#!/usr/bin/env python3
"""Generate reference image assets for the 3-minute silent film.

Uses the normal ComfyUI (port 8188, Animagine XL 4.0), matching
scripts/make_anime_assets.py. Stop the H3 ComfyUI (port 8189) before running.

usage: python3 make_assets.py [--skip-existing] [--only whale_sheet,bg1_waterside_puddle]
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
PROJECT = os.path.dirname(HERE)
ASSETS_JSON = os.path.join(PROJECT, "prompts", "assets.json")
MANIFEST = os.path.join(PROJECT, "results", "assets_manifest.json")
IMG_URL = os.environ.get("COMFY_IMG", "http://127.0.0.1:8188")
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
OUT_ROOT = os.path.join(PROJECT, "assets")


def post(path, data=None):
    req = urllib.request.Request(
        IMG_URL + path,
        data=json.dumps(data).encode() if data else None,
        headers={"Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(req))


def make_graph(asset, ckpt):
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": ckpt}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"text": asset["positive"], "clip": ["1", 1]}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": asset["negative"], "clip": ["1", 1]}},
        "4": {"class_type": "EmptyLatentImage", "inputs": {
            "width": int(asset["width"]), "height": int(asset["height"]), "batch_size": 1}},
        "5": {"class_type": "KSampler", "inputs": {
            "model": ["1", 0], "positive": ["2", 0], "negative": ["3", 0],
            "latent_image": ["4", 0], "seed": int(asset["seed"]),
            "steps": int(asset.get("steps", 28)), "cfg": float(asset.get("cfg", 6.5)),
            "sampler_name": "euler", "scheduler": "normal", "denoise": 1.0}},
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
        "7": {"class_type": "SaveImage", "inputs": {
            "images": ["6", 0], "filename_prefix": f"film_assets/{asset['id']}"}},
    }


def generate(asset, ckpt, skip_existing):
    target = os.path.join(OUT_ROOT, asset["filename"])
    os.makedirs(os.path.dirname(target), exist_ok=True)
    if os.path.exists(target) and skip_existing:
        print(f"SKIP {asset['id']} -> {target}", flush=True)
        rec = {"id": asset["id"], "kind": asset["kind"], "width": asset["width"],
               "height": asset["height"], "status": "skipped", "path": target,
               "bytes": os.path.getsize(target)}
        if asset.get("source_video"):
            rec["source_video"] = asset["source_video"]
            rec["time"] = asset.get("time", 2.5)
        else:
            rec.update({"seed": asset.get("seed"), "steps": asset.get("steps", 28), "cfg": asset.get("cfg", 6.5)})
        return rec
    if asset.get("source_video"):
        src = os.path.join(ROOT, "ComfyUI", "output", "pih3", asset["source_video"])
        t = float(asset.get("time", 2.5))
        t0 = time.time()
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", src,
                        "-frames:v", "1", target], check=True, timeout=120)
        data = open(target, "rb").read()
        wall = round(time.time() - t0, 1)
        rec = {"id": asset["id"], "kind": asset["kind"], "width": asset["width"],
               "height": asset["height"], "source_video": asset["source_video"],
               "time": t, "wall": wall, "status": "success", "path": target,
               "bytes": len(data)}
        print(f"OK {asset['id']} frame {t}s from {asset['source_video']} wall={wall}s -> {target} ({len(data)} bytes)", flush=True)
        return rec
    t0 = time.time()
    graph = make_graph(asset, ckpt)
    pid = post("/prompt", {"prompt": graph})["prompt_id"]
    while True:
        h = json.load(urllib.request.urlopen(IMG_URL + "/history/" + pid))
        if pid in h:
            break
        time.sleep(1)
    h = h[pid]
    status = h.get("status", {}).get("status_str", "error")
    wall = round(time.time() - t0, 1)
    rec = {"id": asset["id"], "kind": asset["kind"], "width": asset["width"],
           "height": asset["height"], "seed": asset["seed"], "steps": asset.get("steps", 28),
           "cfg": asset.get("cfg", 6.5), "wall": wall, "status": status, "path": target}
    if status != "success":
        rec["error"] = h.get("status")
        print(f"FAIL {asset['id']} wall={wall}s status={status}", flush=True)
        return rec
    img = h["outputs"]["7"]["images"][0]
    q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img.get("subfolder", ""), "type": img.get("type", "output")})
    data = urllib.request.urlopen(IMG_URL + "/view?" + q).read()
    with open(target, "wb") as f:
        f.write(data)
    rec["bytes"] = len(data)
    print(f"OK {asset['id']} {asset['width']}x{asset['height']} seed={asset['seed']} wall={wall}s -> {target} ({len(data)} bytes)", flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-existing", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    cfg = json.load(open(ASSETS_JSON, encoding="utf-8"))
    ckpt = os.environ.get("FILM_ASSET_CKPT", cfg.get("model", "animagine-xl-4.0-opt.safetensors"))
    assets = cfg["assets"]
    if args.only:
        wanted = {x.strip() for x in args.only.split(",") if x.strip()}
        assets = [a for a in assets if a["id"] in wanted]
    results = []
    for asset in assets:
        results.append(generate(asset, ckpt, args.skip_existing))
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    payload = {
        "generated": results,
        "existing": cfg.get("existing", {}),
        "style": cfg.get("style"),
        "model": ckpt,
    }
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(json.dumps({"manifest": MANIFEST, "count": len(results), "ok": sum(1 for r in results if r.get("status") in ("success", "skipped"))}))


if __name__ == "__main__":
    main()
