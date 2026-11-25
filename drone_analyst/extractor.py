"""Frame description -> structured detections.

Stand-in for a VLM: frames arrive as text ("Frame 1: Blue Ford F150 at gate").
Swap `parse_description` for a VLM call (BLIP/CLIP/Claude vision) and keep the
Detection contract; nothing downstream changes.
"""
import re
from dataclasses import dataclass
from typing import List, Optional

COLORS = {"red", "blue", "white", "black", "grey", "gray", "silver", "green", "yellow", "orange", "brown"}
KINDS = {"truck": "truck", "pickup": "truck", "f150": "truck", "car": "car", "sedan": "car",
         "hatchback": "car", "van": "van", "suv": "suv", "motorcycle": "motorcycle", "bike": "motorcycle"}
MAKES = {"ford", "toyota", "honda", "tesla", "bmw", "hyundai", "maruti", "mahindra", "tata", "chevrolet"}
PERSON = r"\b(person|man|woman|people|individual|intruder|guard|courier|worker)\b"
ACTIVITIES = [
    ("entering", r"\b(enter(ed|ing|s)?|arriv(ed|ing|es)|drives? in)\b"),
    ("leaving", r"\b(leav(ing|es|e)|exit(ed|ing|s)?|depart(ing|ed|s)?|drives? out)\b"),
    ("loitering", r"\b(loiter\w*|linger\w*|standing|waiting|idle)\b"),
    ("parked", r"\b(parked|stationary)\b"),
    ("climbing", r"\b(climb\w*|scal\w*|jump\w*)\b"),
    ("running", r"\brunn?ing\b"),
    ("walking", r"\b(walk\w*)\b"),
]
SKIP_MODEL = {"at", "in", "on", "near", "entering", "leaving", "parked", "truck", "car", "van", "suv"}


@dataclass
class Detection:
    kind: str            # truck / car / van / suv / motorcycle / person
    label: str           # entity label, e.g. "blue ford f150", "person in grey hoodie"
    activity: str        # entering / leaving / loitering / parked / ... / seen
    color: Optional[str] = None

    @property
    def display(self) -> str:
        return self.label.title()


def _activity(text: str) -> str:
    for name, pat in ACTIVITIES:
        if re.search(pat, text):
            return name
    return "seen"


def _vehicle(part: str) -> Optional[Detection]:
    words = re.findall(r"[a-z0-9]+", part)
    kind = next((KINDS[w] for w in words if w in KINDS), None)
    make_idx = next((i for i, w in enumerate(words) if w in MAKES), None)
    if kind is None and make_idx is None:
        return None
    color = next((w for w in words if w in COLORS), None)
    parts = [color] if color else []
    if make_idx is not None:
        parts.append(words[make_idx])
        nxt = words[make_idx + 1] if make_idx + 1 < len(words) else None
        if nxt and nxt not in COLORS and nxt not in SKIP_MODEL:
            parts.append(nxt)
    else:
        parts.append(kind)
    return Detection(kind=kind or "vehicle", label=" ".join(parts), activity=_activity(part), color=color)


def _person(part: str) -> Optional[Detection]:
    if not re.search(PERSON, part):
        return None
    m = re.search(r"\bin (?:a |an |the )?((?:[a-z]+ )?(?:jacket|hoodie|uniform|coat|shirt|vest))", part)
    label = f"person in {m.group(1)}" if m else "person"
    return Detection(kind="person", label=label, activity=_activity(part))


def parse_description(text: str) -> List[Detection]:
    out = []
    for part in re.split(r";", text.lower()):
        d = _vehicle(part) or _person(part)
        if d:
            out.append(d)
    return out
