#!/usr/bin/env python3
"""Extra objective evaluation for Stage 0 expressiveness results (run with xepiflow venv python)."""
import json
import math
import os

import av
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
RESULTS = os.path.join(ROOT, "verify_express", "results.jsonl")
INPUT_DIR = os.path.join(ROOT, "ComfyUI", "input", "express")
OUT = os.path.join(ROOT, "verify_express", "eval", "extra_s0.json")


def load_rows():
    rows = [json.loads(l) for l in open(RESULTS, encoding="utf-8") if l.strip()]
    out = {}
    for r in rows:
        if r.get("phase") == "s0":
            out[r["id"]] = r
    return out


def decode_all(path, stride=8):
    frames = []
    c = av.open(path)
    for frame in c.decode(c.streams.video[0]):
        frames.append(frame.to_ndarray(format="rgb24")[::stride, ::stride].astype("float32"))
    return frames


def frame_at(path, idx):
    frames = []
    c = av.open(path)
    for frame in c.decode(c.streams.video[0]):
        frames.append(frame.to_ndarray(format="rgb24"))
    return frames[idx]


def image_stats(arr):
    x = arr.astype("float32") / 255.0
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
    gray = 0.299 * r + 0.587 * g + 0.114 * b
    gx = np.abs(np.diff(gray, axis=1)).mean()
    gy = np.abs(np.diff(gray, axis=0)).mean()
    return {"brightness": round(float(x.mean()) * 255, 1), "saturation": round(float(sat.mean()), 3),
            "edge": round(float(gx + gy), 4)}


def img_similarity(a, b):
    a = a.astype("float32")
    b = b.astype("float32")
    mae = float(np.abs(a - b).mean())
    mse = float(((a - b) ** 2).mean())
    psnr = 10 * math.log10((255.0 ** 2) / mse) if mse > 0 else 99.0
    return {"mae": round(mae, 2), "psnr": round(psnr, 2)}


def main():
    rows = load_rows()
    extra = {"cuts": {}, "fl2va": {}, "styles": {}, "camera": {}, "step_compare": {}, "audio": {}}
    for cid in ("s0_b1", "s0_b2", "s0_i1"):
        r = rows.get(cid)
        if not r or not r.get("ok"):
            continue
        frames = decode_all(r["output"])
        gray = [f.mean(axis=2) for f in frames]
        diffs = [float(np.abs(gray[i] - gray[i - 1]).mean()) for i in range(1, len(gray))]
        top = sorted(range(len(diffs)), key=lambda i: diffs[i], reverse=True)[:5]
        exp = {"s0_b1": [59], "s0_b2": [67, 139], "s0_i1": [59]}.get(cid, [])
        extra["cuts"][cid] = {
            "frames": len(frames), "expected_diff_indices": exp,
            "top5": [{"diff_index": int(i), "frame": int(i + 1), "t": round((i + 1) / 24, 2), "diff": round(diffs[i], 2)} for i in top],
            "diff_mean": round(float(np.mean(diffs)), 2), "diff_std": round(float(np.std(diffs)), 2),
        }
    for cid, spec in (("s0_g1", [("first", "fl2_first.png", 0), ("last", "fl2_last.png", -1)]),
                      ("s0_g2", [("last", "fl2_last.png", -1)])):
        r = rows.get(cid)
        if not r or not r.get("ok"):
            continue
        out = {}
        for label, fname, idx in spec:
            got = frame_at(r["output"], idx)
            h, w = got.shape[:2]
            ref = np.asarray(Image.open(os.path.join(INPUT_DIR, fname)).convert("RGB").resize((w, h), Image.LANCZOS))
            out[label] = {"file": fname, "same": img_similarity(got, ref)}
            for other in ("fl2_first.png", "fl2_last.png"):
                if other != fname:
                    ref2 = np.asarray(Image.open(os.path.join(INPUT_DIR, other)).convert("RGB").resize((w, h), Image.LANCZOS))
                    out[label]["vs_" + other] = img_similarity(got, ref2)
        extra["fl2va"][cid] = out
    for cid, r in rows.items():
        if cid.startswith("s0_f") and r.get("ok"):
            frames = decode_all(r["output"])
            picks = [frames[min(len(frames) - 1, int(len(frames) * p))] for p in (0.25, 0.5, 0.75)]
            st = [image_stats(f) for f in picks]
            extra["styles"][cid] = {k: round(float(np.mean([s[k] for s in st])), 3) for k in ("brightness", "saturation", "edge")}
        if cid.startswith("s0_c") and r.get("ok"):
            frames = decode_all(r["output"])
            gray = [f.mean(axis=2) for f in frames]
            diffs = [float(np.abs(gray[i] - gray[i - 1]).mean()) for i in range(1, len(gray))]
            extra["camera"][cid] = {"diff_mean": round(float(np.mean(diffs)), 2), "diff_max": round(float(np.max(diffs)), 2),
                                    "diff_std": round(float(np.std(diffs)), 2)}
        if r.get("ok"):
            extra["audio"][cid] = {"mean_db": r.get("audio_mean_db"), "max_db": r.get("audio_max_db"),
                                   "audio_dur": r.get("audio_duration"), "video_frames": r.get("video_frames")}
    pairs = [("s0_b1", "s0_i1"), ("s0_d1", "s0_i2"), ("s0_e1", "s0_i3"), ("s0_c4", "s0_i4")]
    for base, cmp in pairs:
        rb, rc = rows.get(base), rows.get(cmp)
        if not (rb and rc and rb.get("ok") and rc.get("ok")):
            continue
        extra["step_compare"][base + "_vs_" + cmp] = {
            "base_wall": rb.get("wall"), "cmp_wall": rc.get("wall"),
            "base_denoise": rb.get("denoise_s"), "cmp_denoise": rc.get("denoise_s"),
            "base_audio_db": rb.get("audio_mean_db"), "cmp_audio_db": rc.get("audio_mean_db"),
            "base_diff": rb.get("diff_mean"), "cmp_diff": rc.get("diff_mean"),
        }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(extra, f, ensure_ascii=False, indent=1)
    print(json.dumps(extra, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

