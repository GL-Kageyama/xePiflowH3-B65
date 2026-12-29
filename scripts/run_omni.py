#!/usr/bin/env python3
"""EverWorld-Omni-1.0 runner (standard API route, ComfyUI core nodes only).

usage: run_omni.py NAME W H FRAMES [SEED]
env:
  MODE=t2va|i2va|fl2va|ref2va|compose2va   (default t2va)
  PROMPT / PROMPT_FILE                    prompt text
  FIRST, LAST                             image files (ComfyUI/input relative) for i2va/fl2va/compose2va
  REFS                                    comma-separated image files for ref2va/compose2va ref_images
  REF_AUDIO                               optional audio file for ref2va/compose2va
  REF_IMAGE_SIZE                          match|max (default match)
  SCHEDULE=turbo|base                     turbo = 6-step lcm + ManualSigmas; base = 50-step euler
  STEPS                                   steps for base schedule (default 50)
  UNET, TE, VAE, AVAE                     model filenames (default: Omni pruned int8 turbo + our H3 TE/VAEs)
  LORA, LORA_STRENGTH, LORA2, LORA2_STRENGTH  optional LoRA chain (LoraLoaderModelOnly)
  OUT_PREFIX                              output filename prefix (default pih3/<name>)
"""
import json
import os
import sys
import time
import urllib.request

URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
name, W, H, L = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 42

MODE = os.environ.get("MODE", "t2va")
prompt = os.environ.get("PROMPT", "")
pf = os.environ.get("PROMPT_FILE")
if pf and not prompt:
    prompt = open(pf, encoding="utf-8").read().strip("\n")
SCHEDULE = os.environ.get("SCHEDULE", "turbo")
STEPS = int(os.environ.get("STEPS", "50"))
UNET = os.environ.get("UNET", "everworld_omni_1.0_turbo_pruned_int8_convrot.safetensors")
TE = os.environ.get("TE", "qwen3vl_32b_minimax_h3_int8_convrot.safetensors")
VAE = os.environ.get("VAE", "minimax_h3_video_vae_int8_convrot.safetensors")
AVAE = os.environ.get("AVAE", "minimax_h3_audio_vae_fp32.safetensors")
LORA = os.environ.get("LORA") or None
LORA_STRENGTH = float(os.environ.get("LORA_STRENGTH") or "1.0")
LORA2 = os.environ.get("LORA2") or None
LORA2_STRENGTH = float(os.environ.get("LORA2_STRENGTH") or "1.0")
REF_IMAGE_SIZE = os.environ.get("REF_IMAGE_SIZE", "match")
OUT_PREFIX = os.environ.get("OUT_PREFIX", f"pih3/{name}")
TURBO_SIGMAS = "1.000000000, 0.972972973, 0.923076923, 0.800000000, 0.571428571, 0.333333333, 0.000000000"

g = {
    "1": {"class_type": "UNETLoader", "inputs": {"unet_name": UNET, "weight_dtype": "default"}},
    "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": TE, "type": "minimax", "device": "default"}},
    "3": {"class_type": "VAELoader", "inputs": {"vae_name": VAE}},
    "4": {"class_type": "VAELoader", "inputs": {"vae_name": AVAE}},
}
next_id = 100


def nid():
    global next_id
    k = str(next_id)
    next_id += 1
    return k


def add_image(rel):
    k = nid()
    g[k] = {"class_type": "LoadImage", "inputs": {"image": rel}}
    return [k, 0]


def add_audio(rel):
    k = nid()
    g[k] = {"class_type": "LoadAudio", "inputs": {"audio": rel}}
    return [k, 0]


