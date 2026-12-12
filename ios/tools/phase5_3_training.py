"""Isolated Fairy Forest training with bounded progress and verified menu resume."""
import argparse
from collections import Counter
from pathlib import Path
import json
import logging
import re
import numpy as np
from PIL import Image
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ios import runner
from ios.training_menu import matches as training_menu_matches
import tasks
from maa.event_sink import NotificationType
from maa.pipeline import JOCR
from ios.tools.phase5_3_ranked_boss10 import JOB, LOAD
from ios.tools.phase5_3_usb_bench import summarize

ENTRY = "无尽挑战_点击内部的开始训练"
SELECTION_PLAN = "iOS_训练选卡恢复_不计数规划"
ADVANCE = "无尽局内_过关_训练"
SETTLE = ("无尽局内_继续挑战", "无尽训练_继续训练", "无尽挑战_jumpback_继续挑战")
NO_RESTART = ("无尽挑战_失败", "无尽挑战_提示_返回地图", "无尽挑战_收尾重开",
              "通用_重开_暂停", "通用_重开", "无尽局内_过关_正赛")
TERMINAL = dict(action="DoNothing", next=[], on_error=[], pre_delay=0, post_delay=0)

def menu_matches(session, frame, level):
    """Read-only identity: selected tile number + world + training title + continue button."""
    def ocr(frame, roi, pattern):
        job = session.tasker.post_recognition("OCR", JOCR(
            roi=roi, expected=[pattern], threshold=0.75), frame)
        try:
            session.wait(job, 3)
        except RuntimeError:
            if not job.failed:
                raise
            return False
        detail = job.get()
        return bool(detail and detail.nodes and detail.nodes[-1].recognition.hit)
    return training_menu_matches(frame, level, ocr)


def verify_live_menu(session, level):
    # Acquire each frame after the preceding recognition. Never use session.last twice.
    for _ in range(2):
        if not menu_matches(session, session.capture(), level):
            raise RuntimeError(f"Cannot confirm Fairy Forest training menu at level {level}; no task posted")


