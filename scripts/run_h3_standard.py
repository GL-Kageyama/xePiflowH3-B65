#!/usr/bin/env python3
"""Standard MiniMax H3 runner (base model + optional LoRA, res_multistep/simple).

usage: run_h3_standard.py NAME W H FRAMES [SEED]
env: STEPS (default 20), SAMPLER (res_multistep), SCHEDULER (simple),
     COND_TYPE (t2v|frame|i2v), COND_NAME, H3_PROMPT, LORA, LORA_STRENGTH, UNET.
"""
import json
import os
import sys
import time
import urllib.request

URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
name, W, H, L = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 42
steps = int(os.environ.get("STEPS", "20"))
sampler = os.environ.get("SAMPLER", "res_multistep")
scheduler = os.environ.get("SCHEDULER", "simple")
cond_type = os.environ.get("COND_TYPE", "t2v")
cond_name = os.environ.get("COND_NAME", "")
prompt = os.environ.get("H3_PROMPT", "")
LORA = os.environ.get("LORA") or None
LORA_STRENGTH = float(os.environ.get("LORA_STRENGTH") or "1.0")
LORA2 = os.environ.get("LORA2") or None
LORA2_STRENGTH = float(os.environ.get("LORA2_STRENGTH") or "1.0")

default_unet = "minimax_h3_ref2va_pruned_int8_convrot.safetensors" if cond_type == "r2v" else "minimax_h3_fl2va_pruned_int8_convrot.safetensors"
g = {
    "1": {"class_type": "UNETLoader", "inputs": {"unet_name": os.environ.get("UNET", default_unet), "weight_dtype": "default"}},
    "3": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": sampler}},
    "4": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
    "5": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_int8_convrot.safetensors"}},
    "6": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
    "7": {"class_type": "VAEDecode", "inputs": {"samples": ["12", 0], "vae": ["5", 0]}},
    "8": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["12", 0], "vae": ["6", 0]}},
    "9": {"class_type": "CreateVideo", "inputs": {"images": ["7", 0], "audio": ["8", 0], "fps": 24}},
    "10": {"class_type": "SaveVideo", "inputs": {"video": ["9", 0], "filename_prefix": f"pih3/{name}", "format": "auto", "codec": "auto"}},
    "11": {"class_type": "BasicScheduler", "inputs": {"model": (["21", 0] if LORA2 else (["20", 0] if LORA else ["1", 0])), "scheduler": scheduler, "steps": steps, "denoise": 1.0}},
    "13": {"class_type": "BasicGuider", "inputs": {"model": (["21", 0] if LORA2 else (["20", 0] if LORA else ["1", 0])), "conditioning": ["2", 0]}},
    "12": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["4", 0], "guider": ["13", 0], "sampler": ["3", 0], "sigmas": ["11", 0], "latent_image": ["2", 1]}},
}
if cond_type == "frame":
    g["2"] = {"class_type": "H3FrameCondLoad", "inputs": {"name": cond_name, "width": W, "height": H, "length": L}}
elif cond_type == "i2v":
    g["2"] = {"class_type": "H3I2VCondLoad", "inputs": {"name": cond_name, "width": W, "height": H, "length": L}}
elif cond_type == "r2v":
    g["2"] = {"class_type": "H3R2VCondLoad", "inputs": {"name": cond_name, "width": W, "height": H, "length": L}}
else:
    g["2"] = {"class_type": "H3CondLoad", "inputs": {"prompt": prompt, "width": W, "height": H, "length": L}}
if LORA:
    g["20"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": LORA, "strength_model": LORA_STRENGTH}}
if LORA2:
    g["21"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["20", 0] if LORA else ["1", 0], "lora_name": LORA2, "strength_model": LORA2_STRENGTH}}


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
print(json.dumps({"name": name, "W": W, "H": H, "L": L, "steps": steps, "sampler": sampler, "scheduler": scheduler,
                  "wall": round(time.time() - t0, 1), "status": h["status"]["status_str"]}))
if h["status"]["status_str"] != "success":
    print(json.dumps(h["status"]["messages"][-3:], indent=1)[:3000])
    sys.exit(1)
