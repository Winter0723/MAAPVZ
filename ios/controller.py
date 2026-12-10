"""L1 iOS Platform Controller: pure FrameSpace I/O, gesture lock, timing telemetry, zero game logic."""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from functools import wraps
from threading import RLock
from typing import Any, Callable, Dict, List, Optional, Tuple

from maa.controller import ControllerEventSink, CustomController
from maa.define import MaaControllerFeatureEnum
from maa.event_sink import NotificationType

from ios.geometry import (
    CoordSpace,
    CoordinateBoundsError,
    LayoutSnapshot,
    Point,
    Size,
    validate_landscape,
    validate_point_bounds,
)


@dataclass(frozen=True)
class TimingRecord:
    action: str
    args: Tuple[Any, ...]
    scheduled_ns: int
    start_ns: int
    end_ns: int
    device_ms: float
    gap_from_prev_ms: Optional[float]
    dry_run: bool


def input_callback(method):
    """Keep Python exceptions out of ctypes and propagate failed inputs to the runner."""

    @wraps(method)
    def checked(self, *args):
        try:
            if method(self, *args):
                return True
            reason = "设备拒绝操作或参数不受支持"
        except Exception as exc:
            reason = str(exc)
        self.error = self.error or f"{method.__name__}: {reason}"
        logging.error("%s", self.error)
        return False

    return checked


