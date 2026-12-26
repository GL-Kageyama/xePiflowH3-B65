#!/usr/bin/env python3
"""Generate presentation illustrations with FLUX (ComfyUI on 8188, flux1-dev-fp8).

Posts prompts to http://127.0.0.1:8188 and copies results into
$XEPI_ROOT/verify_film/presentation/assets/illust_*.png

Usage: ~/ComfyUI/.venv/bin/python presentation/gen_illustrations.py [--only cover,metrics]
"""
from __future__ import annotations

import argparse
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

STYLE = ("loose wet watercolor illustration on white watercolor paper, pale diluted washes, bare white paper margins, "
         "soft dissolved edges, muted pastel colors, gentle hand-painted children's picture-book illustration, no text, no letters")

PROMPTS = [
    ("cover", 1344, 768,
     "A huge gentle pale-rainbow iridescent whale swimming in a bright summer sky above white cumulonimbus clouds, "
     "on a grassy hilltop below a 10-year-old girl with short brown bob hair, yellow hair ribbon and yellow dress, "
     "a 10-year-old boy with short black hair, blue T-shirt and beige shorts, and a small teal dragon with mint-green "
     "scales and large pale-cyan wings, all three waving up at the whale, " + STYLE),
    ("metrics", 1024, 1024,
     "A cute round pale-rainbow watercolor whale holding a blue clipboard in its fin, surrounded by floating film reels, "
     "a small bar chart and sparkles, " + STYLE),
    ("env", 1024, 1024,
     "A small cute teal dragon with mint-green scales and pale-cyan wings sitting beside a desktop computer tower and a "
     "hard disk drive, with small gears and a glowing chip, " + STYLE),
    ("check", 1024, 1024,
     "A gentle pale-rainbow watercolor whale looking through a large magnifying glass at tiny floating film frames, "
     "curious expression, " + STYLE),
    ("edit", 1024, 1024,
     "A 10-year-old girl with brown bob hair and yellow dress and a 10-year-old boy with blue T-shirt holding a long film strip "
     "and a wooden clapperboard, with a small teal dragon helping, " + STYLE),
    ("ending", 1344, 768,
     "A cheerful celebration: a 10-year-old girl with yellow dress and ribbon, a 10-year-old boy in blue T-shirt, a small teal "
     "dragon and a huge pale-rainbow whale together under soft rainbows and falling confetti, all smiling, " + STYLE),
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--seed", type=int, default=20261226)
    args = ap.parse_args()
    wanted = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (name, w, h, prompt) in enumerate(PROMPTS):
        if wanted and name not in wanted:
            continue
        dest = OUT / f"illust_{name}.png"
        if dest.exists() and dest.stat().st_size > 10000:
            print("skip", name, flush=True)
            continue
        g = graph(prompt, w, h, args.seed + i, f"presentation/illust_{name}")
        r = post("/prompt", {"prompt": g, "client_id": CLIENT_ID})
        pid = r["prompt_id"]
        t0 = time.time()
        while True:
            time.sleep(4)
            hist = get("/history/" + pid)
            if pid in hist:
                out = hist[pid].get("outputs", {})
                imgs = out.get("7", {}).get("images", [])
                if not imgs:
                    print("no image", name, json.dumps(out)[:200], flush=True)
                    break
                src = COMFY_OUT / imgs[0].get("subfolder", "") / imgs[0]["filename"]
                shutil.copy2(src, dest)
                print(f"done {name} {time.time() - t0:.1f}s -> {dest.name} ({dest.stat().st_size // 1024}KB)", flush=True)
                break
            if time.time() - t0 > 600:
                print("timeout", name, flush=True)
                break
    print("ILLUSTRATIONS_DONE")


if __name__ == "__main__":
    main()
