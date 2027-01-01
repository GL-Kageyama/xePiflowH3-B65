#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L8 構成検品（3/4）: CLIP でカットごとの「キャラ一貫性」を測る（汎用）。

usage:
    python3 scripts/clip_consistency.py --film results/steamheart_105s_v2.mp4 \
        --edl results/edit_v2/edl_v2.json --refs assets --out results/consistency.json --md qa/consistency.md

出力: 各カットの CLIP 埋め込みと参照画像（ref_*_full/face）のコサイン類似度。
      「そのカットの最上位一致が参照どおりか」を beat.json のキャラと突き合わせて集計する。
"""
import argparse
import json
import os
import subprocess
import tempfile

import numpy as np
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

MODEL = "/home/kage/models/clip-vit-base-patch32"


def frame_at(film, t, td, idx):
    p = os.path.join(td, f"c{idx}.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t}", "-i", film,
                    "-frames:v", "1", p], capture_output=True)
    return Image.open(p).convert("RGB") if os.path.exists(p) else None


@torch.no_grad()
def embed(model, proc, images, dev):
    out = []
    for i in range(0, len(images), 8):
        batch = images[i:i + 8]
        inputs = proc(images=batch, return_tensors="pt").to(dev)
        f = model.get_image_features(**inputs)
        if hasattr(f, "pooler_output"):
            f = f.pooler_output  # 512 次元（投影済み）で返る transformers があるため
        out.append((f / f.norm(dim=-1, keepdim=True)).cpu().numpy())
    return np.concatenate(out, 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", required=True)
    ap.add_argument("--edl", required=True)
    ap.add_argument("--refs", required=True, help="assets ディレクトリ")
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", default=None)
    ap.add_argument("--offset", type=float, default=0.6)
    args = ap.parse_args()
    edl = json.load(open(args.edl, encoding="utf-8"))
    cuts = edl["cuts"]
    dev = "xpu" if torch.xpu.is_available() else "cpu"
    model = CLIPModel.from_pretrained(MODEL).to(dev).eval()
    proc = CLIPProcessor.from_pretrained(MODEL)

    ref_files = sorted(f for f in os.listdir(args.refs)
                       if f.startswith("ref_") and f.endswith(".png"))
    ref_imgs = [Image.open(os.path.join(args.refs, f)).convert("RGB") for f in ref_files]
    ref_emb = embed(model, proc, ref_imgs, dev)

    imgs, valid = [], []
    with tempfile.TemporaryDirectory() as td:
        for c in cuts:
            im = frame_at(args.film, c["start"] + args.offset, td, c["idx"])
            if im is not None:
                imgs.append(im)
                valid.append(c)
    cut_emb = embed(model, proc, imgs, dev)
    sims = cut_emb @ ref_emb.T

    beat = {}
    bp = os.path.join(os.path.dirname(args.out), "beat.json")
    if os.path.exists(bp):
        beat = json.load(open(bp, encoding="utf-8"))

    rows = []
    for i, c in enumerate(valid):
        order = np.argsort(-sims[i])[:3]
        b = beat.get(c["clip"], {})
        chars = b.get("characters") or []
        rows.append({"idx": c["idx"], "clip": c["clip"], "time": c["start"],
                     "beat_characters": chars,
                     "top": [{"ref": ref_files[j], "sim": round(float(sims[i][j]), 3)} for j in order]})
    res = {"n": len(rows), "refs": ref_files, "rows": rows}
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    json.dump(res, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(rows[:4], ensure_ascii=False, indent=1))
    if args.md:
        L = ["# CLIP キャラ一貫性（L8）", "", "| # | t | カット | VLM のキャラ | 最上位一致 | sim | 2位 | sim |",
             "|---:|---:|---|---|---|---:|---|---:|"]
        for r in rows:
            t0, t1 = r["top"][0], r["top"][1]
            L.append(f"| {r['idx']} | {r['time']:.1f} | `{r['clip']}` | {', '.join(r['beat_characters']) or '-'} | "
                     f"{t0['ref']} | {t0['sim']} | {t1['ref']} | {t1['sim']} |")
        os.makedirs(os.path.dirname(args.md) or ".", exist_ok=True)
        open(args.md, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("wrote", args.out, "cuts", len(rows))


if __name__ == "__main__":
    main()
