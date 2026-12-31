#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""STEAM HEART の観測（strips + 客観指標）。

usage:
    python3 scripts/eval_sp.py <name> [<name> ...]      # 指定クリップ
    python3 scripts/eval_sp.py --all                    # output/pih3/sp*.mp4 全部

出力:
    qa/strips/<name>.png      … 4 フレームの 2x2 コンタクトシート
    results/metrics/<name>.json … 輝度std / 動き量 / パレット率 / スケール変化 proxy

出力動画は $XEPI_ROOT/ComfyUI/output/pih3/<name>_00001_.mp4
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
OUT_PIH3 = os.path.join(ROOT, "ComfyUI", "output", "pih3")
STRIPS = os.path.join(PROJ, "qa", "strips")
METRICS = os.path.join(PROJ, "results", "metrics")
FONT = os.path.expanduser("~/.local/share/fonts/manga/ZenMaruGothic-Bold.ttf")

TIMES = [0.10, 1.60, 3.20, 4.80]
PALETTE = {  # 世界観 v2 の主要色
    "verdigris": (79, 133, 120), "amber": (255, 182, 92), "navy": (16, 27, 46),
    "steam": (207, 227, 230), "brass": (201, 151, 46), "brick": (122, 62, 50),
}


def clip_path(name):
    p = os.path.join(OUT_PIH3, f"{name}_00001_.mp4")
    return p if os.path.exists(p) else None


def grab_frames(path, times, tmpdir):
    frames = []
    for i, t in enumerate(times):
        dst = os.path.join(tmpdir, f"f{i}.png")
        subprocess.run(["ffmpeg", "-y", "-ss", f"{t}", "-i", path, "-frames:v", "1",
                        "-vf", "scale=864:480", dst], capture_output=True)
        if os.path.exists(dst):
            frames.append(Image.open(dst).convert("RGB"))
    return frames


def metrics(frames):
    arrs = [np.asarray(f).astype(np.float32) for f in frames]
    lum = [a.mean(axis=2) for a in arrs]
    d = {}
    d["n_frames"] = len(frames)
    d["lum_std"] = [round(float(x.std()), 1) for x in lum]
    d["lum_mean"] = [round(float(x.mean()), 1) for x in lum]
    if len(lum) >= 2:
        diffs = []
        for a, b in zip(lum[:-1], lum[1:]):
            diffs.append(float((np.abs(a - b) > 12).mean()))
        d["motion_ratio"] = [round(x, 4) for x in diffs]
    # 変化領域の bbox 面積比（最初と最後）＝スケール変化の代理
    if len(lum) >= 2:
        da = np.abs(lum[0] - lum[-1]) > 14
        ys, xs = np.where(da)
        if len(xs) > 0:
            d["change_bbox_area_ratio"] = round(
                float((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1)) / (da.size), 4)
        else:
            d["change_bbox_area_ratio"] = 0.0
    # パレット寄与率（最後のフレーム）
    last = arrs[-1]
    tot = last.shape[0] * last.shape[1]
    best = 0.0
    area = {}
    for k, c in PALETTE.items():
        dist = np.abs(last - np.array(c, dtype=np.float32)).sum(axis=2)
        m = dist < 90
        area[k] = round(float(m.sum()) / tot, 4)
        best = max(best, area[k])
    d["palette_area"] = area
    return d


def make_strip(name, frames):
    if not frames:
        return None
    W, H = 432, 240
    sheet = Image.new("RGB", (W * 2 + 12, H * 2 + 12), (16, 27, 46))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(FONT, 18)
    for i, im in enumerate(frames[:4]):
        im = im.resize((W, H))
        x = (i % 2) * (W + 12)
        y = (i // 2) * (H + 12)
        sheet.paste(im, (x, y))
        d.text((x + 6, y + 4), f"t={TIMES[i]:.1f}s", font=f, fill=(255, 220, 120))
    os.makedirs(STRIPS, exist_ok=True)
    out = os.path.join(STRIPS, f"{name}.png")
    sheet.save(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    names = list(args.names)
    if args.all:
        names += sorted(os.path.basename(p).replace("_00001_.mp4", "")
                        for p in glob.glob(os.path.join(OUT_PIH3, "sp*_00001_.mp4")))
    names = [n for n in dict.fromkeys(names) if n]
    os.makedirs(METRICS, exist_ok=True)
    res = {}
    for n in names:
        p = clip_path(n)
        if not p:
            print(f"MISSING {n}")
            continue
        with tempfile.TemporaryDirectory() as td:
            frames = grab_frames(p, TIMES, td)
            m = metrics(frames)
            strip = make_strip(n, frames)
        m["clip"] = p
        m["strip"] = strip
        with open(os.path.join(METRICS, f"{n}.json"), "w", encoding="utf-8") as f:
            json.dump(m, f, ensure_ascii=False, indent=1)
        res[n] = m
        print(n, "lum_std", m["lum_std"], "motion", m.get("motion_ratio"),
              "bbox", m.get("change_bbox_area_ratio"))
    print(f"evaluated {len(res)} clips")


if __name__ == "__main__":
    main()
