#!/usr/bin/env python3
"""MiniMax H3 Latent Upscaler 3D runner (standard fl2va route).

Generates low-res AV latents, upscales the video latent with
minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors, then refines with
low-denoise sampling and decodes at the target resolution.

usage: run_h3_latent_upscale.py NAME W H FRAMES [SEED]
env: STEPS (first pass, default 4), REFINE_STEPS (default 4), DENOISE (default 0.25),
     UPSCALE_W / UPSCALE_H (default 2x), LORA (default LightX2V 4step), LORA_STRENGTH,
     PROMPT_FILE (default prompts/default_prompt.txt), SAMPLER (res_multistep), SCHEDULER (simple),
     UPSCALE_MODEL (default minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors),
     UNET (default minimax_h3_fl2va_pruned_int8_convrot.safetensors).
"""
import json
import os
import sys
import time
import urllib.request

URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
name, W, H, L = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 42
steps = int(os.environ.get("STEPS", "4"))
refine_steps = int(os.environ.get("REFINE_STEPS", "4"))
denoise = float(os.environ.get("DENOISE", "0.25"))
UW = int(os.environ.get("UPSCALE_W", str(W * 2)))
UH = int(os.environ.get("UPSCALE_H", str(H * 2)))
sampler = os.environ.get("SAMPLER", "res_multistep")
scheduler = os.environ.get("SCHEDULER", "simple")
LORA = os.environ.get("LORA", "minimax_h3_fl2v_turbo_4step_v1.3_768p_comfyui_bf16.safetensors")
LORA_STRENGTH = float(os.environ.get("LORA_STRENGTH", "1.0"))
prompt_file = os.environ.get("PROMPT_FILE", os.path.join(REPO_ROOT, "prompts", "default_prompt.txt"))
if not os.path.isabs(prompt_file):
    prompt_file = os.path.join(REPO_ROOT, prompt_file)
prompt = os.environ.get("H3_PROMPT") or open(prompt_file, encoding="utf-8").read().strip("\n")

model_out = ["20", 0] if LORA else ["1", 0]
g = {
    "1": {"class_type": "UNETLoader", "inputs": {"unet_name": os.environ.get("UNET", "minimax_h3_fl2va_pruned_int8_convrot.safetensors"), "weight_dtype": "default"}},
    "2": {"class_type": "H3CondLoad", "inputs": {"prompt": prompt, "width": W, "height": H, "length": L}},
    "3": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": sampler}},
    "4": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
    "5": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_int8_convrot.safetensors"}},
    "6": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
    "7": {"class_type": "VAEDecode", "inputs": {"samples": ["35", 0], "vae": ["5", 0]}},
    "8": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["35", 0], "vae": ["6", 0]}},
    "9": {"class_type": "CreateVideo", "inputs": {"images": ["7", 0], "audio": ["8", 0], "fps": 24}},
    "10": {"class_type": "SaveVideo", "inputs": {"video": ["9", 0], "filename_prefix": f"pih3/{name}", "format": "auto", "codec": "auto"}},
    "11": {"class_type": "BasicScheduler", "inputs": {"model": model_out, "scheduler": scheduler, "steps": steps, "denoise": 1.0}},
    "12": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["4", 0], "guider": ["13", 0], "sampler": ["3", 0], "sigmas": ["11", 0], "latent_image": ["2", 1]}},
    "13": {"class_type": "BasicGuider", "inputs": {"model": model_out, "conditioning": ["2", 0]}},
    "30": {"class_type": "LatentUpscaleModelLoader", "inputs": {"model_name": os.environ.get("UPSCALE_MODEL", "minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors")}},
    "31": {"class_type": "MiniMaxH3LatentUpscaleWithModel", "inputs": {"model": ["30", 0], "samples": ["12", 0], "width": UW, "height": UH}},
    "32": {"class_type": "BasicScheduler", "inputs": {"model": model_out, "scheduler": scheduler, "steps": refine_steps, "denoise": denoise}},
    "33": {"class_type": "BasicGuider", "inputs": {"model": model_out, "conditioning": ["2", 0]}},
    "34": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed + int(os.environ.get("REFINE_SEED_OFFSET", "1"))}},
    "35": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["34", 0], "guider": ["33", 0], "sampler": ["3", 0], "sigmas": ["32", 0], "latent_image": ["31", 0]}},
}
if LORA:
    g["20"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": LORA, "strength_model": LORA_STRENGTH}}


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
print(json.dumps({"name": name, "W": W, "H": H, "UW": UW, "UH": UH, "L": L, "steps": steps,
                  "refine_steps": refine_steps, "denoise": denoise, "wall": round(time.time() - t0, 1),
                  "status": h["status"]["status_str"]}))
if h["status"]["status_str"] != "success":
    print(json.dumps(h["status"]["messages"][-3:], indent=1)[:3000])
    sys.exit(1)
