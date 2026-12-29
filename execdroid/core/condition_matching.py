"""Lightweight structural comparison for saved screen conditions.

The accessibility snapshots contain flat elements, not stable tree paths.
Group repeated resource IDs instead of treating every list row as a separate
constraint. Text on data fields is not an assertion about the task parameters.
"""

import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Tuple


Anchor = Tuple[str, str, str]  # (kind, resource ID or label, class)
_CONTROL_CLASSES = {
    "Button", "ImageButton", "ImageView", "Switch", "ToggleButton",
    "CheckBox", "RadioButton", "CompoundButton", "Spinner",
}
# TextView/View without IDs often contain arbitrary document or list data.
# Only use labels to identify actual controls.
_ANONYMOUS_STRUCTURE_WEIGHT = 0.10
_STATE_CLASSES = {
    "Switch", "ToggleButton", "CheckBox", "RadioButton", "CompoundButton",
}
_CONTAINER_CLASSES = {
    "View", "ViewGroup", "FrameLayout", "LinearLayout", "RelativeLayout",
    "DrawerLayout", "RecyclerView", "ScrollView", "ListView", "CardView",
}
_BINARY_STATES = {
    "on": "on", "off": "off", "checked": "checked", "not checked": "not checked",
    "unchecked": "not checked", "selected": "selected", "not selected": "not selected",
}
# These are observable control states, not arbitrary text values (e.g. names).
_STATE_LABELS = {
    "start", "pause", "resume", "stop",
    "mark as favorite", "unmark as favorite",
    "add to favorites", "remove from favorites",
}


def _normalize(value: str) -> str:
    return " ".join((value or "").casefold().split())


def _class(element: Dict) -> str:
    return (element.get("className") or "").rsplit(".", 1)[-1]


def _label(element: Dict) -> str:
    text = _normalize(element.get("text") or "")
    parts = text.split("|")
    # Portal encodes e.g. "On|Bluetooth." as state + accessible label.
    if _class(element) in _STATE_CLASSES and parts[0] in _BINARY_STATES:
        text = parts[-1].split(",", 1)[0].rstrip(".") if len(parts) > 1 else ""
    elif len(parts) > 1 and all(part == parts[0] for part in parts):
        text = parts[0]
    # Numeric values, dates, long descriptions and input contents are not
    # reliable static labels. Short labels remain soft evidence.
    if (not text or len(text) > 48 or len(text.split()) > 6
            or any(char.isdigit() for char in text)
            or not any(char.isalpha() for char in text)):
        return ""
    return text


def _group(elements: List[Dict]) -> Dict[Anchor, List[Dict]]:
    groups = defaultdict(list)
    for element in elements:
        cls = _class(element)
        if not cls:
            continue
        rid = (element.get("resourceId") or "").strip()
        label = _label(element) if cls in _CONTROL_CLASSES else ""
        if rid:
            groups[("id", rid, cls)].append(element)
        elif label:
            groups[("label", label, cls)].append(element)
    return dict(groups)


def _anonymous_class_similarity(reference: List[Dict], current: List[Dict]) -> float:
    """Compare anonymous widget types, not their values or exact locations.

    Repeated rows and wrapped text may produce different node counts.
    A type contributes only once, and generic layout alone cannot verify a
    screen (ScreenCondition.check requires identity anchors or a fallback).
    """
    def classes(elements: List[Dict]) -> set:
        return {
            _class(element) for element in elements
            if not (element.get("resourceId") or "").strip()
            and _class(element)
        }

    expected = classes(reference)
    observed = classes(current)
    union = expected | observed
    return len(expected & observed) / len(union) if union else 1.0


def _state(element: Dict) -> str:
    cls = _class(element)
    raw = _normalize(element.get("state_desc") or "")
    # Network status or other descriptive suffixes are not switch state.
    state = _BINARY_STATES.get(raw.split(",", 1)[0])
    if state:
        return state
    if cls in _STATE_CLASSES:
        return _BINARY_STATES.get(_normalize(element.get("text") or "").split("|", 1)[0], "")
    if cls == "SeekBar" and raw in {"0%", "100%"}:
        return raw
    rid = (element.get("resourceId") or "").rsplit("/", 1)[-1]
    if (cls in {"Button", "ImageButton", "ImageView"} or
            (cls == "TextView" and re.search(
                r"(?:^|_)(?:fab|btn|button|action|toggle)(?:_|$)", rid))):
        label = _label(element)
        if label in _STATE_LABELS:
            return label
    return ""


