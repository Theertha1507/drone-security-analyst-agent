import json
from .extractor import parse_description
from .context import Context
from .index import FrameIndex
from .alerts import evaluate


def load_frames(path):
    with open(path) as fh:
        return [json.loads(l) for l in fh if l.strip()]


def fmt_log(frame, d):
    verb = "spotted" if d.activity == "seen" else d.activity
    return f"{d.display} {verb} at {frame['location']}, {frame['ts'][11:16]}."


def run(frames, index=None, on_log=None, on_alert=None):
    """Stream frames: extract -> index -> update context -> evaluate rules."""
    index = index or FrameIndex()
    ctx = Context()
    for f in frames:
        dets = parse_description(f["description"])
        index.add_frame(f, dets)
        ctx.update(f, dets)
        for d in dets:
            if on_log:
                on_log(fmt_log(f, d))
        for a in evaluate(f, dets, ctx):
            index.add_alert(a)
            if on_alert:
                on_alert(a)
    return index, ctx
