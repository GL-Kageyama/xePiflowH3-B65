#!/usr/bin/env python3
"""A/B test of H3 video VAE variants for the 16px block/grid artifact.

Generates the same cut/seed/cond with different video VAEs and measures the
periodic block-boundary excess (p=16 / p=32) of the decoded frames.

Usage (H3 ComfyUI must be running):
  ~/ComfyUI/.venv/bin/python scripts/test_vae_grid.py \
      --cut S12-C3 --seed 7506 --frames 124 --stages 16,32

VAEs: int8 (baseline minimax_h3_video_vae_int8_convrot),
      fp16 (minimax_h3_video_vae_fp16),
      sol  (minimax_h3_sol_vae_fp16 -- nonzero-causal whole-clip decoder)
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import generate_cuts as gc  # noqa: E402

ROOT = Path(os.environ.get("XEPI_ROOT", "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow"))
VAE_FILES = {
    "int8": "minimax_h3_video_vae_int8_convrot.safetensors",
    "fp16": "minimax_h3_video_vae_fp16.safetensors",
    "sol": "minimax_h3_sol_vae_fp16.safetensors",
}


def build_graph_vae(cut: dict, vae_name: str, prefix: str) -> dict:
    g = gc.build_graph({**cut, "output_prefix": prefix})
    g["9"]["inputs"]["vae_name"] = vae_name
    return g


def load_gray(video: Path):
    w, h = 864, 480
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf",
                        f"scale={w}:{h}:flags=neighbor,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(a) // (w * h)
    return a[: n * w * h].reshape(n, h, w).astype(np.float32)


def blockiness(im, p):
    dx = np.abs(np.diff(im, axis=1))
    dy = np.abs(np.diff(im, axis=0))
    bx = (np.arange(im.shape[1] - 1) + 1) % p == 0
    by = (np.arange(im.shape[0] - 1) + 1) % p == 0
    rx = float(dx[:, bx].mean() / max(1e-6, dx[:, ~bx].mean()))
    ry = float(dy[by, :].mean() / max(1e-6, dy[~by, :].mean()))
    return rx, ry


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", default="S12-C3")
    ap.add_argument("--seed", type=int, default=7506)
    ap.add_argument("--frames", type=int, default=124)
    ap.add_argument("--stages", default="16,32")
    ap.add_argument("--variants", default="int8,fp16,sol")
    ap.add_argument("--tag", default="vae_test")
    args = ap.parse_args()
    periods = [int(x) for x in args.stages.split(",")]
    manifest = json.loads((PROJECT / "results/stage2_pilot_manifest.json").read_text())
    cut = next(c for c in manifest["cuts"] if c["base_cut"] == args.cut)
    cut = {**cut, "frames": args.frames, "seed": args.seed}
    results = {}
    for v in [x.strip() for x in args.variants.split(",") if x.strip()]:
        vae = VAE_FILES[v]
        if not (ROOT / "ComfyUI/models/vae" / vae).exists():
            print(f"SKIP {v}: missing {vae}", flush=True)
            continue
        prefix = f"pih3/{args.tag}/{args.cut}_{v}"
        out = ROOT / "ComfyUI/output" / f"{prefix}_00001_.mp4"
        if out.exists():
            print(f"reuse {out}", flush=True)
        else:
            graph = build_graph_vae(cut, vae, prefix)
            try:
                pid = gc.api_post("/prompt", {"prompt": graph})["prompt_id"]
            except urllib.error.HTTPError as exc:
                print(f"FAIL {v}: HTTP {exc.code} {exc.read().decode('utf-8','ignore')[:300]}", flush=True)
                continue
            hist, wall = gc.poll(pid, timeout=1800)
            ok = bool(hist) and (hist.get("status", {}).get("status_str") == "success") and out.exists()
            print(f"GEN {v} ok={ok} wall={wall}s -> {out.name}", flush=True)
            if not ok:
                continue
        a = load_gray(out)
        row = {"frames": int(len(a)), "size_mb": round(out.stat().st_size / 1048576, 2)}
        for p in periods:
            vals = np.array([blockiness(im, p) for im in a])
            row[f"p{p}_x_med"] = round(float(np.median(vals[:, 0])), 3)
            row[f"p{p}_y_med"] = round(float(np.median(vals[:, 1])), 3)
        results[v] = row
        print(v, row, flush=True)
    out_json = PROJECT / "results" / f"{args.tag}_metrics.json"
    out_json.write_text(json.dumps({"cut": args.cut, "seed": args.seed, "frames": args.frames,
                                    "results": results}, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out_json}", flush=True)


if __name__ == "__main__":
    main()
