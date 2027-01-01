#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6.1 A6 迫力指標: crest / LRA / 低域比率 / トランジェント密度 / エンベロープ変動 / ステレオ幅 / ピーク密度
＋ 総合「迫力スコア（Impact 0-100）」。

usage: python3 scripts/a6_impact.py <file...> [--glob PATTERN] [--out results/v6_impact_x.json]
（wav / mp4 どちらも可。ffmpeg でデコード）
"""
import argparse
import glob
import json
import os
import re
import subprocess

import numpy as np

SR = 48000


def decode(path, t=None):
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if t:
        cmd += ["-t", str(t)]
    cmd += ["-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.float32)
    return a[: (len(a) // 2) * 2].reshape(-1, 2)


def ebur_stats(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-filter_complex",
                        "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    txt = r.stderr
    lufs = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", txt)
    lra = re.findall(r"LRA:\s*(-?[\d.]+)\s*LU", txt)
    tp = re.findall(r"Peak:\s*(-?[\d.]+)\s*dBFS", txt)
    return (float(lufs[-1]) if lufs else None,
            float(lra[-1]) if lra else None,
            float(tp[-1]) if tp else None)


def metrics(x):
    if x.size == 0:
        return {}
    mono = x.mean(axis=1)
    peak = float(np.abs(x).max())
    rms = float(np.sqrt((x ** 2).mean()))
    crest = 20 * np.log10(max(peak, 1e-9) / max(rms, 1e-9))
    # 低域比率（<120Hz）
    n = len(mono)
    if n > 4096:
        S = np.abs(np.fft.rfft(mono[: min(n, SR * 30)])) ** 2
        f = np.fft.rfftfreq(min(n, SR * 30), 1 / SR)
        low = float(S[f < 120].sum() / (S.sum() + 1e-12))
        high = float(S[f > 4000].sum() / (S.sum() + 1e-12))
    else:
        low = high = None
    # トランジェント密度（スペクトルフラックスのピーク）
    hop, win = 512, 1024
    frames = 1 + (len(mono) - win) // hop
    flux = np.zeros(max(frames, 1))
    if frames > 2:
        w = np.hanning(win)
        prev = None
        for i in range(frames):
            seg = np.abs(np.fft.rfft(mono[i * hop:i * hop + win] * w))
            if prev is not None:
                flux[i] = np.maximum(seg - prev, 0).sum()
            prev = seg
        fl = flux[1:]
        thr = fl.mean() + 1.2 * fl.std()
        onsets = int(np.sum((fl[1:-1] > fl[:-2]) & (fl[1:-1] > fl[2:]) & (fl[1:-1] > thr)))
        dur = len(mono) / SR
        onset_rate = onsets / max(dur, 1e-6)
    else:
        onset_rate = 0.0
    # エンベロープ変動（20ms RMS の dB 標準偏差）
    w20 = int(0.02 * SR)
    if len(mono) >= w20:
        fr = mono[: (len(mono) // w20) * w20].reshape(-1, w20)
        r = np.sqrt((fr ** 2).mean(axis=1)) + 1e-9
        env_std = float(np.std(20 * np.log10(r)))
    else:
        env_std = None
    # ステレオ幅（side/mid 比）
    mid = (x[:, 0] + x[:, 1]) / 2
    side = (x[:, 0] - x[:, 1]) / 2
    width = float(np.sqrt((side ** 2).mean()) / (np.sqrt((mid ** 2).mean()) + 1e-12))
    # ピーク密度（-3 dBFS 超の標本率）
    peak_density = float((np.abs(x) > 0.7079).mean())
    return {"crest_db": round(crest, 2), "low_ratio": None if low is None else round(low, 4),
            "high_ratio": None if high is None else round(high, 4),
            "onset_rate": round(float(onset_rate), 2), "env_std_db": None if env_std is None else round(env_std, 2),
            "width": round(width, 3), "peak_density": round(peak_density, 5),
            "rms_db": round(20 * np.log10(max(rms, 1e-9)), 2)}


W = {"crest_db": 0.20, "lra": 0.15, "low_ratio": 0.20, "onset_rate": 0.15,
     "env_std_db": 0.15, "width": 0.10, "peak_density": 0.05}
SCALE = {"crest_db": 20.0, "lra": 20.0, "low_ratio": 0.45, "onset_rate": 6.0,
         "env_std_db": 10.0, "width": 0.8, "peak_density": 0.05}


def score(m):
    def n(k):
        v = m.get(k)
        if v is None:
            return 0.0
        return float(min(1.0, max(0.0, v / SCALE[k])))
    s = sum(W[k] * n(k) for k in W)
    return round(100 * s, 1)


def analyse(path, t=None):
    x = decode(path, t)
    m = metrics(x)
    if not m:
        return {"error": "decode failed"}
    lufs, lra, tp = ebur_stats(path)
    m["lufs"] = lufs
    m["lra"] = lra
    m["tp_db"] = tp
    m["impact"] = score(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--glob", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--trim", type=float, default=None, help="長い動画は冒頭 N 秒だけ測る")
    a = ap.parse_args()
    files = list(a.files) + (sorted(glob.glob(a.glob)) if a.glob else [])
    res = {}
    for f in files:
        m = analyse(f, a.trim)
        res[os.path.basename(f)] = m
        print(f"{os.path.basename(f):28s} impact={m.get('impact'):5} crest={m.get('crest_db')} "
              f"lra={m.get('lra')} low={m.get('low_ratio')} onset={m.get('onset_rate')} "
              f"env={m.get('env_std_db')} width={m.get('width')} lufs={m.get('lufs')}")
    if a.out:
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("wrote", a.out)


if __name__ == "__main__":
    main()
