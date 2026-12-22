#!/usr/bin/env python3
"""Generate Stage-1 probe cuts (or later full cuts) with R2V cond caches.

Usage:
  python3 scripts/generate_cuts.py --manifest results/probe_manifest.json
                                   [--force] [--only S1-C1,S2-C1]

Outputs: $XEPI_ROOT/ComfyUI/output/pih3/film_probe/<Cut>_00001_.mp4
Requires H3 ComfyUI (:8189) and encoded cond caches.
"""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
URL = os.environ.get("COMFY", "http://127.0.0.1:8189").rstrip("/")
UNET = "minimax_h3_ref2va_pruned_int8_convrot.safetensors"
LORA = "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"


def log(msg: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


def api_get(path: str, timeout: int = 30):
    with urllib.request.urlopen(URL + path, timeout=timeout) as r:
        return json.load(r)


def api_post(path: str, data, timeout: int = 3600):
    req = urllib.request.Request(
        URL + path, data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def poll(pid: str, timeout: int = 3600):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            h = api_get("/history/" + pid, timeout=30)
        except Exception as exc:  # noqa: BLE001
            log(f"poll error: {exc}")
            time.sleep(2)
            continue
        if pid in h:
            return h[pid], round(time.time() - t0, 1)
        time.sleep(2)
    return None, round(time.time() - t0, 1)


def build_graph(cut: dict) -> dict:
    return {
        "1": {"class_type": "UNETLoader", "inputs": {
            "unet_name": UNET, "weight_dtype": "default"}},
        "2": {"class_type": "H3R2VCondLoad", "inputs": {
            "name": cut["cond_name"], "width": cut["width"],
            "height": cut["height"], "length": cut["frames"]}},
        "3": {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": ["1", 0], "lora_name": LORA, "strength_model": 1.0}},
        "4": {"class_type": "KSamplerSelect", "inputs": {
            "sampler_name": "res_multistep"}},
        "5": {"class_type": "BasicScheduler", "inputs": {
            "model": ["3", 0], "scheduler": "simple", "steps": 4, "denoise": 1.0}},
        "6": {"class_type": "BasicGuider", "inputs": {
            "model": ["3", 0], "conditioning": ["2", 0]}},
        "7": {"class_type": "RandomNoise", "inputs": {"noise_seed": cut["seed"]}},
        "8": {"class_type": "SamplerCustomAdvanced", "inputs": {
            "noise": ["7", 0], "guider": ["6", 0], "sampler": ["4", 0],
            "sigmas": ["5", 0], "latent_image": ["2", 1]}},
        "9": {"class_type": "VAELoader", "inputs": {
            "vae_name": "minimax_h3_video_vae_int8_convrot.safetensors"}},
        "10": {"class_type": "VAELoader", "inputs": {
            "vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
        "11": {"class_type": "VAEDecode", "inputs": {
            "samples": ["8", 0], "vae": ["9", 0]}},
        "12": {"class_type": "VAEDecodeAudio", "inputs": {
            "samples": ["8", 0], "vae": ["10", 0]}},
        "13": {"class_type": "CreateVideo", "inputs": {
            "images": ["11", 0], "audio": ["12", 0], "fps": cut["fps"]}},
        "14": {"class_type": "SaveVideo", "inputs": {
            "video": ["13", 0], "filename_prefix": cut["output_prefix"],
            "format": "auto", "codec": "auto"}},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="results/probe_manifest.json")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    manifest = json.loads((PROJECT / args.manifest).read_text(encoding="utf-8"))
    stage = manifest.get("stage", "probe")
    cuts = manifest["cuts"]
    wanted = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    if wanted:
        cuts = [c for c in cuts if c["id"] in wanted]
    try:
        api_get("/object_info/H3R2VCondLoad", timeout=5)
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(f"H3 API not ready at {URL}: {exc}")
    log_path = PROJECT / "results" / f"{stage}_generate_results.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    archive_root = ROOT / "verify_film" / "superseded" / stage
    ok_n = fail_n = skip_n = 0
    for cut in cuts:
        cid = cut["id"]
        out = ROOT / cut["hdd_output_rel"]
        cp = ROOT / "cond_r2v" / (cut["cond_name"] + ".pt")
        if out.exists() and not args.force:
            log(f"generate SKIP {cid} (exists {out.name})")
            skip_n += 1
            continue
        if not cp.exists():
            log(f"generate FAIL {cid}: cond missing {cp}")
            fail_n += 1
            continue
        if args.force and out.exists():
            # Move outside the ComfyUI output prefix so SaveVideo restarts at _00001_.
            archive_root.mkdir(parents=True, exist_ok=True)
            out.rename(archive_root / f"{cid}_prev_{int(time.time())}{out.suffix}")
        graph = build_graph(cut)
        t0 = time.time()
        try:
            pid = api_post("/prompt", {"prompt": graph})["prompt_id"]
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "ignore")
            log(f"generate FAIL {cid} HTTP {exc.code}: {body[:400]}")
            fail_n += 1
            continue
        except Exception as exc:  # noqa: BLE001
            log(f"generate FAIL {cid}: {exc}")
            fail_n += 1
            continue
        hist, wall = poll(pid)
        status = (hist or {}).get("status", {})
        ok = bool(hist) and status.get("status_str") == "success" and out.exists()
        rec = {
            "stage": stage, "id": cid,
            "status": status.get("status_str") if hist else "timeout",
            "wall": wall, "ok": ok, "output": str(out),
            "output_exists": out.exists(), "seed": cut["seed"],
            "frames": cut["frames"], "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if ok:
            ok_n += 1
            log(f"generate OK {cid} {wall}s {out.name}")
        else:
            fail_n += 1
            log(f"generate FAIL {cid} {wall}s status={rec['status']}")
            if hist:
                log("  messages: " + str(status.get("messages", [])[-3:])[:600])
    log(f"GENERATE_DONE ok={ok_n} fail={fail_n} skip={skip_n}")
    raise SystemExit(0 if fail_n == 0 else 1)


if __name__ == "__main__":
    main()

