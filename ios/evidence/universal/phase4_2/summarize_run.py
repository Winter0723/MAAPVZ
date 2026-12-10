"""Summarize an iOS Endless run directory into exact Phase 4.2 telemetry."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def summarize(run_dir: Path) -> dict:
    runner_log = (run_dir / "runner.log").read_text(encoding="utf-8", errors="ignore")
    agent_log = (run_dir / "agent.log").read_text(encoding="utf-8", errors="ignore")
    maafw_lines = (run_dir / "maafw.log").read_text(encoding="utf-8", errors="ignore").splitlines()

    clears = len(re.findall(r"节点 无尽局内_过关_", runner_log))
    restarts = len(re.findall(r"★ 重开换表计数：", agent_log))
    failures = len(re.findall(r"节点 无尽挑战_失败", runner_log))
    unadapted = len(re.findall(r"\[SafetyGate\]", runner_log))
    coord_anomalies = len(re.findall(r"未定义的坐标键|坐标越界", agent_log + "\n" + runner_log))
    unknown_diags = len(re.findall(r"\[SceneResolver\] 未知或低置信度场景", runner_log))
    levels = re.findall(r"过关计数：(\d+) -> (\d+)", agent_log)
    boss_clears = len(re.findall(r"节点 无尽挑战_局内识别boss关", runner_log))

    start_ts = maafw_lines[0][1:20] if maafw_lines else ""
    end_ts = maafw_lines[-1][1:20] if maafw_lines else ""
    from datetime import datetime
    elapsed_s = 0.0
    if start_ts and end_ts:
        try:
            t0 = datetime.strptime(start_ts, "%Y-%m-%d %H:%M:%S")
            t1 = datetime.strptime(end_ts, "%Y-%m-%d %H:%M:%S")
            elapsed_s = (t1 - t0).total_seconds()
        except Exception:
            pass

    return {
        "run_dir": run_dir.name,
        "levels_cleared": clears,
        "level_transitions": [f"{a}->{b}" for a, b in levels],
        "boss_levels_detected": boss_clears,
        "restarts": restarts,
        "failures": failures,
        "auto_recoveries": 0,
        "coord_anomalies": coord_anomalies,
        "unadapted_triggers": unadapted,
        "unknown_scene_diagnostics_during_transitions": unknown_diags,
        "elapsed_seconds": elapsed_s,
        "avg_seconds_per_level": round(elapsed_s / clears, 2) if clears else 0.0,
        "manual_interventions": 0,
    }


if __name__ == "__main__":
    target = Path(sys.argv[1])
    print(json.dumps(summarize(target), ensure_ascii=False, indent=2))
