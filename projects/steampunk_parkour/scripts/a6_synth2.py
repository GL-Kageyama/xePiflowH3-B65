#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6.1 迫力強化版（手続き合成）: サブベース・プレスウェル・サチュレーション・太鼓/スネア・ライザー・サイドチェイン。

usage: python3 scripts/a6_synth2.py --out audio/v6/gen_loop_v61 [--only sfx|amb|bgm]
出力: <out>/sfx_*.wav, amb_*.wav, bgm_*.wav（48kHz/24bit/stereo）
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a6_synth import (SR, RNG, w_noise, pink, bp, lp, hp, env, adsr, reverb, stereo,  # noqa: E402
                      norm, save, tone, fade_loop, midi_hz)


def sat(x, drive=3.0):
    return (np.tanh(drive * x) / np.tanh(drive)).astype(np.float32)


def subdrop(dur=1.2, f0=80.0, f1=30.0, g=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-3.0 * t)
    x = (np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.55, 2.2)).astype(np.float32)
    return (x * g).astype(np.float32)


def riser(dur=1.0, f0=250.0, f1=6000.0, g=1.0):
    """逆回転スウェル＋音程が上がるライザー。"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    p = (t / dur) ** 2.2
    fc = f0 + (f1 - f0) * p
    ns = pink(n)
    y = np.zeros(n, dtype=np.float32)
    blk = 256
    for k in range(0, n - blk, blk):
        c = float(fc[k])
        y[k:k + blk] = bp(ns[k:k + blk], max(60.0, c * 0.6), min(SR / 2 - 200, c * 1.8))
    tone_up = np.sin(2 * np.pi * np.cumsum(80 + 700 * p) / SR).astype(np.float32) * 0.25
    amp = (t / dur) ** 1.8
    return ((y + tone_up) * amp * g).astype(np.float32)


def haas(x, ms=14.0):
    d = int(ms / 1000 * SR)
    y = np.zeros_like(x)
    y[d:] = x[:-d]
    return y


def widen(x):
    """L/R に短い遅延（Haas）を入れて広げる。"""
    return np.stack([x, haas(x, 12.0)], axis=1).astype(np.float32)


def pad(x, total_s):
    n = int(total_s * SR)
    if len(x) >= n:
        return x[:n]
    return np.concatenate([x, np.zeros(n - len(x), dtype=np.float32)])


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n, dtype=np.float32)
    for p in parts:
        out[: len(p)] += p
    return out


def delayed(x, t_s):
    d = int(t_s * SR)
    return np.concatenate([np.zeros(d, dtype=np.float32), x]).astype(np.float32)


# ---------------- SFX v6.1（プレスウェル → ヒット → サブドロップ＋余韻） ----------------
def sfx2(name):
    if name == "boot_slam":
        n = int(2.4 * SR)
        hit = np.zeros(n, dtype=np.float32)
        m = int(0.35 * SR)
        t = np.arange(m) / SR
        th = (np.sin(2 * np.pi * (140 * np.exp(-9 * t) + 48) * t) * env(m, 0.001, 0.16, 2.4)).astype(np.float32)
        ns = bp(w_noise(m), 250, 7000) * env(m, 0.001, 0.05, 4.5)
        hit[:m] = sat((th + ns * 0.8) * 1.6, 2.5)
        x = mix(riser(0.55, 300, 5000, 0.55), delayed(hit, 0.55), subdrop(1.3, 95, 32, 1.2))
        return widen(reverb(x, 0.35, 1.4, 3))
    if name == "impact_boom":
        n = int(3.2 * SR)
        m = int(0.6 * SR)
        t = np.arange(m) / SR
        body = (np.sin(2 * np.pi * (120 * np.exp(-4 * t) + 34) * t) * env(m, 0.001, 0.4, 2.0)).astype(np.float32)
        ns = lp(w_noise(m), 3000) * env(m, 0.001, 0.25, 3.0)
        hit = sat(body * 1.5 + ns * 0.6, 3.0)
        x = mix(riser(0.7, 200, 7000, 0.5), delayed(hit, 0.7), subdrop(2.2, 80, 26, 1.3),
                delayed(subdrop(1.8, 60, 24, 0.7), 0.16))
        return widen(reverb(x, 0.45, 2.2, 5))
    if name == "metal_impact":
        n = int(2.6 * SR)
        x = np.zeros(n, dtype=np.float32)
        for i, p in enumerate([180, 270, 430, 690, 1020, 1560, 2300]):
            x += tone(p, n, "sine") * env(n, 0.001, 0.35 / (i + 1), 3.2) * (0.9 / (i + 1))
        x += bp(w_noise(n), 350, 8000) * env(n, 0.001, 0.04, 4.5)
        x = mix(riser(0.35, 400, 6000, 0.35), delayed(sat(x * 1.4, 2.2), 0.35), subdrop(1.2, 90, 30, 1.0))
        return widen(reverb(x, 0.4, 1.6, 5))
    if name == "metal_creak":
        n = int(2.8 * SR)
        t = np.arange(n) / SR
        f = 180 + 110 * np.sin(2 * np.pi * 0.6 * t) + 55 * np.sin(2 * np.pi * 2.1 * t)
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = (np.sin(ph) * 0.7 + np.sin(2.01 * ph) * 0.3).astype(np.float32)
        x *= adsr(n, 0.12, 0.2, 0.75, 0.3)
        low = (np.sin(2 * np.pi * 55 * t) * 0.5 * adsr(n, 0.2, 0.2, 0.8, 0.3)).astype(np.float32)
        y = mix(hp(x, 200) * 0.9, lp(low, 160))
        return widen(reverb(sat(y, 1.8), 0.35, 1.8, 4))
    if name == "footsteps":
        n = int(3.0 * SR)
        x = np.zeros(n, dtype=np.float32)
        for k in range(7):
            i = int((0.06 + k * 0.30) * SR)
            m = int(0.22 * SR)
            t = np.arange(m) / SR
            th = (np.sin(2 * np.pi * (110 * np.exp(-14 * t) + 52) * t) * env(m, 0.001, 0.09, 2.6)).astype(np.float32)
            ns = bp(w_noise(m), 200, 3000) * env(m, 0.001, 0.05, 4.0)
            x[i:i + m] += sat((th + ns * 0.6) * (1.2 if k % 2 else 1.0), 2.0)
        return widen(reverb(x, 0.2, 0.9, 9))
    if name == "bell":
        n = int(3.4 * SR)
        x = np.zeros(n, dtype=np.float32)
        for i, (p, d) in enumerate([(990, 1.4), (1320, 2.0), (1980, 1.4), (2640, 1.0),
                                    (3960, 0.7), (5280, 0.5)]):
            x += tone(p, n, "sine") * np.exp(-np.linspace(0, 6 / d, n)).astype(np.float32) * (0.9 / (i + 1))
        x += (np.sin(2 * np.pi * 180 * np.arange(n) / SR) * np.exp(-np.linspace(0, 8, n))).astype(np.float32) * 0.4
        return widen(reverb(x, 0.4, 2.0, 6))
    if name == "orb_hum":
        n = int(4.0 * SR)
        t = np.arange(n) / SR
        base = (np.sin(2 * np.pi * 55 * t) * 0.8 + np.sin(2 * np.pi * 58 * t) * 0.6
                + np.sin(2 * np.pi * 110.5 * t) * 0.35 + np.sin(2 * np.pi * 221 * t) * 0.15).astype(np.float32)
        swell = (0.55 + 0.45 * np.sin(2 * np.pi * 0.5 * t - 1.2)).astype(np.float32)
        x = base * swell * adsr(n, 0.3, 0.1, 0.9, 0.3)
        shim = bp(pink(n), 3000, 9000) * 0.06 * swell
        return widen(sat(x + shim, 1.5))
    if name == "paper_flutter":
        n = int(2.2 * SR)
        x = np.zeros(n, dtype=np.float32)
        for _ in range(60):
            i = int(RNG.uniform(0, n - 2400))
            m = int(RNG.uniform(0.01, 0.05) * SR)
            x[i:i + m] += bp(w_noise(m), 2500, 9000) * env(m, 0.01, 0.3, 3.0) * RNG.uniform(0.2, 0.8)
        x = mix(riser(0.5, 500, 4000, 0.35), delayed(x, 0.5))
        return widen(reverb(x, 0.3, 1.0, 13))
    if name == "steam_hiss":
        n = int(3.0 * SR)
        t = np.arange(n) / SR
        hiss = bp(pink(n), 1500, 10000) * (0.3 + 0.7 * (t / 3.0) ** 1.5).astype(np.float32)
        lowp = lp(pink(n), 200) * 0.9
        x = (hiss * 0.8 + lowp) * adsr(n, 0.2, 0.1, 0.85, 0.3)
        return widen(sat(x, 1.6))
    if name == "steam_jet":
        n = int(2.2 * SR)
        t = np.arange(n) / SR
        car = bp(pink(n), 400, 5000)
        sweep = np.sin(2 * np.pi * np.cumsum(200 + 2200 * np.exp(-4 * t)) / SR).astype(np.float32)
        low = (np.sin(2 * np.pi * np.cumsum(90 * np.exp(-2 * t) + 40) / SR) * 0.8).astype(np.float32)
        x = sat((car * 0.8 + sweep * 0.3 + low) * adsr(n, 0.01, 0.7, 0.15, 0.35), 2.2)
        x = mix(riser(0.25, 500, 5000, 0.4), delayed(x, 0.25))
        return widen(reverb(x, 0.3, 1.2, 2))
    if name == "whoosh":
        n = int(1.5 * SR)
        t = np.arange(n) / SR
        ns = pink(n)
        out = np.zeros(n, dtype=np.float32)
        blk = 512
        for k in range(0, n - blk, blk):
            c = 300 + 6000 * np.exp(-((t[k] - 0.55) ** 2) / 0.015)
            out[k:k + blk] = bp(ns[k:k + blk], max(60.0, c * 0.5), min(SR / 2 - 200, c * 1.7))
        out *= env(n, 0.2, 0.5, 2.0)
        sub = (np.sin(2 * np.pi * np.cumsum(200 * np.exp(-3 * t) + 45) / SR)
               * env(n, 0.25, 0.5, 2.2) * 0.9).astype(np.float32)
        return widen(sat(out * 0.9 + sub, 1.8))
    if name == "wind":
        n = int(4.0 * SR)
        base = lp(pink(n), 500) + lp(pink(n), 120) * 1.2
        lfo = (1 + 0.75 * np.sin(2 * np.pi * 0.18 * np.arange(n) / SR)).astype(np.float32)
        x = base * lfo * adsr(n, 0.25, 0.2, 0.9, 0.3)
        return widen(sat(x, 1.4))
    raise SystemExit("unknown sfx2 " + name)


# ---------------- AMB v6.1 ----------------
def amb2(name):
    if name == "city_steam_hum":
        n = int(24 * SR)
        t = np.arange(n) / SR
        deep = lp(pink(n), 90) * 1.6
        mid = lp(pink(n), 400) * 0.5
        hiss = bp(pink(n), 2500, 9000) * 0.06
        breath = (0.6 + 0.4 * np.sin(2 * np.pi * 0.05 * t)).astype(np.float32)
        x = sat((deep * 1.0 + mid * 0.7 + hiss) * breath, 1.6)
        return stereo(fade_loop(x), fade_loop(np.roll(x, 7000)))
    if name == "distant_bells":
        n = int(24 * SR)
        x = np.zeros(n, dtype=np.float32)
        bell = sfx2("bell")[:, 0]
        for k in range(4):
            i = int((2.0 + k * 5.5) * SR)
            m = min(len(bell), n - i)
            x[i:i + m] += bell[:m] * (0.5 - 0.08 * k)
        deep = lp(pink(n), 110) * 0.7
        x = sat(x + deep * 0.5, 1.4)
        return stereo(reverb(x, 0.55, 3.0, 111), reverb(np.roll(x, 2400), 0.55, 3.0, 112))
    if name == "night_air":
        n = int(24 * SR)
        t = np.arange(n) / SR
        deep = lp(pink(n), 100) * 1.2
        air = hp(lp(pink(n), 1500), 300) * 0.12
        breath = (0.55 + 0.45 * np.sin(2 * np.pi * 0.03 * t + 1.0)).astype(np.float32)
        x = sat((deep + air) * breath, 1.3)
        return stereo(fade_loop(x), fade_loop(np.roll(x, 14000)))
    raise SystemExit("unknown amb2 " + name)


# ---------------- BGM v6.1（キック・太鼓・スネア・ライザー・歪みベース・サイドチェイン） ----------------
CHORDS2 = {"calm": [(45, 57, 60, 64), (41, 53, 57, 60), (36, 48, 52, 55), (43, 55, 59, 62)],
           "chase": [(38, 50, 53, 57), (34, 46, 50, 53), (29, 41, 45, 48), (36, 48, 52, 55)],
           "climax": [(40, 52, 55, 59), (36, 48, 52, 55), (31, 43, 47, 50), (38, 50, 54, 57)],
           "end": [(41, 53, 57, 60), (33, 45, 48, 52), (43, 55, 59, 62), (36, 48, 52, 55)]}
BPM2 = {"calm": 92, "chase": 132, "climax": 156, "end": 76}
BARS2 = {"calm": 12, "chase": 16, "climax": 16, "end": 12}


def kick():
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    f = 46 + 120 * np.exp(-22 * t)
    x = (np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.22, 2.6)).astype(np.float32)
    click = bp(w_noise(n), 1500, 6000) * env(n, 0.0005, 0.02, 5.0) * 0.35
    return sat((x + click) * 1.8, 2.2)


def taiko():
    n = int(0.7 * SR)
    t = np.arange(n) / SR
    body = (np.sin(2 * np.pi * np.cumsum(70 + 60 * np.exp(-10 * t)) / SR)
            * env(n, 0.002, 0.35, 2.0)).astype(np.float32)
    ns = bp(w_noise(n), 300, 2500) * env(n, 0.001, 0.12, 3.0) * 0.5
    return sat((body + ns) * 1.6, 2.0)


def snare():
    n = int(0.25 * SR)
    return sat(bp(w_noise(n), 1200, 6000) * env(n, 0.001, 0.09, 3.5) * 1.2, 2.0)


def hat():
    n = int(0.09 * SR)
    return (hp(w_noise(n), 7000) * env(n, 0.001, 0.05, 4.0) * 0.5).astype(np.float32)


def bgm2(mood):
    beat = 60.0 / BPM2[mood]
    bar = beat * 4
    n = int(bar * BARS2[mood] * SR)
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)
    duck_t = np.zeros(n, dtype=np.float32)

    def add(start_s, sig, gain=1.0, pan=0.0, duck=False):
        i = int(start_s * SR)
        if i >= n:
            return
        m = min(len(sig), n - i)
        s = sig[:m] * gain
        L[i:i + m] += s * (1 - max(0.0, pan)) ** 0.5
        R[i:i + m] += s * (1 + min(0.0, pan)) ** 0.5
        if duck:
            d = np.exp(-np.linspace(0, 6, min(m, int(0.3 * SR)))).astype(np.float32)
            e = min(n, i + len(d))
            duck_t[i:e] = np.maximum(duck_t[i:e], d[: e - i])

    K, T, S, H = kick(), taiko(), snare(), hat()
    for b in range(BARS2[mood]):
        ch = CHORDS2[mood][b % 4]
        t0 = b * bar
        build = (b % 8) >= 6
        for k, mn in enumerate(ch[1:]):
            seg = tone(midi_hz(mn), int(bar * SR), "saw")
            seg = lp(seg, 2600 if mood in ("chase", "climax") else 1400) * adsr(len(seg), 0.12, 0.15, 0.85, 0.2)
            add(t0, seg, 0.09, (-0.5, 0.0, 0.5)[k % 3])
        root = midi_hz(ch[0])
        if mood == "chase":
            m = int(beat / 2 * SR * 0.9)
            for e in range(8):
                add(t0 + e * beat / 2, lp(sat(tone(root, m, "saw") * env(m, 0.008, 0.35, 3), 2.4), 600), 0.42)
        elif mood == "climax":
            m = int(beat * 0.9 * SR)
            for e in range(4):
                add(t0 + e * beat, lp(sat(tone(root, m, "saw") * env(m, 0.008, 0.4, 2.6), 2.6), 700), 0.46)
        else:
            m = int(bar * SR)
            add(t0, lp(tone(root, m, "tri") * adsr(m, 0.05, 0.2, 0.9, 0.2), 250), 0.34)
        # アルペジオ
        if mood in ("calm", "end"):
            m = int(beat / 2 * SR * 0.8)
            for e in range(8):
                seg = tone(midi_hz(ch[1 + (e % 3)] + 12), m, "tri") * env(m, 0.004, 0.22, 3.0)
                add(t0 + e * beat / 2, reverb(seg, 0.45, 1.2, 30 + e), 0.15, 0.25 if e % 2 else -0.25)
        else:
            m = int(beat / 4 * SR * 0.65)
            for e in range(16):
                seg = lp(tone(midi_hz(ch[1 + (e % 3)] + 12), m, "saw") * env(m, 0.004, 0.18, 3.4), 4200)
                add(t0 + e * beat / 4, sat(seg, 1.6), 0.10, 0.35 if e % 2 else -0.35)
        # ドラム
        if mood == "chase":
            for e in range(4):
                add(t0 + e * beat, K, 0.85, 0.0, duck=True)
                add(t0 + e * beat + beat / 2, H, 0.28, 0.3)
            add(t0 + beat * 3.5, S, 0.5)
        elif mood == "climax":
            for e in range(4):
                add(t0 + e * beat, T, 0.7, 0.0, duck=True)
                add(t0 + e * beat, K, 0.6, 0.0, duck=True)
                add(t0 + e * beat + beat / 2, T, 0.45, -0.2)
                add(t0 + e * beat + beat / 4, H, 0.35, 0.35)
                add(t0 + e * beat + 3 * beat / 4, H, 0.30, -0.35)
            if b % 2 == 1:
                add(t0 + beat * 3.5, S, 0.55)
        elif mood in ("calm", "end"):
            if b % 2 == 0:
                add(t0, K, 0.45, 0.0, duck=True)
        if build:
            add(t0, riser(bar * 0.98, 200, 7000, 0.35), 0.5)
    # サイドチェイン（パッド・アルペジオを少し沈ませる）
    g = 1 - 0.45 * duck_t
    L *= g
    R *= g
    return stereo(fade_loop(L, 80), fade_loop(R, 80))


SFX_NAMES = ["steam_hiss", "steam_jet", "wind", "footsteps", "boot_slam", "metal_creak",
             "metal_impact", "bell", "orb_hum", "whoosh", "impact_boom", "paper_flutter"]
AMB_NAMES = ["city_steam_hum", "distant_bells", "night_air"]
BGM_NAMES = ["calm", "chase", "climax", "end"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    todo = a.only.split(",") if a.only else ["sfx", "amb", "bgm"]
    if "sfx" in todo:
        for nm in SFX_NAMES:
            print("sfx", save(os.path.join(a.out, f"sfx_{nm}.wav"), sfx2(nm)), flush=True)
    if "amb" in todo:
        for nm in AMB_NAMES:
            print("amb", save(os.path.join(a.out, f"amb_{nm}.wav"), amb2(nm)), flush=True)
    if "bgm" in todo:
        for nm in BGM_NAMES:
            print("bgm", save(os.path.join(a.out, f"bgm_{nm}.wav"), bgm2(nm)), flush=True)


if __name__ == "__main__":
    main()
