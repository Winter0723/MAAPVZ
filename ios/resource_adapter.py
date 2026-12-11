"""L4 Platform Resource Adapter: ReferenceSpace -> FrameSpace pipeline overrides & geometry audit."""
from __future__ import annotations

import json
import re
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ios.geometry import (
    AnchorStrategy,
    CoordSpace,
    Point,
    Rect,
    Size,
    TransformContext,
    point_transform,
    rect_transform,
)

HERE = Path(__file__).resolve().parent
DEFAULT_PLATFORM_GUARD = HERE / "profiles" / "platform.json"
DEFAULT_IOS_RESOURCES = HERE / "resources"

GEOMETRY_CATEGORIES = (
    "roi",
    "target",
    "target_offset",
    "roi_offset",
    "swipe_begin",
    "swipe_end",
    "multiswipe",
    "custom_action_param",
    "batch_swipe_dsl",
    "agent_dynamic_override",
    "compiled_jobset_geometry",
    "guard_roi",
)


def _strip_json_comments(text: str) -> str:
    """Remove // and /* */ comments outside string literals for audit reading."""
    out: List[str] = []
    i = 0
    n = len(text)
    in_str = False
    esc = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] not in ("\r", "\n"):
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _loads_jsonc(text: str) -> Any:
    """Parse JSONC (//, /* */ comments + trailing commas)."""
    cleaned = _strip_json_comments(text)
    cleaned = re.sub(r",(\s*[}\]])", r"\1", cleaned)
    return json.loads(cleaned)


def audit_pipeline_geometry(pipeline_dir: Path) -> Dict[str, Any]:
    """Audit Android/iOS pipeline JSON files for fixed geometry & custom action params."""
    counts: Dict[str, int] = {k: 0 for k in GEOMETRY_CATEGORIES}
    samples: Dict[str, List[str]] = {k: [] for k in GEOMETRY_CATEGORIES}

    def _record(cat: str, node: str) -> None:
        counts[cat] += 1
        if len(samples[cat]) < 8 and node not in samples[cat]:
            samples[cat].append(node)

    for path in sorted(Path(pipeline_dir).rglob("*.json")):
        try:
            data = json.loads(_strip_json_comments(path.read_text(encoding="utf-8")))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        for node_name, body in data.items():
            if not isinstance(body, dict):
                continue
            if isinstance(body.get("roi"), list) and len(body["roi"]) == 4:
                _record("roi", node_name)
            if isinstance(body.get("target"), list) and len(body["target"]) >= 2:
                _record("target", node_name)
            if "target_offset" in body:
                _record("target_offset", node_name)
            if "roi_offset" in body:
                _record("roi_offset", node_name)
            if isinstance(body.get("begin"), list):
                _record("swipe_begin", node_name)
            if isinstance(body.get("end"), list):
                _record("swipe_end", node_name)
            if isinstance(body.get("swipes"), list):
                _record("multiswipe", node_name)
            cap = body.get("custom_action_param")
            if cap is not None:
                _record("custom_action_param", node_name)
                if isinstance(cap, str) and (
                    "guard:" in cap or "roi:" in cap or "swipe:" in cap or "click:" in cap
                ):
                    _record("batch_swipe_dsl", node_name)
                    if "guard:" in cap:
                        _record("guard_roi", node_name)

    return {"counts": counts, "samples": samples}


