#!/usr/bin/env python3
"""A2 fast-motion descriptor metrics + strips (run with $XEPI_ROOT/.venv/bin/python).

Metrics are DESCRIPTIVE only (pass/fail is rubric + visual; see FAST_MOTION_PLAN §5).
"""
import json
import os
import sys
from pathlib import Path
import numpy as np
import av
from PIL import Image, ImageDraw

REPO = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
R = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
OUT = Path(R) / "verify_thirdparty" / "eval"
OUT.mkdir(parents=True, exist_ok=True)
P = Path(R) / "ComfyUI" / "output" / "pih3"
MAN = REPO / "prompts" / "fast_motion" / "a2_manifest.json"


def frames_rgb(path):
    c = av.open(str(path))
    return np.stack([f.to_ndarray(format="rgb24") for f in c.decode(video=0)])


def analyze(path):
    fr = frames_rgb(path)
    g = fr.astype(np.float32)
    g = g[..., 0] * 0.299 + g[..., 1] * 0.587 + g[..., 2] * 0.114
    n, h, w = g.shape
    d = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))
    lap = (g[:, 1:-1, 1:-1] * -4 + g[:, :-2, 1:-1] + g[:, 2:, 1:-1]
           + g[:, 1:-1, :-2] + g[:, 1:-1, 2:]).var(axis=(1, 2))
    dx = np.abs(np.diff(g, axis=2))
    b16 = float(dx[:, :, 15::16].mean()) / (float(np.delete(dx, slice(15, None, 16), axis=2).mean()) + 1e-6)
    peak = int(np.argmax(d))
    return fr, {
        "frames": int(n), "h": int(h), "w": int(w),
        "mean": round(float(g.mean()), 2), "std": round(float(g.std()), 2),
        "diff_mean": round(float(d.mean()), 3),
        "diff_p95": round(float(np.percentile(d, 95)), 3),
        "diff_max": round(float(d.max()), 2),
        "peak_frame": peak,
        "lap_mean": round(float(lap.mean()), 1),
        "lap_p95": round(float(np.percentile(lap, 95)), 1),
        "block16": round(b16, 4),
    }


def strip(fr, peak, out_path):
    n = len(fr)
    ov = [int(round(i * (n - 1) / 3)) for i in range(4)]
    start = max(0, min(n - 9, peak - 4))
    dense = [min(n - 1, start + i) for i in range(8)]
    W = 4 * 320
    sheet = Image.new("RGB", (W, 180 + 14 + 8 * 90 + 4), (22, 22, 22))
    d = ImageDraw.Draw(sheet)
    for k, i in enumerate(ov):
        im = Image.fromarray(fr[i]).resize((320, 180))
        sheet.paste(im, (k * 320, 14))
        d.text((k * 320 + 3, 2), f"overview f{i}", fill=(255, 255, 255))
    for k, i in enumerate(dense):
        im = Image.fromarray(fr[i]).resize((160, 90))
        sheet.paste(im, ((k % 8) * 160, 194 + (k // 8) * 90))
        d.text(((k % 8) * 160 + 2, 194 + (k // 8) * 90 - 11), f"peak f{i}", fill=(255, 220, 120))
    sheet.save(out_path)


def main():
    man = json.load(open(MAN, encoding="utf-8"))
    res = {}
    for c in man:
        cid = c["id"]
        cands = sorted(P.glob(f"a2_{cid}_*.mp4"))
        if not cands:
            print("MISSING", cid); continue
        fr, m = analyze(cands[-1])
        strip(fr, m["peak_frame"], OUT / f"a2_strip_{cid}.png")
        m["file"] = cands[-1].name
        m.update({"block": c.get("block"), "style": c.get("style"), "place": c.get("place"),
                  "motion": c.get("motion"), "class": c.get("class")})
        res[cid] = m
    json.dump(res, open(OUT / "a2_metrics.json", "w"), ensure_ascii=False, indent=1)
    print("evaluated", len(res), "->", OUT / "a2_metrics.json")


if __name__ == "__main__":
    main()
