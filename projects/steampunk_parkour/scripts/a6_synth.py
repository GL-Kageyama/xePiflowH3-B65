#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6 保険エンジン（手続き合成）: SFX 12 種 / AMB 3 種 / BGM 4 ムード を numpy+scipy で生成。

usage: python3 scripts/a6_synth.py --out audio/v6/gen_loop [--only sfx|amb|bgm]
出力: <out>/sfx_*.wav, amb_*.wav, bgm_*.wav  （48kHz / 24bit / stereo）
"""
import argparse
import os
import subprocess

import numpy as np
from scipy import signal

SR = 48000
RNG = np.random.default_rng(20260102)


def w_noise(n):
    return RNG.standard_normal(n).astype(np.float32)


def pink(n):
    w = w_noise(n)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, w).astype(np.float32)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo / (SR / 2), hi / (SR / 2)], btype="band", output="sos")
    return signal.sosfilt(sos, x)


def lp(x, f, order=2):
    sos = signal.butter(order, f / (SR / 2), btype="low", output="sos")
    return signal.sosfilt(sos, x)


def hp(x, f, order=2):
    sos = signal.butter(order, f / (SR / 2), btype="high", output="sos")
    return signal.sosfilt(sos, x)


def env(n, a=0.01, d=0.2, curve=2.0):
    t = np.linspace(0, 1, n)
    e = np.minimum(t / max(a, 1e-4), 1.0) * np.exp(-curve * t / max(d, 1e-4))
    return e.astype(np.float32)


def adsr(n, a, dec, sus, rel):
    t = np.linspace(0, 1, n)
    e = np.ones_like(t)
    a_i, d_i, r_i = int(a * n), int(dec * n), int(rel * n)
    e[:a_i] = np.linspace(0, 1, a_i)
    if d_i > 0:
        e[a_i:a_i + d_i] = np.linspace(1, sus, d_i)
    e[a_i + d_i:] = sus
    if r_i > 0:
        e[-r_i:] *= np.linspace(1, 0, r_i)
    return e.astype(np.float32)


def reverb(x, room=0.6, decay=1.2, seed=0):
    n = int(decay * SR)
    r = np.random.default_rng(seed)
    ir = r.standard_normal(n).astype(np.float32) * np.exp(-np.linspace(0, 6, n)).astype(np.float32)
    ir = lp(ir, 6000)
    y = signal.fftconvolve(x, ir, mode="full")[: len(x)]
    return (1 - room) * x + room * (y / (np.abs(y).max() + 1e-9) * np.abs(x).max())


def stereo(xl, xr=None):
    if xr is None:
        xr = xl
    n = max(len(xl), len(xr))
    out = np.zeros((n, 2), dtype=np.float32)
    out[: len(xl), 0] = xl
    out[: len(xr), 1] = xr
    return out


def norm(x, peak_db=-3.0):
    p = np.abs(x).max() + 1e-9
    return (x / p * (10 ** (peak_db / 20))).astype(np.float32)


def save(path, x):
    x = norm(np.asarray(x, dtype=np.float32))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2",
                        "-i", "-", "-c:a", "pcm_s24le", path], input=x.astype(np.float32).tobytes())
    if p.returncode != 0:
        raise RuntimeError("ffmpeg encode failed: " + path)
    return path


def tone(freq, n, kind="sine"):
    t = np.arange(n) / SR
    ph = 2 * np.pi * freq * t
    if kind == "saw":
        return (2 * ((ph / (2 * np.pi)) % 1.0) - 1).astype(np.float32)
    if kind == "tri":
        return (2 * np.abs(2 * ((ph / (2 * np.pi)) % 1.0) - 1) - 1).astype(np.float32)
    return np.sin(ph).astype(np.float32)


def fade_loop(x, ms=60):
    n = int(ms / 1000 * SR)
    y = x.copy()
    ramp = np.linspace(0, 1, n, dtype=np.float32)
    y[:n] = y[:n] * ramp + x[-n:] * (1 - ramp)
    return y


# ---------------- SFX 12 ----------------
def sfx(name):
    if name == "steam_hiss":
        n = int(2.4 * SR)
        x = bp(pink(n), 1800, 9000) * adsr(n, 0.25, 0.1, 0.8, 0.35)
        return stereo(x, np.roll(x, 311))
    if name == "steam_jet":
        n = int(1.6 * SR)
        t = np.arange(n) / SR
        car = bp(pink(n), 500, 4000)
        sweep = (np.sin(2 * np.pi * (300 + 1800 * np.exp(-3 * t)) * t) * 0.25).astype(np.float32)
        x = (car * 0.8 + sweep) * adsr(n, 0.02, 0.6, 0.15, 0.4)
        return stereo(reverb(x, 0.25, 0.6, 1), reverb(x, 0.25, 0.6, 2))
    if name == "wind":
        n = int(3.2 * SR)
        base = lp(pink(n), 700)
        lfo = (1 + 0.5 * np.sin(2 * np.pi * 0.24 * np.arange(n) / SR)).astype(np.float32)
        x = base * lfo * adsr(n, 0.2, 0.2, 0.9, 0.3)
        return stereo(x, np.roll(x, 977))
    if name == "footsteps":
        n = int(2.4 * SR)
        x = np.zeros(n, dtype=np.float32)
        for k in range(8):
            i = int((0.1 + k * 0.26) * SR)
            m = int(0.12 * SR)
            x[i:i + m] += bp(w_noise(m), 180, 2200) * env(m, 0.005, 0.06, 3.0) * (0.9 if k % 2 == 0 else 0.7)
        return stereo(x, np.roll(x, 180))
    if name == "boot_slam":
        n = int(0.9 * SR)
        t = np.arange(n) / SR
        th = (np.sin(2 * np.pi * (110 * np.exp(-6 * t) + 45) * t) * env(n, 0.002, 0.12, 2.5)).astype(np.float32)
        ns = bp(w_noise(n), 300, 6000) * env(n, 0.001, 0.05, 4.0)
        return stereo(reverb(th + ns * 0.5, 0.3, 0.5, 3))
    if name == "metal_creak":
        n = int(1.8 * SR)
        t = np.arange(n) / SR
        f = 220 + 90 * np.sin(2 * np.pi * 0.7 * t) + 40 * np.sin(2 * np.pi * 2.3 * t)
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = (np.sin(ph) * 0.6 + np.sin(2.01 * ph) * 0.25 + bp(w_noise(n), 1200, 5000) * 0.15).astype(np.float32)
        x *= adsr(n, 0.15, 0.2, 0.7, 0.3)
        return stereo(reverb(x, 0.3, 0.8, 4), np.roll(x, 240))
    if name == "metal_impact":
        n = int(1.6 * SR)
        x = np.zeros(n, dtype=np.float32)
        for i, p in enumerate([198, 305, 512, 764, 1120, 1710]):
            x += tone(p, n, "sine") * env(n, 0.001, 0.25 / (i + 1), 3.5) * (0.8 / (i + 1))
        x += bp(w_noise(n), 400, 7000) * env(n, 0.001, 0.03, 4)
        return stereo(reverb(x, 0.35, 0.9, 5))
    if name == "bell":
        n = int(2.8 * SR)
        x = np.zeros(n, dtype=np.float32)
        for i, (p, d) in enumerate([(1320, 1.8), (2640, 1.2), (3960, 0.8), (5280, 0.5)]):
            x += tone(p, n, "sine") * np.exp(-np.linspace(0, 6 / d, n)).astype(np.float32) * (0.9 / (i + 1))
        return stereo(reverb(x, 0.3, 1.4, 6))
    if name == "orb_hum":
        n = int(3.0 * SR)
        t = np.arange(n) / SR
        x = (np.sin(2 * np.pi * 110 * t) * 0.5 + np.sin(2 * np.pi * 116 * t) * 0.4
             + np.sin(2 * np.pi * 220.5 * t) * 0.2).astype(np.float32)
        x *= (0.7 + 0.3 * np.sin(2 * np.pi * 0.8 * t)).astype(np.float32)
        x *= adsr(n, 0.2, 0.1, 0.9, 0.25)
        return stereo(x, np.roll(x, 120))
    if name == "whoosh":
        n = int(1.0 * SR)
        t = np.arange(n) / SR
        ns = pink(n)
        out = np.zeros(n, dtype=np.float32)
        for k in range(0, n - 512, 512):
            fc = 400 + 3500 * np.exp(-((t[k] - 0.45) ** 2) / 0.02)
            out[k:k + 512] = bp(ns[k:k + 512], max(60.0, fc * 0.6), min(SR / 2 - 100, fc * 1.6))
        out *= env(n, 0.25, 0.4, 2.0)
        return stereo(out, np.roll(out, 90))
    if name == "impact_boom":
        n = int(2.0 * SR)
        t = np.arange(n) / SR
        sub = (np.sin(2 * np.pi * (90 * np.exp(-3.5 * t) + 32) * t) * env(n, 0.002, 0.5, 2.0)).astype(np.float32)
        ns = lp(w_noise(n), 2500) * env(n, 0.001, 0.2, 3.0)
        return stereo(reverb(sub + ns * 0.4, 0.35, 1.0, 7))
    if name == "paper_flutter":
        n = int(1.8 * SR)
        x = np.zeros(n, dtype=np.float32)
        for _ in range(40):
            i = int(RNG.uniform(0, n - 2400))
            m = int(RNG.uniform(0.01, 0.05) * SR)
            x[i:i + m] += bp(w_noise(m), 2500, 9000) * env(m, 0.01, 0.3, 3.0) * RNG.uniform(0.2, 0.7)
        return stereo(x, np.roll(x, 137))
    raise SystemExit("unknown sfx " + name)


# ---------------- AMB 3 ----------------
def amb(name):
    if name == "city_steam_hum":
        n = int(20 * SR)
        base = lp(pink(n), 220) * 0.8 + lp(pink(n), 900) * 0.15
        lfo = (1 + 0.25 * np.sin(2 * np.pi * 0.07 * np.arange(n) / SR)).astype(np.float32)
        x = base * lfo
        return stereo(fade_loop(x), fade_loop(np.roll(x, 4800)))
    if name == "distant_bells":
        n = int(20 * SR)
        x = np.zeros(n, dtype=np.float32)
        bell = sfx("bell")[:, 0]
        for _ in range(6):
            i = int(RNG.uniform(0.5, 18) * SR)
            m = min(len(bell), n - i)
            x[i:i + m] += bell[:m] * RNG.uniform(0.15, 0.35)
        return stereo(reverb(x, 0.55, 2.5, 11))
    if name == "night_air":
        n = int(20 * SR)
        x = lp(pink(n), 500) * 0.5 + hp(lp(pink(n), 2000), 400) * 0.10
        lfo = (1 + 0.3 * np.sin(2 * np.pi * 0.04 * np.arange(n) / SR)).astype(np.float32)
        x = x * lfo
        return stereo(fade_loop(x), fade_loop(np.roll(x, 9600)))
    raise SystemExit("unknown amb " + name)


# ---------------- BGM 4 ----------------
CHORDS = {"calm": [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)],
          "chase": [(50, 53, 57), (46, 50, 53), (41, 45, 48), (48, 52, 55)],
          "climax": [(52, 55, 59), (48, 52, 55), (43, 47, 50), (50, 54, 57)],
          "end": [(53, 57, 60), (45, 48, 52), (55, 59, 62), (48, 52, 55)]}
BPM = {"calm": 92, "chase": 132, "climax": 156, "end": 76}
BARS = {"calm": 12, "chase": 16, "climax": 16, "end": 12}


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def bgm(mood):
    beat = 60.0 / BPM[mood]
    bar = beat * 4
    n = int(bar * BARS[mood] * SR)
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)

    def add(start_s, sig, gain=1.0, pan=0.0):
        i = int(start_s * SR)
        if i >= n:
            return
        m = min(len(sig), n - i)
        L[i:i + m] += sig[:m] * gain * (1 - max(0.0, pan)) ** 0.5
        R[i:i + m] += sig[:m] * gain * (1 + min(0.0, pan)) ** 0.5

    for b in range(BARS[mood]):
        ch = CHORDS[mood][b % 4]
        t0 = b * bar
        for k, mn in enumerate(ch):                                   # pad
            seg = tone(midi_hz(mn), int(bar * SR), "saw" if mood in ("chase", "climax") else "tri")
            seg = lp(seg, 1800 if mood != "climax" else 3000) * adsr(len(seg), 0.15, 0.2, 0.8, 0.25)
            add(t0, seg, 0.12, (-0.4, 0.0, 0.4)[k])
        root = midi_hz(ch[0] - 24)                                    # bass
        if mood == "chase":
            m = int(beat / 2 * SR * 0.9)
            for e in range(8):
                add(t0 + e * beat / 2, lp(tone(root, m, "saw") * env(m, 0.01, 0.4, 3), 400), 0.28)
        elif mood == "climax":
            m = int(beat * 0.9 * SR)
            for e in range(4):
                add(t0 + e * beat, lp(tone(root, m, "saw") * env(m, 0.01, 0.5, 2.5), 500), 0.30)
        else:
            m = int(bar * SR)
            add(t0, lp(tone(root, m, "tri") * adsr(m, 0.05, 0.2, 0.9, 0.2), 300), 0.22)
        if mood in ("calm", "end"):                                   # アルペジオ（ゆっくり）
            m = int(beat / 2 * SR * 0.8)
            for e in range(8):
                seg = tone(midi_hz(ch[e % 3] + 12), m, "tri") * env(m, 0.005, 0.25, 3)
                add(t0 + e * beat / 2, reverb(seg, 0.4, 1.0, 20 + e), 0.16, 0.2 if e % 2 else -0.2)
        else:                                                         # 16 分の刻み
            m = int(beat / 4 * SR * 0.7)
            for e in range(16):
                seg = lp(tone(midi_hz(ch[e % 3] + 12), m, "saw") * env(m, 0.005, 0.2, 3), 3500)
                add(t0 + e * beat / 4, seg, 0.10, 0.3 if e % 2 else -0.3)
        if mood in ("chase", "climax"):                               # 打楽器
            m = int(0.12 * SR)
            for e in range(4):
                hit = bp(w_noise(m), 2000, 9000) * env(m, 0.001, 0.25, 4)
                add(t0 + e * beat, hit, 0.18 if e % 2 else 0.10, 0.25)
            if mood == "climax":
                m2 = int(0.3 * SR)
                tt = np.arange(m2) / SR
                kick = (np.sin(2 * np.pi * (80 * np.exp(-8 * tt) + 40) * tt) * env(m2, 0.002, 0.3, 2)).astype(np.float32)
                for e in (0, 2):
                    add(t0 + e * beat, kick, 0.5)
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
            print("sfx", save(os.path.join(a.out, f"sfx_{nm}.wav"), sfx(nm)))
    if "amb" in todo:
        for nm in AMB_NAMES:
            print("amb", save(os.path.join(a.out, f"amb_{nm}.wav"), amb(nm)))
    if "bgm" in todo:
        for nm in BGM_NAMES:
            print("bgm", save(os.path.join(a.out, f"bgm_{nm}.wav"), bgm(nm)))


if __name__ == "__main__":
    main()