class ResourceAdapter:
    """Builds FrameSpace pipeline overrides from iOS safety guards and ReferenceSpace overrides."""

    def __init__(
        self,
        platform_guard_path: Optional[Path] = None,
        ios_resources_dir: Optional[Path] = None,
    ) -> None:
        self.platform_guard_path = Path(platform_guard_path or DEFAULT_PLATFORM_GUARD)
        self.ios_resources_dir = Path(ios_resources_dir or DEFAULT_IOS_RESOURCES)
        self.platform_guard: Dict[str, Any] = {}
        if self.platform_guard_path.is_file():
            self.platform_guard = json.loads(
                self.platform_guard_path.read_text(encoding="utf-8")
            )

    def _translate_node(self, body: Dict[str, Any], ctx: TransformContext) -> Dict[str, Any]:
        out = deepcopy(body)
        strat = AnchorStrategy(str(out.pop("_ios_strategy", "relative")))
        target_strat_raw = out.pop("_ios_target_strategy", None)
        target_strat = AnchorStrategy(str(target_strat_raw)) if target_strat_raw else strat
        # Do NOT translate target_offset or roi_offset — they are relative offsets, not absolute boxes.
        if isinstance(out.get("roi"), list) and len(out["roi"]) == 4:
            x, y, w, h = out["roi"]
            r = rect_transform(
                Rect(float(x), float(y), float(w), float(h), CoordSpace.REFERENCE),
                CoordSpace.FRAME,
                ctx,
                strategy=strat,
            )
            out["roi"] = list(r.as_int_tuple())
        if isinstance(out.get("target"), list):
            t = out["target"]
            if len(t) == 4:
                r = rect_transform(
                    Rect(float(t[0]), float(t[1]), float(t[2]), float(t[3]), CoordSpace.REFERENCE),
                    CoordSpace.FRAME,
                    ctx,
                    strategy=target_strat,
                )
                out["target"] = list(r.as_int_tuple())
            elif len(t) == 2:
                p = point_transform(
                    Point(float(t[0]), float(t[1]), CoordSpace.REFERENCE),
                    CoordSpace.FRAME,
                    ctx,
                    strategy=target_strat,
                )
                out["target"] = list(p.as_int_tuple())
        def _translate_geom(val: Any) -> Any:
            if isinstance(val, list) and len(val) == 4 and all(isinstance(v, (int, float)) for v in val):
                r = rect_transform(
                    Rect(float(val[0]), float(val[1]), float(val[2]), float(val[3]), CoordSpace.REFERENCE),
                    CoordSpace.FRAME,
                    ctx,
                    strategy=strat,
                )
                return list(r.as_int_tuple())
            if isinstance(val, list) and len(val) >= 2 and all(isinstance(v, (int, float)) for v in val[:2]):
                p = point_transform(
                    Point(float(val[0]), float(val[1]), CoordSpace.REFERENCE),
                    CoordSpace.FRAME,
                    ctx,
                    strategy=strat,
                )
                return list(p.as_int_tuple())
            return val

        if isinstance(out.get("begin"), list):
            out["begin"] = _translate_geom(out["begin"])
        if isinstance(out.get("end"), list):
            if out["end"] and isinstance(out["end"][0], list):
                out["end"] = [_translate_geom(item) for item in out["end"]]
            else:
                out["end"] = _translate_geom(out["end"])
        if isinstance(out.get("swipes"), list):
            new_swipes = []
            for sw in out["swipes"]:
                if isinstance(sw, dict):
                    sw_copy = deepcopy(sw)
                    if isinstance(sw_copy.get("begin"), list):
                        sw_copy["begin"] = _translate_geom(sw_copy["begin"])
                    if isinstance(sw_copy.get("end"), list):
                        if sw_copy["end"] and isinstance(sw_copy["end"][0], list):
                            sw_copy["end"] = [_translate_geom(item) for item in sw_copy["end"]]
                        else:
                            sw_copy["end"] = _translate_geom(sw_copy["end"])
                    new_swipes.append(sw_copy)
                else:
                    new_swipes.append(sw)
            out["swipes"] = new_swipes
        for sub_key in ("all_of", "any_of"):
            if isinstance(out.get(sub_key), list):
                new_subs = []
                for item in out[sub_key]:
                    if isinstance(item, dict):
                        sub_item = dict(item)
                        sub_item.setdefault("_ios_strategy", strat.value)
                        new_subs.append(self._translate_node(sub_item, ctx))
                    else:
                        new_subs.append(item)
                out[sub_key] = new_subs
        return out

    def translate_override_map(
        self,
        raw_overrides: Dict[str, Any],
        frame_size: Size,
        ref_size: Size = Size(1558, 720),
        content_rect: Optional[Rect] = None,
    ) -> Dict[str, Any]:
        ctx = TransformContext(
            frame_size=frame_size,
            ref_size=ref_size,
            content_rect=content_rect,
            validate_bounds=False,
        )
        translated: Dict[str, Any] = {}
        for node, fields in raw_overrides.items():
            if isinstance(fields, dict):
                translated[node] = self._translate_node(fields, ctx)
        return translated

    def build_overrides(
        self,
        frame_size: Size,
        ref_size: Size = Size(1558, 720),
        content_rect: Optional[Rect] = None,
    ) -> Dict[str, Any]:
        merged = self.translate_override_map(
            self.platform_guard, frame_size, ref_size=ref_size, content_rect=content_rect
        )
        # 2. Independent iOS pipeline overrides
        pipe_dir = self.ios_resources_dir / "pipeline"
        if pipe_dir.is_dir():
            for p in sorted(pipe_dir.glob("*.json")):
                data = _loads_jsonc(p.read_text(encoding="utf-8"))
                translated = self.translate_override_map(
                    data, frame_size, ref_size=ref_size, content_rect=content_rect
                )
                for node, fields in translated.items():
                    merged.setdefault(node, {}).update(fields)
        return merged

    def audit_task_overrides(
        self,
        reachable_nodes: List[str],
        android_nodes: Dict[str, Dict[str, Any]],
        overrides: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Return reachable nodes that still carry unadapted Android fixed geometry."""
        unadapted: List[Dict[str, Any]] = []
        geom_keys = ("roi", "target", "begin", "end", "swipes")
        for name in reachable_nodes:
            a_body = android_nodes.get(name, {}).get("body", {})
            if not isinstance(a_body, dict):
                continue
            ov = overrides.get(name, {})
            if isinstance(ov, dict) and ov.get("enabled") is False:
                continue
            replaced_by_composite = (
                isinstance(ov, dict)
                and ov.get("recognition") in ("Or", "And")
                and any(
                    isinstance(ov.get(ck), list)
                    and ov[ck]
                    and all(
                        (isinstance(ch, str) and ch in overrides)
                        or (isinstance(ch, dict) and ("roi" in ch or ch.get("recognition") == "DirectHit"))
                        for ch in ov[ck]
                    )
                    for ck in ("any_of", "all_of")
                )
            )
            missing = []
            for k in geom_keys:
                if k == "roi" and replaced_by_composite:
                    continue
                val = a_body.get(k)
                if isinstance(val, list) and len(val) >= 2:
                    if not (isinstance(ov, dict) and k in ov):
                        missing.append(k)
            if missing:
                unadapted.append({"node": name, "missing_fields": missing})
        return unadapted

    def resource_bundle_dir(self) -> Optional[Path]:
        if (self.ios_resources_dir / "image").is_dir():
            return self.ios_resources_dir
        return None
