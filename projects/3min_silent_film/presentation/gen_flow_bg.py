#!/usr/bin/env python3
"""Generate CHARACTER-FREE watercolor flow-map backgrounds with FLUX (8188).

Outputs: assets/flow_bg_a.png, flow_bg_b.png (1344x768)
(Characters from the film are composited afterwards from canonical cutouts.)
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
         "soft dissolved edges, muted pastel colors, gentle hand-painted children's picture-book style, "
         "NO people, NO children, NO animals, NO whale, NO dragon, no characters")

PROMPTS = [
    ("flow_bg_a", 1344, 768,
     "A storybook watercolor map: a winding path from the bottom-left to the top-right with EIGHT round stepping-stone "
     "stations along it, numbered 1, 2, 3, 4, 5, 6, 7, 8 in order, small simple icons on the stones (pencil, paintbrush, "
     "film clapperboard, magnifying glass, gear, play triangle, scissors, flag), clouds and small stars in the sky, "
     + STYLE),
    ("flow_bg_b", 1344, 768,
     "A horizontal watercolor roadmap: EIGHT circular milestone badges connected from left to right by a dotted curved "
     "line, numbered 1, 2, 3, 4, 5, 6, 7, 8 in order, each badge with a tiny icon (pencil, paintbrush, clapperboard, "
     "magnifier, gear, arrow up, scissors, flag), light clouds around, " + STYLE),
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
    for i, (name, w, h, prompt) in enumerate(PROMPTS):
        dest = OUT / f"{name}.png"
        if dest.exists() and dest.stat().st_size > 10000:
            print("skip", name, flush=True)
            continue
        pid = post("/prompt", {"prompt": graph(prompt, w, h, 20261230 + i, f"presentation/{name}"),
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
                print(f"done {name} {time.time() - t0:.1f}s -> {dest.name}", flush=True)
                break
            if time.time() - t0 > 600:
                print("timeout", name, flush=True); break
    print("FLOWBG_DONE")


if __name__ == "__main__":
    main()
