"""Running context: per-entity state + short rolling window. Lets rules reason over time
(repeat entries, dwell) without re-querying the DB each frame."""
from collections import deque
from datetime import datetime


def parse_ts(ts: str) -> datetime:
    return datetime.fromisoformat(ts)


class Context:
    def __init__(self, window: int = 30):
        self.recent = deque(maxlen=window)   # (datetime, location, [kinds])
        self.entities = {}                   # label -> state
        self._fired = {}                     # alert key -> datetime

    def update(self, frame: dict, dets) -> None:
        t = parse_ts(frame["ts"])
        self.recent.append((t, frame["location"], [d.kind for d in dets]))
        for d in dets:
            e = self.entities.setdefault(d.label, {"kind": d.kind, "entries": 0, "sightings": 0,
                                                   "first": frame["ts"], "last": frame["ts"], "locations": set()})
            e["sightings"] += 1
            e["last"] = frame["ts"]
            e["locations"].add(frame["location"])
            if d.activity == "entering":
                e["entries"] += 1

    def dwell(self, kind: str, location: str, now: datetime, minutes: int = 10) -> int:
        """Frames in the last `minutes` where `kind` was seen at `location`."""
        return sum(1 for t, loc, kinds in self.recent
                   if loc == location and kind in kinds and 0 <= (now - t).total_seconds() <= minutes * 60)

    def should_fire(self, key, now: datetime, cooldown_min: int = 30) -> bool:
        last = self._fired.get(key)
        if last and (now - last).total_seconds() < cooldown_min * 60:
            return False
        self._fired[key] = now
        return True
