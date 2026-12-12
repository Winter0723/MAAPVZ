"""One Fairy Forest ranked round, from a verified post-reset level-1 menu."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ios import runner
import tasks  # same top-level module used by ios.runner.run_task
from maa.event_sink import NotificationType
from maa.pipeline import JRecognitionType, JOCR

LOAD = "无尽挑战_加载作业集代码"
AUTO = "无尽挑战_自动计数"
BEGIN = "无尽挑战_点击内部的开始挑战"
ADV = "无尽局内_过关_正赛"
RETRY_PLAN = "iOS_正赛败后同关_不计数规划"
DEFEAT = "无尽挑战_失败"
BACK = "无尽挑战_提示_返回地图"
DECK_PANEL = "无尽_确认在编队界面"
BATTLE_START = "无尽挑战_选取植物_开始战斗"
MAIN_SETTLE = "无尽局内_继续挑战"
SETTLE = (MAIN_SETTLE, "无尽挑战_jumpback_继续挑战")
STRICT_OFF = ("无尽挑战_重置", "无尽挑战_重置_开始挑战", "无尽挑战_方案1_失败后重置",
              "无尽挑战_计数重复次数", "无尽补给_使用金币查看", "无尽训练_继续训练")
JOB = "pvz_20261210_090646_squad"
SHA = "7ec1c107fa20f95d33aa86eaaa8fe7e71814728cb15be0a4a22fbacf3decddde"
HALT = {"action":"DoNothing","next":[],"on_error":[],"pre_delay":0,"post_delay":0}
CONF = {"tasks": {"无尽挑战(beta)": {
    "作业集模式":"使用本地作业集","无尽模式_重构":"正赛","何处开启":"主界面",
    "无尽挑战_选择世界":"童话世界","无尽挑战_打几轮":{"重复次数":"0"},
}}}


def scoped(ov, resume_after=0, resume_selection=0, resume_post_click=False):
    ov.setdefault(LOAD,{}).update(next=[BATTLE_START if resume_post_click else DECK_PANEL if resume_selection else MAIN_SETTLE if resume_after else AUTO])
    ov.setdefault(AUTO,{}).update(next=[BEGIN])
    for name in STRICT_OFF:
        ov.setdefault(name,{}).update(enabled=False, action="DoNothing", next=[])
    return ov


def ocr(session, img, roi, expected):
    job = session.tasker.post_recognition(JRecognitionType.OCR, JOCR(roi=roi, expected=[expected]), img)
    try:
        session.wait(job, 10)
    except RuntimeError:
        if job.failed:
            return False
        raise
    d=job.get()
    return bool(d and d.nodes and d.nodes[-1].recognition and d.nodes[-1].recognition.hit)



class RankedSettlementRecovery:
    """Recovery is allowed only for a still-unclicked victory of a known entered level."""

    def __init__(self, limit=8):
        self.entered = set()
        self.continue_attempted = set()
        self.defeated = set()
        self.recovered = set()
        self.limit = limit

    def observe(self, level, name):
        if name in ("无尽挑战_进入到局内", "无尽挑战_进入到局内_boss"):
            self.entered.add(level)
        elif name in SETTLE:
            # Starting, not Succeeded: a Windows or USB failure can lose the acknowledgement.
            self.continue_attempted.add(level)
        elif name == DEFEAT:
            self.defeated.add(level)

    def allowed(self, level, target):
        return (1 <= level <= target <= 149 and len(self.recovered) < self.limit
                and level in self.entered and level not in self.defeated
                and level not in self.continue_attempted and level not in self.recovered)

    def claim(self, level, target):
        if not self.allowed(level, target):
            return False
        self.recovered.add(level)
        return True


def is_ranked_victory(session, frame, level, *, require_continue=True):
    return bool(
        frame.shape[:2] == (720, 1558)
        and session.recognize("无尽局内_恭喜过关", frame)
        # Ordinary labels sit on the right; boss labels are centered above the banner.
        and any(ocr(session,frame,roi,rf"第\s*{level}\s*关")
                for roi in ((867,42,124,45),(1008,72,184,48)))
        and ocr(session, frame, (680,158,195,49), "当前积分")
        and not ocr(session, frame, (470,438,615,64), "训练中不会累积")
        and (not require_continue or session.recognize(MAIN_SETTLE, frame))
    )


def verify_ranked_victory(session, level, *, require_continue=True, seconds=22, frames=10):
    """Fresh stable visual proof, no cached frame, input or stage counter mutations."""
    original_deadline = session.deadline
    end = min(original_deadline, time.monotonic()+seconds)
    session.deadline = end
    consecutive = 0
    try:
        for _ in range(frames):
            if time.monotonic() >= end or session.tasker.running or session.controller.error:
                return False
            image = session.capture()
            hit = is_ranked_victory(session,image,level,require_continue=require_continue)
            consecutive = consecutive + 1 if hit else 0
            if consecutive == 2:
                return time.monotonic() < end
    except (RuntimeError, TimeoutError, ConnectionError):
        return False
    finally:
        session.deadline = original_deadline
    return False


def verify_exit_view(session, predicate, name, seconds=18):
    """Two fresh matching frames; a timeout never causes a click."""
    old = session.deadline
    end = min(old, time.monotonic() + seconds)
    session.deadline = end
    hits = 0
    try:
        while time.monotonic() < end:
            frame = session.capture()
            hits = hits + 1 if frame.shape[:2] == (720,1558) and predicate(frame) else 0
            if hits == 2 and time.monotonic() < end:
                session.save(name)
                return True
            time.sleep(.25)
    except (RuntimeError, TimeoutError, ConnectionError):
        return False
    finally:
        session.deadline = old
    return False


def exit_ranked149_home(session, *, from_panel=False):
    """Leave a confirmed lv149 victory without starting lv150 or resetting."""
    def text(frame, roi, pattern):
        return ocr(session,frame,roi,pattern)
    def entrance(frame):
        return all(text(frame,roi,pat) for roi,pat in (
            ((645,194,270,74),r"挑战第\s*1[5sS]0\s*关"),
            ((349,607,226,69),"^返回$"),((980,607,244,73),"^开始挑战$")))
    def panel(frame):
        if not all(text(frame,roi,pat) for roi,pat in (
            ((680,30,210,65),"^无尽挑战$"),((680,551,200,64),"^无尽商店$"),
            ((943,550,207,69),"^开始挑战$"))):
            return False
        box=session.recognize("定位_主界面_ui_关闭按钮",frame)
        return bool(box and 1146 <= box[0]+box[2]/2 <= 1215
                    and 48 <= box[1]+box[3]/2 <= 111)
    def home(frame):
        return not text(frame,(680,30,210,65),"^无尽挑战$") and all(
            session.recognize(n,frame) for n in runner.HOME_NODES)
    if not from_panel:
        def victory(frame):
            return (is_ranked_victory(session,frame,149,require_continue=False) and
                    text(frame,(482,607,253,68),"^返回入口$"))
        if not verify_exit_view(session,victory,"ranked-149-before-exit"):
            return False
        session.wait(session.controller.post_click(608,643))
        if not verify_exit_view(session,entrance,"ranked-149-after-return-entry"):
            return False
        session.wait(session.controller.post_click(460,642))
    if not verify_exit_view(session,panel,"ranked-149-before-close-panel"):
        return False
    session.wait(session.controller.post_click(1183,81))
    return verify_exit_view(session,home,"ranked-149-returned-home")


def build_settlement_reentry(override, level):
    import copy
    ov = copy.deepcopy(override)
    scoped(ov, resume_after=level)
    # Enter at LOAD, never the top-level route, so the verified panel remains untouched
    # until the original Continue node and its original ranking count hook.
    ov[LOAD]["custom_action_param"].update({"起始关卡": level, "重置": True})
    ov[LOAD]["recognition"] = "DirectHit"
    ov[LOAD]["on_error"] = []
    if level == 149:
        for name in SETTLE:
            ov.setdefault(name, {}).update(HALT)
    return ov


def run_ranked_pipeline(session, entry, override, *, run_once, state, target, recovery, event,
                        retry_failed=False):
    """Run original nodes. Recover only typed pipeline failures with visual proof."""
    next_entry, next_override = entry, override
    all_nodes = []
    try:
        while True:
            try:
                all_nodes.extend(run_once(session,next_entry,next_override))
                break
            except tasks.PipelineIncomplete as exc:
                level=state["current"]
                if (retry_failed or not recovery.allowed(level,target)
                        or session.tasker.running or session.controller.error
                        or not session.tasker.controller.connected
                        or session.agent_proc is None or session.agent_proc.poll() is not None):
                    raise
                if not verify_ranked_victory(session,level,require_continue=(level!=target)):
                    raise
                if not recovery.claim(level,target):
                    raise
                all_nodes.extend(getattr(getattr(session,"last_sink",None),"names",()))
                diag=session.folder/"failure_report.json"
                if diag.is_file():
                    (session.folder/f"ranked-recovered-failure-{level}.json").write_bytes(diag.read_bytes())
                session.save(f"ranked-recovered-victory-{level}")
                event(session,"victory_recovered",reason=str(exc))
                if level==target:
                    event(session,"final_victory",recovered=True)
                    return all_nodes
                next_entry, next_override=LOAD,build_settlement_reentry(override,level)
                session.ranked_attempt_prefix=f"recover-{level}-"
        if state["armed"] and state["current"]==target:
            if retry_failed:
                if session.recognize("无尽局内_恭喜过关",session.last):
                    event(session,"final_victory")
                elif session.recognize(DEFEAT,session.last) and session.recognize(BACK,session.last):
                    event(session,"final_defeat")
            elif verify_ranked_victory(session,target,require_continue=False):
                session.save(f"ranked-confirmed-victory-{target}")
                event(session,"final_victory")
        return all_nodes
    finally:
        session.ranked_attempt_prefix=""


def verify_usb_deck_checkpoint(session, level, run_id):
    import numpy as np
    from ios.tools.phase5_3_training import _load_bgr
    if not re.fullmatch(r"\d{8}-\d{6}-\d{6}", run_id or ""):
        raise RuntimeError("第几次运行的 USB 断点无效")
    old=ROOT/"ios"/"runs"/run_id
    ended=old/"task_result.json"
    if not 0 <= time.time()-ended.stat().st_mtime <= 1800:
        raise RuntimeError("旧 USB 断点已过期，不自动开战")
    result=json.loads(ended.read_text(encoding="utf-8"))
    if (result.get("framework_status")!="ERROR" or result.get("business_status")!="PARTIAL"
            or "iOS 截图持续为空" not in str(result.get("reason"))):
        raise RuntimeError("没有经核实的 USB 断线退出记录")
    es=[json.loads(i) for i in (old/"ranked149_events.jsonl").read_text(encoding="utf-8").splitlines()]
    ad=[e for e in es if e.get("event")=="advanced"]
    if (not ad or (ad[-1].get("level"),ad[-1].get("next_level"))!=(level-1,level)
            or not es or es[-1].get("event")!="runner_finished" or es[-1].get("level")!=level
            or any(e.get("level")==level and str(e.get("name","")).startswith("无尽挑战_进入到局内") for e in es)):
        raise RuntimeError("旧计数不能证明本关还未开打")
    ref=_load_bgr(old/"last-frame.png")
    for _ in range(2):
        live=session.capture()
        # An in-flight scroll can finish after USB drops. Ignore only the scrolling
        # squad list; require unchanged deck rail, scene, artifact and sun.
        anchors=((88,83,116,521),(1340,647,195,55),(406,1,233,42),(440,83,175,44),
                 (878,105,128,191),(115,4,117,49),(1026,180,248,384))
        same=live.shape==ref.shape and all(
            np.abs(live[y:y+h,x:x+w].astype(np.int16)-ref[y:y+h,x:x+w].astype(np.int16)).mean()<=3
            for x,y,w,h in anchors)
        if (not same
                or not session.recognize(DECK_PANEL,live)
                or not session.recognize("无尽挑战_识别开始战斗",live)):
            raise RuntimeError("实时选编队画面不符合原断点；未开战")



def verify_ranked18_after_click(session, run_id):
    """Recover the known 17->18 transition with no replay or new settlement click."""
    import numpy as np
    from ios.tools.phase5_3_training import _load_bgr
    if run_id != "20261212-152337-285040":
        raise RuntimeError("该断点仅适用于已核实的第17关→18关续跑")
    runs = ROOT / "ios/runs"
    old = runs / run_id
    pointer = json.loads((runs / "phase53-ranked149-active.json").read_text(encoding="utf-8"))
    if (pointer.get("campaign") != "diamond_reset_fresh" or pointer.get("resumed_after") != 17
            or Path(pointer.get("run_path", "")).resolve() != old.resolve()):
        raise RuntimeError("旧断点已被替换")
    events = [json.loads(x) for x in (old / "ranked149_events.jsonl").read_text(encoding="utf-8").splitlines()]
    report = json.loads((old / "failure_report.json").read_text(encoding="utf-8"))
    log_tail = (old / "maafw.log").read_text(encoding="utf-8").splitlines()[-2200:]
    if not (
        [(e["event"], e["level"]) for e in events] ==
            [("verified_ranked_resume_after", 17), ("node", 17), ("runner_finished", 17)]
        and events[1].get("name") == MAIN_SETTLE
        and any(e.get("name") == ADV and e.get("event") == "action.fail" for e in report["trace"])
        and any('"action":"Click"' in x and f'"name":"{MAIN_SETTLE}"' in x
                and '"success":true' in x for x in log_tail)
    ):
        raise RuntimeError("未核实单次结算点击及计数超时")
    ref = _load_bgr(old / "error.png")
    anchors = ((90,90,112,540),(1350,649,170,47),(425,4,180,37),(882,111,108,183),(113,5,104,42))
    for _ in range(2):
        live = session.capture()
        if (live.shape != ref.shape or not all(
                np.abs(live[y:y+h,x:x+w].astype(np.int16)-ref[y:y+h,x:x+w]).mean() <= 4
                for x,y,w,h in anchors)
                or not ocr(session,live,(397,0,248,50),"选择你的植物")
                or not ocr(session,live,(1342,645,200,63),"^开始战斗$")
                or session.recognize("无尽局内_恭喜过关",live)):
            raise RuntimeError("当前未核实第18关原选卡画面，未触控")

MANUAL65_SOURCE="20261212-152819-191649"
MANUAL65_SELECTION_SHA="6a129842616ca7c26792dcfc9820877b748f6061313d2c1c87f6457d568303b2"

def matches_manual65_selection(ref,live,*,level=65):
    import numpy as np
    if ref.shape!=live.shape or ref.shape[:2]!=(720,1558):
        return False
    # Each card checked separately (one shifted or replaced card cannot average away).
    rects=[(95,83+70*i,102,58,3.5) for i in range(8)]
    # Title, Start, artifact, sun, plant info and visible carried-plant silhouettes
    # along the right edge of the picker. Do not infer hidden squares from the picker.
    rects.extend([(418,1,204,39,3.5),(1342,648,194,53,3.5),(882,92,119,198,3.5),
                  (108,3,111,46,3.5),(242,154,556,219,3.5),
                  (1026,180,248,384,3.5),(871,332,84,95,24),(865,544,85,98,24),
                  (905,388,25,19,20),(916,495,20,23,20),(906,608,24,21,20)])
    if level == 135:
        rects.remove((916,495,20,23,20))  # visible plant's idle motion, other anchors unchanged
    return all(np.abs(live[y:y+h,x:x+w].astype(np.int16)-ref[y:y+h,x:x+w]).mean()<=cap
               for x,y,w,h,cap in rects)

def verify_ranked_manual_restart(session, run_id, level):
    profiles = {
        65: (MANUAL65_SOURCE, MANUAL65_SELECTION_SHA),
        90: ("20261212-163611-548757", "16d4014080d5d820a8bb8382d72be44a7b04466df8424010d54389e32673d53f"),
        135: ("20261212-172810-436758", "6fadb99bf4da4ce6b5dfe82c81b5265506a474054f24ad9c9a28cce9a950fbe6"),
    }
    source, screenshot_hash = profiles[level]
    from ios.tools.phase5_3_training import _load_bgr
    if run_id!=source:
        raise RuntimeError("只接受已核实人工重开且保留阵容的同关记录")
    runs=ROOT/"ios/runs"; old=runs/run_id
    pointer=json.loads((runs/"phase53-ranked149-active.json").read_text(encoding="utf-8"))
    if (pointer.get("campaign")!="diamond_reset_fresh" or pointer.get("target")!=149
            or Path(pointer.get("run_path","")).resolve()!=old.resolve()
            or any(f.parent.name>run_id and f.parent!=session.folder
                   for f in runs.glob("*/ranked149_events.jsonl"))):
        raise RuntimeError("旧正赛断点已被替换")
    r=json.loads((old/"task_result.json").read_text(encoding="utf-8"))
    events=[json.loads(i) for i in (old/"ranked149_events.jsonl").read_text(encoding="utf-8").splitlines()]
    adv=[e for e in events if e.get('event')=='advanced']
    tail=events[events.index(adv[-1])+1:] if adv else []
    if (r.get("framework_status")!="ERROR" or r.get("business_status")!="PARTIAL"
            or not adv or (adv[-1].get("level"),adv[-1].get("next_level"))!=(level-1,level)
            or [(e.get("event"),e.get("level"),e.get("name")) for e in tail] != [
                   ("node",level,"无尽挑战_进入到局内_boss"), ("node",level,"无尽挑战_重开计数_boss"),
                   ("runner_finished",level,None)]):
        raise RuntimeError("原运行不符合人工同关重开记录")
    path=old/"error.png"
    if hashlib.sha256(path.read_bytes()).hexdigest()!=screenshot_hash:
        raise RuntimeError("原始来源截图已改变")
    ref=_load_bgr(path)
    for _ in range(2):
        live=session.capture()
        if (not matches_manual65_selection(ref,live,level=level)
                or not ocr(session,live,(397,0,248,50),"选择你的植物")
                or not ocr(session,live,(1342,645,200,63),"^开始战斗$")
                or session.recognize("无尽局内_恭喜过关",live)):
            raise RuntimeError("当前不是保留同一组卡牌、阵面、阳光和神器的同关选卡页；未触控")


def retry_scope(ov):
    """Single ranked attempt: narrow the stock start button, not an approximate coordinate."""
    ov[LOAD]["next"]=[BEGIN]
    ov.setdefault(BEGIN,{}).update(recognition="OCR",expected=["^开始挑战$"],
        roi=[986,608,230,70], action="Click",target=True,max_hit=1,next=[RETRY_PLAN],on_error=[])
    params=dict(ov.get(ADV,{}).get("custom_action_param",{}))
    params.update({"训练模式":False,"计数":False})
    ov[RETRY_PLAN]=dict(action="Custom",custom_action="JobSetPlan",custom_action_param=params,
        pre_delay=0,post_delay=0,next=["无尽挑战_跳转_未变","无尽挑战_跳转_变化"])
    # All movements during the level remain authored. True defeat is a terminal observation.
    for n in (*SETTLE, DEFEAT, BACK, ADV, "无尽挑战_方案2_失败后继续", "无尽挑战_149点击开始挑战"):
        ov.setdefault(n,{}).update(HALT)
    return ov


def ranked_failed_menu(session, img, level):
    if img is None or img.shape[:2] != (720,1558):
        return False
    b,g,r=img[617:671,997:1204,:3].transpose(2,0,1)
    if ((g.astype(int)-r>45)&(g.astype(int)-b>45)&(g>135)).mean()<.23:
        return False
    # The small card typeface reads Latin s for 5; the central banner must still match exact digits.
    card=str(level).replace("5","[5sS]")
    return all(ocr(session,img,roi,pattern) for roi,pattern in (
        ((685,55,181,68), rf"^第\s*{card}\s*关$"),
        ((615,193,317,77), rf"^挑战第\s*{level}\s*关$"),
        ((651,407,253,56), "当前积分"),
        ((986,608,230,70),"^开始挑战$"),
        ((662,550,276,55),"当前最高可跳至")))


def verify_failed_ranked(session, level, run_id):
    from ios.tools.phase5_3_training import _load_bgr
    if not re.fullmatch(r"\d{8}-\d{6}-\d{6}",run_id or ""):
        raise RuntimeError("需要这次明确战败的运行编号")
    folder=ROOT/"ios/runs"/run_id
    result=json.loads((folder/"task_result.json").read_text(encoding="utf-8"))
    events=[json.loads(i) for i in (folder/"ranked149_events.jsonl").read_text(encoding="utf-8").splitlines()]
    if (not events or result.get("task")!="无尽挑战(beta)"
            or result.get("business_status") not in ("PARTIAL","FAILED","BLOCKED")
            or events[-1].get("event")!="runner_finished" or events[-1].get("level")!=level
            or not any(e.get("event")=="node" and e.get("name")==DEFEAT and e.get("level")==level for e in events)
            or any(e.get("event")=="advanced" and e.get("level")==level for e in events)):
        raise RuntimeError("来源记录不是同关正赛真实战败")
    if any(f.parent.name>run_id and f.parent!=session.folder
           for f in folder.parent.glob("*/ranked149_events.jsonl")):
        raise RuntimeError("此正赛断点已被后续运行替代")
    if not ranked_failed_menu(session,_load_bgr(folder/"error.png"),level):
        raise RuntimeError("来源截图不是正赛同关重试菜单")
    for _ in range(2):
        if not ranked_failed_menu(session,session.capture(),level):
            raise RuntimeError("实时画面不匹配正赛同关重试菜单，未触控")


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--execute", action="store_true")
    modes=args.add_mutually_exclusive_group()
    modes.add_argument("--resume-after", type=int, default=0)
    modes.add_argument("--resume-selection", type=int, default=0)
    modes.add_argument("--retry-failed", type=int, default=0, help="one attempt on verified same-level ranked defeat; stop at win or loss")
    modes.add_argument("--resume-post-click-18", action="store_true")
    modes.add_argument("--resume-manual-restart-65", action="store_true")
    modes.add_argument("--resume-manual-restart-90", action="store_true")
    modes.add_argument("--resume-manual-restart-135", action="store_true")
    args.add_argument("--boss-gap-16", action="store_true", help="iOS ranked 16-second boss gap trial")
    args.add_argument("--checkpoint-run")
    a=args.parse_args()
    manual_level = 135 if a.resume_manual_restart_135 else 90 if a.resume_manual_restart_90 else 65 if a.resume_manual_restart_65 else 0
    if not 0 <= a.resume_after <= 148 or not 0 <= a.resume_selection <= 149:
        args.error("invalid checkpoint level")
    if (a.resume_selection or a.resume_post_click_18 or manual_level) and not a.checkpoint_run:
        args.error("selection recovery requires the last USB-disconnect run")
    if a.retry_failed and (not 1 <= a.retry_failed <=149 or not a.checkpoint_run):
        args.error("failed ranked retry requires exact level and original run")
    if a.retry_failed and a.retry_failed > 0:
        target=a.retry_failed
    else:
        target=149
    start = manual_level or ( 18 if a.resume_post_click_18 else a.retry_failed or a.resume_selection or a.resume_after or 1)
    cfg = json.loads(json.dumps(CONF))
    if a.resume_after or a.resume_selection or a.retry_failed or a.resume_post_click_18 or manual_level:
        cfg["tasks"]["无尽挑战(beta)"].update({"何处开启":"关内","无尽_起始关卡":str(start)})
    f=ROOT/"assets"/"resource"/"jobs"/(JOB+".json")
    if hashlib.sha256(f.read_bytes()).hexdigest()!=SHA:
        raise RuntimeError("作业集已变化，不启动")
    os.environ.pop("MAAPVZ_IOS_STOCK_EXPERIMENT",None)
    os.environ["MAAPVZ_IOS_ENDLESS_NO_COINS"]="1"
    os.environ.pop("MAAPVZ_IOS_BOSS_BEAN_RECHECK", None)
    if manual_level in (90,135):
        os.environ["MAAPVZ_IOS_BOSS_BEAN_RECHECK"] = "1"
    os.environ.pop("MAAPVZ_IOS_BOSS_GAP_16", None)
    if a.boss_gap_16:
        os.environ["MAAPVZ_IOS_BOSS_GAP_16"] = "1"
    orig_plan=runner.Catalog.plan
    def plan(self, names, config, job):
        entries=orig_plan(self,names,cfg,job)
        if len(entries)!=1:
            raise RuntimeError("expected exactly one ranked task")
        if (a.resume_after or a.resume_selection or a.retry_failed or a.resume_post_click_18 or manual_level) and entries[0].override[LOAD]["custom_action_param"].get("起始关卡") != start:
            raise RuntimeError("ranked checkpoint counter not configured")
        scoped(entries[0].override, a.resume_after, a.resume_selection, a.resume_post_click_18 or manual_level)
        if a.retry_failed:
            retry_scope(entries[0].override)
        elif start==149:
            for name in SETTLE:
                entries[0].override.setdefault(name,{}).update(HALT)
        return entries
    runner.Catalog.plan=plan
    orig_run=runner.run_task
    state={"current":start,"armed":bool(a.retry_failed or start==149)}
    recovery=RankedSettlementRecovery()

    def event(s, kind, **kw):
        if kind=="final_victory":
            state["final_victory"]=True
        payload=dict(event=kind,level=state["current"],time=time.time(),**kw)
        with (s.folder/"ranked149_events.jsonl").open("a",encoding="utf-8") as out:
            print(json.dumps(payload,ensure_ascii=False),file=out)

    class RankedLog(tasks.NodeLog):
        def on_node_action(self, ctx, noti, detail):
            name=getattr(detail,"name","")
            if noti == NotificationType.Starting:
                recovery.observe(state["current"],name)
            if name == ADV and noti == NotificationType.Succeeded and not a.retry_failed:
                event(self.session,"advanced",next_level=state["current"]+1)
                state["current"]+=1
                if state["current"]==149:
                    state["armed"]=bool(ctx.override_pipeline({n:dict(HALT) for n in SETTLE}))
                    event(self.session,"final_armed",ok=state["armed"])
                    if not state["armed"]:
                        self.session.tasker.post_stop()
            if noti==NotificationType.Starting and name in (
                "无尽选卡_80个植物_确定","无尽挑战_失败","无尽挑战_收尾重开","无尽挑战_重开计数_boss",
                "无尽挑战_进入到局内","无尽挑战_进入到局内_boss", MAIN_SETTLE,"无尽挑战_完成"
            ):
                event(self.session,"node",name=name)
            return super().on_node_action(ctx,noti,detail)

    def run(session, entry, ov):
        scoped(ov, a.resume_after, a.resume_selection, a.resume_post_click_18 or manual_level)
        frame=session.last
        if frame.shape[:2] != (720,1558):
            raise RuntimeError("本次一级正赛入口只核对过 iPhone 12 / 1558×720")
        if a.retry_failed:
            retry_scope(ov)
            verify_failed_ranked(session,start,a.checkpoint_run)
            event(session,"verified_ranked_same_level_retry",source_run=a.checkpoint_run,one_attempt=True)
        elif manual_level:
            verify_ranked_manual_restart(session,a.checkpoint_run,manual_level)
            event(session,f"verified_ranked_manual_restart_{manual_level}",source_run=a.checkpoint_run)
        elif a.resume_post_click_18:
            verify_ranked18_after_click(session,a.checkpoint_run)
            event(session,"verified_ranked_post_click_18",source_run=a.checkpoint_run)
        elif a.resume_selection:
            verify_usb_deck_checkpoint(session,start,a.checkpoint_run)
            event(session,"verified_ranked_usb_selection")
        elif a.resume_after:
            if not verify_ranked_victory(session,start):
                raise RuntimeError(f"当前不是正赛第{start}关胜利面板，未触控")
            event(session,"verified_ranked_resume_after")
        else:
            for roi, pattern in [((680,53,196,55),"无尽挑战"),((916,374,174,52),r"第\s*1\s*[关天]"),((908,534,202,81),r"(开始挑战|继续挑战)")]:
                if not ocr(session,frame,roi,pattern):
                    raise RuntimeError("当前不是已核实的第1关正赛菜单；未开赛")
            event(session,"verified_ranked_1")
        tasks.NodeLog=RankedLog
        try:
            nodes = run_ranked_pipeline(session,entry,ov,run_once=orig_run,state=state,
                target=target,recovery=recovery,event=event,retry_failed=bool(a.retry_failed))
            if target == 149 and not a.retry_failed and state.get("final_victory"):
                try:
                    returned = exit_ranked149_home(session)
                except (RuntimeError, TimeoutError, ConnectionError):
                    returned = False
                event(session,"final_returned_home" if returned else "final_exit_unverified")
            return nodes
        finally:
            if getattr(session, "last", None) is not None:
                session.save("ranked-final")
            event(session,"runner_finished")
    runner.run_task=run
    sys.argv=[str(ROOT/"ios"/"runner.py"),"--log-level","info","run","endless",
              "--jobset",JOB,"--timeout","36000"]
    if not a.execute:
        sys.argv.append("--plan")
    return runner.main()

if __name__ == "__main__":
    raise SystemExit(main())
