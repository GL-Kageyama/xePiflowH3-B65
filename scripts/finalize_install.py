#!/usr/bin/env python3
"""Verify downloaded MiniMax H3 weights by SHA256 against HF metadata, then install them
into <XEPI_ROOT>/ComfyUI/models and copy xePiflowH3 custom nodes."""

import hashlib
import json
import os
import shutil
import sys
import urllib.request

HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
DL = os.path.join(ROOT, "dl")
COMFY = os.path.join(ROOT, "ComfyUI")
MODELS = os.path.join(COMFY, "models")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)

FILES = {
    "diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors": "diffusion_models",
    "vae/minimax_h3_video_vae_int8_convrot.safetensors": "vae",
    "vae/minimax_h3_audio_vae_fp32.safetensors": "vae",
    "text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors": "text_encoders",
}


def hf_meta(repo):
    url = f"https://huggingface.co/api/models/{repo}?blobs=true"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    d = json.load(urllib.request.urlopen(req, timeout=30))
    out = {}
    for s in d.get("siblings", []):
        lfs = s.get("lfs") or {}
        if s.get("size"):
            out[s["rfilename"]] = (s["size"], lfs.get("sha256"))
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(16 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


meta = hf_meta("Comfy-Org/MiniMax-H3")
ok = True
for rel, folder in FILES.items():
    src = os.path.join(DL, rel)
    dst = os.path.join(MODELS, folder, os.path.basename(rel))
    exists_dst = os.path.exists(dst)
    path = dst if exists_dst else src
    if not os.path.exists(path):
        print(f"MISSING {rel}")
        ok = False
        continue
    size = os.path.getsize(path)
    exp_size, exp_sha = meta.get(rel, (None, None))
    print(f"{os.path.basename(rel)}: size={size} expected={exp_size} path={path}", flush=True)
    if exp_size and size != exp_size:
        print("  SIZE MISMATCH")
        ok = False
        continue
    if exp_sha:
        got = sha256(path)
        if got != exp_sha:
            print(f"  SHA256 MISMATCH got={got} exp={exp_sha}")
            ok = False
            continue
        print("  SHA256 OK", flush=True)
    if not exists_dst:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(path, dst)
        print(f"  moved -> {dst}")

# adapter from Lakonik/pi-H3
adapter_rel = "pi_h3_1_5_2step_dwd_adapter_int8_convrot.safetensors"
adapter_dst = os.path.join(MODELS, "loras", adapter_rel)
try:
    ameta = hf_meta("Lakonik/pi-H3")
    exp_size, exp_sha = ameta.get(adapter_rel, (None, None))
    if os.path.exists(adapter_dst):
        size = os.path.getsize(adapter_dst)
        print(f"{adapter_rel}: size={size} expected={exp_size}")
        if exp_size and size != exp_size:
            print("  SIZE MISMATCH"); ok = False
        elif exp_sha:
            got = sha256(adapter_dst)
            print("  SHA256 OK" if got == exp_sha else f"  SHA256 MISMATCH got={got} exp={exp_sha}")
            if got != exp_sha: ok = False
    else:
        print(f"MISSING {adapter_dst}"); ok = False
except Exception as e:
    print("adapter verify skipped:", e)

# copy xePiflowH3 custom nodes
src_nodes = os.path.join(REPO_ROOT, "custom_nodes")
dst_nodes = os.path.join(COMFY, "custom_nodes")
os.makedirs(dst_nodes, exist_ok=True)
n = 0
for name in os.listdir(src_nodes):
    if name.endswith(".py"):
        shutil.copy2(os.path.join(src_nodes, name), os.path.join(dst_nodes, name))
        n += 1
print(f"copied {n} custom node files -> {dst_nodes}")

print("RESULT:", "OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
