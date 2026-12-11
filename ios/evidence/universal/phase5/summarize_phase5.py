"""Non-intrusive Phase 5 Endless log summarizer and low-frequency progress checker."""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path


def _parse_ts(line: str) -> datetime | None:
    if len(line) >= 20 and line.startswith("["):
        try:
            return datetime.strptime(line[1:20], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return None
    return None


def summarize(run_dir: Path) -> dict:
    runner_log = (run_dir / "runner.log").read_text(encoding="utf-8", errors="ignore") if (run_dir / "runner.log").is_file() else ""
    agent_log = (run_dir / "agent.log").read_text(encoding="utf-8", errors="ignore") if (run_dir / "agent.log").is_file() else ""
    maafw_lines = (run_dir / "maafw.log").read_text(encoding="utf-8", errors="ignore").splitlines() if (run_dir / "maafw.log").is_file() else []

    auto_count_m = re.search(r"自动计数：识别「([^」]+)」->\s*第\s*(\d+)\s*关", agent_log)
    initial_level = int(auto_count_m.group(2)) if auto_count_m else None
    world_m = re.search(r"世界[：:]\s*([^\s,，]+)", agent_log)
    initial_world = world_m.group(1) if world_m else None

    transitions = re.findall(r"过关计数：(\d+)\s*->\s*(\d+)", agent_log)
    clears = len(re.findall(r"节点 无尽局内_过关_", runner_log))
    boss_clears = len(re.findall(r"节点 无尽挑战_局内识别boss关", runner_log))
    normal_clears = max(0, clears - boss_clears)

    restarts = len(re.findall(r"★ 重开换表计数：", agent_log))
    restart_attempts = len(re.findall(r"节点 无尽挑战_收尾重开", runner_log))
    restart_failures = max(0, restart_attempts - restarts) if restart_attempts > restarts else 0

    normal_table_switches = len(re.findall(r"节点 无尽挑战_跳转_变化", runner_log))
    restart_table_switches = len(re.findall(r"达到重开阈值|重开换表", agent_log))
    supplies = len(re.findall(r"节点 无尽局内_补给", runner_log))
    failures = len(re.findall(r"节点 无尽挑战_失败", runner_log))
    auto_recoveries = len(re.findall(r"节点 无尽挑战_方案2_失败后继续", runner_log))
    unadapted_triggers = len(re.findall(r"\[SafetyGate\]", runner_log))
    scene_anomalies = len(re.findall(r"\[SceneResolver\] 未知或低置信度场景", runner_log))
    completed_round = bool(re.search(r"节点 (无尽挑战_完成|无尽挑战_结束)\b", runner_log))

    # Per-level timestamps from 节点 无尽挑战_进入到局内 / 无尽局内_过关_
    level_durations: list[float] = []
    # Parse maafw.log for level start/end timestamps
    enter_ts: datetime | None = None
    for line in maafw_lines:
        ts = _parse_ts(line)
        if ts is None:
            continue
        if "无尽挑战_进入到局内" in line and enter_ts is None:
            enter_ts = ts
        elif "无尽局内_过关_" in line and enter_ts is not None:
            dur = (ts - enter_ts).total_seconds()
            if dur >= 0:
                level_durations.append(round(dur, 2))
            enter_ts = None

    t0 = _parse_ts(maafw_lines[0]) if maafw_lines else None
    t1 = _parse_ts(maafw_lines[-1]) if maafw_lines else None
    elapsed_s = round((t1 - t0).total_seconds(), 2) if (t0 and t1) else 0.0
    last_age_s = round((datetime.now() - t1).total_seconds(), 1) if t1 else None

    if transitions:
        if initial_level is None:
            initial_level = int(transitions[0][0])
        final_level = int(transitions[-1][1])
    else:
        final_level = initial_level

    return {
        "run_dir": run_dir.name,
        "initial_world": initial_world,
        "initial_level": initial_level,
        "final_level": final_level,
        "levels_cleared": clears,
        "normal_levels_cleared": normal_clears,
        "boss_levels_cleared": boss_clears,
        "level_transitions": [f"{a}->{b}" for a, b in transitions],
        "restarts": restarts,
        "restart_failures": restart_failures,
        "normal_table_switches": normal_table_switches,
        "restart_table_switches": restart_table_switches,
        "supplies": supplies,
        "failures": failures,
        "auto_recoveries": auto_recoveries,
        "unadapted_triggers": unadapted_triggers,
        "scene_anomalies": scene_anomalies,
        "manual_interventions": 0,
        "avg_seconds_per_level": round(sum(level_durations) / len(level_durations), 2) if level_durations else (round(elapsed_s / clears, 2) if clears else 0.0),
        "max_seconds_per_level": max(level_durations) if level_durations else 0.0,
        "elapsed_seconds": elapsed_s,
        "completed_round": completed_round,
        "last_log_age_seconds": last_age_s,
        "last_maafw_line": maafw_lines[-1][:160] if maafw_lines else "",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--check-progress", action="store_true")
    args = parser.parse_args()
    data = summarize(args.run_dir)
    if args.check_progress:
        print(
            f"dir={data['run_dir']} init={data['initial_level']} cur={data['final_level']} "
            f"clears={data['levels_cleared']} (boss={data['boss_levels_cleared']}) "
            f"restarts={data['restarts']} supplies={data['supplies']} "
            f"fail={data['failures']} sg={data['unadapted_triggers']} "
            f"elapsed={data['elapsed_seconds']}s age={data['last_log_age_seconds']}s "
            f"done={data['completed_round']}"
        )
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
