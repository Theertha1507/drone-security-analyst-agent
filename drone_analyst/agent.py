"""Follow-up Q&A over the index. Deterministic intent routing; optional LLM fallback (see llm.py)."""
import re
from .summary import summarize

STOP = {"the", "a", "an", "show", "me", "all", "events", "event", "what", "were", "was", "in", "video", "of", "at", "to"}


class Agent:
    def __init__(self, index, ctx, llm=None):
        self.index, self.ctx, self.llm = index, ctx, llm

    def _term(self, q):
        for o in self.index.distinct_objects():
            if o["label"] in q:
                return o["label"]
        for o in self.index.distinct_objects():
            if o["kind"] in q or o["kind"] + "s" in q:
                return o["kind"]
        return None

    def ask(self, question: str) -> str:
        q = question.lower().strip()
        if "summar" in q:
            return summarize(self.index, self.ctx)
        if "alert" in q:
            rows = self.index.alerts()
            return "\n".join(f"[{r['severity']}] {r['message']}" for r in rows) or "No alerts."
        m = re.search(r"between (\d{1,2}:\d{2}) and (\d{1,2}:\d{2})", q)
        if m:
            a, b = (x.zfill(5) for x in m.groups())
            rows = self.index.by_time(a, b)
            return "\n".join(f"{r['ts'][11:19]} @ {r['location']}: {r['description']}" for r in rows) or "No frames."
        if re.search(r"what objects|which objects|list objects", q):
            return "\n".join(f"{k['kind']} - in {k['frames']} frames, {k['first'][11:19]}-{k['last'][11:19]} "
                             f"(labels: {', '.join(k['labels'])})" for k in self.index.kind_summary())
        term = self._term(q)
        if "how many" in q and term:
            rows = self.index.by_object(term)
            entries = sum(1 for r in rows if r["activity"] == "entering")
            return f"{len(rows)} sightings of '{term}', {entries} entries."
        if term:
            rows = self.index.by_object(term)
            return "\n".join(f"{r['ts'][11:19]} {r['label']} {r['activity']} @ {r['location']}" for r in rows) or "None."
        rows = self.index.search(" ".join(w for w in re.findall(r"[a-z0-9]+", q) if w not in STOP))
        if rows:
            return "\n".join(f"{r['ts'][11:19]} @ {r['location']}: {r['description']}" for r in rows)
        return self.llm(question, summarize(self.index, self.ctx)) if self.llm else "No matching frames."