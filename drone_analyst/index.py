"""Frame-by-frame index: SQLite (+FTS5 for free-text search) keyed by frame id / timestamp / object."""
import re
import sqlite3
from typing import List


class FrameIndex:
    def __init__(self, path: str = ":memory:"):
        self.c = sqlite3.connect(path)
        self.c.row_factory = sqlite3.Row
        self.c.executescript("""
        CREATE TABLE IF NOT EXISTS frames(frame_id INTEGER PRIMARY KEY, ts TEXT, location TEXT,
            x REAL, y REAL, altitude REAL, battery REAL, description TEXT);
        CREATE TABLE IF NOT EXISTS objects(id INTEGER PRIMARY KEY AUTOINCREMENT, frame_id INTEGER, ts TEXT,
            location TEXT, kind TEXT, label TEXT, activity TEXT);
        CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY AUTOINCREMENT, frame_id INTEGER, ts TEXT,
            severity TEXT, rule TEXT, message TEXT);
        CREATE INDEX IF NOT EXISTS ix_obj_label ON objects(label);
        CREATE INDEX IF NOT EXISTS ix_obj_kind ON objects(kind);
        CREATE INDEX IF NOT EXISTS ix_frames_ts ON frames(ts);
        """)
        try:
            self.c.execute("CREATE VIRTUAL TABLE IF NOT EXISTS frames_fts USING fts5(description, frame_id UNINDEXED)")
            self.fts = True
        except sqlite3.OperationalError:
            self.fts = False

    def add_frame(self, f: dict, dets) -> None:
        self.c.execute("INSERT OR REPLACE INTO frames VALUES(?,?,?,?,?,?,?,?)",
                       (f["frame_id"], f["ts"], f["location"], f["position"][0], f["position"][1],
                        f["altitude"], f["battery"], f["description"]))
        if self.fts:
            self.c.execute("INSERT INTO frames_fts(description, frame_id) VALUES(?,?)", (f["description"], f["frame_id"]))
        for d in dets:
            self.c.execute("INSERT INTO objects(frame_id,ts,location,kind,label,activity) VALUES(?,?,?,?,?,?)",
                           (f["frame_id"], f["ts"], f["location"], d.kind, d.label, d.activity))
        self.c.commit()

    def add_alert(self, a) -> None:
        self.c.execute("INSERT INTO alerts(frame_id,ts,severity,rule,message) VALUES(?,?,?,?,?)",
                       (a.frame_id, a.ts, a.severity, a.rule, a.message))
        self.c.commit()

    # --- queries -----------------------------------------------------------
    def by_time(self, start: str, end: str) -> List[sqlite3.Row]:
        """HH:MM window (single-day dataset)."""
        return self.c.execute("SELECT * FROM frames WHERE substr(ts,12,5) BETWEEN ? AND ? ORDER BY ts",
                              (start, end)).fetchall()

    def by_object(self, term: str) -> List[sqlite3.Row]:
        """All detections whose label or kind contains `term` (e.g. 'truck', 'f150')."""
        t = f"%{term.lower()}%"
        return self.c.execute("SELECT * FROM objects WHERE label LIKE ? OR kind LIKE ? ORDER BY ts", (t, t)).fetchall()

    def search(self, text: str) -> List[sqlite3.Row]:
        toks = re.findall(r"[a-z0-9]+", text.lower())
        if not toks:
            return []
        if self.fts:
            q = " OR ".join(f'"{t}"' for t in toks)
            return self.c.execute("SELECT f.* FROM frames_fts s JOIN frames f ON f.frame_id=s.frame_id "
                                  "WHERE frames_fts MATCH ? ORDER BY f.ts", (q,)).fetchall()
        like = " OR ".join("description LIKE ?" for _ in toks)
        return self.c.execute(f"SELECT * FROM frames WHERE {like} ORDER BY ts", [f"%{t}%" for t in toks]).fetchall()

    def distinct_objects(self) -> List[sqlite3.Row]:
        return self.c.execute("SELECT label, kind, COUNT(*) n, MIN(ts) first, MAX(ts) last FROM objects "
                              "GROUP BY label ORDER BY n DESC").fetchall()

    def kind_summary(self):
        """Per object kind: number of FRAMES it appears in (not distinct objects) + label variants."""
        rows = self.c.execute("SELECT kind, COUNT(DISTINCT frame_id) frames, MIN(ts) first, MAX(ts) last "
                              "FROM objects GROUP BY kind ORDER BY frames DESC").fetchall()
        out = []
        for r in rows:
            labels = [x[0] for x in self.c.execute("SELECT DISTINCT label FROM objects WHERE kind=?", (r["kind"],))]
            out.append({"kind": r["kind"], "frames": r["frames"], "first": r["first"], "last": r["last"], "labels": labels})
        return out

    def alerts(self) -> List[sqlite3.Row]:
        return self.c.execute("SELECT * FROM alerts ORDER BY ts").fetchall()

    def count_frames(self) -> int:
        return self.c.execute("SELECT COUNT(*) FROM frames").fetchone()[0]