model_ref = ["1", 0]
if LORA:
    g["40"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": model_ref, "lora_name": LORA, "strength_model": LORA_STRENGTH}}
    model_ref = ["40", 0]
if LORA2:
    g["41"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": model_ref, "lora_name": LORA2, "strength_model": LORA2_STRENGTH}}
    model_ref = ["41", 0]

# ---- conditioning / latent ----
COND_CACHE = os.environ.get("COND_CACHE") or None
if COND_CACHE:
    # reuse an existing H3 R2V conditioning cache (.pt) - compatibility test with Omni UNET
    g["10"] = {"class_type": "H3R2VCondLoad", "inputs": {"name": COND_CACHE, "width": W, "height": H, "length": L}}
    cond_ref, latent_ref = ["10", 0], ["10", 1]
elif MODE in ("t2va", "i2va", "fl2va"):
    inp = {"clip": ["2", 0], "vae": ["3", 0], "prompt": prompt, "width": W, "height": H, "length": L}
    if MODE in ("i2va", "fl2va"):
        inp["first_frame"] = add_image(os.environ["FIRST"])
    if MODE == "fl2va":
        inp["last_frame"] = add_image(os.environ["LAST"])
    g["10"] = {"class_type": "MiniMaxH3ImageToVideo", "inputs": inp}
    cond_ref, latent_ref = ["10", 0], ["10", 1]
else:  # ref2va / compose2va
    inp = {"clip": ["2", 0], "vae": ["3", 0], "audio_vae": ["4", 0], "prompt": prompt,
           "width": W, "height": H, "length": L, "ref_image_size": REF_IMAGE_SIZE}
    refs = [r for r in os.environ.get("REFS", "").split(",") if r.strip()]
    for i, r in enumerate(refs):
        inp[f"ref_images.ref_image_{i}"] = add_image(r.strip())
    ra = os.environ.get("REF_AUDIO")
    if ra:
        inp["ref_audios.ref_audio_0"] = add_audio(ra)
    g["10"] = {"class_type": "MiniMaxH3ReferenceToVideo", "inputs": inp}
    cond_ref, latent_ref = ["10", 0], ["10", 1]
    if MODE == "compose2va":
        prev = cond_ref
        for key, idx in (("FIRST", 0), ("LAST", -1)):
            if not os.environ.get(key):
                continue
            img = add_image(os.environ[key])
            cid = nid()
            g[cid] = {"class_type": "MiniMaxH3AddGuide", "inputs": {
                "positive": prev, "vae": ["3", 0], "latent": latent_ref, "image": img, "frame_idx": idx}}
            prev = [cid, 0]
        cond_ref = prev

# ---- sampler ----
if SCHEDULE == "turbo":
    g["20"] = {"class_type": "ManualSigmas", "inputs": {"sigmas": TURBO_SIGMAS}}
    sigmas_ref = ["20", 0]
    g["22"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "lcm"}}
else:
    g["21"] = {"class_type": "BasicScheduler", "inputs": {"model": model_ref, "scheduler": "simple", "steps": STEPS, "denoise": 1.0}}
    sigmas_ref = ["21", 0]
    if SCHEDULE == "h3":
        g["22"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": os.environ.get("SAMPLER", "res_multistep")}}
    else:
        g["22"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}}
g["23"] = {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}}
g["24"] = {"class_type": "BasicGuider", "inputs": {"model": model_ref, "conditioning": cond_ref}}
g["25"] = {"class_type": "SamplerCustomAdvanced", "inputs": {
    "noise": ["23", 0], "guider": ["24", 0], "sampler": ["22", 0], "sigmas": sigmas_ref, "latent_image": latent_ref}}
g["30"] = {"class_type": "VAEDecode", "inputs": {"samples": ["25", 0], "vae": ["3", 0]}}
g["31"] = {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["25", 0], "vae": ["4", 0]}}
g["32"] = {"class_type": "CreateVideo", "inputs": {"images": ["30", 0], "audio": ["31", 0], "fps": 24}}
g["33"] = {"class_type": "SaveVideo", "inputs": {"video": ["32", 0], "filename_prefix": OUT_PREFIX, "format": "auto", "codec": "auto"}}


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
res = {"name": name, "mode": MODE, "schedule": SCHEDULE, "W": W, "H": H, "L": L, "seed": seed,
       "unet": UNET, "lora": LORA, "lora_strength": LORA_STRENGTH if LORA else None,
       "lora2": LORA2, "lora2_strength": LORA2_STRENGTH if LORA2 else None,
       "wall": round(time.time() - t0, 1), "status": h["status"]["status_str"]}
print(json.dumps(res))
if h["status"]["status_str"] != "success":
    print(json.dumps(h["status"]["messages"][-3:], indent=1)[:3000])
    sys.exit(1)

