#!/usr/bin/env python3
"""Generate anime reference assets for the anime acting verification.

Uses the normal ComfyUI (port 8188, Animagine XL 4.0) to generate 10 character
reference images, and extracts 4 style reference frames from approved anchor
videos. Stop the H3 ComfyUI (port 8189) before running this script.

usage: python3 make_anime_assets.py [--skip-existing] [--only c01_girl,c07_cat]
env: COMFY_IMG=http://127.0.0.1:8188, XEPI_ROOT=...
"""
import argparse
import json
import os
import subprocess
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
IMG_URL = os.environ.get("COMFY_IMG", "http://127.0.0.1:8188")
OUT_PIH3 = os.path.join(ROOT, "ComfyUI", "output", "pih3")
INPUT_ANIME = os.path.join(ROOT, "ComfyUI", "input", "anime")
CHARS = os.path.join(REPO_ROOT, "prompts", "anime", "characters.json")
CKPT = os.environ.get("ANIME_CKPT", "animagine-xl-4.0-opt.safetensors")

QUALITY_POS = "masterpiece, best quality, clean lineart, cel shading, anime coloring, character reference sheet, centered, plain white background, simple background"
QUALITY_NEG = "lowres, bad anatomy, bad hands, text, error, missing finger, extra digits, fewer digits, cropped, worst quality, low quality, low score, bad score, average score, signature, watermark, username, blurry, nsfw, abstract background, complex background, swirls, smoke, effects, floating particles, gradient background, scenery"


def post(path, data=None):
    req = urllib.request.Request(IMG_URL + path, data=json.dumps(data).encode() if data else None, headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))


def make_graph(char, seed, width, height, steps, cfg):
    pos = f"{QUALITY_POS}, {char['sdxl_pos']}"
    neg = QUALITY_NEG + (", " + char["sdxl_neg_extra"] if char.get("sdxl_neg_extra") else "")
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": CKPT}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"text": pos, "clip": ["1", 1]}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": neg, "clip": ["1", 1]}},
        "4": {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}},
        "5": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["2", 0], "negative": ["3", 0], "latent_image": ["4", 0],
                                                    "seed": seed, "steps": steps, "cfg": cfg, "sampler_name": "euler", "scheduler": "normal", "denoise": 1.0}},
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
        "7": {"class_type": "SaveImage", "inputs": {"images": ["6", 0], "filename_prefix": f"anime_assets/characters/{char['id']}_neutral"}},
    }


def generate_characters(args):
    chars = json.load(open(CHARS, encoding="utf-8"))["characters"]
    if args.only:
        wanted = {x.strip() for x in args.only.split(",") if x.strip()}
        chars = [c for c in chars if c["id"] in wanted]
    outdir = os.path.join(INPUT_ANIME, "characters")
    os.makedirs(outdir, exist_ok=True)
    made = 0
    for idx, char in enumerate(chars):
        target = os.path.join(outdir, char["id"] + "_neutral.png")
        if os.path.exists(target) and args.skip_existing:
            print(f"SKIP {char['id']} -> {target}")
            continue
        seed = args.seed + idx
        graph = make_graph(char, seed, args.width, args.height, args.steps, args.cfg)
        t0 = time.time()
        pid = post("/prompt", {"prompt": graph})["prompt_id"]
        while True:
            h = json.load(urllib.request.urlopen(IMG_URL + "/history/" + pid))
            if pid in h:
                break
            time.sleep(1)
        h = h[pid]
        if h.get("status", {}).get("status_str") != "success":
            print(f"FAIL {char['id']}: {h.get('status')}")
            continue
        img = h["outputs"]["7"]["images"][0]
        q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img.get("subfolder", ""), "type": img.get("type", "output")})
        data = urllib.request.urlopen(IMG_URL + "/view?" + q).read()
        with open(target, "wb") as f:
            f.write(data)
        made += 1
        print(f"OK {char['id']} seed={seed} wall={time.time()-t0:.1f}s -> {target} ({len(data)} bytes)")
    return made


def extract_style_refs(args):
    outdir = os.path.join(INPUT_ANIME, "styles")
    os.makedirs(outdir, exist_ok=True)
    sources = {
        "cel": os.path.join(OUT_PIH3, "expr_s0_f2_anime2d_00001_.mp4"),
        "water": os.path.join(OUT_PIH3, "expr_s0_f5_watercolor_00001_.mp4"),
        "sketch": os.path.join(OUT_PIH3, "expr_s1_l_sketch_10_looping_sketch_1.0_00001_.mp4"),
    }
    made = 0
    for name, src in sources.items():
        dst = os.path.join(outdir, f"style_ref_{name}.png")
        if os.path.exists(dst) and args.skip_existing:
            print(f"SKIP style {name}")
            continue
        if not os.path.exists(src):
            print(f"MISSING anchor video: {src}")
            continue
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "2.0", "-i", src, "-frames:v", "1", dst], check=True, timeout=60)
        if os.path.exists(dst):
            made += 1
            print(f"OK style {name} -> {dst}")
    dst_r2v = os.path.join(outdir, "style_ref_r2v.png")
    src_r2v = os.path.join(ROOT, "ComfyUI", "input", "express", "style_ref_anime.png")
    if not (os.path.exists(dst_r2v) and args.skip_existing) and os.path.exists(src_r2v):
        with open(src_r2v, "rb") as a, open(dst_r2v, "wb") as b:
            b.write(a.read())
        made += 1
        print(f"OK style r2v -> {dst_r2v}")
    return made


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-existing", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--no-characters", action="store_true")
    ap.add_argument("--no-styles", action="store_true")
    ap.add_argument("--seed", type=int, default=1001)
    ap.add_argument("--width", type=int, default=1024)
    ap.add_argument("--height", type=int, default=1024)
    ap.add_argument("--steps", type=int, default=28)
    ap.add_argument("--cfg", type=float, default=6.5)
    args = ap.parse_args()
    total = 0
    if not args.no_styles:
        total += extract_style_refs(args)
    if not args.no_characters:
        total += generate_characters(args)
    print(json.dumps({"done": total}))


if __name__ == "__main__":
    main()
