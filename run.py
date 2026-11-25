"""python run.py [--data PATH] [--ask "question"] [--chat] [--db file.db]"""
import argparse
from drone_analyst.pipeline import load_frames, run
from drone_analyst.index import FrameIndex
from drone_analyst.agent import Agent
from drone_analyst.summary import summarize

p = argparse.ArgumentParser()
p.add_argument("--data", default="data/scenario.jsonl")
p.add_argument("--ask")
p.add_argument("--chat", action="store_true")
p.add_argument("--db", default=":memory:")
a = p.parse_args()

idx, ctx = run(load_frames(a.data), FrameIndex(a.db),
               on_log=lambda s: print("LOG  ", s),
               on_alert=lambda al: print(f"ALERT [{al.severity}] {al.message}"))
print("\nSUMMARY:", summarize(idx, ctx))
agent = Agent(idx, ctx)
if a.ask:
    print("\nQ:", a.ask, "\n" + agent.ask(a.ask))
if a.chat:
    while (q := input("\nask> ").strip()):
        print(agent.ask(q))
