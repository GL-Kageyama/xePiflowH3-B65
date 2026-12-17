#!/usr/bin/env python3
"""pi-H3 1.5 DWD FL2VA/L2VA using cached frame conditioning (DiT only; no TE/video VAE).

usage: run_pih3_framed_cached.py NAME COND_NAME W H FRAMES [SEED]
"""
import json
import os
import sys
import time
import urllib.request

URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
name, cname, W, H, L = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
seed = int(sys.argv[6]) if len(sys.argv) > 6 else 42
steps = int(os.environ.get("STEPS", "2"))
LORA = os.environ.get("LORA")
LORA_STRENGTH = float(os.environ.get("LORA_STRENGTH", "1.0"))

g = {
    "1": {"class_type": "UNETLoader", "inputs": {"unet_name": os.environ.get("UNET", "minimax_h3_fl2va_pruned_int8_convrot.safetensors"), "weight_dtype": "default"}},
    "2": {"class_type": "Load LakonLab Adapter", "inputs": {"model": ["1", 0], "adapter_name": f"pi_h3_1_5_{steps}step_dwd_adapter_int8_convrot.safetensors", "adapter_strength": 1.0}},
    "3": {"class_type": "H3FrameCondLoad", "inputs": {"name": cname, "width": W, "height": H, "length": L}},
    "5": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
    "7": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
    "8": {"class_type": "pi-Flow Scheduler", "inputs": {"model": ["19", 0], "steps": steps, "min_raw_t": 0.0, "max_raw_t": 1.0, "final_step_size_scale": 0.5}},
    "9": {"class_type": "BasicGuider", "inputs": {"model": ["19", 0], "conditioning": ["3", 0]}},
    "10": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
    "11": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["10", 0], "guider": ["9", 0], "sampler": ["7", 0], "sigmas": ["8", 0], "latent_image": ["3", 1]}},
    "12": {"class_type": "DWD Decode", "inputs": {"samples": ["11", 0]}},
    "13": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["11", 0], "vae": ["5", 0]}},
    "14": {"class_type": "CreateVideo", "inputs": {"images": ["12", 0], "audio": ["13", 0], "fps": 24}},
    "15": {"class_type": "SaveVideo", "inputs": {"video": ["14", 0], "filename_prefix": f"pih3/{name}", "format": "auto", "codec": "auto"}},
    "19": {"class_type": "MiniMaxH3SigmaShift", "inputs": {"model": ["22", 0] if LORA else ["2", 0], "shift_video": 12.0 + (int(os.environ.get("SALT", 0)) % 1000) * 1e-7, "shift_audio": 3.0}},
}
if LORA:
    g["22"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["2", 0], "lora_name": LORA, "strength_model": LORA_STRENGTH}}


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
print(json.dumps({"name": name, "W": W, "H": H, "L": L, "steps": steps, "wall": round(time.time() - t0, 1), "status": h["status"]["status_str"]}))
if h["status"]["status_str"] != "success":
    print(json.dumps(h["status"]["messages"][-3:], indent=1)[:3000])
    sys.exit(1)
