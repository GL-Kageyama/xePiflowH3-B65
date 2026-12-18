#!/usr/bin/env python3
"""MiniMax H3 Fun ControlNet Union 2.0 runner (Ref2VA base + optional LoRA + cached R2V conditioning).

usage: run_h3_controlnet.py NAME W H FRAMES [SEED]
env: COND_NAME, CONTROL_FILE, MASK_FILE (optional), SOURCE_FILE (optional),
     STEPS (default 4), SAMPLER (res_multistep), SCHEDULER (simple),
     LORA, LORA_STRENGTH, UNET (default ref2va pruned int8),
     MODEL_PATCH (default minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors),
     STRENGTH (default 1.0), START_PERCENT (0.0), END_PERCENT (1.0).
"""
import json
import os
import sys
import time
import urllib.request

URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
name, W, H, L = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 42
steps = int(os.environ.get("STEPS", "4"))
sampler = os.environ.get("SAMPLER", "res_multistep")
scheduler = os.environ.get("SCHEDULER", "simple")
cond_name = os.environ["COND_NAME"]
control_file = os.environ["CONTROL_FILE"]
LORA = os.environ.get("LORA")
LORA_STRENGTH = float(os.environ.get("LORA_STRENGTH", "1.0"))

g = {
    "1": {"class_type": "UNETLoader", "inputs": {"unet_name": os.environ.get("UNET", "minimax_h3_ref2va_pruned_int8_convrot.safetensors"), "weight_dtype": "default"}},
    "2": {"class_type": "H3R2VCondLoad", "inputs": {"name": cond_name, "width": W, "height": H, "length": L}},
    "3": {"class_type": "ModelPatchLoader", "inputs": {"name": os.environ.get("MODEL_PATCH", "minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors")}},
    "4": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_int8_convrot.safetensors"}},
    "5": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
    "6": {"class_type": "LoadVideo", "inputs": {"file": control_file}},
    "7": {"class_type": "GetVideoComponents", "inputs": {"video": ["6", 0]}},
    "8": {"class_type": "MiniMaxH3FunControlNetApply", "inputs": {
        "model": ["20", 0] if LORA else ["1", 0], "model_patch": ["3", 0], "vae": ["4", 0],
        "strength": float(os.environ.get("STRENGTH", "1.0")),
        "start_percent": float(os.environ.get("START_PERCENT", "0.0")),
        "end_percent": float(os.environ.get("END_PERCENT", "1.0")),
        "control_video": ["7", 0]}},
    "9": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": sampler}},
    "10": {"class_type": "BasicScheduler", "inputs": {"model": ["8", 0], "scheduler": scheduler, "steps": steps, "denoise": 1.0}},
    "11": {"class_type": "BasicGuider", "inputs": {"model": ["8", 0], "conditioning": ["2", 0]}},
    "12": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
    "13": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["12", 0], "guider": ["11", 0], "sampler": ["9", 0], "sigmas": ["10", 0], "latent_image": ["2", 1]}},
    "14": {"class_type": "VAEDecode", "inputs": {"samples": ["13", 0], "vae": ["4", 0]}},
    "15": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["13", 0], "vae": ["5", 0]}},
    "16": {"class_type": "CreateVideo", "inputs": {"images": ["14", 0], "audio": ["15", 0], "fps": 24}},
    "17": {"class_type": "SaveVideo", "inputs": {"video": ["16", 0], "filename_prefix": f"pih3/{name}", "format": "auto", "codec": "auto"}},
}
if LORA:
    g["20"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": LORA, "strength_model": LORA_STRENGTH}}
if os.environ.get("MASK_FILE"):
    g["18"] = {"class_type": "LoadVideo", "inputs": {"file": os.environ["MASK_FILE"]}}
    g["19"] = {"class_type": "GetVideoComponents", "inputs": {"video": ["18", 0]}}
    g["21"] = {"class_type": "ImageToMask", "inputs": {"image": ["19", 0], "channel": "red"}}
    g["8"]["inputs"]["mask"] = ["21", 0]
if os.environ.get("SOURCE_FILE"):
    g["22"] = {"class_type": "LoadVideo", "inputs": {"file": os.environ["SOURCE_FILE"]}}
    g["23"] = {"class_type": "GetVideoComponents", "inputs": {"video": ["22", 0]}}
    g["8"]["inputs"]["source_video"] = ["23", 0]


def post(path, data=None):
    import urllib.error
    req = urllib.request.Request(URL + path, data=json.dumps(data).encode() if data else None, headers={"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req))
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode("utf-8", "ignore")[:3000])
        raise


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
