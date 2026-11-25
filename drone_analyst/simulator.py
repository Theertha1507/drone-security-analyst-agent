"""Deterministic one-day scenario -> data/scenario.jsonl (telemetry + simulated frame descriptions)."""
import json
import sys

DAY = "2026-01-15"
LOCS = {"Main Gate": (0, 0), "Garage": (40, 10), "Front Door": (20, 30), "Server Room": (60, 50), "Perimeter East": (90, 20)}
# (HH:MM, location, description, battery)
EVENTS = [
    ("00:00", "Main Gate", "Person walking near main gate", 96),
    ("00:01", "Main Gate", "Person loitering at main gate", 95),
    ("00:02", "Main Gate", "Person standing at main gate", 95),
    ("00:03", "Main Gate", "Person leaving main gate", 94),
    ("03:10", "Server Room", "Person in black hoodie near server room door", 80),
    ("09:00", "Main Gate", "White delivery van entering main gate; person in brown uniform walking", 70),
    ("09:05", "Front Door", "Person in brown uniform at front door", 69),
    ("12:00", "Garage", "Blue Ford F150 truck parked at garage", 60),
    ("12:01", "Main Gate", "Blue Ford F150 truck entering main gate", 59),
    ("12:30", "Main Gate", "Blue Ford F150 truck leaving main gate", 55),
    ("15:00", "Main Gate", "Blue Ford F150 truck entering main gate", 45),
    ("15:02", "Garage", "Blue Ford F150 truck parked at garage", 44),
    ("19:30", "Perimeter East", "Person climbing fence at perimeter east", 18),
    ("23:15", "Main Gate", "Red Toyota car entering main gate", 15),
]


def build():
    frames = []
    for i, (hm, loc, desc, batt) in enumerate(EVENTS, 1):
        x, y = LOCS[loc]
        frames.append({"frame_id": i, "ts": f"{DAY}T{hm}:00", "location": loc, "position": [x, y],
                       "altitude": 30, "battery": batt, "description": desc})
    return frames


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "data/scenario.jsonl"
    with open(out, "w") as fh:
        for f in build():
            fh.write(json.dumps(f) + "\n")
    print(f"wrote {out}")
