"""Offline regression: starting at a verified next-stage menu must count exactly once."""
import json
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import unittest
import tempfile
from unittest.mock import patch
import numpy as np
from PIL import Image
from ios.tools import phase5_3_training as training

ROOT=Path(__file__).resolve().parents[2]
RUN=ROOT/"ios/runs/20261212-103738-480660"
FIXTURES=(RUN/"error.png", ROOT/"ios/runs/20261212-110901-119997/before.png")


class TrainingHarnessTests(unittest.TestCase):
    def plan(self, *args):
        p=subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT/"ios/tools/phase5_3_training.py"), *args],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(p.returncode,0,p.stderr)
        return json.loads(p.stdout)[0]["override"]

    def test_menu_owns_one_advance(self):
        ov=self.plan("--resume-menu","14","--stop-at","60")
        self.assertEqual(ov[training.LOAD]["custom_action_param"]["起始关卡"],13)
        self.assertEqual(ov[training.LOAD]["next"], [training.SETTLE[1]])
        self.assertEqual(ov["无尽局内_过关_正赛"]["next"], [])

    def test_selection_plan_seeds_without_increment(self):
        ov=self.plan("--resume-selection","15","--checkpoint-run","20261212-111319-852148","--stop-at","60")
        self.assertEqual(ov[training.LOAD]["custom_action_param"]["起始关卡"],15)
        self.assertEqual(ov[training.LOAD]["next"],[training.SELECTION_PLAN])
        self.assertTrue(ov[training.SELECTION_PLAN]["custom_action_param"]["训练模式"])
        self.assertFalse(ov[training.SELECTION_PLAN]["custom_action_param"]["计数"])
        self.assertTrue(ov[training.ADVANCE]["custom_action_param"]["计数"])

    @unittest.skipUnless((ROOT/"ios/runs/20261212-111919-937521/before.png").is_file(),
                         "saved selection checkpoints unavailable")
    def test_matching_selection_checks_reject_changed_card_panel(self):
        ref=training._load_bgr(ROOT/"ios/runs/20261212-111319-852148/error.png")
        live=training._load_bgr(ROOT/"ios/runs/20261212-111919-937521/before.png")
        self.assertTrue(training._same_selection(ref,live))
        live[83:604,88:204]=0
        self.assertFalse(training._same_selection(ref,live))

    def test_original_entry_modes(self):
        self.assertEqual(self.plan()[training.LOAD]["next"],[training.ENTRY])
        self.assertEqual(self.plan("--resume-after","5","--stop-at","60")[training.LOAD]["next"],[training.SETTLE[0]])

    def test_fresh_frames_and_mismatch(self):
        it=iter(["first","changed"])
        session=SimpleNamespace(capture=lambda:next(it))
        with patch.object(training,"menu_matches",side_effect=[True,False]) as m:
            with self.assertRaisesRegex(RuntimeError,"no task posted"):
                training.verify_live_menu(session,14)
            self.assertEqual([call.args[1] for call in m.call_args_list], ["first","changed"])

    def test_stop_armed_on_60_and_does_not_advance_into_61(self):
        # Exercise the harness event sink as the native pipeline would; no USB.
        stub_ctrl = SimpleNamespace(current_snapshot=SimpleNamespace(base_scene="battle"))
        applied=[]
        class Context:
            def override_pipeline(self, v):
                applied.append(v)
                return True
        with tempfile.TemporaryDirectory() as folder:
            ss=SimpleNamespace(folder=Path(folder), last=None, last_sink=None,
                               controller=SimpleNamespace(error=None),
                               recognize=lambda name,frame: True)
            def native_run(session, entry, override):
                self.assertEqual(override[training.LOAD]["next"], [training.SETTLE[1]])
                log=training.tasks.NodeLog(session)
                context=Context()
                for previous in range(13,60):
                    self.assertFalse(applied,previous)
                    # Fake captures verify frame tags are integer stage counters.
                    training.runner.IOSPlatformController.screencap(stub_ctrl)
                    log.on_node_action(context,training.NotificationType.Succeeded,
                                       SimpleNamespace(name=training.ADVANCE))
                training.runner.IOSPlatformController.screencap(stub_ctrl)
                ss.last_sink=log
                return []
            def runner_main():
                training.runner.run_task(ss,'load',{training.LOAD:{}})
                return 0
            with patch.object(training.runner.Catalog,'plan'), \
                 patch.object(training.runner,'run_task',native_run), \
                 patch.object(training.runner,'main',runner_main), \
                 patch.object(training.runner.IOSPlatformController,'screencap',lambda ctrl:None), \
                 patch.object(training,'verify_live_menu'), \
                 patch.object(training.tasks,'NodeLog',training.tasks.NodeLog), \
                 patch.object(sys,'argv',['training','--resume-menu','14','--stop-at','60']):
                self.assertEqual(training.main(),0)
            self.assertEqual(len(applied),1)
            self.assertEqual(set(applied[0]), set(training.SETTLE))
            self.assertTrue(all(v["action"] == "DoNothing" and not v["next"] for v in applied[0].values()))
            m=json.loads((ss.folder/"phase53_training_metrics.json").read_text(encoding="utf-8"))
            self.assertEqual(m["advances"],47)
            self.assertTrue(m["final_stop_armed"])
            self.assertEqual(m["boss_events"][-1]["event"],"final_victory")
            self.assertEqual(m["boss_events"][-1]["level"], 60)
            self.assertEqual(set(m["bosses"]), {str(n) for n in range(15,61,5)})

    @unittest.skipUnless(all(p.is_file() for p in FIXTURES),"local historical screenshots are optional")
    def test_two_historical_frames_native_ocr(self):
        from maa.controller import CustomController
        from maa.resource import Resource
        from maa.tasker import Tasker
        from maa.define import LoggingLevelEnum
        class OfflineController(CustomController):
            def connect(self): return True
            def connected(self): return True
            def request_uuid(self): return "offline-historical-menu"
        Tasker.set_stdout_level(LoggingLevelEnum.Off)
        c=OfflineController(); self.assertTrue(c.post_connection().wait().succeeded)
        r=Resource();r.use_cpu();self.assertTrue(r.post_bundle(ROOT/"assets/resource").wait().succeeded)
        t=Tasker();self.assertTrue(t.bind(r,c))
        class OfflineSession:
            tasker=t
            def wait(self, j, limit):
                j.wait()
                if not j.succeeded: raise RuntimeError("no hit")
        ss=OfflineSession()
        for path in FIXTURES:
            f=np.array(Image.open(path).convert("RGB"))[:,:,::-1].copy()
            self.assertTrue(training.menu_matches(ss,f,14))
            self.assertFalse(training.menu_matches(ss,f,13))
            self.assertFalse(training.menu_matches(ss,f,15))
            # Number could still be present on an unselected/neighboring tile.
            f[7:20,690:782]=0
            self.assertFalse(training.menu_matches(ss,f,14))
        battle=np.array(Image.open(RUN/"128-无尽挑战_组合动作_循环.png").convert("RGB"))[:,:,::-1].copy()
        self.assertFalse(training.menu_matches(ss,battle,14))

