https://drive.google.com/drive/folders/1bJdS4C57ZfteJt1Fkc4CRD4OEKRz8m7h?usp=drive_link


Frames are sampled with OpenCV and captioned with BLIP. Telemetry (position, altitude, battery, timestamps) is simulated.

## Data
- `data/scenario.jsonl`: simulated full day (text frames + telemetry) that exercises every alert rule.
- The test clip (`clip.mp4`, not in the repo) is **AI-generated with Google Gemini**, not real footage. It is 10 seconds; frames were sampled once per second.
- Caption runs on that clip:

| File | Captioner |
|---|---|
| `data/clip_scenario.jsonl` | BLIP-base, no prefix |
| `data/clip_large.jsonl` | BLIP-large, no prefix (outputs the artifact word "araffe") |
| `data/clip_large_prompted.jsonl` | BLIP-large + prefix "a photography of" (best; used for results) |

## AI tools used
- **Claude (chat):** proposed the architecture; generated the first version of the extractor, index, context, alert rules, Q&A agent, simulator, tests, `video_to_scenario.py`, `scalability_test.py`; drafted the report from my results.
- **Google Gemini:** generated the test video from a prompt I wrote.
- **What I did:** set up the repo and environment, ran everything, debugged a Transformers version error (the `image-to-text` pipeline was removed, so BLIP is loaded directly), ran the BLIP-base / BLIP-large / prefix comparison, applied the fixes, ran the scalability test, and recorded the demo.
- **Where the AI was wrong:** the first extractor dropped the person whenever a car was in the same caption; this was found on real BLIP captions and fixed. The BLIP script also needed changes for the newer library.
- **Impact:** AI sped up scaffolding and debugging; the experiments and the analysis of failures are based on my runs.

## Not built
No LangChain agent. Q&A is rule-based, with an optional LLM fallback (`llm.py`) that is not used in the results.
