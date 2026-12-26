#!/usr/bin/env python3
"""Generate slide ART (backgrounds) for all 19 slides with FLUX (ComfyUI 8188).

Each slide gets a watercolor slide background: topic motif at the right, plain white paper at left
for HTML text overlay (text is added by us, not by the image model).
Output: assets/sbg_01..sbg_19.png (1344x768)
"""
from __future__ import annotations

import json
import shutil
import time
import urllib.request
import uuid
from pathlib import Path

BASE = "http://127.0.0.1:8188"
CLIENT_ID = str(uuid.uuid4())
OUT = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/presentation/assets")
COMFY_OUT = Path("/home/kage/ComfyUI/output")

PAPER = ("Minimalist watercolor presentation slide background: {m} painted in loose wet watercolor on the RIGHT side; "
         "the LEFT two-thirds and top-left are plain white watercolor paper with subtle paper texture and generous "
         "empty space for text; soft pastel colors, gentle hand-painted children's picture-book style; "
         "no text, no letters, no words, no numbers, clean and simple")
FULL = ("Watercolor picture-book illustration, full-bleed: {m}. Loose wet watercolor on white paper, pale diluted washes, "
        "soft dissolved edges, muted pastel colors, gentle hand-painted children's picture-book style, no text")

WHALE = "a gigantic gentle whale with a rounded pale-rainbow iridescent body"
GIRL = "a 10-year-old girl with short brown bob hair, a yellow hair ribbon and a yellow dress"
BOY = "a 10-year-old boy with short black hair, a blue T-shirt and beige shorts"
DRAGON = "a small teal dragon with mint-green scales and large pale-cyan wings"

PROMPTS = [
    ("sbg_01", FULL.format(m=f"{GIRL}, {BOY} and {DRAGON} standing on a grassy hilltop waving up at {WHALE} swimming in a bright summer sky above white cumulonimbus clouds")),
    ("sbg_02", PAPER.format(m="a small pale-rainbow whale holding a little wooden picture frame next to a film reel")),
    ("sbg_03", PAPER.format(m="a small watercolor film clapperboard, a curling film strip and a few stars")),
    ("sbg_04", PAPER.format(m="a tiny clipboard with a checklist and a pencil standing beside a small toy robot holding a paintbrush")),
    ("sbg_05", PAPER.format(m="a cute pale-rainbow whale beside a wooden abacus and a neat stack of film reels")),
    ("sbg_06", PAPER.format(m="a winding watercolor path with eight small round stepping stones and tiny clouds")),
    ("sbg_07", PAPER.format(m="a small desktop computer tower, a hard disk drive and two little gears")),
    ("sbg_08", PAPER.format(m="a watercolor paint palette, a paintbrush and three small painting canvases")),
    ("sbg_09", PAPER.format(m="a magnifying glass with a small red flag and sparkles")),
    ("sbg_10", PAPER.format(m="a wooden easel holding a small painting in progress with paint pots")),
    ("sbg_11", PAPER.format(m="a large magnifying glass over a checklist paper and a gold star")),
    ("sbg_12", PAPER.format(m="two small square picture frames side by side with a tiny arrow between them")),
    ("sbg_13", PAPER.format(m="a film strip with scissors and a wooden clapperboard")),
    ("sbg_14", PAPER.format(m="a small picture frame growing into a bigger picture frame with tiny sparkles")),
    ("sbg_15", PAPER.format(m="a woven grid pattern swatch on paper being lightly brushed with a soft brush")),
    ("sbg_16", PAPER.format(m="two puzzle pieces of picture frames being matched together")),
    ("sbg_17", PAPER.format(m="a small blueprint sheet, a wooden ruler, a pencil and tiny gears")),
    ("sbg_18", PAPER.format(m="an open notebook, a pencil and three small stars")),
    ("sbg_19", FULL.format(m=f"{GIRL}, {BOY}, {DRAGON} and {WHALE} celebrating together under a soft rainbow with falling confetti, all smiling")),
]


def post(path, payload):
    req = urllib.request.Request(BASE + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def get(path):
    return json.load(urllib.request.urlopen(BASE + path, timeout=60))


def graph(prompt: str, w: int, h: int, seed: int, prefix: str) -> dict:
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "flux1-dev-fp8.safetensors"}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": prompt}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": ""}},
        "4": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "5": {"class_type": "KSampler", "inputs": {
            "model": ["1", 0], "positive": ["2", 0], "negative": ["3", 0], "latent_image": ["4", 0],
            "seed": seed, "steps": 20, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
        "7": {"class_type": "SaveImage", "inputs": {"images": ["6", 0], "filename_prefix": prefix}},
    }


def main() -> None:
    for i, (name, prompt) in enumerate(PROMPTS):
        dest = OUT / f"{name}.png"
        if dest.exists() and dest.stat().st_size > 10000:
            continue
        pid = post("/prompt", {"prompt": graph(prompt, 1344, 768, 20261301 + i, f"presentation/{name}"),
                               "client_id": CLIENT_ID})["prompt_id"]
        t0 = time.time()
        while True:
            time.sleep(4)
            hist = get("/history/" + pid)
            if pid in hist:
                imgs = hist[pid].get("outputs", {}).get("7", {}).get("images", [])
                if not imgs:
                    print("no image", name, flush=True); break
                src = COMFY_OUT / imgs[0].get("subfolder", "") / imgs[0]["filename"]
                shutil.copy2(src, dest)
                print(f"done {name} {time.time() - t0:.1f}s", flush=True)
                break
            if time.time() - t0 > 600:
                print("timeout", name, flush=True); break
    print("SLIDE_ARTS_DONE")


if __name__ == "__main__":
    main()
