"""No physical device. A failed Maa job can still expose a cached image."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np
from maa.event_sink import NotificationType

from ios import device, runner  # runner configures the package imports for tasks
from ios.tasks import DesktopLog, DesktopResults, ENDLESS_ENTRY


class CaptureRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.ctrl = Mock(connected=True, uuid="original", info={"type": "ios", "udid": "original"})
        self.ctrl.post_connection.return_value = SimpleNamespace(done=True, succeeded=True)
        self.tasker = SimpleNamespace(controller=self.ctrl, stopping=False, post_stop=Mock())
        self.stream = device.DesktopCapture({"ios": {}}, "original")
        self.frame = np.full((720, 1558, 3), 128, np.uint8)
        self.failed = Mock(succeeded=False)
        self.failed.get.side_effect = AssertionError("read stale cache")
        self.fresh = Mock(succeeded=True)
        self.fresh.get.return_value = self.frame
        self.wait = self.ctrl.post_screencap.return_value.wait
        self.wait.return_value = self.failed
        usb = patch.object(device, "devices", return_value=["original"])
        self.devices = usb.start()
        self.addCleanup(usb.stop)
        sleep = patch.object(device.time, "sleep")
        sleep.start()
        self.addCleanup(sleep.stop)

    def test_transient_failure_skips_cache_and_keeps_connection(self):
        self.wait.side_effect = [self.failed, self.fresh]
        self.assertIs(self.stream.endless_frame(self.tasker), self.frame)
        self.ctrl.post_connection.assert_not_called()
        self.tasker.post_stop.assert_not_called()

    def test_recover_once_then_stop_on_a_second_outage(self):
        self.wait.side_effect = [self.failed, self.failed, self.fresh, self.failed, self.failed]
        self.assertIs(self.stream.endless_frame(self.tasker), self.frame)
        self.assertEqual(self.devices.call_count, 2)
        with self.assertRaisesRegex(RuntimeError, "截图服务"):
            self.stream.endless_frame(self.tasker)
        self.ctrl.post_connection.assert_called_once()
        self.tasker.post_stop.assert_called_once()

    def test_missing_or_ambiguous_usb_cannot_reconnect(self):
        for targets in ([], ["different"], ["original", "different"]):
            self.devices.return_value = targets
            with self.assertRaisesRegex(RuntimeError, "USB"):
                self.stream.read(self.tasker, self.ctrl)
        self.ctrl.post_connection.assert_not_called()

    def test_failed_reconnect_stops_even_if_ocr_retries(self):
        self.ctrl.post_connection.return_value.succeeded = False
        for _ in range(2):
            with self.assertRaisesRegex(RuntimeError, "重连失败"):
                self.stream.endless_frame(self.tasker)
        self.tasker.post_stop.assert_called_once()
        self.assertEqual(self.wait.call_count, 2)

    def test_recheck_usb_after_reconnect(self):
        self.devices.side_effect = [["original"], ["other"]]
        with self.assertRaisesRegex(RuntimeError, "USB"):
            self.stream.endless_frame(self.tasker)
        self.assertEqual(self.wait.call_count, 2)

    def test_reconnect_timeout_never_resumes_ocr(self):
        self.ctrl.post_connection.return_value.done = False
        with patch.object(device.time, "monotonic", side_effect=[0, 13]):
            with self.assertRaisesRegex(RuntimeError, "超时"):
                self.stream.endless_frame(self.tasker)
        self.tasker.post_stop.assert_called_once()
        self.assertEqual(self.wait.call_count, 2)

    def test_stopped_task_and_changed_size_do_not_reconnect(self):
        self.tasker.stopping = True
        with self.assertRaisesRegex(RuntimeError, "停止"):
            self.stream.read(self.tasker, self.ctrl)
        self.wait.assert_not_called()
        self.tasker.stopping = False
        self.stream.shape = (1558, 720)
        self.wait.return_value = self.fresh
        with self.assertRaisesRegex(RuntimeError, "尺寸"):
            self.stream.endless_frame(self.tasker)
        self.ctrl.post_connection.assert_not_called()

    def test_input_failure_cannot_use_cached_frame_or_report_success(self):
        with tempfile.TemporaryDirectory() as folder:
            session = SimpleNamespace(udid="original", desktop_capture=self.stream,
                                      folder=Path(folder), unadapted_nodes={}, on_transition=Mock())
            sink = DesktopLog(session, ENDLESS_ENTRY)
            context = SimpleNamespace(tasker=self.tasker, get_node_data=lambda _: {"action": {"type": "Click"}})
            sink.on_node_action(context, NotificationType.Starting, SimpleNamespace(name="模拟点击"))
            self.failed.get.assert_not_called()
            self.tasker.post_stop.assert_called_once()
            self.ctrl.post_connection.assert_not_called()
            results = DesktopResults(sink, {ENDLESS_ENTRY: "无尽挑战(beta)"})
            detail = SimpleNamespace(entry=ENDLESS_ENTRY, task_id=1)
            results.on_tasker_task(self.tasker, NotificationType.Succeeded, detail)
            report = json.loads((Path(folder) / "task-1.json").read_text(encoding="utf8"))
            self.assertEqual(report["business_status"], "FAILED")
            self.assertEqual(report["completion_rule"], "capture_failed")
            self.assertIn("触控前截图失败", report["reason"])
            results.on_tasker_task(self.tasker, NotificationType.Starting, detail)
            self.assertIsNone(session.desktop_capture)
