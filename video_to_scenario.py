"""Real video -> frames -> VLM captions -> data/clip_scenario.jsonl (same format as scenario.jsonl).

  pip install opencv-python
  pip install transformers torch pillow        # for --captioner blip (default, local, no key)
  pip install anthropic                        # for --captioner claude (needs ANTHROPIC_API_KEY)

  python video_to_scenario.py clip.mp4 --every 2
  python run.py --data data/clip_scenario.jsonl --chat

Telemetry (position, altitude, battery) is SIMULATED; only the frames/captions are real.
"""
import argparse
import base64
import json
import os
from datetime import datetime, timedelta

import cv2


def blip_captioner():
    from transformers import BlipProcessor, BlipForConditionalGeneration
    from PIL import Image
    name =  "Salesforce/blip-image-captioning-large"
    processor = BlipProcessor.from_pretrained(name)
    model = BlipForConditionalGeneration.from_pretrained(name)

    def cap(path):
        img = Image.open(path).convert("RGB")
        inputs = processor(images=img, text="a photography of", return_tensors="pt")
        out = model.generate(**inputs, max_new_tokens=40)
        return processor.decode(out[0], skip_special_tokens=True)
    return cap


def claude_captioner(model="claude-sonnet-4-6"):
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    prompt = ("Describe this security-camera frame in one short sentence. Mention each vehicle "
              "(colour, type) and each person, and what they are doing. Separate objects with ';'.")

    def cap(path):
        data = base64.b64encode(open(path, "rb").read()).decode()
        r = client.messages.create(model=model, max_tokens=150, messages=[{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": data}},
            {"type": "text", "text": prompt}]}])
        return r.content[0].text.strip()
    return cap


def dummy_captioner():
    return lambda path: "a white car leaving the parking lot"


def extract_frames(video, every, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    step = max(1, int(fps * every))
    i = n = 0
    frames = []
    while True:
        ok, img = cap.read()
        if not ok:
            break
        if i % step == 0:
            path = os.path.join(out_dir, f"{n:04d}.jpg")
            cv2.imwrite(path, img)
            frames.append((path, i / fps))
            n += 1
        i += 1
    cap.release()
    return frames


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--every", type=float, default=2.0, help="seconds between sampled frames")
    ap.add_argument("--captioner", choices=["blip", "claude", "dummy"], default="blip")
    ap.add_argument("--location", default="Parking Lot Exit")
    ap.add_argument("--start", default="2026-01-15T12:00:00")
    ap.add_argument("--frames-dir", default="frames")
    ap.add_argument("--out", default="data/clip_scenario.jsonl")
    a = ap.parse_args()

    caption = {"blip": blip_captioner, "claude": claude_captioner, "dummy": dummy_captioner}[a.captioner]()
    t0 = datetime.fromisoformat(a.start)
    frames = extract_frames(a.video, a.every, a.frames_dir)
    with open(a.out, "w") as fh:
        for k, (path, sec) in enumerate(frames, 1):
            desc = caption(path)
            rec = {"frame_id": k, "ts": (t0 + timedelta(seconds=sec)).isoformat(timespec="seconds"),
                   "location": a.location, "position": [10 + k, 5], "altitude": 30,
                   "battery": round(90 - 0.1 * k, 1), "description": desc, "image": path}
            fh.write(json.dumps(rec) + "\n")
            print(f"frame {k:03d} @ {rec['ts'][11:]}: {desc}")
    print(f"wrote {a.out} ({len(frames)} frames)")


if __name__ == "__main__":
    main()
