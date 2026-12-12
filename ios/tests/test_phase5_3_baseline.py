import unittest
from unittest.mock import Mock, patch

from ios.controller import IOSPlatformController
from ios.geometry import Size
from ios.tools.phase5_3_usb_bench import collect, summarize


class Phase53BaselineTests(unittest.TestCase):
    def test_distribution_with_nearest_rank(self):
        self.assertEqual(summarize([]), {"n": 0})
        self.assertEqual(summarize([800, 30, 20, 1000, 700]),
                         {"n": 5, "p50": 700, "p95": 1000, "p99": 1000, "max": 1000})

    def test_pending_job_times_out_without_wait_or_resubmit(self):
        job = Mock(done=False)
        with patch("ios.tools.phase5_3_usb_bench.time.perf_counter", return_value=1.0):
            with self.assertRaisesRegex(TimeoutError, "capture"):
                collect({"capture": (job, 0.0, 0.001)}, 0.5)
        job.wait.assert_not_called()

    def test_cleanup_releases_only_known_contacts_after_sticky_error(self):
        native = Mock(connected=True)
        native.post_touch_down.__name__ = "post_touch_down"
        native.post_touch_up.__name__ = "post_touch_up"
        native.post_touch_down.return_value.wait.return_value.succeeded = True
        native.post_touch_up.return_value.done = True
        native.post_touch_up.return_value.succeeded = True
        ctrl = IOSPlatformController(native, "test.bundle")
        try:
            ctrl.frame_size = Size(1280, 720)
            self.assertTrue(ctrl.touch_down(0, 100, 100, 1))
            ctrl.error = "previous capture failed"
            self.assertFalse(ctrl.click(100, 100))
            self.assertFalse(ctrl.touch_down(1, 100, 100, 1))
            ctrl.release()
            native.post_click.assert_not_called()
            native.post_touch_down.assert_called_once()
            native.post_touch_up.assert_called_once_with(0)
            self.assertEqual(ctrl.contacts, {})
            self.assertEqual(ctrl.error, "previous capture failed")
        finally:
            ctrl.release()
