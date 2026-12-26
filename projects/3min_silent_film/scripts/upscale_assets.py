#!/usr/bin/env python3
"""Upscale every approved cut clip (per-cut, 2x or 4x) for hand editing in iMovie.

Reads results/stage6_edit_manifest.json and writes (same file naming as imovie_assets/):
  06_final/imovie_assets_2x/NN_<Cut>_<seed>_<variant>.mp4   (1728x960, audio copied)
  06_final/imovie_assets_4x/...                              (3456x1920, --scale 4)

  ~/ComfyUI/.venv/bin/python scripts/upscale_assets.py --scale 2
Outputs: results/stage7_upscale_percut_<scale>x.json, cut_list.csv + README in the dir.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
STAGE06 = HDD / "xepiflow/verify_film/stages/06_final"
EDL = PROJECT / "results" / "stage6_edit_manifest.json"
VENV_PY = "/home/kage/ComfyUI/.venv/bin/python"
MODEL = "RealESRGAN_x4plus_anime_6B.safetensors"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=int, default=2, choices=[2, 4])
    ap.add_argument("--cuts", default="")
    ap.add_argument("--crf", type=int, default=16)
    args = ap.parse_args()
    edl = json.loads(EDL.read_text(encoding="utf-8"))
    out_dir = STAGE06 / f"imovie_assets_{args.scale}x"
    out_dir.mkdir(parents=True, exist_ok=True)
    wanted = {c.strip() for c in args.cuts.split(",") if c.strip()} if args.cuts else None
    rows, done = [], 0
    t_all = time.time()
    for r in edl["cuts"]:
        if wanted and r["cut"] not in wanted:
            continue
        variant = r["candidate"].split("__")[-1]
        name = f"{r['order']:02d}_{r['cut']}_{r['seed']}_{variant}.mp4"
        src = Path(r["approved_file"])
        out = out_dir / name
        if out.exists() and out.stat().st_size > 0:
            print(f"skip {name}", flush=True)
        else:
            cmd = [VENV_PY, str(HERE / "upscale_video.py"), "--video", str(src), "--model", MODEL,
                   "--out", str(out), "--half", "--batch", "4", "--with-audio",
                   "--crf", str(args.crf)]
            if args.scale == 2:
                cmd += ["--target", "1728x960"]
            t0 = time.time()
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                print(f"FAIL {name}: {res.stderr[-300:]}", flush=True)
                continue
            done += 1
            print(f"upscaled {name} wall={time.time() - t0:.1f}s", flush=True)
        rows.append({"order": r["order"], "filename": name, "cut": r["cut"], "scene": r["scene"],
                     "frames": r["frames"], "duration_sec": r["duration_sec"],
                     "candidate": r["candidate"], "seed": r["seed"], "loop": r["loop"] or "",
                     "source_approved": str(src), "upscaled": str(out),
                     "size_mb": round(out.stat().st_size / 1048576, 3)})
        json.dump({"date": time.strftime("%Y-%m-%d %H:%M:%S"), "scale": args.scale, "model": MODEL,
                   "target": "1728x960" if args.scale == 2 else "3456x1920 (native 4x)",
                   "done": done, "cuts": rows},
                  (PROJECT / "results" / f"stage7_upscale_percut_{args.scale}x.json").open("w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
    if rows:
        with (out_dir / "cut_list.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        (out_dir / "README.txt").write_text(
            f"3min_silent_film — {args.scale}x upscaled clips (RealESRGAN_x4plus_anime_6B)\n"
            f"- resolution: {'1728x960' if args.scale == 2 else '3456x1920'}, 24fps, H.264, audio copied\n"
            f"- naming/order: same as imovie_assets/ (01_... 28_...)\n"
            f"- cut_list.csv: mapping\n", encoding="utf-8")
        for extra in ("CUT_SELECTION_TABLE.md",):
            p = STAGE06 / "imovie_assets" / extra
            if p.exists():
                shutil.copy2(p, out_dir / extra)
    print(f"DONE scale={args.scale}x cuts={len(rows)} new={done} wall={time.time() - t_all:.0f}s -> {out_dir}")


if __name__ == "__main__":
    main()