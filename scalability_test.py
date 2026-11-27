"""Scalability test: replay the simulated day many times and time ingest + queries.
  python scalability_test.py            # 1,000 and 10,000 frames
  python scalability_test.py 50000      # custom sizes
"""
import sys
import time
from datetime import datetime, timedelta
from drone_analyst.simulator import build
from drone_analyst.pipeline import run
from drone_analyst.index import FrameIndex


def make_frames(n):
    base = build()
    t0 = datetime(2026, 1, 1)
    out = []
    for i in range(n):
        f = dict(base[i % len(base)])
        f["frame_id"] = i + 1
        f["ts"] = (t0 + timedelta(seconds=30 * i)).isoformat(timespec="seconds")
        out.append(f)
    return out


def timed(fn, reps=20):
    t = time.perf_counter()
    for _ in range(reps):
        r = fn()
    return (time.perf_counter() - t) / reps * 1000, len(r)


for n in [int(a) for a in sys.argv[1:]] or [1000, 10000]:
    frames = make_frames(n)
    alerts = []
    t = time.perf_counter()
    idx, ctx = run(frames, FrameIndex(), on_alert=alerts.append)
    dt = time.perf_counter() - t
    q_obj, n_obj = timed(lambda: idx.by_object("truck"))
    q_time, n_time = timed(lambda: idx.by_time("12:00", "12:30"))
    q_txt, n_txt = timed(lambda: idx.search("fence"))
    print(f"\n{n:,} frames: ingest {dt:.2f}s ({n/dt:,.0f} frames/s), {len(alerts):,} alerts")
    print(f"  query by object 'truck': {q_obj:.2f} ms ({n_obj:,} rows)")
    print(f"  query by time 12:00-12:30: {q_time:.2f} ms ({n_time:,} rows)")
    print(f"  full-text 'fence': {q_txt:.2f} ms ({n_txt:,} rows)")