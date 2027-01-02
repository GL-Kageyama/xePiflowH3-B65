#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MV 用: 連結クリップ映像を解析して「カット割りのリズム」を数値化する。

usage: python3 scripts/mv_analyze.py <video.mp4> [--out results/mv_analysis.json] [--verbose]
出力: {duration, fps, n_cuts, cuts:[t...], shot_durs:[...], shot_mean, shot_median,
       energy_curve:[...], bpm_candidates:[{bpm, grid, align, n}], best_bpm, sections}
"""
import argparse
import json
import os
import subprocess

import numpy as np

W, H = 160, 90
FPS = 12  # 解析用に 12fps へ落とす


def decode(path):
    """軽量デコード（4fps / 64x36 のグレースケール）でエネルギー用のフレーム列を得る。"""
    w, h = 64, 36
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-an", "-sn", "-dn",
                        "-vf", f"fps=4,scale={w}:{h}", "-pix_fmt", "gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(a) // (w * h)
    return a[: n * w * h].reshape(n, h, w).astype(np.float32) / 255.0


def scene_cuts(path, thr=0.30):
    """ffmpeg の scene detect でカット時刻を取る（高速・1 パス）。"""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-an", "-sn", "-dn",
                        "-vf", f"select='gt(scene,{thr})',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True)
    times = []
    for line in r.stderr.splitlines():
        if "pts_time:" in line and "showinfo" in line:
            try:
                t = float(line.split("pts_time:")[1].split()[0])
                times.append(round(t, 2))
            except Exception:
                pass
    return times


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,codec_name", "-of", "json", path],
                       capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    dur = float((d.get("format") or {}).get("duration") or 0)
    streams = [s.get("codec_type") for s in (d.get("streams") or [])]
    return dur, streams


def detect_cuts(frames, thr_factor=3.0, min_gap=0.35):
    """フレーム間差分のスパイクでカットを検出。"""
    if len(frames) < 3:
        return []
    diff = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2))
    med = np.median(diff)
    mad = np.median(np.abs(diff - med)) + 1e-6
    thr = med + thr_factor * mad * 1.4826
    thr = max(thr, med * 2.2)
    cand = [i + 1 for i in range(len(diff)) if diff[i] > thr]
    cuts = []
    for c in cand:
        if not cuts or (c - cuts[-1]) / FPS >= min_gap:
            cuts.append(c)
        elif diff[c - 1] > diff[cuts[-1] - 1]:
            cuts[-1] = c
    return [round(c / FPS, 2) for c in cuts], diff


def align_score(cuts, dur, bpm):
    """カットがビートグリッド（1/2 ビート単位も可）に乗る割合。"""
    grid = 60.0 / bpm
    if not cuts:
        return 0.0, 0
    n = 0
    for t in cuts:
        r = (t % (grid / 2)) / (grid / 2)
        r = min(r, 1 - r)
        if r * (grid / 2) <= 0.08:
            n += 1
    return n / len(cuts), n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", default=None)
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    dur, streams = probe(a.video)
    cuts = scene_cuts(a.video, 0.30)
    frames = decode(a.video)
    diff = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2)) if len(frames) > 2 else np.zeros(1)
    FPS_E = 4
    shot = [round(cuts[0], 2)] + [round(b - a2, 2) for a2, b in zip(cuts, cuts[1:])]
    shot.append(round(dur - cuts[-1], 2) if cuts else round(dur, 2))
    # 候補 BPM: サンプルの平均ショット長から逆算（1 カット=1/2/4 拍）
    mean_shot = float(np.mean([s for s in shot if 0.3 < s < 12])) if shot else 2.5
    cands = []
    for base in (60.0 / mean_shot, 120.0 / mean_shot, 30.0 / mean_shot, 240.0 / mean_shot):
        for mult in (0.5, 1.0, 1.5, 2.0):
            bpm = base * mult
            if 70 <= bpm <= 180:
                bpm = round(bpm * 2) / 2
                al, n = align_score(cuts, dur, bpm)
                cands.append({"bpm": bpm, "align": round(al, 3), "n_on_grid": n})
    # 重複除去して並べ替え
    best = {}
    for c in cands:
        k = c["bpm"]
        if k not in best or c["align"] > best[k]["align"]:
            best[k] = c
    cands = sorted(best.values(), key=lambda x: (-x["align"], abs(x["bpm"] - 130)))[:10]
    # エネルギーの時間変化（1 秒ごとの平均差分）
    sec = 4
    energy = [round(float(diff[i:i + sec].mean()), 4) for i in range(0, len(diff) - sec, sec)]
    res = {"video": a.video, "duration": round(dur, 2), "streams": streams, "fps_analysis": FPS,
           "n_cuts": len(cuts), "cuts": cuts, "shot_durs": shot,
           "shot_mean": round(mean_shot, 2), "shot_median": round(float(np.median(shot)), 2),
           "energy_curve_1s": energy, "bpm_candidates": cands,
           "best_bpm": cands[0]["bpm"] if cands else None,
           "best_align": cands[0]["align"] if cands else None}
    if a.out:
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k not in ("cuts", "energy_curve_1s")},
                     ensure_ascii=False, indent=1)[:1800])
    if a.verbose:
        print("cuts:", cuts)


if __name__ == "__main__":
    main()
