"""Unified business task outcome evaluation (prevents false-positive exit-0)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

RULES_PATH = Path(__file__).resolve().parent / "profiles" / "task_outcomes.json"


class TaskOutcome:
    PASS = "PASS"
    ALREADY_DONE = "ALREADY-DONE"
    SKIPPED = "SKIPPED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"
    UNSUPPORTED = "UNSUPPORTED"
    UNCONFIRMED = "UNCONFIRMED"


def load_outcome_rules(path: Optional[Path] = None) -> Dict[str, Any]:
    target = path or RULES_PATH
    if not target.is_file():
        return {}
    return json.loads(target.read_text(encoding="utf-8")).get("tasks", {})


def evaluate_task_outcome(
    task_name: str,
    entry: str,
    *,
    framework_ok: bool,
    executed_nodes: Iterable[str],
    reco_hits: Iterable[str] = (),
    agent_log: str = "",
    error_reason: Optional[str] = None,
    unadapted_blocked_count: int = 0,
    rules: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    rules_map = rules if rules is not None else load_outcome_rules()
    rule = rules_map.get(task_name, {})
    nodes = list(executed_nodes)
    hits = list(reco_hits)
    combined = set(nodes) | set(hits)
    returned_home = "定位_在主界面" in combined

    if rule.get("unsupported"):
        return {
            "task": task_name,
            "entry": entry,
            "framework_status": "OK" if framework_ok else "ERROR",
            "business_status": TaskOutcome.UNSUPPORTED,
            "completion_rule": "unsupported",
            "evidence": [],
            "reason": "当前版本尚未支持此任务",
            "returned_home": returned_home,
        }

    if error_reason and "存档" in error_reason:
        return {
            "task": task_name,
            "entry": entry,
            "framework_status": "ERROR",
            "business_status": TaskOutcome.BLOCKED,
            "completion_rule": "save_conflict_guard",
            "evidence": [],
            "reason": error_reason,
            "returned_home": returned_home,
        }

    # Endless special evaluation (levels cleared vs completed round)
    if task_name == "无尽挑战(beta)":
        clears = sum(1 for n in nodes if n.startswith("无尽局内_过关_"))
        if any(n in combined for n in rule.get("pass_any", [])) and framework_ok:
            return {
                "task": task_name,
                "entry": entry,
                "framework_status": "OK",
                "business_status": TaskOutcome.PASS,
                "completion_rule": "endless_round_complete",
                "evidence": [n for n in rule.get("pass_any", []) if n in combined],
                "reason": "",
                "returned_home": returned_home,
            }
        if clears > 0:
            return {
                "task": task_name,
                "entry": entry,
                "framework_status": "OK" if framework_ok else "ERROR",
                "business_status": TaskOutcome.PARTIAL,
                "completion_rule": "endless_partial_clears",
                "evidence": [f"levels_cleared={clears}"],
                "reason": error_reason or "未完成整轮即结束",
                "returned_home": returned_home,
            }
        return {
            "task": task_name,
            "entry": entry,
            "framework_status": "OK" if framework_ok else "ERROR",
            "business_status": TaskOutcome.FAILED,
            "completion_rule": "endless_no_clears",
            "evidence": [],
            "reason": error_reason or "未完成任何无尽关卡",
            "returned_home": returned_home,
        }

    if unadapted_blocked_count > 0 or (error_reason and "[SafetyGate]" in error_reason):
        return {
            "task": task_name,
            "entry": entry,
            "framework_status": "ERROR",
            "business_status": TaskOutcome.FAILED,
            "completion_rule": "safety_gate_block",
            "evidence": [],
            "reason": error_reason or "SafetyGate 阻断未适配节点",
            "returned_home": returned_home,
        }

    # Anti-false-positive check: 免广告卡 fall-through to Home without entering any sub-flow
    if rule.get("require_non_home_entry"):
        non_home_nodes = [
            n
            for n in nodes
            if n not in ("有免广告卡_前置检查", "定位_在主界面", "定位_不在主界面", "定位_主界面_非主界面元素")
        ]
        if not non_home_nodes:
            return {
                "task": task_name,
                "entry": entry,
                "framework_status": "OK" if framework_ok else "ERROR",
                "business_status": TaskOutcome.FAILED,
                "completion_rule": "anti_false_positive_home_fallthrough",
                "evidence": nodes,
                "reason": "假阳性退出：未进入任何免广告卡子流程即跌落回主界面",
                "returned_home": returned_home,
            }

    # Anti-false-positive check: 碎片挑战 hitting 碎片挑战_已完成 without battle or exhausted/closed confirmation
    false_done = rule.get("false_done_node")
    if false_done and false_done in combined:
        pass_ev = [n for n in rule.get("pass_any", []) if n in combined]
        exh_ev = [n for n in rule.get("exhausted_any", []) if n in combined]
        if not pass_ev and not exh_ev:
            return {
                "task": task_name,
                "entry": entry,
                "framework_status": "OK" if framework_ok else "ERROR",
                "business_status": TaskOutcome.FAILED,
                "completion_rule": "anti_false_positive_fragment_done",
                "evidence": [false_done],
                "reason": "假阳性退出：未完成对战且未确认次数用完/尚未开放即命中碎片挑战_已完成",
                "returned_home": returned_home,
            }

    if not framework_ok:
        return {
            "task": task_name,
            "entry": entry,
            "framework_status": "ERROR",
            "business_status": TaskOutcome.FAILED,
            "completion_rule": "framework_error",
            "evidence": nodes[-5:],
            "reason": error_reason or "框架执行失败",
            "returned_home": returned_home,
        }

    # Positive PASS evidence
    pass_ev = [n for n in rule.get("pass_any", []) if n in combined]
    if pass_ev:
        return {
            "task": task_name,
            "entry": entry,
            "framework_status": "OK",
            "business_status": TaskOutcome.PASS,
            "completion_rule": "pass_any",
            "evidence": pass_ev,
            "reason": "",
            "returned_home": returned_home,
        }

    # Explicit ALREADY-DONE evidence
    done_ev = [n for n in rule.get("already_done_any", []) if n in combined]
    if done_ev:
        return {
            "task": task_name,
            "entry": entry,
            "framework_status": "OK",
            "business_status": TaskOutcome.ALREADY_DONE,
            "completion_rule": "already_done_any",
            "evidence": done_ev,
            "reason": "游戏内确认今日已完成或无可用次数",
            "returned_home": returned_home,
        }

    done_all = rule.get("already_done_all", [])
    if done_all and all(n in combined for n in done_all):
        return {
            "task": task_name,
            "entry": entry,
            "framework_status": "OK",
            "business_status": TaskOutcome.ALREADY_DONE,
            "completion_rule": "already_done_all",
            "evidence": done_all,
            "reason": "已检查全部条目，无可执行项",
            "returned_home": returned_home,
        }

    exh_ev = [n for n in rule.get("exhausted_any", []) if n in combined]
    if exh_ev:
        return {
            "task": task_name,
            "entry": entry,
            "framework_status": "OK",
            "business_status": TaskOutcome.ALREADY_DONE,
            "completion_rule": "exhausted_any",
            "evidence": exh_ev,
            "reason": "挑战次数已用完或今日未开放",
            "returned_home": returned_home,
        }

    return {
        "task": task_name,
        "entry": entry,
        "framework_status": "OK",
        "business_status": TaskOutcome.UNCONFIRMED,
        "completion_rule": "no_business_evidence",
        "evidence": nodes[-5:],
        "reason": "Tasker 退出 0 但缺少明确业务完成证据（不默认判定 PASS）",
        "returned_home": returned_home,
    }
