"""MaaPVZ 真机 Runner。调试手势使用当前短边缩放后的完整截图坐标。"""
import argparse
import json
import logging
import signal
import sys
import time
from dataclasses import astuple
from datetime import datetime
from pathlib import Path
import subprocess
from maa.agent_client import AgentClient

from PIL import Image
from maa.define import LoggingLevelEnum
from maa.resource import Resource
from maa.tasker import Tasker

import device
from tasks import run_task
from interface import Catalog, merge_nodes
from virtual_controller import VirtualController

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "assets" / "resource"
CONFIG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
HOME_NODES = ["定位_主界面_ui_" + label for label in ("商店", "日常", "竞技", "植物")]
PLATFORM = json.loads((HERE / "profiles/platform.json").read_text(encoding="utf-8"))


class Session:
    def __init__(self, folder):
        self.folder = folder
        self.controller = self.resource = self.tasker = self.last = None
        self.deadline = time.monotonic() + CONFIG["task_timeout_seconds"]
        self.agent_client = None
        self.agent_proc = None

    def wait(self, job, seconds=12):
        limit = min(self.deadline, time.monotonic() + seconds)
        while not job.done:
            if time.monotonic() >= limit:
                raise TimeoutError("Maa 操作超时")
            time.sleep(0.04)
        if not job.succeeded:
            raise RuntimeError("Maa 操作失败，请检查日志和 USB 连接")
        return job

    def load(self, profile, logical=True, roots=(BASE,)):
        if not all((BASE / "model" / "ocr" / name).is_file()
                   for name in ("det.onnx", "rec.onnx", "keys.txt")):
            raise RuntimeError("缺少中文 OCR 模型，请运行 tools/configure.py")
        self.resource = Resource()
        self.resource.use_cpu()
        for root in roots:
            self.wait(self.resource.post_bundle(root), 25)
        if profile:
            overlay = HERE / profile["logical_resource"]
            self.wait(self.resource.post_bundle(overlay))
        if logical and not self.resource.override_pipeline(PLATFORM):
            raise RuntimeError("iOS 平台覆盖加载失败")
        self.tasker = self.tasker or Tasker()
        if not self.tasker.bind(self.resource, self.controller):
            raise RuntimeError("Tasker 绑定失败")

    def capture(self, name=None):
        frame = self.wait(self.controller.post_screencap()).get()
        if frame is None or not frame.size:
            raise RuntimeError("截图为空")
        self.last = frame
        if name:
            self.save(name)
        if frame[::4, ::4].max() < 16:
            raise RuntimeError("黑屏")
        return frame

    def save(self, name):
        Image.fromarray(self.last[:, :, 2::-1]).save(self.folder / (name + ".png"))

    def recognize(self, name, frame):
        definition = self.resource.get_node_object(name)
        if not definition:
            raise ValueError("找不到节点 " + name)
        rec = definition.recognition
        if rec.type not in ("TemplateMatch", "OCR", "And", "Or"):
            raise RuntimeError("不支持的识别类型 " + str(rec.type))
        job = self.tasker.post_recognition(rec.type, rec.param, frame)
        # A miss may return a failed task status with recognition detail.
        try:
            self.wait(job)
        except RuntimeError:
            if not job.failed:
                raise
        detail = job.get()
        node = detail.nodes[-1].recognition if detail and detail.nodes else None
        box = astuple(node.box) if node and node.hit and node.box else None
        candidates = node.raw_detail.get("all", []) if node and isinstance(node.raw_detail, dict) else []
        score = max((item["score"] for item in candidates if isinstance(item, dict) and "score" in item),
                    default=None)
        record = {"node": name, "roi": getattr(rec.param, "roi", None), "hit": bool(box), "box": box,
                  "score": getattr(node.best_result, "score", None) if box else score}
        logging.info(json.dumps(record, ensure_ascii=False))
        return box

    def close(self):
        if self.tasker and self.tasker.running:
            stop = self.tasker.post_stop()
            until = time.monotonic() + 4
            while not stop.done and time.monotonic() < until:
                time.sleep(0.05)
        self.stop_agent()
        if isinstance(self.controller, VirtualController):
            self.controller.release()
        self.tasker = self.resource = self.controller = None

    def start_agent(self):
        self.agent_client = AgentClient()

        if not self.agent_client.bind(self.resource):
            raise RuntimeError("Agent 绑定失败")

        self.agent_client.set_timeout(20000)

        with (self.folder / "agent.log").open("ab") as log:
            self.agent_proc = subprocess.Popen(
                [
                    sys.executable,
                    "-X", "utf8",
                    "-u",
                    str(HERE.parent / "agent/main.py"),
                    self.agent_client.identifier
                ],
                stdout=log,
                stderr=subprocess.STDOUT
            )

        if not self.agent_client.connect():
            raise RuntimeError("AgentServer 连接失败")

        logging.info("AgentServer 连接成功")
        logging.info("自定义动作: %s", self.resource.custom_action_list)
        logging.info("自定义识别: %s", self.resource.custom_recognition_list)

    def stop_agent(self):
        try:
            if self.agent_client is not None:
                if self.agent_client.connected:
                    self.agent_client.disconnect()
        finally:
            if self.agent_proc is not None:
                if self.agent_proc.poll() is None:
                    self.agent_proc.terminate()
                    try:
                        self.agent_proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        self.agent_proc.kill()
                        self.agent_proc.wait()

            self.agent_proc = None
            self.agent_client = None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--udid", help="选择已发现的 USB 设备")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd in ("devices", "tasks", "bundle", "start", "stop"):
        sub.add_parser(cmd)
    sub.add_parser("list")
    sub.add_parser("options").add_argument("task")
    sub.add_parser("shot").add_argument("--raw", action="store_true", help="使用设备原始尺寸")
    probe = sub.add_parser("probe")
    probe.add_argument("--original", action="store_true")
    probe.add_argument("nodes", nargs="*")
    run = sub.add_parser("run")
    run.add_argument("task", nargs="+", help="原版任务名、预设名或别名")
    run.add_argument("--config", type=Path, help="任务选项 JSON 文件")
    run.add_argument("--plan", action="store_true", help="仅解析任务及覆盖")
    run.add_argument("--jobset", help="无尽挑战使用的本地作业集代码")
    run.add_argument("--timeout", type=int, help="每个原版任务的秒数上限")
    run.add_argument("--agent", action="store_true")
    sub.add_parser("tap").add_argument("coords", nargs=2, type=int)
    sub.add_parser("swipe").add_argument("coords", nargs=4, type=int)
    args = parser.parse_args()
    catalog = Catalog(HERE.parent / "assets/interface.json", CONFIG)
    if args.cmd == "list":
        print(json.dumps({"tasks": list(catalog.tasks), "presets": list(catalog.presets),
                          "aliases": CONFIG["aliases"], "shortcuts": list(CONFIG["shortcuts"])},
                         ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "options":
        try:
            print(json.dumps(catalog.describe(args.task), ensure_ascii=False, indent=2))
        except ValueError as exc:
            parser.error(str(exc))
        return 0
    if args.cmd == "run":
        try:
            settings = json.loads(args.config.read_text(encoding="utf-8")) if args.config else {}
            plan = catalog.plan(args.task, settings, args.jobset)
            for item in plan:
                merge_nodes(item.override, PLATFORM)
            if args.timeout is not None and args.timeout <= 0:
                raise ValueError("超时秒数必须大于零")
            if args.plan:
                print(json.dumps([vars(t) for t in plan], ensure_ascii=False, indent=2))
                return 0
            if not plan:
                print("此预设没有启用的任务")
                return 0
        except (OSError, KeyError, TypeError, ValueError) as exc:
            parser.error(str(exc))
    if args.cmd == "tasks":
        print(json.dumps({**CONFIG["aliases"], **{k: v["entry"] for k, v in CONFIG["shortcuts"].items()}},
                         ensure_ascii=False, indent=2))
        return 0
    folder = HERE / "runs" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True, mode=0o700)
    logging.basicConfig(level=logging.INFO, format="[ios] %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler(folder / "runner.log", encoding="utf-8")])
    logging.info("记录目录 %s", folder)
    Tasker.set_log_dir(folder)
    Tasker.set_stdout_level(LoggingLevelEnum.Off)
    session = Session(folder)
    try:
        found = device.devices()
        if args.cmd == "devices":
            print(json.dumps(found))
            return 0
        udid = args.udid or (found[0] if len(found) == 1 else None)
        if udid not in found:
            raise RuntimeError("没有唯一匹配的 USB 设备，请检查连接或指定 --udid")
        if args.cmd in ("bundle", "start", "stop"):
            app = device.game(udid, CONFIG["app_names"])
            logging.info("%s", app)
            if args.cmd == "bundle":
                print(app["bundle_id"])
                return 0
        session.controller = device.connect(udid, CONFIG["controller"],
                                           args.cmd == "shot" and args.raw, session.wait)
        if args.cmd in ("start", "stop"):
            method = (session.controller.post_start_app if args.cmd == "start"
                      else session.controller.post_stop_app)
            session.wait(method(app["bundle_id"]))
            return 0
        frame = session.capture("before")
        h, w = frame.shape[:2]
        logging.info("原始尺寸 %s，当前帧 %dx%d", session.controller.resolution, w, h)
        if args.cmd == "shot":
            return 0
        if args.cmd in ("tap", "swipe"):
            points = args.coords
            if not all(0 <= x < w and 0 <= y < h for x, y in zip(points[::2], points[1::2])):
                raise ValueError("坐标越界")
            job = (session.controller.post_click(*points) if len(points) == 2
                   else session.controller.post_swipe(*points, 400))
            session.wait(job)
            time.sleep(0.8)
            session.capture("after")
            return 0
        profile = next((p for p in CONFIG["profiles"] if p["frame"] == [w, h]), None)
        if args.cmd == "run" and not profile:
            raise RuntimeError("此尺寸尚无实测配置，可使用 probe --original")
        if profile and not (args.cmd == "probe" and args.original):
            logging.info("画面配置 %s", profile["name"])
        if args.cmd == "probe":
            session.load(None if args.original else profile, logical=not args.original)
            matches = [session.recognize(n, frame) for n in args.nodes or HOME_NODES]
            return 0 if all(matches) else 2
        native = session.controller
        for i, item in enumerate(plan, 1):
            if len(plan) > 1:
                session.folder = folder / f"{i:02d}"
                session.folder.mkdir()
            session.deadline = time.monotonic() + (args.timeout or 300)
            session.controller = VirtualController(native, profile, HERE / profile["geometry"],
                                                   CONFIG["game_bundle_id"])
            if not session.controller.set_screenshot_use_raw_size(True):
                raise RuntimeError("逻辑帧配置失败")
            session.wait(session.controller.post_connection())
            session.load(profile, logical=True, roots=catalog.resources)
            session.start_agent()
            logging.info("执行 %s，入口 %s", item.name, item.entry)
            session.capture("task-before")
            run_task(session, item.entry, item.override)
            session.stop_agent()
            session.controller.release()
        return 0
    except (Exception, KeyboardInterrupt) as error:
        logging.error("%s: %s", type(error).__name__, error)
        if session.tasker and session.tasker.running:
            session.tasker.post_stop()
        if session.last is not None:
            session.save("last-frame")
        controller = session.controller
        connected = controller.connected() if isinstance(controller, VirtualController) else (
            controller is not None and controller.connected)
        if connected:
            try:
                session.deadline = time.monotonic() + 3
                session.capture("error")
            except Exception as capture_error:
                logging.error("异常截图失败 %s", capture_error)
        return 1
    finally:
        session.close()


if __name__ == "__main__":
    def interrupt(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupt)
    sys.exit(main())
