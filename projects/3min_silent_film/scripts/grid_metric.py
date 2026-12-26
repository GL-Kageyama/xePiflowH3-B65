#!/usr/bin/env python3
"""Measure the H3 16px VAE-grid artifact (block-boundary excess) + sharpness on videos.

Reuses the metric from scripts/test_vae_grid.py:
  blockiness(im, p) = mean|dx| on boundaries where (x+1) % p == 0 / mean|dx| elsewhere
  (p = 16 / 32; value > 1 means a periodic grid is present).

Usage:
  python3 scripts/grid_metric.py --videos a.mp4 b.mp4 --out results/x.json
  python3 scripts/grid_metric.py --glob '$XEPI_ROOT/verify_film/stages/06_final/trials/*.mp4'
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))


def probe_size(video: Path) -> tuple[int, int, int, float]:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,nb_frames,r_frame_rate", "-of", "json", str(video)],
                       capture_output=True, text=True)
    s = json.loads(r.stdout or "{}").get("streams", [{}])[0]
    fr = s.get("r_frame_rate", "24/1")
    num, den = (int(x) for x in fr.split("/")) if "/" in fr else (24, 1)
    return int(s.get("width", 0)), int(s.get("height", 0)), int(s.get("nb_frames") or 0), num / den


def iter_frames(video: Path, w: int, h: int, chunk: int = 64):
    """Stream gray frames as uint8 chunks (keeps RAM small for 1728x960 films)."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video), "-vf",
                          f"scale={w}:{h}:flags=neighbor,format=gray", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    fsz = w * h
    assert p.stdout is not None
    while True:
        buf = p.stdout.read(fsz * chunk)
        if not buf:
            break
        n = len(buf) // fsz
        if n == 0:
            break
        yield np.frombuffer(buf[: n * fsz], dtype=np.uint8).reshape(n, h, w)
    p.wait()


def load_gray(video: Path, w: int, h: int) -> np.ndarray:
    """Kept for small clips only (whole clip as float32). Prefer iter_frames for films."""
    return np.concatenate([c.astype(np.float32) for c in iter_frames(video, w, h)])


def blockiness(im: np.ndarray, p: int) -> tuple[float, float]:
    dx = np.abs(np.diff(im, axis=1))
    dy = np.abs(np.diff(im, axis=0))
    bx = (np.arange(im.shape[1] - 1) + 1) % p == 0
    by = (np.arange(im.shape[0] - 1) + 1) % p == 0
    rx = float(dx[:, bx].mean() / max(1e-6, dx[:, ~bx].mean()))
    ry = float(dy[by, :].mean() / max(1e-6, dy[~by, :].mean()))
    return rx, ry


def sharpness(im: np.ndarray) -> float:
    lap = (4 * im[1:-1, 1:-1] - im[:-2, 1:-1] - im[2:, 1:-1] - im[1:-1, :-2] - im[1:-1, 2:])
    return float(lap.var())


def measure(video: Path, periods: list[int], sharp_step: int = 4) -> dict:
    w, h, nbf, fps = probe_size(video)
    row = {"file": str(video), "name": video.name, "width": w, "height": h, "fps": round(fps, 3),
           "size_mb": round(video.stat().st_size / 1048576, 3)}
    per = {p: [] for p in periods}
    sh, luma, n = [], 0.0, 0
    for chunk in iter_frames(video, w, h):
        for i, im8 in enumerate(chunk):
            im = im8.astype(np.float32)
            for p in periods:
                per[p].append(blockiness(im, p))
            if (n + i) % sharp_step == 0:
                sh.append(sharpness(im))
            luma += float(im8.mean())
        n += len(chunk)
    row["frames"] = int(n)
    for p in periods:
        vals = np.array(per[p]) if per[p] else np.zeros((1, 2))
        row[f"p{p}_x_med"] = round(float(np.median(vals[:, 0])), 4)
        row[f"p{p}_y_med"] = round(float(np.median(vals[:, 1])), 4)
        row[f"p{p}_x_p90"] = round(float(np.percentile(vals[:, 0], 90)), 4)
        row[f"p{p}_y_p90"] = round(float(np.percentile(vals[:, 1], 90)), 4)
        row[f"p{p}_x_max"] = round(float(vals[:, 0].max()), 4)
        row[f"p{p}_y_max"] = round(float(vals[:, 1].max()), 4)
    row["sharpness_med"] = round(float(np.median(sh)), 2) if sh else None
    row["luma_mean"] = round(luma / max(1, n), 2)
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos", nargs="*", default=[])
    ap.add_argument("--glob", default="")
    ap.add_argument("--periods", default="16,32")
    ap.add_argument("--out", default="")
    ap.add_argument("--label", default="")
    args = ap.parse_args()
    files = [Path(v) for v in args.videos]
    if args.glob:
        files += [Path(p) for p in sorted(glob.glob(os.path.expandvars(args.glob)))]
    periods = [int(x) for x in args.periods.split(",") if x.strip()]
    rows = []
    t0 = time.time()
    for f in files:
        if not f.exists():
            print(f"SKIP missing {f}")
            continue
        row = measure(f, periods)
        rows.append(row)
        keys = " ".join(f"p{p}={row[f'p{p}_x_med']}/{row[f'p{p}_y_med']}" for p in periods)
        print(f"{row['name']}: {row['width']}x{row['height']} {keys} sharp={row['sharpness_med']} "
              f"size={row['size_mb']}MB", flush=True)
    doc = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "label": args.label,
           "periods": periods, "wall": round(time.time() - t0, 1), "videos": rows}
    if args.out:
        out = Path(args.out)
        if not out.is_absolute():
            out = PROJECT / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {out}")
    print(f"wall={doc['wall']}s")


if __name__ == "__main__":
    main()
