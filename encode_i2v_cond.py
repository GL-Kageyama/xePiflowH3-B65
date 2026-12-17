#!/usr/bin/env python3
"""Precompute H3 I2V conditioning (CLIPLoader + video VAELoader + LoadImage + H3I2VCondSave).

usage: H3_PROMPT_FILE=prompts/long/balloon_cont_b.txt python3 encode_i2v_cond.py NAME IMAGE_IN_INPUT W H
The image file must already be in <XEPI_ROOT>/ComfyUI/input/.
"""
import json
import os
import sys
import time
import urllib.request

URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
name, image, W, H = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
pf = os.environ.get("H3_PROMPT_FILE", "")
prompt = os.environ.get("H3_PROMPT") or (open(pf, encoding="utf-8").read().strip("\n") if pf else "")
if not prompt:
    sys.exit("prompt empty")

g = {
    "1": {"class_type": "CLIPLoader", "inputs": {"clip_name": os.environ.get("CLIP", "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"), "type": "minimax", "device": "default"}},
    "2": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_int8_convrot.safetensors"}},
    "3": {"class_type": "LoadImage", "inputs": {"image": image}},
    "4": {"class_type": "H3I2VCondSave", "inputs": {"clip": ["1", 0], "vae": ["2", 0], "image": ["3", 0], "name": name, "prompt": prompt, "width": W, "height": H}},
}


def post(path, data=None):
    req = urllib.request.Request(URL + path, data=json.dumps(data).encode() if data else None, headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))


t0 = time.time()
pid = post("/prompt", {"prompt": g})["prompt_id"]
while True:
    h = json.load(urllib.request.urlopen(URL + "/history/" + pid))
    if pid in h:
        break
    time.sleep(1)
h = h[pid]
wall = round(time.time() - t0, 1)
cp = os.path.join(os.environ.get("XEPI_ROOT", "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow"), "cond_i2v", name + ".pt")
print(json.dumps({"name": name, "status": h["status"]["status_str"], "wall": wall, "cond": cp, "exists": os.path.exists(cp), "bytes": os.path.getsize(cp) if os.path.exists(cp) else 0}))
if h["status"]["status_str"] != "success":
    print(json.dumps(h["status"]["messages"][-3:], indent=1)[:3000])
    sys.exit(1)
