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
    ("entering", r"\b(enter(ed|ing|s)?|arriv(ed|ing|es)|driv(e|es|ing) in)\b"),
    ("leaving", r"\b(leav(ing|es|e)|exit(ed|ing|s)?|depart(ing|ed|s)?|driv(e|es|ing) out)\b"),
    ("loitering", r"\b(loiter\w*|linger\w*|standing|waiting|idle)\b"),
    ("parked", r"\b(parked|stationary)\b"),
    ("climbing", r"\b(climb\w*|scal\w*|jump\w*)\b"),
    ("running", r"\brunn?ing\b"),
    ("walking", r"\b(walk\w*)\b"),
    ("moving", r"\b(driving|moving|passing|reversing|backing|driv\w+)\b"),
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
    # normalise simple plurals ("cars" -> "car") so VLM captions like "a lot full of cars" match
    words = [w[:-1] if w.endswith("s") and w[:-1] in KINDS else w for w in words]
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
    """One clause may mention both a person and a vehicle ("a woman standing in front of a car")."""
    out = []
    for part in re.split(r";", text.lower()):
        v, p = _vehicle(part), _person(part)
        if v and p:
            # the activity words belong to the person; the vehicle is only "parked"/"moving" if said so
            act = _activity(part)
            v.activity = act if act in ("parked", "moving", "entering", "leaving") else "seen"
            if re.search(r"\bparked\b", part):
                v.activity = "parked"
            if p.activity in ("parked", "moving"):
                p.activity = "seen"
            out += [p, v]
        elif v or p:
            out.append(v or p)
    return out
