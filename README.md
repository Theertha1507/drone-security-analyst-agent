# Drone Security Analyst Agent (prototype)

## Feature spec
**Value:** automated, searchable monitoring of a fixed property by a docked drone: immediate alerts plus a queryable history ("show all truck events").

**Requirements**
1. Ingest telemetry + frames (simulated as text descriptions) and log detected objects with time/location.
2. Raise real-time alerts from rules: loitering, night presence, restricted zones, repeat vehicle entries, perimeter breach, low drone battery.
3. Index every frame; query by time window, object, or free text.

## Setup / run
Python 3.10+, no third-party dependencies (SQLite FTS5 is bundled with Python).
```
python -m drone_analyst.simulator data/scenario.jsonl   # regenerate scenario
python run.py                                          # logs + alerts + summary
python run.py --ask "show all truck events"
python run.py --chat                                   # follow-up Q&A
python -m unittest discover -s tests -t .              # 21 tests
```
Optional LLM fallback: `pip install anthropic`, set `ANTHROPIC_API_KEY`, pass `llm=make_llm()` to `Agent`.

## Design decisions
- **Extractor behind a contract** (`Detection`): text parser today, VLM tomorrow, downstream unchanged.
- **Context object** holds per-entity counts and a rolling window, so rules like "entered 2 times today" and dwell-based loitering don't re-query the DB.
- **Cooldowns** per (rule, location) stop alert spam.
- **SQLite + FTS5** for frame index: zero-setup, supports time, object and full-text queries.
- Q&A uses deterministic intent routing first (cheap, testable), LLM only as fallback.

## Testing
`tests/test_all.py`: extraction (truck logged correctly, clothing, multi-object, empty), alerts (midnight loitering at 00:01, cooldown, repeat vehicle, restricted zone, breach, battery, no false alert by day, dwell-based loitering), index (time, object, FTS, completeness), Q&A and summary.

## AI tools used
<!-- Fill in honestly: which tool, what it generated, what you changed. -->
