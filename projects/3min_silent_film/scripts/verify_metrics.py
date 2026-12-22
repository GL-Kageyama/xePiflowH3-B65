#!/usr/bin/env python3
"""Tier-0 technical/motion/style metrics for probe/full cut videos.

Usage: ~/ComfyUI/.venv/bin/python scripts/verify_metrics.py \
         --manifest results/probe_manifest.json --stage probe
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

PROJECT = Path(__file__).resolve().parents[1]
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))


def ffprobe(path: Path) -> dict:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(r.stdout)


def motion(video: Path) -> dict:
    w, h = 216, 120
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-vf",
         f"fps=24,scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"],
        capture_output=True,
    )
    if r.returncode != 0 or not r.stdout:
        return {"error": "decode failed"}
    arr = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(arr) // (w * h)
    if n < 2:
        return {"error": "too few frames"}
    arr = arr[: n * w * h].reshape(n, h, w).astype(np.float32)[:, ::2, ::2]
    diffs = np.abs(np.diff(arr, axis=0)).mean(axis=(1, 2))
    return {
        "frames": int(n),
        "diff_mean": round(float(diffs.mean()), 3),
        "diff_last10_mean": round(float(diffs[-10:].mean()), 3),
        "static_ratio": round(float((diffs < 0.5).mean()), 3),
    }


def style_stats(video: Path, duration: float) -> dict:
    times = [0.03, duration * 0.34, duration * 0.67, max(0.03, duration - 0.03)]
    vals = []
    with tempfile.TemporaryDirectory() as td:
        for i, t in enumerate(times):
            p = Path(td) / f"{i}.jpg"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video),
                 "-frames:v", "1", "-vf", "scale=256:144", str(p)],
                capture_output=True,
            )
            if not p.exists():
                continue
            a = np.asarray(Image.open(p).convert("RGB")).astype(np.float32) / 255.0
            r, g, b = a[..., 0], a[..., 1], a[..., 2]
            luma = 0.299 * r + 0.587 * g + 0.114 * b
            mx, mn = a.max(axis=2), a.min(axis=2)
            sat = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
            vals.append({
                "luma": float(luma.mean() * 255),
                "contrast": float(luma.std() * 255),
                "saturation": float(sat.mean()),
                "edge": float((np.abs(np.diff(luma, axis=1)).mean() + np.abs(np.diff(luma, axis=0)).mean()) * 0.5),
            })
    if not vals:
        return {}
    return {k: round(sum(v[k] for v in vals) / len(vals), 4) for k in vals[0]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="results/probe_manifest.json")
    ap.add_argument("--stage", default="probe")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    manifest = json.loads((PROJECT / args.manifest).read_text(encoding="utf-8"))
    wanted = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    out = []
    for cut in manifest["cuts"]:
        if wanted and cut["id"] not in wanted:
            continue
        video = ROOT / cut["hdd_output_rel"]
        rec = {"id": cut["id"], "ok": False, "errors": []}
        if not video.exists():
            rec["errors"].append("video missing")
            out.append(rec)
            continue
        info = ffprobe(video)
        streams = info.get("streams", [])
        v = next((s for s in streams if s.get("codec_type") == "video"), None)
        a = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if not v:
            rec["errors"].append("no video stream")
            out.append(rec)
            continue
        fps = v.get("r_frame_rate")
        nb = int(v.get("nb_frames") or 0)
        dur = float(v.get("duration") or info.get("format", {}).get("duration") or 0.0)
        if v.get("width") != cut["width"] or v.get("height") != cut["height"]:
            rec["errors"].append(f"dimensions {v.get('width')}x{v.get('height')}")
        if fps != "24/1":
            rec["errors"].append(f"fps {fps}")
        if nb != cut["frames"]:
            rec["errors"].append(f"frames {nb} != {cut['frames']}")
        if abs(dur - cut["frames"] / cut["fps"]) > 0.08:
            rec["errors"].append(f"duration {dur:.3f}")
        rec.update({
            "ok": not rec["errors"], "width": v.get("width"), "height": v.get("height"),
            "fps": fps, "nb_frames": nb, "duration": dur,
            "size_mb": round(video.stat().st_size / 1048576, 3),
            "has_audio_stream": bool(a),
            "motion": motion(video), "style": style_stats(video, dur),
        })
        out.append(rec)
    report = {"stage": args.stage, "cuts": out,
              "ok_count": sum(1 for r in out if r["ok"]), "count": len(out)}
    path = PROJECT / "results" / f"{args.stage}_metrics.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"METRICS stage={args.stage} ok={report['ok_count']}/{report['count']}")
    for r in out:
        if r["errors"]:
            print(" ERROR", r["id"], r["errors"])
    print("wrote", path)


if __name__ == "__main__":
    main()
