"""Deterministic screen matching over flat accessibility observations.

Preserve saved snapshots. Abstract repeated collection rows at comparison
time; never treat their text or count as a task-state assertion. Bounds are
only evidence of region membership and coarse layout, not exact identities.
"""

import math
import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

Anchor = Tuple[str, str, str]
Rect = Tuple[float, float, float, float]
Template = Tuple[str, str, str]  # class, resource ID, paired-label marker
_CONTROL_CLASSES = {
    "Button", "ImageButton", "ImageView", "Switch", "ToggleButton",
    "CheckBox", "RadioButton", "CompoundButton", "Spinner",
}
_STATE_CLASSES = {
    "Switch", "ToggleButton", "CheckBox", "RadioButton", "CompoundButton",
}
_COLLECTION_CLASSES = {"RecyclerView", "ListView", "GridView", "ScrollView",
                       "HorizontalScrollView", "NestedScrollView", "ViewPager", "ViewPager2"}
_CONTAINER_CLASSES = {
    "View", "ViewGroup", "FrameLayout", "LinearLayout", "RelativeLayout",
    "DrawerLayout", "CardView", *_COLLECTION_CLASSES,
}
_BINARY_STATES = {
    "on": "on", "off": "off", "checked": "checked", "not checked": "not checked",
    "unchecked": "not checked", "selected": "selected", "not selected": "not selected",
}
_STATE_LABELS = {
    "start", "pause", "resume", "stop", "mark as favorite", "unmark as favorite",
    "add to favorites", "remove from favorites",
}


def _normalize(value: str) -> str:
    return " ".join((value or "").casefold().split())


def _class(element: Dict) -> str:
    return (element.get("className") or "").rsplit(".", 1)[-1]


def _rid(element: Dict) -> str:
    return (element.get("resourceId") or "").strip()


def _text(element: Dict) -> str:
    parts = [_normalize(part) for part in (element.get("text") or "").split("|")]
    if parts and all(part == parts[0] for part in parts):
        return parts[0]
    return "|".join(parts)


def _label(element: Dict) -> str:
    text = _text(element)
    parts = text.split("|")
    if _class(element) in _STATE_CLASSES and parts[0] in _BINARY_STATES:
        text = parts[-1].split(",", 1)[0].rstrip(".") if len(parts) > 1 else ""
    if (not text or len(text) > 48 or len(text.split()) > 6
            or not any(char.isalpha() for char in text)):
        return ""
    return text


def _state(element: Dict) -> str:
    cls = _class(element)
    raw = _normalize(element.get("state_desc") or "")
    state = _BINARY_STATES.get(raw.split(",", 1)[0])
    if state:
        return state
    if cls in _STATE_CLASSES:
        return _BINARY_STATES.get(_text(element).split("|", 1)[0], "")
    if cls == "SeekBar" and raw in {"0%", "100%"}:
        return raw
    rid = _rid(element).rsplit("/", 1)[-1]
    if (cls in {"Button", "ImageButton", "ImageView"} or
            (cls == "TextView" and re.search(
                r"(?:^|_)(?:fab|btn|button|action|toggle)(?:_|$)", rid))):
        label = _label(element)
        if label in _STATE_LABELS:
            return label
    return ""


def _label_sensitive(anchor: Anchor) -> bool:
    return anchor[2] in _CONTROL_CLASSES or (
        anchor[2] == "TextView" and bool(re.search(
            r"(?:^|_)(?:fab|btn|button|action|toggle|tab)(?:_|$)",
            anchor[1].rsplit("/", 1)[-1])))


def _rect(element: Dict) -> Optional[Rect]:
    try:
        x1, y1, x2, y2 = (float(v) for v in element.get("bounds", "").split(","))
        if all(math.isfinite(v) for v in (x1, y1, x2, y2)) and x2 > x1 and y2 > y1:
            return x1, y1, x2, y2
    except (TypeError, ValueError, AttributeError):
        pass
    return None


def _area(rect: Rect) -> float:
    return (rect[2] - rect[0]) * (rect[3] - rect[1])


def _overlap(a: Rect, b: Rect) -> float:
    return max(0., min(a[2], b[2]) - max(a[0], b[0])) * (
        max(0., min(a[3], b[3]) - max(a[1], b[1])))