def _load_bgr(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"))[:, :, ::-1].copy()


def _same_selection(reference, live):
    if reference.shape != live.shape:
        return False
    # Stable identity panels: card slots, board/selection detail, start button and title.
    from ios.training_menu import _ref_roi
    for spec in ((88,83,116,521), (254,145,530,172), (1340,647,195,55), (406,1,233,42)):
        x,y,w,h=_ref_roi(live,spec)
        a=reference[y:y+h,x:x+w].astype(np.int16)
        b=live[y:y+h,x:x+w].astype(np.int16)
        if np.abs(a-b).mean() > 3.0:
            return False
    return True


def verify_selection_checkpoint(session, run_id, level, reconnect_shot=None):
    # Selection itself has no level/mode label. Require a recent, terminal,
    # ordered training trace AND matching untouched selection on two fresh frames.
    if not re.fullmatch(r"\d{8}-\d{6}-\d{6}", run_id or ""):
        raise ValueError("invalid training checkpoint run")
    folder=ROOT/"ios/runs"/run_id
    metrics=json.loads((folder/"phase53_training_metrics.json").read_text(encoding="utf-8"))
    outcome=json.loads((folder/"task_result.json").read_text(encoding="utf-8"))
    if outcome.get("business_status") != "PARTIAL" or outcome.get("framework_status") != "ERROR":
        raise RuntimeError("checkpoint run was not an interrupted training task")
    completed = metrics["start_level"] + metrics["advances"]
    if completed != (level if reconnect_shot else level-1):
        raise RuntimeError("checkpoint level or last run state is inconsistent")
    if not 0 <= time.time()-(folder/"task_result.json").stat().st_mtime <= 1800:
        raise RuntimeError("selection checkpoint is stale")
    # Refuse obsolete episodes if another verified training run already started.
    if any(f.parent.name > run_id and f.parent != session.folder
           for f in folder.parent.glob("*/phase53_boss_events.jsonl")):
        raise RuntimeError("another training run has superseded this checkpoint")
    actions=sorted((f for f in folder.glob("*.png") if re.match(r"^\d+-", f.name)),
                   key=lambda f:int(f.name.split("-",1)[0]))
    if reconnect_shot:
        if not re.fullmatch(r"\d{8}-\d{6}-\d{6}", reconnect_shot) or reconnect_shot <= run_id:
            raise RuntimeError("invalid post-reconnect screenshot run")
        ref_path=folder.parent/reconnect_shot/"before.png"
        if (not str(outcome.get("reason", "")).startswith("RuntimeError: iOS 截图持续为空")
                or not 0 <= time.time()-ref_path.stat().st_mtime <= 180
                or len(actions)<4
                or not all(token in f.name for token,f in zip(
                    ("继续训练","过关_训练","跳转_"),actions[-3:]))
                or not menu_matches(session,_load_bgr(folder/"last-frame.png"),level)
                or not any(session.recognize("无尽局内_恭喜过关",_load_bgr(f)) for f in actions[-9:-3])):
            raise RuntimeError("no verified continuation from training menu after USB failure")
    else:
        ref_path=folder/"error.png"
        if (len(actions)<2 or not menu_matches(session,_load_bgr(actions[-1]),level)
                or not menu_matches(session,_load_bgr(folder/"last-frame.png"),level)
                or not session.recognize("无尽局内_恭喜过关",_load_bgr(actions[-2]))):
            raise RuntimeError("missing previous victory and next-stage menu proof")
    ref=_load_bgr(ref_path)
    for _ in range(2):
        live=session.capture()
        if (not _same_selection(ref,live)
                or not session.recognize("无尽挑战_识别开始战斗_清空卡牌",live)
                or not session.recognize("无尽挑战_识别开始战斗",live)):
            raise RuntimeError("selection differs from the terminal checkpoint; no task posted")


def scoped(override, resume=False, menu=False, selection=False):
    override[LOAD]["next"] = [SETTLE[1] if menu else SETTLE[0] if resume else ENTRY]
    if selection:
        override[LOAD]["next"]=[SELECTION_PLAN]
        param=dict(override.get(ADVANCE,{}).get("custom_action_param",{}))
        param.update({"训练模式":True,"计数":False})
        override[SELECTION_PLAN]=dict(action="Custom", custom_action="JobSetPlan",
            custom_action_param=param, pre_delay=0,post_delay=0,
            next=["无尽挑战_跳转_未变","无尽挑战_跳转_变化"])
    for n in NO_RESTART:
        override.setdefault(n, {}).update(TERMINAL)
    for n in ("无尽挑战_点击内部的开始挑战", "无尽挑战_点击开始挑战", "无尽补给_使用金币查看"):
        override.setdefault(n, {}).update(action="DoNothing", next=[], enabled=False)
    override.setdefault(ENTRY, {}).update(expected=["开始训练"])

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--execute", action="store_true")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--resume-after", type=int, default=0)
    mode.add_argument("--resume-menu", type=int, help="Highlighted next level on the Fairy Forest training menu")
    mode.add_argument("--resume-selection", type=int, help="Verified current stage selection after a bounded run")
    ap.add_argument("--checkpoint-run", help="Terminal run ID with paired victory/menu/selection images")
    ap.add_argument("--reconnect-shot", help="Recent read-only screenshot after a USB interruption")
    ap.add_argument("--stop-at", type=int, default=5)
    a = ap.parse_args()
    if not 0 <= a.resume_after < a.stop_at <= 149:
        ap.error("invalid training level range")
    if a.resume_after and a.resume_after % 5:
        ap.error("resume requires an already cleared Boss settlement")
    if a.resume_menu is not None and not 2 <= a.resume_menu <= a.stop_at:
        ap.error("menu level must be between 2 and the requested final level")
    if (a.resume_selection is not None) != bool(a.checkpoint_run):
        ap.error("--resume-selection and --checkpoint-run must be given together")
    if a.reconnect_shot and not a.resume_selection:
        ap.error("--reconnect-shot requires --resume-selection")
    if a.resume_selection is not None and not 2 <= a.resume_selection <= a.stop_at:
        ap.error("selection level outside target range")
    # Continue-training owns the only +1; initialize to the cleared level, not the menu level.
    start = a.resume_menu - 1 if a.resume_menu is not None else a.resume_selection or a.resume_after or 1
    cap = a.stop_at - start
    cfg = {"tasks":{"无尽挑战(beta)":{
        "无尽模式_重构":"训练模式","无尽_起始关卡":str(start),
        "无尽挑战_选择世界":"童话世界","作业集模式":"使用本地作业集",
    }}}
    original_plan = runner.Catalog.plan
    def plan(self, tasks, settings, job):
        items = original_plan(self, tasks, cfg, job)
        assert len(items) == 1 and items[0].override[LOAD]["custom_action_param"]["起始关卡"] == start
        scoped(items[0].override, bool(a.resume_after), a.resume_menu is not None, a.resume_selection is not None)
        return items
    runner.Catalog.plan = plan
    original_run = runner.run_task
    original_capture = runner.IOSPlatformController.screencap
    captures = []
    state = dict(count=0, armed=False)
    events = []
    def status(session, kind, **kwargs):
        event = dict(event=kind, level=start+state["count"], time=time.time(), **kwargs)
        events.append(event)
        with (session.folder/"phase53_boss_events.jsonl").open("a",encoding="utf-8") as f:
            print(json.dumps(event,ensure_ascii=False),file=f)
    def timed_capture(self):
        t0=time.perf_counter()
        captured_level=start+state["count"]
        try:
            return original_capture(self)
        finally:
            snap=self.current_snapshot
            captures.append(dict(start=t0,end=time.perf_counter(),
                                 scene=getattr(snap,"base_scene",None),level=captured_level))
    class TrainingLog(tasks.NodeLog):
        def on_node_action(self, context, noti_type, detail):
            name = getattr(detail, "name", "")
            level = start+state["count"]
            if noti_type == NotificationType.Starting and level % 5 == 0:
                if name in ("无尽挑战_重开计数_boss", "无尽挑战_失败", "无尽挑战_收尾重开"):
                    status(self.session, name)
            if name == ADVANCE and noti_type == NotificationType.Succeeded:
                if level % 5 == 0 and level != (start if a.resume_menu is not None else a.resume_after):
                    status(self.session, "boss_advanced")
                state["count"] += 1
                if state["count"] == cap:
                    state["armed"] = bool(context.override_pipeline({n: TERMINAL for n in SETTLE}))
                    logging.info("Training final stop armed at level %s: %s", a.stop_at, state["armed"])
                    if not state["armed"]:
                        self.session.controller.error = "Unable to arm final training stop"
                        self.session.tasker.post_stop()
            return super().on_node_action(context, noti_type, detail)
    def invoke(session, entry, override):
        scoped(override, bool(a.resume_after), a.resume_menu is not None, a.resume_selection is not None)
        if a.resume_selection is not None:
            verify_selection_checkpoint(session,a.checkpoint_run,a.resume_selection,a.reconnect_shot)
        elif a.resume_menu is not None:
            verify_live_menu(session, a.resume_menu)
        elif a.resume_after:
            if not (session.recognize("无尽局内_恭喜过关", session.last)
                    and session.recognize(SETTLE[0], session.last)):
                raise RuntimeError("expected a cleared training Boss settlement; no task posted")
        elif not session.recognize(ENTRY, session.last):
            raise RuntimeError("training start screen was not recognized; no task posted")
        if cap == 0:
            state["armed"] = True
            override.update({n: {**override.get(n, {}), **TERMINAL} for n in SETTLE})
        status(session, "started", stop_at=a.stop_at, resume_after=a.resume_after, resume_menu=a.resume_menu,resume_selection=a.resume_selection)
        runner.IOSPlatformController.screencap = timed_capture
        tasks.NodeLog = TrainingLog
        try:
            executed = original_run(session, entry, override)
            if state["armed"] and state["count"] == cap:
                if session.recognize("无尽局内_恭喜过关", session.last):
                    status(session, "final_victory")
                elif a.stop_at < 149 and menu_matches(session, session.last, a.stop_at + 1):
                    status(session, "final_victory_verified_next_menu", next_level=a.stop_at+1)
            return executed
        finally:
            sink = session.last_sink
            battle = [v for v in captures if v["scene"]=="battle"]
            timing = [1000*(v["end"]-v["start"]) for v in battle]
            gaps = [1000*(b["end"]-c["end"]) for c,b in zip(captures,captures[1:])
                    if c["scene"]==b["scene"]=="battle"]
            bosses={}
            for lv in sorted({v["level"] for v in battle if v["level"] % 5 == 0 and v["level"] > a.resume_after}):
                sample=[v for v in battle if v["level"]==lv]
                bosses[lv]={"capture_ms":summarize([1000*(v["end"]-v["start"]) for v in sample]),
                            "frame_gap_ms":summarize([1000*(b["end"]-c["end"]) for c,b in zip(captures,captures[1:])
                                 if c["level"]==b["level"]==lv and c["scene"]==b["scene"]=="battle"])}
            result = dict(advances=state["count"], final_stop_armed=state["armed"],
                          start_level=start, stop_at=a.stop_at, bosses=bosses, boss_events=events,
                          nodes=Counter(getattr(sink,"names",[])),
                          hits=Counter(getattr(sink,"reco_hits",[])),
                          all_captures=len(captures), battle_capture_ms=summarize(timing),
                          consecutive_battle_frame_gaps_ms=summarize(gaps))
            (session.folder/"phase53_training_metrics.json").write_text(
                json.dumps(result,ensure_ascii=False,indent=2), encoding="utf-8")
            (session.folder/"phase53_training_frames.json").write_text(
                json.dumps(captures,ensure_ascii=False), encoding="utf-8")
            logging.info("Phase 5.3 timing: %s", {k:v for k,v in result.items() if k not in ("nodes","hits")})
    runner.run_task=invoke
    sys.argv=[str(ROOT/"ios"/"runner.py"),"--log-level","debug","run","endless","--jobset",JOB,"--timeout","7200" if a.stop_at > 10 else "1200"]
    if not a.execute:
        sys.argv.append("--plan")
    return runner.main()


if __name__ == "__main__":
    raise SystemExit(main())
