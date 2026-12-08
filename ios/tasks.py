"""Execute a unified pipeline graph against a bound Maa session."""
import logging
import re
import time

from maa.context import ContextEventSink
from maa.event_sink import NotificationType
from virtual_controller import VirtualController


class NodeLog(ContextEventSink):
    def __init__(self, session):
        self.session = session
        self.names = []

    def on_node_action(self, context, noti_type, detail):
        controller = self.session.controller
        if isinstance(controller, VirtualController):
            node = context.get_node_object(detail.name) if noti_type == NotificationType.Starting else None
            controller.prepare_action(node.action if node else None)
        if noti_type != NotificationType.Starting:
            return
        self.names.append(detail.name)
        logging.info("节点 %s", detail.name)
        frame = self.session.controller.cached_image
        if frame is not None and frame.size:
            self.session.last = frame
            filename = re.sub(r'[<>:"/\\|?*]', "_", detail.name)
            self.session.save(f"{len(self.names):02d}-{filename}")


def run_task(session, entry, override=None):
    sink = NodeLog(session)
    sink_id = session.tasker.add_context_sink(sink)
    if sink_id is None:
        raise RuntimeError("无法记录任务节点")
    try:
        job = session.tasker.post_task(entry, override or {})
        while not job.done:
            if time.monotonic() >= session.deadline:
                raise TimeoutError("任务超时")
            if getattr(session.controller, "error", None):
                raise RuntimeError(session.controller.error)
            if not session.tasker.controller.connected:
                raise ConnectionError("设备断连")
            frame = session.controller.cached_image
            if frame is not None and frame.size and frame[::4, ::4].max() < 16:
                raise RuntimeError("任务中检测到黑屏")
            time.sleep(0.15)
        if getattr(session.controller, "error", None):
            raise RuntimeError(session.controller.error)
        if not job.succeeded:
            raise RuntimeError("任务未到达预期结束节点")
        session.capture("after")
        logging.info("结果 %s 已结束", entry)
        return sink.names
    finally:
        if session.tasker.running:
            session.tasker.post_stop()
        session.tasker.remove_context_sink(sink_id)