class IOSPlatformController(CustomController, ControllerEventSink):
    """Unified FrameSpace controller backed by native MaaFramework IOSController.

    Frames from native IOSController (configured with short_side=720) are passed
    through unchanged in FrameSpace (W x 720). Touches in FrameSpace are forwarded
    directly to native IOSController without double-scaling or frame stitching.
    """

    def __init__(
        self,
        native: Any,
        bundle_id: str,
        *,
        dry_run: bool = False,
        allow_portrait_screencap: bool = False,
        allow_black_frames: bool = False,
        on_frame: Optional[Callable[[Any], Optional[LayoutSnapshot]]] = None,
    ) -> None:
        self.native = native
        self.bundle_id = bundle_id
        self.dry_run = dry_run
        self.allow_portrait_screencap = allow_portrait_screencap
        self.allow_black_frames = allow_black_frames
        self.on_frame = on_frame
        self.lock = RLock()
        self.error: Optional[str] = None
        self.frame_size: Optional[Size] = None
        self.current_snapshot: Optional[LayoutSnapshot] = None
        self.contacts: Dict[int, Size] = {}
        self.contact_snapshots: Dict[int, Optional[LayoutSnapshot]] = {}
        self.native_gesture: Optional[bool] = None
        self.simple_node_gesture: bool = False
        self.timing_log: List[TimingRecord] = []
        self.dry_run_actions: List[Tuple[str, Tuple[Any, ...]]] = []
        self._last_end_ns: Optional[int] = None
        super().__init__()
        self.input_sink = self.add_sink(self)
        if self.input_sink is None:
            raise RuntimeError("无法监听控制器输入")

    def connect(self) -> bool:
        return bool(self.native.connected)

    connected = connect

    def request_uuid(self) -> str:
        return str(self.native.uuid)

    def get_features(self) -> MaaControllerFeatureEnum:
        native = self.simple_node_gesture if self.native_gesture is None else self.native_gesture
        return (
            MaaControllerFeatureEnum.Null
            if native
            else MaaControllerFeatureEnum.UseMouseDownAndUpInsteadOfClick
        )

    def prepare_action(self, action: Any) -> None:
        self.simple_node_gesture = False
        if action and action.type in ("Click", "Swipe"):
            p = action.param
            simple = action.type == "Click" or (
                len(p.end) == 1 and not p.only_hover and not any(p.end_hold)
            )
            self.simple_node_gesture = simple and p.contact == 0 and p.pressure == 1
        if not action or action.type != "MultiSwipe":
            return
        contacts = set()
        for index, stroke in enumerate(action.param.swipes):
            contact = stroke["contact"] or index
            if not 0 <= contact < 5 or contact in contacts:
                self.error = "iOS MultiSwipe 需要独立的触点 0 至 4"
                return
            contacts.add(contact)
            # MaaFramework 5.16.1 ends each stroke at step_index == duration / 10.
            if len(stroke["end"]) != 1 or any(ms <= 0 or ms % 10 for ms in stroke["duration"]):
                self.error = "Maa 5.16.1 MultiSwipe 仅支持单段且时长为 10 毫秒正整倍数"
                return

    def on_controller_action(self, controller: Any, noti_type: Any, detail: Any) -> None:
        if noti_type == NotificationType.Starting and detail.action in ("click", "swipe"):
            self.native_gesture = (
                detail.param.get("contact", 0) == 0 and detail.param.get("pressure", 1) == 1
            )
        else:
            self.native_gesture = None

    def screencap(self):
        with self.lock:
            try:
                job = self.native.post_screencap().wait()
                frame = job.get() if job.succeeded else None
                if frame is None or not getattr(frame, "size", 0):
                    raise RuntimeError("iOS 截图失败")
                if not self.allow_black_frames and frame[::4, ::4].max() < 16:
                    raise RuntimeError("iOS 截图黑屏")
                fh, fw = frame.shape[:2]
                size = Size(int(fw), int(fh))
                if fw < fh:
                    if not self.allow_portrait_screencap:
                        validate_landscape(size)
                    self.frame_size = size
                    self.current_snapshot = None
                    return frame
                validate_landscape(size)
                self.frame_size = size
                if self.on_frame is not None:
                    self.current_snapshot = self.on_frame(frame)
                return frame
            except Exception as exc:
                self.error = str(exc)
                raise

    def _validate_xy(self, x: int, y: int, bounds_size: Optional[Size] = None) -> None:
        size = bounds_size or self.frame_size
        if size is None:
            raise CoordinateBoundsError("尚未获取帧尺寸，无法校验坐标")
        validate_landscape(size)
        validate_point_bounds(Point(float(x), float(y), CoordSpace.FRAME), size)

    def _send(self, method: Any, *args: Any) -> bool:
        if self.error:
            return False
        sched_ns = time.perf_counter_ns()
        gap_ms = (
            (sched_ns - self._last_end_ns) / 1_000_000.0
            if self._last_end_ns is not None
            else None
        )
        start_ns = time.perf_counter_ns()
        if self.dry_run:
            self.dry_run_actions.append((method.__name__, args))
            ok = True
        else:
            ok = bool(method(*args).wait().succeeded)
        end_ns = time.perf_counter_ns()
        self._last_end_ns = end_ns
        self.timing_log.append(
            TimingRecord(
                action=method.__name__,
                args=args,
                scheduled_ns=sched_ns,
                start_ns=start_ns,
                end_ns=end_ns,
                device_ms=(end_ns - start_ns) / 1_000_000.0,
                gap_from_prev_ms=gap_ms,
                dry_run=self.dry_run,
            )
        )
        return ok

    @input_callback
    def click(self, x: int, y: int) -> bool:
        with self.lock:
            self._validate_xy(x, y)
            return self._send(self.native.post_click, int(x), int(y))

    @input_callback
    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration: int) -> bool:
        with self.lock:
            self._validate_xy(x1, y1)
            self._validate_xy(x2, y2)
            return self._send(
                self.native.post_swipe,
                int(x1),
                int(y1),
                int(x2),
                int(y2),
                int(duration),
            )

    @input_callback
    def touch_down(self, contact: int, x: int, y: int, pressure: int) -> bool:
        with self.lock:
            if contact in self.contacts or not 0 <= contact < 5:
                return False
            self._validate_xy(x, y)
            assert self.frame_size is not None
            locked_size = self.frame_size
            locked_snap = self.current_snapshot
            if self._send(
                self.native.post_touch_down, int(x), int(y), int(contact), int(pressure)
            ):
                self.contacts[contact] = locked_size
                self.contact_snapshots[contact] = locked_snap
                return True
            return False

    @input_callback
    def touch_move(self, contact: int, x: int, y: int, pressure: int) -> bool:
        with self.lock:
            locked_size = self.contacts.get(contact)
            if locked_size is None:
                return False
            self._validate_xy(x, y, bounds_size=locked_size)
            return self._send(
                self.native.post_touch_move, int(x), int(y), int(contact), int(pressure)
            )

    @input_callback
    def touch_up(self, contact: int) -> bool:
        with self.lock:
            if contact not in self.contacts:
                return False
            ok = self._send(self.native.post_touch_up, int(contact))
            if ok:
                del self.contacts[contact]
                self.contact_snapshots.pop(contact, None)
            return ok

    def release(self) -> None:
        with self.lock:
            for contact in list(self.contacts):
                if not self.touch_up(contact):
                    logging.error("释放触点 %d 失败", contact)
            if self.input_sink is not None:
                self.remove_sink(self.input_sink)
                self.input_sink = None

    @input_callback
    def start_app(self, intent: str) -> bool:
        return intent == self.bundle_id and self._send(self.native.post_start_app, intent)

    @input_callback
    def stop_app(self, intent: str) -> bool:
        return intent == self.bundle_id and self._send(self.native.post_stop_app, intent)

    @input_callback
    def unsupported(self, *args: Any) -> bool:
        logging.error("iOS 不支持此 Android 输入 %s", args)
        return False

    click_key = key_down = key_up = scroll = relative_move = unsupported

    def shell(self, cmd: str, timeout: int = 0) -> None:
        self.unsupported("Android Shell")
        return None

    @input_callback
    def input_text(self, text: str) -> bool:
        return text.isascii() and self._send(self.native.post_input_text, text)