def _label_sensitive(anchor: Anchor) -> bool:
    if anchor[2] in _CONTROL_CLASSES:
        return True
    # A title/heading/label may contain a task-specific name even with an ID.
    # Retain labels as auxiliary evidence for TextViews that implement actions
    # or tabs.
    return anchor[2] == "TextView" and bool(re.search(
        r"(?:^|_)(?:fab|btn|button|action|toggle|tab)(?:_|$)",
        anchor[1].rsplit("/", 1)[-1]))


def _weight(anchor: Anchor, expected: List[Dict], current: List[Dict]) -> float:
    # Repeated row fields contribute once and carry less weight than unique
    # page controls, including when a list becomes empty.
    if max(len(expected), len(current)) > 1:
        return 0.35
    if anchor[0] == "label":
        return 0.75
    if anchor[2] in _CONTAINER_CLASSES:
        return 0.6
    return 1.0


@dataclass(frozen=True)
class StructureMatch:
    score: float
    reference_count: int
    matched_count: int
    missing: Tuple[Anchor, ...]
    unexpected: Tuple[Anchor, ...]
    state_conflicts: Tuple[Anchor, ...]
    anonymous_class_score: float = 1.0


def compare_ui_structure(reference: List[Dict], current: List[Dict]) -> StructureMatch:
    """Weighted identity overlap, with a weak anonymous-widget type signal.

    Anonymous data values are never identity anchors. Widget types can only
    reduce a score backed by IDs/control labels, not boost a weak identity
    match above the threshold. Exact bounds and row counts are not identities.
    No embedding or language model calls are needed for this comparison.
    """
    expected = _group(reference)
    observed = _group(current)
    missing = tuple(sorted(expected.keys() - observed.keys()))
    unexpected = tuple(sorted(observed.keys() - expected.keys()))
    conflicts = []
    numerator = denominator = 0.0
    for key in sorted(expected.keys() | observed.keys()):
        ref = expected.get(key, [])
        now = observed.get(key, [])
        weight = _weight(key, ref, now)
        denominator += weight

        # Only assert an explicit state when the widget is uniquely identified.
        # The state of a repeated list-row control cannot be bound to a
        # particular item using a resource ID alone.
        if len(ref) == 1:
            required_state = _state(ref[0])
            if required_state and (len(now) != 1 or _state(now[0]) != required_state):
                conflicts.append(key)
        if not ref or not now:
            continue

        quality = 1.0
        if key[0] == "id" and len(ref) == len(now) == 1 and _label_sensitive(key):
            label = _label(ref[0])
            if label and label != _label(now[0]):
                quality = 0.5
        numerator += weight * quality
    anonymous_class_score = _anonymous_class_similarity(reference, current)
    if expected:
        identity_score = numerator / denominator if denominator else 0.0
        score = identity_score * (
            1.0 - _ANONYMOUS_STRUCTURE_WEIGHT
            * (1.0 - anonymous_class_score)
        )
    else:
        # No reference identity anchors: report type overlap for the
        # conservative full-screen fallback, never as sufficient evidence.
        score = anonymous_class_score if any(_class(e) for e in reference) and any(
            _class(e) for e in current) else 0.0
    return StructureMatch(
        score=score,
        reference_count=len(expected),
        matched_count=len(expected.keys() & observed.keys()),
        missing=missing,
        unexpected=unexpected,
        state_conflicts=tuple(conflicts),
        anonymous_class_score=anonymous_class_score,
    )


def anchor_summary(anchors: Tuple[Anchor, ...]) -> List[str]:
    """Do not include raw UI text (which may contain user data) in logs."""
    return [f"{key if kind == 'id' else '<label>'} ({cls})"
            for kind, key, cls in anchors]
