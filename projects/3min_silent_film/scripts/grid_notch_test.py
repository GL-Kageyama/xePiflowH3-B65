#!/usr/bin/env python3
"""Quick test: frequency-domain comb (notch) filter for the periodic 16/32px grid.

On a 2x ESRGAN output (1728x960) the source 16px grid sits at period 32px. A comb
mask in FFT space attenuates frequencies near multiples of 1/period without a
global blur. Tests on a short segment (default 24 frames) and measures p16/p32/p64,
sharpness, with optional crop output.

  ~/ComfyUI/.venv/bin/python scripts/grid_notch_test.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import grid_metric as gm  # noqa: E402

HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
TRIALS = HDD / "xepiflow/verify_film/stages/06_final/upscale_trials"
OUT_JSON = PROJECT / "results" / "stage7_grid_notch_test.json"
OUT_MD = PROJECT / "qa" / "STAGE7_GRID_NOTCH_TEST.md"


def comb_mask(shape: tuple[int, int], period: int, alpha: float, sigma_rel: float):
    ny, nx = shape
    fy = np.fft.fftfreq(ny)[:, None]
    fx = np.fft.rfftfreq(nx)[None, :]
    sig = sigma_rel / period

    def axis(f):
        k = np.round(f * period)
        d = np.abs(f - k / period)
        m = 1.0 - alpha * np.exp(-(d / sig) ** 2)
        m = np.where(np.abs(k) >= 1, m, 1.0)
        return m
    return axis(fy) * axis(fx)


def filter_frame(rgb: np.ndarray, mask: np.ndarray) -> np.ndarray:
    out = np.empty_like(rgb)
    for c in range(3):
        f = np.fft.rfft2(rgb[:, :, c])
        out[:, :, c] = np.fft.irfft2(f * mask, s=rgb.shape[:2])
    return np.clip(out, 0, 255)


def run_variant(src: Path, out: Path, period: int, alpha: float, sigma_rel: float, n: int) -> dict:
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height,r_frame_rate", "-of", "json", str(src)],
                           capture_output=True, text=True)
    st = json.loads(probe.stdout)["streams"][0]
    w, h = int(st["width"]), int(st["height"])
    fps = st["r_frame_rate"]
    mask = comb_mask((h, w), period, alpha, sigma_rel).astype(np.float32)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(src), "-frames:v", str(n),
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{w}x{h}", "-r", fps, "-i", "-", "-an",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
                            str(out)], stdin=subprocess.PIPE)
    fsz = w * h * 3
    i = 0
    while i < n:
        buf = dec.stdout.read(fsz)
        if len(buf) < fsz:
            break
        arr = np.frombuffer(buf, dtype=np.uint8).reshape(h, w, 3).astype(np.float32)
        res = filter_frame(arr, mask)
        enc.stdin.write(res.round().astype(np.uint8).tobytes())
        i += 1
    enc.stdin.close()
    enc.wait()
    dec.kill()
    dec.wait()
    return {"frames": i}


def main() -> None:
    cut = "S12-C3"
    src = TRIALS / cut / "anime6b_2x.mp4"
    n = 24
    variants = [
        ("base", None, None),
        ("notch_a0.7_s0.08", 0.7, 0.08),
        ("notch_a0.9_s0.12", 0.9, 0.12),
        ("notch_a0.5_s0.05", 0.5, 0.05),
    ]
    doc = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "cut": cut, "source": str(src),
           "frames": n, "period": 32, "variants": {}}
    for name, alpha, sig in variants:
        if alpha is None:
            p = src
            m = gm.measure(p, [16, 32, 64])
            m["note"] = "full clip (124f)"
        else:
            out = TRIALS / cut / f"notch_{name}_{n}f.mp4"
            run_variant(src, out, 32, alpha, sig, n)
            p = out
            m = gm.measure(p, [16, 32, 64])
        doc["variants"][name] = m
        print(f"{name}: p16={m['p16_x_med']}/{m['p16_y_med']} p32={m['p32_x_med']}/{m['p32_y_med']} "
              f"p64={m['p64_x_med']}/{m['p64_y_med']} sharp={m['sharpness_med']} size={m['size_mb']}MB",
              flush=True)
    OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    L = ["# Stage 7 格子ノッチ（FFTコム）簡易テスト", "",
         f"- {doc['date']} / {cut} anime6b_2x (1728×960) / {n}f 区間 / period={doc['period']}px",
         "- mask: 周波数 f の周期 k/32 近傍を (1 - alpha*exp(-(d/sigma)^2)) で減衰（DCは除外）。", "",
         "| variant | p16 x/y | p32 x/y | p64 x/y | sharp |", "|---|---:|---:|---:|---:|"]
    for name, m in doc["variants"].items():
        L.append(f"| {name} | {m['p16_x_med']}/{m['p16_y_med']} | {m['p32_x_med']}/{m['p32_y_med']} | "
                 f"{m['p64_x_med']}/{m['p64_y_med']} | {m['sharpness_med']} |")
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", OUT_JSON, OUT_MD)


if __name__ == "__main__":
    main()