def _center(rect: Rect) -> Tuple[float, float]:
    return (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2


@dataclass
class _Region:
    index: int
    key: Tuple[str, str]
    rect: Rect
    candidates: Dict[Template, List[int]]
    repeated: Dict[Template, List[int]]


@dataclass
class _Screen:
    elements: List[Dict]
    rects: List[Optional[Rect]]
    size: Tuple[float, float]
    regions: List[_Region]


def _aligned(a: Rect, b: Rect, region: Rect) -> bool:
    """Distinct, aligned controls consistent with repeated rows/columns."""
    if _overlap(a, b) > .1 * min(_area(a), _area(b)):
        return False
    ax, ay = _center(a)
    bx, by = _center(b)
    rw, rh = region[2] - region[0], region[3] - region[1]
    aw, ah = a[2] - a[0], a[3] - a[1]
    bw, bh = b[2] - b[0], b[3] - b[1]
    return ((abs(ax - bx) <= .06 * rw and abs(aw - bw) <= .15 * rw)
            or (abs(ay - by) <= .06 * rh and abs(ah - bh) <= .15 * rh))


def _abstract(elements: List[Dict], size=None) -> _Screen:
    rects = [_rect(e) for e in elements]
    if size is None:
        size = (max((r[2] for r in rects if r), default=1.),
                max((r[3] for r in rects if r), default=1.))
    size = (max(1., size[0]), max(1., size[1]))
    regions = [_Region(i, (_rid(e), _class(e)), rects[i], {}, {})
               for i, e in enumerate(elements)
               if _class(e) in _COLLECTION_CLASSES and rects[i]]
    labels = defaultdict(list)
    for i, e in enumerate(elements):
        if _class(e) == "TextView" and _text(e) and rects[i]:
            labels[_text(e)].append(i)

    # Assign candidates to the smallest containing scroll region, not every
    # enclosing region. A sticky toolbar/FAB is not a repeated list item.
    for i, e in enumerate(elements):
        rect, cls, rid = rects[i], _class(e), _rid(e)
        if not rect or cls in _CONTAINER_CLASSES or not cls:
            continue
        inside = [r for r in regions if _area(rect) < _area(r.rect)
                  and _overlap(rect, r.rect) >= .85 * _area(rect)]
        if not inside:
            continue
        region = min(inside, key=lambda r: _area(r.rect))
        if rid:
            key = (cls, rid, "")
        elif cls in {"Button", "ImageButton"} and _text(e) and any(
                # A text label actually inside the button, rather than just
                # another text element with the same value somewhere on screen.
                _area(rects[j]) <= 1.1 * _area(rect)
                and _overlap(rect, rects[j]) >= .85 * _area(rects[j])
                for j in labels.get(_text(e), [])):
            key = (cls, "", "paired-label")
        else:
            continue
        region.candidates.setdefault(key, []).append(i)

    for region in regions:
        for key, indices in region.candidates.items():
            # Geometry, collection membership and repeated role must agree.
            # For anonymous controls require >=3 aligned instances, rather
            # than categorizing a single button+label pair as dynamic data.
            minimum = 2 if key[1] else 3
            members = []
            for i in indices:
                aligned = 0
                for j in indices:
                    if i != j and _aligned(rects[i], rects[j], region.rect):
                        aligned += 1
                        if aligned >= minimum - 1:
                            members.append(i)
                            break
            if len(members) >= minimum:
                region.repeated[key] = members
    return _Screen(elements, rects, size, regions)


def _normalized(rect: Rect, size: Tuple[float, float]) -> Rect:
    return (rect[0]/size[0], rect[1]/size[1], rect[2]/size[0], rect[3]/size[1])


def _region_pairs(a: _Screen, b: _Screen):
    """Match region identities and normalized geometry one-to-one."""
    options = []
    for i, x in enumerate(a.regions):
        for j, y in enumerate(b.regions):
            if x.key != y.key:
                continue
            rx, ry = _normalized(x.rect, a.size), _normalized(y.rect, b.size)
            # List height can change (keyboard, wrapping, empty results).
            overlap = _overlap(rx, ry) / min(_area(rx), _area(ry))
            if overlap >= .5:
                options.append((overlap, i, j))
    used_a, used_b = set(), set()
    pairs = []
    for _, i, j in sorted(options, reverse=True):
        if i not in used_a and j not in used_b:
            pairs.append((i, j))
            used_a.add(i)
            used_b.add(j)
    return pairs


def _same_role(target: _Screen, region: _Region, index: int,
               source: _Screen, other: _Region, samples: List[int]) -> bool:
    """Transfer a learned row role to a short/scrolled collection only."""
    rect = target.rects[index]
    width = (rect[2]-rect[0]) / (region.rect[2]-region.rect[0])
    height = (rect[3]-rect[1]) / (region.rect[3]-region.rect[1])
    cx, cy = _center(rect)
    x = (cx-region.rect[0]) / (region.rect[2]-region.rect[0])
    y = (cy-region.rect[1]) / (region.rect[3]-region.rect[1])
    for k in samples:
        r = source.rects[k]
        sw, sh = other.rect[2]-other.rect[0], other.rect[3]-other.rect[1]
        sx, sy = _center(r)
        if (abs(width-(r[2]-r[0])/sw) <= .18 and
                abs(x-(sx-other.rect[0])/sw) <= .12):
            return True
        if (abs(height-(r[3]-r[1])/sh) <= .18 and
                abs(y-(sy-other.rect[1])/sh) <= .12):
            return True
    return False


def _dynamic_indices(a: _Screen, b: _Screen, pairs) -> Tuple[set, set]:
    da = {i for r in a.regions for ids in r.repeated.values() for i in ids}
    db = {i for r in b.regions for ids in r.repeated.values() for i in ids}
    for ia, ib in pairs:
        ra, rb = a.regions[ia], b.regions[ib]
        for target, region, source, other, dynamic in (
                (a, ra, b, rb, da), (b, rb, a, ra, db)):
            for key, samples in other.repeated.items():
                for index in region.candidates.get(key, []):
                    if key[1] or _same_role(target, region, index, source, other, samples):
                        dynamic.add(index)
    return da, db


def _group(screen: _Screen, dynamic: set) -> Dict[Anchor, List[int]]:
    groups = defaultdict(list)
    for i, e in enumerate(screen.elements):
        if i in dynamic:
            continue
        cls, rid = _class(e), _rid(e)
        label = _label(e) if cls in _CONTROL_CLASSES else ""
        if cls and rid:
            groups[("id", rid, cls)].append(i)
        elif cls and label:
            groups[("label", label, cls)].append(i)
    return dict(groups)


def _weight(anchor: Anchor, count: int) -> float:
    if count > 1:
        return .35
    if anchor[0] == "label":
        return .75
    if anchor[2] in _CONTAINER_CLASSES:
        return .6
    return 1.


def _position(a: _Screen, i: int, b: _Screen, j: int) -> float:
    if not a.rects[i] or not b.rects[j]:
        return 1.  # unknown geometry is not evidence of a mismatch
    ax, ay = _center(_normalized(a.rects[i], a.size))
    bx, by = _center(_normalized(b.rects[j], b.size))
    # Ignore small shifts; spatial evidence never determines identity alone.
    return max(0., 1. - max(0., max(abs(ax-bx), abs(ay-by))-.08)/.5)


def _jaccard(a: set, b: set) -> float:
    return len(a & b)/len(a | b) if a or b else 1.


def _modal_roles(screen: _Screen) -> set:
    # Only explicit modal markers; flat a11y cannot reliably identify all
    # dialogs. Avoid guesses based on text such as "Cancel".
    result = set()
    for e in screen.elements:
        cls = _class(e)
        rid = _rid(e).rsplit("/", 1)[-1]
        if cls in {"Dialog", "AlertDialog", "PopupWindow"}:
            result.add(("class", cls))
        if re.search(r"(?:^|[_-])(?:dialog|popup|alertdialog)$", rid, re.I):
            result.add(("id", rid))
    return result


def _body_conflict(a: _Screen, b: _Screen, pairs) -> bool:
    """Reject a proven collection body replaced by a large editor/document.

    A missing collection alone may mean an empty list, and must not be a
    hard failure. Require positive evidence of another body type occupying
    its region. Check both directions (list -> detail and detail -> list).
    """
    body_classes = {"EditText", "WebView", "SurfaceView", "TextureView"}
    for source, target, mapping in (
            (a, b, dict(pairs)), (b, a, {j: i for i, j in pairs})):
        for i, region in enumerate(source.regions):
            if not region.repeated:
                continue
            if i in mapping:
                other = target.regions[mapping[i]]
                if set(region.repeated) & set(other.candidates):
                    continue
            bounds = _normalized(region.rect, source.size)
            if _area(bounds) < .15:
                continue
            old_roles = {_class(e) for e, r in zip(source.elements, source.rects)
                         if r and _class(e) in body_classes
                         and _overlap(bounds, _normalized(r, source.size)) >= .25 * _area(bounds)}
            for element, rect in zip(target.elements, target.rects):
                cls = _class(element)
                if rect and cls in body_classes - old_roles:
                    normalized = _normalized(rect, target.size)
                    if _overlap(bounds, normalized) >= .25 * _area(bounds):
                        return True
    return False


@dataclass(frozen=True)
class StructureMatch:
    score: float
    reference_count: int
    matched_count: int
    missing: Tuple[Anchor, ...]
    unexpected: Tuple[Anchor, ...]
    state_conflicts: Tuple[Anchor, ...]
    anonymous_class_score: float = 1.
    anchor_score: float = 1.
    anchor_coverage: float = 1.
    layout_score: float = 1.
    collection_score: float = 1.
    reference_dynamic_count: int = 0
    current_dynamic_count: int = 0
    modal_conflict: bool = False
    body_conflict: bool = False
    distinctive_count: int = 0


def compare_ui_structure(reference: List[Dict], current: List[Dict], *,
                         reference_size=None, current_size=None) -> StructureMatch:
    """Compare fixed anchors, coarse layout and collection roles.

    Anchor score is reference-weighted coverage, with a bounded penalty for
    unexpected anchors. Missing optional collection rows do not imply failure
    when the collection itself remains. Explicit legacy control-state
    conflicts are retained for uniquely identified non-collection controls.
    """
    a, b = _abstract(reference, reference_size), _abstract(current, current_size)
    pairs = _region_pairs(a, b)
    da, db = _dynamic_indices(a, b, pairs)
    expected, observed = _group(a, da), _group(b, db)
    shared = expected.keys() & observed.keys()
    missing = tuple(sorted(expected.keys() - observed.keys()))
    unexpected = tuple(sorted(observed.keys() - expected.keys()))
    conflicts = []
    numerator = denominator = matched_weight = observed_weight = positions = 0.
    for key, ref in expected.items():
        weight = _weight(key, len(ref))
        denominator += weight
        now = observed.get(key, [])
        if len(ref) == 1:
            required = _state(reference[ref[0]])
            if required and (len(now) != 1 or _state(current[now[0]]) != required):
                conflicts.append(key)
        if not now:
            continue
        quality = 1.
        if key[0] == "id" and len(ref) == len(now) == 1 and _label_sensitive(key):
            label = _label(reference[ref[0]])
            if label and label != _label(current[now[0]]):
                quality = .5
        numerator += weight * quality
        matched_weight += weight
        positions += weight * max(_position(a, i, b, j) for i in ref for j in now)
    for key, now in observed.items():
        observed_weight += _weight(key, len(now))
    precision = (sum(_weight(k, len(observed[k])) for k in shared) /
                 observed_weight if observed_weight else 0.)
    coverage = numerator / denominator if denominator else 0.
    anchor = coverage * (.85 + .15 * precision)

    classes_a = {_class(e) for e in reference if _class(e)}
    classes_b = {_class(e) for e in current if _class(e)}
    classes = _jaccard(classes_a, classes_b)
    anon = _jaccard({_class(e) for e in reference if not _rid(e) and _class(e)},
                     {_class(e) for e in current if not _rid(e) and _class(e)})
    spatial = positions / matched_weight if matched_weight else classes
    layout = .6 * classes + .4 * spatial

    # Compare collection identity and roles; a missing row in a still-present
    # region is not a missing structural anchor (e.g. an empty task list).
    region_total = max(len(a.regions), len(b.regions))
    if region_total:
        region_scores = []
        for i, j in pairs:
            ra, rb = a.regions[i], b.regions[j]
            sa, sb = set(ra.repeated), set(rb.repeated)
            if sa and sb:
                role = _jaccard(sa, sb)
            elif sa:
                role = 1. if not rb.candidates or any(k in rb.candidates for k in sa) else .5
            elif sb:
                role = 1. if not ra.candidates or any(k in ra.candidates for k in sb) else .5
            else:
                role = 1.
            region_scores.append(.75 + .25 * role)
        collection = sum(region_scores) / region_total
    else:
        collection = 1.

    # With no anchors, layout merely supplies evidence to the legacy sparse
    # fallback; it can never establish page identity on its own.
    score = (.65 * anchor + .25 * layout + .10 * collection
             if expected else layout if classes_a and classes_b else 0.)
    return StructureMatch(
        score=score, reference_count=len(expected), matched_count=len(shared),
        missing=missing, unexpected=unexpected, state_conflicts=tuple(sorted(conflicts)),
        anonymous_class_score=anon, anchor_score=anchor, anchor_coverage=coverage,
        layout_score=layout, collection_score=collection,
        reference_dynamic_count=len(da), current_dynamic_count=len(db),
        modal_conflict=_modal_roles(a) != _modal_roles(b),
        body_conflict=_body_conflict(a, b, pairs),
        distinctive_count=sum(k[2] not in _CONTAINER_CLASSES for k in shared),
    )


def anchor_summary(anchors: Tuple[Anchor, ...]) -> List[str]:
    """Do not include raw UI text (which may contain user data) in logs."""
    return [f"{key if kind == 'id' else '<label>'} ({cls})"
            for kind, key, cls in anchors]
