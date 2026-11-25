"""Rule-based alert engine. Each rule: (frame, detections, ctx) -> [Alert]."""
from dataclasses import dataclass
from typing import List
from .context import parse_ts

NIGHT_START, NIGHT_END = 22, 5
RESTRICTED = {"server room", "roof", "restricted zone", "generator room"}
VEHICLES = {"truck", "car", "van", "suv", "motorcycle", "vehicle"}
LOITER_FRAMES = 3
LOW_BATTERY = 20


@dataclass
class Alert:
    frame_id: int
    ts: str
    severity: str
    rule: str
    message: str


def is_night(hour: int) -> bool:
    return hour >= NIGHT_START or hour < NIGHT_END


def evaluate(frame: dict, dets, ctx) -> List[Alert]:
    t = parse_ts(frame["ts"])
    hhmm = t.strftime("%H:%M")
    loc = frame["location"]
    out: List[Alert] = []
    mk = lambda sev, rule, msg: out.append(Alert(frame["frame_id"], frame["ts"], sev, rule, msg))

    for d in dets:
        # 1. loitering person (explicit, or dwell >= N frames within 10 min)
        if d.kind == "person":
            loiter = d.activity == "loitering" or ctx.dwell("person", loc, t) >= LOITER_FRAMES
            if loiter and ctx.should_fire(("loiter", loc), t):
                sev = "HIGH" if is_night(t.hour) else "MEDIUM"
                mk(sev, "loitering", f"Person loitering at {loc}, {hhmm}.")
            # 2. any person at night
            elif is_night(t.hour) and ctx.should_fire(("night_person", loc), t, 60):
                mk("MEDIUM", "night_person", f"Person detected at {loc} at night, {hhmm}.")
        # 3. restricted zone
        if loc.lower() in RESTRICTED and ctx.should_fire(("restricted", loc, d.label), t, 15):
            mk("CRITICAL", "restricted_zone", f"{d.display} in restricted zone '{loc}', {hhmm}.")
        # 4. repeat vehicle entry
        if d.kind in VEHICLES and d.activity == "entering":
            n = ctx.entities[d.label]["entries"]
            if n >= 2:
                mk("LOW", "repeat_vehicle", f"{d.display} entered {n} times today, {hhmm}.")
        # 5. climbing
        if d.activity == "climbing" and ctx.should_fire(("climb", loc), t, 10):
            mk("CRITICAL", "perimeter_breach", f"{d.display} climbing at {loc}, {hhmm}.")

    # 6. drone health
    if frame["battery"] < LOW_BATTERY and ctx.should_fire(("battery",), t, 120):
        mk("LOW", "drone_battery", f"Drone battery low ({frame['battery']:.0f}%), {hhmm}. Return to dock.")
    return out
