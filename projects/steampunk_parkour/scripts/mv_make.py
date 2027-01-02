#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MV 用: ACE-Step 1.5 で映像尺に合わせた音楽を生成し、映像リズムとの一致を判定する。

usage: python3 scripts/mv_make.py --analysis results/mv_analysis.json --name mv1 --bpm 116 --duration 162
"""
import argparse
import json
import os
import re
import subprocess
import time
import urllib.request

import numpy as np

URL = "http://127.0.0.1:8188"
SR = 48000


def post(path, data=None):
    req = urllib.request.Request(URL + path, data=json.dumps(data).encode() if data else None,
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def build_graph(name, tags, seconds, bpm, keyscale, language, seed, steps=8, lyrics=""):
    return {
        "1": {"class_type": "CheckpointLoaderSimple",
              "inputs": {"ckpt_name": "ace_step_1.5_turbo_aio.safetensors"}},
        "2": {"class_type": "TextEncodeAceStepAudio1.5",
              "inputs": {"clip": ["1", 1], "tags": tags, "lyrics": lyrics, "seed": seed, "bpm": bpm,
                         "duration": seconds, "timesignature": "4", "language": language,
                         "keyscale": keyscale, "generate_audio_codes": True, "cfg_scale": 2.0,
                         "temperature": 0.85, "top_p": 0.9, "top_k": 0, "min_p": 0.0}},
        "3": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["2", 0]}},
        "4": {"class_type": "EmptyAceStep1.5LatentAudio", "inputs": {"seconds": seconds, "batch_size": 1}},
        "5": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3.0}},
        "6": {"class_type": "KSampler",
              "inputs": {"seed": seed, "steps": steps, "cfg": 1.0, "sampler_name": "euler",
                         "scheduler": "simple", "denoise": 1.0, "model": ["5", 0],
                         "positive": ["2", 0], "negative": ["3", 0], "latent_image": ["4", 0]}},
        "7": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["6", 0], "vae": ["1", 2]}},
        "8": {"class_type": "SaveAudio", "inputs": {"audio": ["7", 0], "filename_prefix": f"ace15/{name}"}},
    }


def generate(a, seconds):
    lyr = open(a.lyrics_file, encoding="utf-8").read() if getattr(a, "lyrics_file", None) else ""
    g = build_graph(a.name, a.tags, seconds, a.bpm, a.keyscale, a.language, a.seed, a.steps, lyr)
    r = post("/prompt", {"prompt": g, "client_id": "mv"})
    pid = r.get("prompt_id")
    t0 = time.time()
    while True:
        time.sleep(8)
        h = post(f"/history/{pid}")
        if pid in h:
            for _k, v in (h[pid].get("outputs") or {}).items():
                for au in (v.get("audio") or []):
                    return os.path.join("/home/kage/ComfyUI/output", au.get("subfolder", ""), au["filename"])
        if time.time() - t0 > 1800:
            raise TimeoutError("generation timeout")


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


def rms_env(x, sr=SR, win=1.0):
    n = int(win * sr)
    m = len(x) // n
    return np.sqrt((x[: m * n].reshape(m, n) ** 2).mean(axis=1) + 1e-12)


def score(cuts, video_energy, audio_path, bpm):
    x = load_audio(audio_path)
    env, dt = onset_env(x)
    beat = 60.0 / bpm
    # 拍の位相（グローバルずれ）を最適化してからカットの乗りを測る
    best = None
    for ph in np.arange(0.0, beat, 0.005):
        d = [min((t - ph) % beat, beat - ((t - ph) % beat)) for t in cuts]
        m = float(np.mean(d))
        if best is None or m < best[0]:
            best = (m, float(np.mean([x <= 0.08 for x in d])), float(ph), d)
    mean_dev, within80, phase, devs = best
    idx = [int((t / dt) % max(len(env), 1)) for t in np.arange(0.0, len(x) / SR, beat)]
    beat_strength = float(np.mean([env[i] for i in idx if i < len(env)])) / (float(env.mean()) + 1e-9)
    r_a = rms_env(x)
    v = np.asarray(video_energy[: len(r_a)], dtype=np.float64)
    a = r_a[: len(v)]
    corr = float(np.corrcoef(v, a)[0, 1]) if (len(v) > 3 and v.std() > 0 and a.std() > 0) else None
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", audio_path, "-filter_complex",
                        "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    il = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", r.stderr)
    return {"bpm": bpm, "beat_sec": round(beat, 4), "phase_sec": round(phase, 3),
            "cut_mean_dev_ms": round(mean_dev * 1000, 1),
            "cut_within_80ms_ratio": round(within80, 3), "beat_onset_strength": round(beat_strength, 2),
            "energy_corr": None if corr is None else round(corr, 3),
            "lufs": float(il[-1]) if il else None, "audio_dur": round(len(x) / SR, 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--bpm", type=int, default=116)
    ap.add_argument("--duration", type=float, default=0.0)
    ap.add_argument("--tags", default="steampunk adventure music video, energetic orchestral, brass, drums, strings")
    ap.add_argument("--language", default="ja")
    ap.add_argument("--keyscale", default="D minor")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--lyrics-file", default=None)
    a = ap.parse_args()
    an = json.load(open(a.analysis, encoding="utf-8"))
    vid_dur = an["duration"]
    seconds = a.duration if a.duration > 0 else vid_dur + 1.0
    print(f"video {vid_dur}s cuts {an['n_cuts']} bpm {a.bpm} gen {seconds}s", flush=True)
    path = generate(a, seconds)
    print("generated", path, flush=True)
    sc = score(an["cuts"], an.get("energy_curve_1s", []), path, a.bpm)
    sc.update({"name": a.name, "tags": a.tags, "seed": a.seed, "file": path, "video_duration": vid_dur})
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "results", f"mv_match_{a.name}.json")
    json.dump(sc, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(sc, ensure_ascii=False, indent=1))
    ok = (sc["cut_mean_dev_ms"] <= 60) and (sc["energy_corr"] is None or sc["energy_corr"] > 0.1)
    print("VERDICT", "PASS" if ok else "RETRY", flush=True)


if __name__ == "__main__":
    main()
