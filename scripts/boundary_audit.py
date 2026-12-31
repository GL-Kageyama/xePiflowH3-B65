#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L4 つながり検品：カット境界の PSNR（汎用・作品非依存）。

usage:
    python3 scripts/boundary_audit.py --parts-dir results/edit_v2 --out results/boundary_v2.json \
        --md qa/boundary_v2.md [--i2v "sp05_zeff_sprint,sp19_lyra_glide"]
    python3 scripts/boundary_audit.py --clips a.mp4 b.mp4 ... --out x.json

各部分の「最終フレーム」と「次の部分の頭フレーム」の PSNR を計算する。
I2V 継続ペアは 22 dB 以上、全体平均 20 dB 以上を合格の目安とする（09/10 検証: 継続 28–31 dB・ハードカット 7–11 dB）。
"""
import argparse
import glob
import json
import math
import os
import re

import cv2
import numpy as np


def first_last(path):
    cap = cv2.VideoCapture(path)
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(cv2.resize(fr, (216, 120)))
    cap.release()
    return frames[0].astype(np.float32), frames[-1].astype(np.float32)


def psnr(a, b):
    mse = float(np.mean((a - b) ** 2))
    return 99.0 if mse < 1e-6 else 10 * math.log10(255.0 ** 2 / mse)


def clean(n):
    n = os.path.splitext(os.path.basename(n))[0]
    return re.sub(r"^c\d+_", "", n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts-dir", default=None)
    ap.add_argument("--clips", nargs="*", default=[])
    ap.add_argument("--i2v", default="", help="継続ペア（クリップ名のカンマ区切り・複数は ; 区切り）")
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", default=None)
    args = ap.parse_args()
    clips = list(args.clips)
    if args.parts_dir:
        clips += sorted(glob.glob(os.path.join(args.parts_dir, "c[0-9][0-9]_*.mp4")))
    ends = [first_last(p) for p in clips]
    rows = []
    for i in range(len(clips) - 1):
        rows.append({"a": clean(clips[i]), "b": clean(clips[i + 1]),
                     "psnr": round(psnr(ends[i][1], ends[i + 1][0]), 1)})
    vals = [r["psnr"] for r in rows]
    i2v_pairs = []
    for grp in filter(None, args.i2v.split(";")):
        parts = [x.strip() for x in grp.split(",") if x.strip()]
        if len(parts) >= 2:
            i2v_pairs.append((parts[0], parts[1]))
    i2v_rows = [r for r in rows if (r["a"], r["b"]) in i2v_pairs
                or any(r["a"].startswith(a) and r["b"].startswith(b) for a, b in i2v_pairs)]
    res = {"n_cuts": len(clips), "n_boundaries": len(rows),
           "psnr_mean": round(sum(vals) / len(vals), 1) if vals else None,
           "psnr_min": min(vals) if vals else None, "psnr_max": max(vals) if vals else None,
           "n_ge_20db": sum(1 for v in vals if v >= 20),
           "n_ge_22db": sum(1 for v in vals if v >= 22),
           "i2v_pairs": [{"a": r["a"], "b": r["b"], "psnr": r["psnr"]} for r in i2v_rows],
           "rows": rows}
    if i2v_rows:
        res["i2v_pass"] = all(r["psnr"] >= 22 for r in i2v_rows)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    json.dump(res, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, ensure_ascii=False, indent=1))
    if args.md:
        L = ["# つながり検品（境界 PSNR）", "",
             f"- cuts {res['n_cuts']} / boundaries {res['n_boundaries']} / mean **{res['psnr_mean']} dB** "
             f"/ min {res['psnr_min']} / max {res['psnr_max']}",
             f"- 20dB 以上 {res['n_ge_20db']} / 22dB 以上 {res['n_ge_22db']}"
             + (f" / I2V 継続ペア合格: **{res.get('i2v_pass')}**" if i2v_rows else ""), "",
             "| # | 前 | 次 | PSNR dB |", "|---:|---|---|---:|"]
        for i, r in enumerate(rows, 1):
            L.append(f"| {i} | `{r['a']}` | `{r['b']}` | {r['psnr']} |")
        L.append("")
        os.makedirs(os.path.dirname(args.md) or ".", exist_ok=True)
        open(args.md, "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
