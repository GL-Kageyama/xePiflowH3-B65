#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6.2 BGM: v6.1 の反省（低域過多・クレスト低下・幅不足）を修正した迫力版 BGM。

- 低域を絞る（kick hp 45 / bass hp 50・ゲイン減）→ low_ratio ~0.35-0.5
- 8 小節の「山」構造（0-5: 抑え / 6-7: ドロップ）＋リバーススウェル → LRA・crest 上昇
- パッド/アルペジオを Haas で広げる → width 上昇
usage: python3 scripts/a6_bgm3.py --out audio/v6/gen_loop_v62
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a6_synth import SR, w_noise, pink, bp, lp, hp, env, adsr, reverb, stereo, save, tone, fade_loop, midi_hz  # noqa: E402
from a6_synth2 import sat, riser, delayed, kick, taiko, snare, hat  # noqa: E402

CH = {"calm": [(45, 57, 60, 64), (41, 53, 57, 60), (36, 48, 52, 55), (43, 55, 59, 62)],
      "chase": [(38, 50, 53, 57), (34, 46, 50, 53), (29, 41, 45, 48), (36, 48, 52, 55)],
      "climax": [(40, 52, 55, 59), (36, 48, 52, 55), (31, 43, 47, 50), (38, 50, 54, 57)],
      "end": [(41, 53, 57, 60), (33, 45, 48, 52), (43, 55, 59, 62), (36, 48, 52, 55)]}
BPM = {"calm": 92, "chase": 132, "climax": 156, "end": 76}
BARS = {"calm": 16, "chase": 16, "climax": 16, "end": 16}
INTENS = [0.62, 0.70, 0.85, 0.95, 0.80, 1.00, 1.35, 1.45]   # 8 小節の強弱（山を作る）


def bgm3(mood):
    beat = 60.0 / BPM[mood]
    bar = beat * 4
    n = int(bar * BARS[mood] * SR)
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)
    duck = np.zeros(n, dtype=np.float32)

    def add(t0, sig, gain=1.0, pan=0.0, dk=False, delay_ms=0.0):
        i = int(t0 * SR)
        if i >= n:
            return
        m = min(len(sig), n - i)
        s = sig[:m] * gain
        gl, gr = (1 - max(0.0, pan)) ** 0.5, (1 + min(0.0, pan)) ** 0.5
        L[i:i + m] += s * gl
        R[i:i + m] += s * gr
        if delay_ms:
            d = int(delay_ms / 1000 * SR)
            if i + d < n:
                mm = min(m, n - (i + d))
                # Haas: 片側だけ遅らせて広げる
                if pan >= 0:
                    L[i + d:i + d + mm] += s[:mm] * gl * 0.8
                else:
                    R[i + d:i + d + mm] += s[:mm] * gr * 0.8
        if dk:
            d2 = np.exp(-np.linspace(0, 6, min(m, int(0.28 * SR)))).astype(np.float32)
            e = min(n, i + len(d2))
            duck[i:e] = np.maximum(duck[i:e], d2[: e - i])

    K, T, S, H = kick(), taiko(), snare(), hat()
    K = hp(K, 45) * 0.6
    T = hp(T, 50) * 0.6
    for b in range(BARS[mood]):
        ch = CH[mood][b % 4]
        t0 = b * bar
        g = INTENS[b % 8]
        for k, mn in enumerate(ch[1:]):                                # pad（Haas で広げる）
            seg = tone(midi_hz(mn), int(bar * SR), "saw")
            seg = lp(seg, 2000 if mood in ("chase", "climax") else 1200) * adsr(len(seg), 0.12, 0.15, 0.85, 0.2)
            add(t0, seg, 0.10 * g, (-0.55, 0.0, 0.55)[k % 3], delay_ms=14.0)
        root = midi_hz(ch[0])                                          # bass（低域を絞る）
        if mood == "chase":
            m = int(beat / 2 * SR * 0.9)
            for e in range(8):
                add(t0 + e * beat / 2, hp(lp(sat(tone(root, m, "saw") * env(m, 0.008, 0.3, 3.2), 1.6), 520), 50),
                    0.30 * g)
        elif mood == "climax":
            m = int(beat * 0.9 * SR)
            for e in range(4):
                add(t0 + e * beat, hp(lp(sat(tone(root, m, "saw") * env(m, 0.008, 0.34, 2.8), 1.8), 600), 50),
                    0.32 * g)
        else:
            m = int(bar * SR)
            add(t0, hp(lp(tone(root, m, "tri") * adsr(m, 0.05, 0.2, 0.9, 0.2), 220), 50), 0.26 * g)
        # アルペジオ（Haas で広げる）
        if mood in ("calm", "end"):
            m = int(beat / 2 * SR * 0.8)
            for e in range(8):
                seg = tone(midi_hz(ch[1 + (e % 3)] + 12), m, "tri") * env(m, 0.004, 0.22, 3.0)
                add(t0 + e * beat / 2, reverb(seg, 0.45, 1.2, 40 + e), 0.14 * g, 0.35 if e % 2 else -0.35,
                    delay_ms=11.0)
        else:
            m = int(beat / 4 * SR * 0.65)
            for e in range(16):
                seg = lp(tone(midi_hz(ch[1 + (e % 3)] + 12), m, "saw") * env(m, 0.004, 0.18, 3.4), 4500)
                add(t0 + e * beat / 4, sat(seg, 1.3), 0.085 * g, 0.4 if e % 2 else -0.4, delay_ms=10.0)
        # ドラム
        if mood == "chase":
            for e in range(4):
                add(t0 + e * beat, K, 0.80 * g, 0.0, dk=True)
                add(t0 + e * beat + beat / 2, H, 0.30 * g, 0.35)
            add(t0 + beat * 3.5, S, 0.42 * g)
        elif mood == "climax":
            for e in range(4):
                add(t0 + e * beat, T, 0.72 * g, 0.0, dk=True)
                add(t0 + e * beat, K, 0.55 * g, 0.0, dk=True)
                add(t0 + e * beat + beat / 2, T, 0.42 * g, -0.25)
                add(t0 + e * beat + beat / 4, H, 0.34 * g, 0.4)
                add(t0 + e * beat + 3 * beat / 4, H, 0.30 * g, -0.4)
            if b % 2 == 1:
                add(t0 + beat * 3.5, S, 0.5 * g)
        else:
            add(t0, K, 0.40 * g, 0.0, dk=True)
            for e in range(4):
                add(t0 + e * beat, H, 0.10 * g, 0.25 if e % 2 else -0.25)
        if (b % 8) == 6:
            add(t0, riser(bar * 0.98, 250, 7000, 0.42 * g), 0.6)
        if (b % 8) == 7:
            add(t0 + beat * 2, riser(bar * 0.5, 400, 9000, 0.5 * g), 0.7)
    duckg = 1 - 0.40 * duck
    L *= duckg
    R *= duckg
    L, R = hp(L, 35), hp(R, 35)
    return stereo(fade_loop(L, 80), fade_loop(R, 80))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    for nm in ("calm", "chase", "climax", "end"):
        print("bgm", save(os.path.join(a.out, f"bgm_{nm}.wav"), bgm3(nm)), flush=True)


if __name__ == "__main__":
    main()
