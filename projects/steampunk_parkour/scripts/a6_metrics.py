#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6 A1 信号検品: ラウドネス・トゥルーピーク・クリップ・DC・帯域重心・無音・ループ継ぎ目・尺。

usage:
    python3 scripts/a6_metrics.py <wav> [<wav> ...]
    python3 scripts/a6_metrics.py --glob "audio/v6/gen/*.wav" [--out results/v6_metrics.json] [--loop]

出力: JSON {file: {dur, sr, ch, lufs, tp_db, clip, dc, rms_db, centroid, flatness, silence_ratio,
                  seam_rms_db, seam_corr}}
"""
import argparse
import glob
import json
import os
import re
import subprocess

import numpy as np


def ffprobe_dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:
        return None


def decode(path, sr=48000):
    """ffmpeg で f32le stereo にデコードして numpy 配列で返す。"""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(sr),
                        "-f", "f32le", "-"], capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.float32)
    return a[: (len(a) // 2) * 2].reshape(-1, 2)


def ebur128(path):
    """ffmpeg ebur128 で integrated LUFS と true peak を取る。"""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path,
                        "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    txt = r.stderr
    # ebur128 は 400ms ごとの中間値を出すので「最後の」Integrated loudness / True peak を取る
    il = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", txt)
    pk = re.findall(r"Peak:\s*(-?[\d.]+)\s*dBFS", txt)
    lufs = float(il[-1]) if il else None
    tp = float(pk[-1]) if pk else None
    return lufs, tp


def spectrum(x, sr=48000):
    """スペクトル重心（Hz）と平坦度（0-1）。"""
    if len(x) < 2048:
        return None, None
    n = 2048
    hop = max(1, len(x) // 64)
    cen, fl = [], []
    w = np.hanning(n)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    for i in range(0, len(x) - n, hop):
        seg = x[i:i + n].mean(axis=1) * w
        mag = np.abs(np.fft.rfft(seg)) + 1e-12
        cen.append(float((mag * freqs).sum() / mag.sum()))
        fl.append(float(np.exp(np.mean(np.log(mag))) / np.mean(mag)))
    return (float(np.mean(cen)), float(np.mean(fl))) if cen else (None, None)


def analyse(path, loop=False):
    a = decode(path)
    if a.size == 0:
        return {"error": "decode failed"}
    sr = 48000
    dur = ffprobe_dur(path) or (len(a) / sr)
    lufs, tp = ebur128(path)
    peak = float(np.abs(a).max()) if a.size else 0.0
    clip = int((np.abs(a) >= 0.999).sum())
    dc = float(np.abs(a.mean(axis=0)).max())
    rms = float(np.sqrt((a ** 2).mean()))
    rms_db = 20 * np.log10(max(rms, 1e-9))
    cen, flat = spectrum(a, sr)
    # 無音率（20ms 窓の RMS が -60 dBFS 未満）
    w = int(0.02 * sr)
    if len(a) >= w:
        fr = a[: (len(a) // w) * w].reshape(-1, w, 2)
        r = np.sqrt((fr ** 2).mean(axis=(1, 2)))
        sil = float((r < 1e-3).mean())
    else:
        sil = None
    out = {"dur": round(dur, 3), "sr": sr, "lufs": lufs, "tp_db": tp,
           "peak": round(peak, 4), "clip": clip, "dc": round(dc, 5),
           "rms_db": round(rms_db, 2), "centroid": None if cen is None else round(cen, 1),
           "flatness": None if flat is None else round(flat, 4),
           "silence_ratio": None if sil is None else round(sil, 3)}
    if loop and len(a) > sr // 10:
        n = int(0.05 * sr)
        head, tail = a[:n], a[-n:]
        r1 = np.sqrt((head ** 2).mean())
        r2 = np.sqrt((tail ** 2).mean())
        out["seam_rms_db"] = round(float(abs(20 * np.log10(max(r1, 1e-9)) - 20 * np.log10(max(r2, 1e-9)))), 2)
        h = head.mean(axis=1) - head.mean()
        t = tail.mean(axis=1) - tail.mean()
        den = (np.linalg.norm(h) * np.linalg.norm(t)) or 1e-9
        out["seam_corr"] = round(float(np.dot(h, t) / den), 3)
    return out


def verdict(m, target_lufs=(-24.0, -14.0), tp_max=-1.0, loop=False):
    """A1 の合格判定（doc: §3-3）。"""
    fails = []
    if m.get("lufs") is None or not (target_lufs[0] <= m["lufs"] <= target_lufs[1]):
        fails.append("lufs")
    if m.get("tp_db") is not None and m["tp_db"] > tp_max:
        fails.append("tp")
    if m.get("clip", 0) > 0:
        fails.append("clip")
    if m.get("dc", 0) > 0.01:
        fails.append("dc")
    if loop:
        if m.get("seam_rms_db") is None or m["seam_rms_db"] > 3.0:
            fails.append("seam_rms")
        if m.get("seam_corr") is not None and m["seam_corr"] < 0.5:
            fails.append("seam_corr")
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--glob", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--loop", action="store_true")
    args = ap.parse_args()
    files = list(args.files)
    if args.glob:
        files += sorted(glob.glob(args.glob))
    res = {}
    for f in files:
        m = analyse(f, loop=args.loop)
        if "error" not in m:
            m["a1_fails"] = verdict(m, loop=args.loop)
            m["a1_pass"] = not m["a1_fails"]
        res[os.path.basename(f)] = m
        print(f"{os.path.basename(f):34s} {m.get('dur')}s LUFS={m.get('lufs')} TP={m.get('tp_db')} "
              f"clip={m.get('clip')} cent={m.get('centroid')} -> {'PASS' if m.get('a1_pass') else m.get('a1_fails')}")
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        json.dump(res, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("wrote", args.out)


if __name__ == "__main__":
    main()
