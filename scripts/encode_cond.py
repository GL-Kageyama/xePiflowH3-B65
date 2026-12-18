#!/usr/bin/env python3
"""Precompute MiniMax H3 text conditioning via ComfyUI API (H3CondSave).

usage:
  H3_PROMPT="$(cat prompt.txt)" python encode_cond.py
  python encode_cond.py path/to/prompt.txt
  python encode_cond.py "inline prompt"

The saved file is $XEPI_ROOT/cond/<sha1(prompt)>.pt.  Use the SAME prompt string
with COND_CACHE=1 and run_pih3.py so H3CondLoad finds it.
"""
import hashlib
import json
import os
import sys
import time
import urllib.request

URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
ROOT = os.environ.get("XEPI_ROOT", "/data/xepiflow")

prompt = os.environ.get("H3_PROMPT")
if not prompt:
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if os.path.exists(arg):
            with open(arg, encoding="utf-8") as f:
                prompt = f.read().rstrip("\n")
        else:
            prompt = arg
    else:
        prompt = sys.stdin.read().rstrip("\n")

if not prompt:
    sys.exit("encode_cond.py: empty prompt")

g = {
    "1": {"class_type": "CLIPLoader", "inputs": {
        "clip_name": os.environ.get("CLIP", "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"),
        "type": "minimax", "device": "default"}},
    "2": {"class_type": "H3CondSave", "inputs": {"clip": ["1", 0], "prompt": prompt}},
}


def post(path, data=None):
    req = urllib.request.Request(
        URL + path,
        data=json.dumps(data).encode() if data else None,
        headers={"Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(req))


t0 = time.time()
pid = post("/prompt", {"prompt": g})["prompt_id"]
while True:
    h = json.load(urllib.request.urlopen(URL + "/history/" + pid))
    if pid in h:
        break
    time.sleep(1)
wall = time.time() - t0
h = h[pid]
path = os.path.join(ROOT, "cond", hashlib.sha1(prompt.encode()).hexdigest() + ".pt")
print(json.dumps({"status": h["status"]["status_str"], "wall": round(wall, 1), "path": path,
                  "exists": os.path.exists(path), "bytes": os.path.getsize(path) if os.path.exists(path) else 0}))
if h["status"]["status_str"] != "success":
    print(json.dumps(h["status"]["messages"][-3:], indent=1)[:3000])
    sys.exit(1)
