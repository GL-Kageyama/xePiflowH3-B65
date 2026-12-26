#!/usr/bin/env python3
"""Generate candidate illustrations for the overall pipeline (flow) slide with FLUX (8188).

Outputs: assets/flow_idea{1..4}.png (river map / badges / board tiles / roadmap)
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

STYLE = ("loose wet watercolor illustration on white watercolor paper, pale diluted washes, bare white paper margins, "
         "soft dissolved edges, muted pastel colors, gentle hand-painted children's picture-book style")

PROMPTS = [
    ("flow_idea1", 1344, 768,
     "A storybook watercolor map: a winding path from the bottom-left to the top-right with EIGHT round stepping-stone "
     "stations along it, numbered 1, 2, 3, 4, 5, 6, 7, 8, small icons on the stones (pencil, paintbrush, film clapperboard, "
     "magnifying glass, gear, play button), a small pale-rainbow whale swimming above the path, tiny girl, boy and teal "
     "dragon walking along, " + STYLE + ", no other text"),
    ("flow_idea2", 1344, 768,
     "A horizontal watercolor process infographic: EIGHT circular badges connected left to right by a dotted curved line, "
     "numbered 1, 2, 3, 4, 5, 6, 7, 8, each badge containing a tiny watercolor icon (pencil, paintbrush, clapperboard, "
     "magnifier, gear, arrow up, scissors, flag), a small pale-rainbow whale swimming above the row, " + STYLE + ", no words"),
    ("flow_idea3", 1344, 768,
     "A watercolor board-game style path: EIGHT square numbered tiles from left to right on a curving road, numbers 1 to 8, "
     "stars and small clouds, a tiny pale-rainbow whale leaping over the road, small teal dragon and two children as tiny "
     "travellers, " + STYLE + ", no words"),
    ("flow_idea4", 1344, 768,
     "A winding watercolor river with EIGHT round islands in order, each island with a simple icon (pencil, brush, film, "
     "magnifier, gears, play, flag), numbers 1 to 8 above each island, a small rainbow whale guiding the way along the river, "
     "tiny children and dragon on a little boat, " + STYLE + ", no words"),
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
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (name, w, h, prompt) in enumerate(PROMPTS):
        dest = OUT / f"{name}.png"
        if dest.exists() and dest.stat().st_size > 10000:
            print("skip", name, flush=True)
            continue
        g = graph(prompt, w, h, 20261227 + i, f"presentation/{name}")
        pid = post("/prompt", {"prompt": g, "client_id": CLIENT_ID})["prompt_id"]
        t0 = time.time()
        while True:
            time.sleep(4)
            hist = get("/history/" + pid)
            if pid in hist:
                imgs = hist[pid].get("outputs", {}).get("7", {}).get("images", [])
                if not imgs:
                    print("no image", name, flush=True)
                    break
                src = COMFY_OUT / imgs[0].get("subfolder", "") / imgs[0]["filename"]
                shutil.copy2(src, dest)
                print(f"done {name} {time.time() - t0:.1f}s -> {dest.name} ({dest.stat().st_size // 1024}KB)", flush=True)
                break
            if time.time() - t0 > 600:
                print("timeout", name, flush=True)
                break
    print("FLOW_DONE")


if __name__ == "__main__":
    main()
