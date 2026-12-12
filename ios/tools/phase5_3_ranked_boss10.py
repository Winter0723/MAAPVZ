"""Single-attempt ranked Boss acceptance. Defaults to an offline plan."""
import argparse
import hashlib
import json
import logging
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ios import runner

JOB = "pvz_20261210_090646_squad"
DIGEST = "7ec1c107fa20f95d33aa86eaaa8fe7e71814728cb15be0a4a22fbacf3decddde"
LOAD = "无尽挑战_加载作业集代码"
PICK = "无尽挑战_识别开始战斗"
STOP = (
    "无尽局内_继续挑战", "无尽挑战_jumpback_继续挑战",
    "无尽局内_过关_正赛", "无尽训练_继续训练",
    "无尽挑战_失败", "无尽挑战_提示_返回地图",
    "无尽挑战_收尾重开", "无尽挑战_重开计数_收尾",
    "通用_重开_暂停", "通用_重开",
)
BLOCK = ("无尽挑战_点击竞技", "无尽挑战_点击无尽挑战",
         "无尽挑战_点击开始挑战", "无尽挑战_149点击开始挑战",
         "无尽局内_补给", "无尽补给_使用金币查看")


def isolated(override):
    override[LOAD]["next"] = [PICK]
    for node in STOP:
        override.setdefault(node, {}).update(
            action="DoNothing", next=[], on_error=[], pre_delay=0, post_delay=0,
        )
    for node in BLOCK:
        override.setdefault(node, {}).update(enabled=False, action="DoNothing", next=[])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--execute", action="store_true", help="requires confirmed ranked Boss 10 selection screen")
    ap.add_argument('--confirm-exact-formation', action='store_true',
                    help='confirm slot identities and existing board match the authored Boss jobset')
    a = ap.parse_args()
    if a.execute and not a.confirm_exact_formation:
        ap.error('refusing a ranked attempt without exact card-slot and board confirmation')
    src = ROOT / "assets" / "resource" / "jobs" / (JOB + ".json")
    if hashlib.sha256(src.read_bytes()).hexdigest() != DIGEST:
        ap.error("original jobset digest changed")
    cfg = {"tasks": {"无尽挑战(beta)": {
        "作业集模式": "使用本地作业集",
        "无尽模式_重构": "正赛",
        "何处开启": "关内",
        "无尽_起始关卡": "10",
        "无尽挑战_选择世界": "童话世界",
        "无尽挑战_打几轮": {"重复次数": "0"},
    }}}
    orig = runner.Catalog.plan
    def plan(self, tasks, settings, job):
        items = orig(self, tasks, cfg, job)
        if len(items) != 1 or items[0].override[LOAD]["custom_action_param"].get("起始关卡") != 10:
            raise RuntimeError("failed to set a single ranked Boss 10 plan")
        isolated(items[0].override)
        return items
    runner.Catalog.plan = plan
    orig_run = runner.run_task
    def guarded_run(session, entry, override):
        # Reassert after the platform's per-device ROI overrides have merged.
        isolated(override)
        frame = session.last
        state, _ = session.scene_resolver.resolve(frame)
        if state.base_scene != "selection" or not state.is_safe or not session.recognize(PICK, frame):
            raise RuntimeError("expected the confirmed Boss 10 ranked plant-selection screen; no task posted")
        try:
            return orig_run(session, entry, override)
        finally:
            sink = session.last_sink
            terminal = [n for n in getattr(sink, "names", ()) if n in STOP]
            logging.info("Boss10 isolated terminal nodes: %s", terminal)
            (session.folder / "boss10_isolated_result.json").write_text(
                json.dumps({"terminal_nodes": terminal}, ensure_ascii=False, indent=2), encoding="utf-8")
    runner.run_task = guarded_run
    sys.argv = [str(ROOT / "ios" / "runner.py"), "--log-level", "debug",
                "run", "endless", "--jobset", JOB, "--timeout", "420"]
    if not a.execute:
        sys.argv.append("--plan")
    return runner.main()


if __name__ == "__main__":
    raise SystemExit(main())
