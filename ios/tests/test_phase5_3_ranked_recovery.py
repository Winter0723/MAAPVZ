"""Replay ranked terminal states without connecting to iOS."""
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from ios.tools import phase5_3_ranked149 as h


class RankedRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.session=SimpleNamespace(
            deadline=time.monotonic()+60, tasker=SimpleNamespace(running=False,controller=SimpleNamespace(connected=True)),
            controller=SimpleNamespace(error=None), agent_proc=SimpleNamespace(poll=lambda:None),
            folder=Path(self.tmp.name), last_sink=SimpleNamespace(names=["old_battle"]),
            save=Mock(), capture=Mock())
        self.entry="original"
        self.override={h.LOAD:{"custom_action_param":{"作业集代码":h.JOB,"起始关卡":1}}}
        self.recovery=h.RankedSettlementRecovery()
        self.recovery.observe(17,"无尽挑战_进入到局内")
        self.event=Mock()
        self.run=Mock()

    def execute(self, level=17, target=149, armed=False):
        return h.run_ranked_pipeline(self.session,self.entry,self.override,run_once=self.run,
            state={"current":level,"armed":armed},target=target,recovery=self.recovery,event=self.event)

    def test_late_victory_reenters_only_original_settlement(self):
        self.run.side_effect=[h.tasks.PipelineIncomplete("old node timed out"),["continue","count"]]
        with patch.object(h,"verify_ranked_victory",return_value=True) as check:
            self.assertEqual(self.execute(),["old_battle","continue","count"])
        check.assert_called_once_with(self.session,17,require_continue=True)
        self.assertEqual(self.run.call_count,2)
        _, node, override=self.run.call_args.args
        self.assertEqual(node,h.LOAD)
        self.assertEqual(override[h.LOAD]["next"],[h.MAIN_SETTLE])
        self.assertEqual(override[h.LOAD]["custom_action_param"]["起始关卡"],17)
        self.assertEqual(self.override[h.LOAD]["custom_action_param"]["起始关卡"],1)
        self.assertTrue(all(not override[name]["enabled"] for name in h.STRICT_OFF))
        self.event.assert_called_once()
        self.assertEqual(self.event.call_args.args[1],"victory_recovered")

    def test_repeat_failure_never_retries_twice(self):
        self.run.side_effect=h.tasks.PipelineIncomplete("timed out")
        with patch.object(h,"verify_ranked_victory",return_value=True) as check:
            with self.assertRaises(h.tasks.PipelineIncomplete):
                self.execute()
        self.assertEqual(self.run.call_count,2)
        self.assertEqual(check.call_count,1)

    def test_defeat_click_already_attempted_or_unknown_level_blocks_recovery(self):
        for name in (h.MAIN_SETTLE,h.SETTLE[1],h.DEFEAT):
            with self.subTest(name=name):
                self.recovery=h.RankedSettlementRecovery()
                self.recovery.observe(17,"无尽挑战_进入到局内")
                self.recovery.observe(17,name)
                self.run.reset_mock(side_effect=True)
                self.run.side_effect=h.tasks.PipelineIncomplete("end")
                with patch.object(h,"verify_ranked_victory") as check:
                    with self.assertRaises(h.tasks.PipelineIncomplete):
                        self.execute()
                    check.assert_not_called()
                    self.assertEqual(self.run.call_count,1)

    def test_non_pipeline_error_and_dead_agent_never_recover(self):
        with patch.object(h,"verify_ranked_victory") as check:
            self.run.side_effect=RuntimeError("real exception")
            with self.assertRaisesRegex(RuntimeError,"real exception"):
                self.execute()
            self.session.agent_proc.poll=lambda:1
            self.run.side_effect=h.tasks.PipelineIncomplete("agent ended")
            with self.assertRaises(h.tasks.PipelineIncomplete):
                self.execute()
            check.assert_not_called()

    def test_two_consecutive_fresh_frames_required(self):
        images=list(range(6))
        self.session.capture.side_effect=images
        original_deadline=self.session.deadline
        with patch.object(h,"is_ranked_victory",side_effect=[True,False,True,False,True,True]) as check:
            self.assertTrue(h.verify_ranked_victory(self.session,17,frames=6))
        self.assertEqual([c.args[1] for c in check.call_args_list],images)
        self.assertEqual(self.session.deadline,original_deadline)

    def test_final_victory_never_clicks_or_restarts(self):
        self.recovery.observe(149,"无尽挑战_进入到局内_boss")
        self.run.side_effect=h.tasks.PipelineIncomplete("end")
        with patch.object(h,"verify_ranked_victory",return_value=True) as check:
            self.assertEqual(self.execute(level=149,armed=True),["old_battle"])
        check.assert_called_once_with(self.session,149,require_continue=False)
        self.assertEqual(self.run.call_count,1)
        self.assertEqual([c.args[1] for c in self.event.call_args_list],["victory_recovered","final_victory"])
        ov=h.build_settlement_reentry(self.override,149)
        self.assertTrue(all(ov[name]["action"]=="DoNothing" and not ov[name]["next"] for name in h.SETTLE))
