"""Measure the native iOS USB queue without starting PVZ2 or reading a jobset."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def ms(start, end):
    return round((end - start) * 1000, 3)


def summarize(values):
    ordered = sorted(values)
    def percentile(p):
        return ordered[max(0, math.ceil(p * len(ordered)) - 1)]
    return {"n": len(ordered), **({
        "p50": percentile(.50), "p95": percentile(.95),
        "p99": percentile(.99), "max": ordered[-1],
    } if ordered else {})}


def submit(fn, *args):
    start = time.perf_counter()
    job = fn(*args)
    return job, start, time.perf_counter()


def collect(pending, timeout):
    """Observe completion independently; do not call the unbounded native wait()."""
    ends = {}
    deadline = min(t0 for _, t0, _ in pending.values()) + timeout
    while len(ends) != len(pending):
        for name, (job, _, _) in pending.items():
            if name not in ends and job.done:
                ends[name] = time.perf_counter()
                if not job.succeeded:
                    raise RuntimeError(f"{name}: native job failed")
        if len(ends) != len(pending):
            if time.perf_counter() >= deadline:
                outstanding = ", ".join(sorted(set(pending) - set(ends)))
                raise TimeoutError(f"native jobs not done: {outstanding}; stopping without retry")
            time.sleep(.005)
    return {
        name: {"submit_ms": ms(t0, posted), "total_ms": ms(t0, ends[name])}
        for name, (_, t0, posted) in pending.items()
    }


def fetch_frame(job):
    from ios.controller import classify_frame

    start = time.perf_counter()
    frame = job.get()
    read_ms = ms(start, time.perf_counter())
    start = time.perf_counter()
    kind = classify_frame(frame)
    classification_ms = ms(start, time.perf_counter())
    if kind != "normal":
        raise RuntimeError(f"expected a stable landscape screen, got {kind}")
    return frame, read_ms, classification_ms


def bench(settings, count, timeout, touch, swipe):
    from ios import device

    devices = device.devices()
    if len(devices) != 1:
        raise RuntimeError(f"connect exactly one USB iOS device; found {len(devices)}")
    def finish(job):
        collect({"connect": (job, time.perf_counter(), time.perf_counter())}, timeout)
        return job
    native = device.connect(devices[0], settings, False, finish)
    first = submit(native.post_screencap)
    collect({"warmup": first}, timeout)
    frame, _, _ = fetch_frame(first[0])
    shape = frame.shape[:2]
    points = ([touch] if touch else []) + ([swipe[:2], swipe[2:4]] if swipe else [])
    for x, y in points:
        if not (0 <= x < shape[1] and 0 <= y < shape[0]):
            raise ValueError("touch/swipe coordinates outside native FrameSpace")
    results = {}

    def record(kind, values):
        for key, value in values.items():
            results.setdefault(kind + "." + key, []).append(value)

    def capture(label):
        job = submit(native.post_screencap)
        record(label, collect({"capture": job}, timeout)["capture"])
        current, read_ms, classify_ms = fetch_frame(job[0])
        if current.shape[:2] != shape:
            raise RuntimeError("screen size changed")
        record(label, {"frame_read_ms": read_ms, "classify_ms": classify_ms})

    for _ in range(count):
        capture("capture_only")
        for gesture, action, coords in (
            ("click", native.post_click, touch), ("swipe", native.post_swipe, swipe),
        ):
            if not coords:
                continue
            record(gesture + "_only", collect({gesture: submit(action, *coords)}, timeout)[gesture])
            cap = submit(native.post_screencap)
            if cap[0].done:
                # Do not count an already-completed capture as actual overlap.
                collect({"capture": cap}, timeout)
                fetch_frame(cap[0])
                record(gesture + "_overlap", {"already_done": 1})
                continue
            op = submit(action, *coords)
            info = collect({"capture": cap, gesture: op}, timeout)
            current, read_ms, classify_ms = fetch_frame(cap[0])
            if current.shape[:2] != shape:
                raise RuntimeError("screen size changed")
            record(gesture + "_during_capture", info[gesture])
            record(gesture + "_overlap_capture", {
                **info["capture"], "frame_read_ms": read_ms, "classify_ms": classify_ms,
            })
    return {"frame_space": [shape[1], shape[0]], "sample_count": count,
            "method": "native same controller, 5 ms status polling; not a test of a separate channel",
            "metrics": {key: summarize(values) for key, values in results.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=15)
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--touch", nargs=2, type=int, metavar=("X", "Y"))
    parser.add_argument("--swipe", nargs=5, type=int, metavar=("X1", "Y1", "X2", "Y2", "MS"))
    parser.add_argument("--confirm-neutral-screen", action="store_true",
                        help="authorize actual input on a supervised, harmless landscape screen")
    args = parser.parse_args()
    if not 1 <= args.samples <= 500 or not 0.1 <= args.timeout <= 60:
        parser.error("require 1–500 samples and a timeout between 0.1 and 60 seconds")
    if any((args.touch, args.swipe, args.confirm_neutral_screen)):
        if not ((args.touch or args.swipe) and args.confirm_neutral_screen):
            parser.error("input requires --touch or --swipe plus --confirm-neutral-screen")
        if args.swipe and not 1 <= args.swipe[-1] <= 3000:
            parser.error("swipe duration must be 1–3000 ms")
    settings = json.loads((ROOT / "ios" / "config.json").read_text(encoding="utf-8"))["controller"]
    try:
        result = bench(settings, args.samples, args.timeout, args.touch, args.swipe)
    except subprocess.TimeoutExpired as exc:
        print(f"Benchmark stopped: XDeviceBridge timed out after {exc.timeout}s", file=sys.stderr)
        return 1
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Benchmark stopped: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
