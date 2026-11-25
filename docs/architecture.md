# Architecture

```mermaid
flowchart LR
    A[Drone telemetry<br/>pos, altitude, battery] --> C
    B[Video frames<br/>simulated text / VLM] --> D[Extractor<br/>frame -> detections]
    D --> E[(FrameIndex<br/>SQLite + FTS5)]
    D --> C[Context<br/>entity state, dwell window]
    C --> F[Alert engine<br/>rules + cooldowns]
    F --> E
    F --> G[Real-time alerts]
    E --> H[Q&A agent<br/>time / object / free-text]
    C --> H
    E --> I[1-line summary]
```

Swap points: `extractor.parse_description` -> real VLM (BLIP/Claude vision); `agent.Agent(llm=...)` -> LLM fallback.
