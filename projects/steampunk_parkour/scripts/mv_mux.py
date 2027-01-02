#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MV 用: 生成音楽の拍位相を映像カットの位相に合わせてから mux する。

usage: python3 scripts/mv_mux.py --match results/mv_match_mv_b.json --video <video.mp4> --out audio/v7/mv_video_with_music.mp4
"""
import argparse
import json
import os
import subprocess

import numpy as np

SR = 48000


def load_audio(path, sr=SR):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32)


def onset_env(x, sr=SR, hop=480, n_fft=1024):
    frames = 1 + max(0, (len(x) - n_fft)) // hop
    prev, env = None, np.zeros(max(frames, 1))
    w = np.hanning(n_fft)
    for i in range(frames):
        seg = np.abs(np.fft.rfft(x[i * hop:i * hop + n_fft] * w))
        if prev is not None:
            env[i] = np.maximum(seg - prev, 0).sum()
        prev = seg
    return env, hop / sr


def beat_phase(x, bpm):
    env, dt = onset_env(x)
    beat = 60.0 / bpm
    best = (-1, 0.0)
    for ph in np.arange(0.0, beat, 0.005):
        idx = [int(((ph + k * beat) / dt)) for k in range(int((len(x) / SR) / beat))]
        idx = [i for i in idx if i < len(env)]
        if not idx:
            continue
        s = float(np.mean([env[i] for i in idx]))
        if s > best[0]:
            best = (s, float(ph))
    return best[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--match", required=True)
    ap.add_argument("--video", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lufs", type=float, default=-14.0)
    a = ap.parse_args()
    m = json.load(open(a.match, encoding="utf-8"))
    bpm = m["bpm"]
    beat = 60.0 / bpm
    cut_phase = m.get("phase_sec", 0.0)
    music_phase = beat_phase(load_audio(m["file"]), bpm)
    delta = (cut_phase - music_phase) % beat
    print(f"bpm {bpm} beat {beat:.4f}s cut_phase {cut_phase:.3f} music_phase {music_phase:.3f} -> shift {delta:.3f}s")
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    # 音声を delta 遅らせ（頭に無音）、尺は映像に合わせる
    af = (f"adelay={int(delta * 1000)}:all=1,atrim=0:{m['video_duration']:.3f},"
          f"loudnorm=I={a.lufs}:TP=-1.5:LRA=11,aresample=48000")
    tmp = "/tmp/mv_audio.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", m["file"], "-af", af, "-ac", "2",
                    "-c:a", "pcm_s24le", tmp], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-i", tmp,
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", a.out], check=True)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
