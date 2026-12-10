"""Phase 2 live verification, 6-path coordinate audit, and performance benchmark tool."""
from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
IOS_DIR = HERE.parent
ROOT = IOS_DIR.parent
for p in (str(ROOT), str(IOS_DIR), str(ROOT / "agent")):
    if p not in sys.path:
        sys.path.insert(0, p)

import device
from controller import IOSPlatformController
from ios.geometry import CoordinateProvider, LayoutProvider, Size, validate_landscape
from ios.resource_adapter import ResourceAdapter
from ios.scenes import SceneResolver


def _wait(job, seconds: float = 15.0):
    t0 = time.monotonic()
    while not job.done:
        if time.monotonic() - t0 > seconds:
            raise TimeoutError("Maa 操作超时")
        time.sleep(0.02)
    if not job.succeeded:
        raise RuntimeError("Maa 操作失败")
    return job


def cmd_launch_pvz2(args) -> int:
    cfg = json.loads((IOS_DIR / "config.json").read_text(encoding="utf-8"))
    bundle_id = cfg["game_bundle_id"]
    found = device.devices()
    udid = args.udid or (found[0] if len(found) == 1 else None)
    if udid not in found:
        raise RuntimeError(f"未找到唯一 USB 设备: {found}")

    out_dir = IOS_DIR / "evidence" / "universal"
    out_dir.mkdir(parents=True, exist_ok=True)

    ctrl = device.connect(udid, cfg["controller"], raw=False, wait=_wait)
    try:
        _wait(ctrl.post_start_app(bundle_id), seconds=15)
        deadline = time.monotonic() + args.wait_seconds
        frame = None
        elapsed_ms = 0.0
        while time.monotonic() < deadline:
            frame, elapsed_ms = device.capture_once(ctrl, _wait)
            fh, fw = frame.shape[:2]
            if fw > fh:
                break
            time.sleep(0.5)
        assert frame is not None
        fh, fw = frame.shape[:2]
        frame_path = out_dir / "phase2_pvz2_frame.png"
        Image.fromarray(frame[:, :, 2::-1]).save(frame_path)
        res = list(ctrl.resolution)
    finally:
        del ctrl
        gc.collect()

    # Capture matching raw screenshot too
    ctrl_raw = device.connect(udid, cfg["controller"], raw=True, wait=_wait)
    try:
        raw_frame, raw_ms = device.capture_once(ctrl_raw, _wait)
        raw_path = out_dir / "phase2_pvz2_raw.png"
        Image.fromarray(raw_frame[:, :, 2::-1]).save(raw_path)
        rh, rw = raw_frame.shape[:2]
    finally:
        del ctrl_raw
        gc.collect()

    provider = LayoutProvider()
    resolver = SceneResolver(provider)
    scene_info: Dict[str, Any] = {}
    if fw > fh:
        state, snap = resolver.resolve(frame)
        scene_info = {
            "profile": snap.profile_name if snap else provider.select_profile(Size(fw, fh)).name,
            "base_scene": state.base_scene,
            "overlays": list(state.overlays),
            "confidence": state.confidence,
            "scores": state.scores,
            "is_safe": state.is_safe,
            "resolve_ms": round(state.elapsed_ms, 2),
        }
    else:
        scene_info = {"error": f"设备尚未进入横屏 ({fw}x{fh})"}

    print(
        json.dumps(
            {
                "udid": udid,
                "bundle_id": bundle_id,
                "controller_resolution": res,
                "raw_shape": [rw, rh],
                "raw_capture_ms": round(raw_ms, 2),
                "frame_shape": [fw, fh],
                "frame_capture_ms": round(elapsed_ms, 2),
                "raw_saved": str(raw_path),
                "frame_saved": str(frame_path),
                "scene": scene_info,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_audit_paths(args) -> int:
    with Image.open(args.image) as im:
        bgr = np.ascontiguousarray(np.asarray(im.convert("RGB"))[:, :, ::-1])
    fh, fw = bgr.shape[:2]
    frame_size = Size(fw, fh)
    validate_landscape(frame_size)

    provider = LayoutProvider()
    resolver = SceneResolver(provider)
    state, snap = resolver.resolve(bgr)
    if snap is None:
        raise RuntimeError(f"当前画面未识别到安全场景: {state.base_scene}")

    coords = CoordinateProvider.resolve_coords(snap)
    key = args.key
    if key not in coords:
        raise KeyError(f"语义键 {key!r} 不在当前场景 {state.base_scene} 的坐标表中")
    pt_frame = coords[key]

    # ReferenceSpace lookup
    layout = provider.load_scene_layout(snap.profile_name, state.base_scene)
    pt_ref = None
    strat = None
    if layout and key in layout.points and layout.points[key].ref_point is not None:
        pt_ref = layout.points[key].ref_point.as_int_tuple()
        strat = layout.points[key].strategy.value

    # L4 ResourceAdapter check
    adapter = ResourceAdapter()
    overrides = adapter.build_overrides(frame_size)

    print(
        json.dumps(
            {
                "scene": state.base_scene,
                "overlays": list(state.overlays),
                "profile": snap.profile_name,
                "semantic_key": key,
                "strategy": strat,
                "reference_coord": list(pt_ref) if pt_ref else None,
                "frame_coord": pt_frame,
                "l4_override_count": len(overrides),
                "endless_pause_roi": overrides.get("通用_重开_暂停", {}).get("roi"),
                "endless_enter_roi": overrides.get("无尽挑战_进入到局内", {}).get("roi"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_bench(args) -> int:
    img_path = Path(args.image)
    with Image.open(img_path) as im:
        bgr = np.ascontiguousarray(np.asarray(im.convert("RGB"))[:, :, ::-1])
    fh, fw = bgr.shape[:2]
    provider = LayoutProvider()
    t0 = time.perf_counter()
    provider.resolve(Size(fw, fh), "battle")
    layout_cold = (time.perf_counter() - t0) * 1000.0
    t0 = time.perf_counter()
    provider.resolve(Size(fw, fh), "battle")
    layout_warm = (time.perf_counter() - t0) * 1000.0

    resolver = SceneResolver(provider)
    t0 = time.perf_counter()
    resolver.resolve(bgr)
    scene_cold = (time.perf_counter() - t0) * 1000.0
    t0 = time.perf_counter()
    for _ in range(30):
        resolver.resolve(bgr)
    scene_warm = ((time.perf_counter() - t0) * 1000.0) / 30.0

    print(
        json.dumps(
            {
                "frame_size": [fw, fh],
                "layout_cold_ms": round(layout_cold, 3),
                "layout_warm_ms": round(layout_warm, 4),
                "scene_cold_ms": round(scene_cold, 3),
                "scene_warm_ms": round(scene_warm, 3),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    s_launch = sub.add_parser("launch-pvz2", help="启动 PVZ2 并等待横屏截图")
    s_launch.add_argument("--udid")
    s_launch.add_argument("--wait-seconds", type=float, default=22.0)

    s_audit = sub.add_parser("audit-paths", help="对比同一语义坐标的各层输出")
    s_audit.add_argument("--image", required=True)
    s_audit.add_argument("--key", default="种植物_初始化_第一个槽位")

    s_bench = sub.add_parser("bench", help="冷/热场景与布局解析耗时基准")
    s_bench.add_argument("--image", default=str(IOS_DIR / "runs/20261210-143258-862214/before.png"))

    args = parser.parse_args(argv)
    if args.cmd == "launch-pvz2":
        return cmd_launch_pvz2(args)
    if args.cmd == "audit-paths":
        return cmd_audit_paths(args)
    if args.cmd == "bench":
        return cmd_bench(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
