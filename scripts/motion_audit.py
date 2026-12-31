#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""高速モーション検品 L1/L2（汎用・作品非依存）

全フレームの時系列指標（フレーム差分・オプティカルフロー・エッジ一致・動き領域）を
計算し、12 コマの密シートと差分シートを出力する。

usage:
    python3 scripts/motion_audit.py --clips a.mp4 b.mp4 --metrics-out results/motion --sheets-out qa/motion
    python3 scripts/motion_audit.py --glob "$XEPI_ROOT/ComfyUI/output/pih3/pk_mv_*.mp4" \
        --metrics-out /tmp/cal/metrics --sheets-out /tmp/cal/sheets

出力: <metrics-out>/<name>.json ／ <sheets-out>/<name>_dense.png ／ <name>_diff.png
指標（higher_worse=大きいと破綻 / higher_better=小さいと破綻）:
    motion_energy_mean, flow_div_p95, flow_coherence_mean, dir_flip_count,
    edge_iou_p05/min, flicker_max, area_spike_max, centroid_jump_max, peak_stability
"""
import argparse
import glob
import json
import os
import re

import cv2
import numpy as np

FONT = os.path.expanduser("~/.local/share/fonts/manga/ZenMaruGothic-Bold.ttf")
DENSE_N = 12


def clean_name(path):
    stem = os.path.splitext(os.path.basename(path))[0]
    return re.sub(r"_0000[0-9]_$", "", stem).rstrip("_")


def read_frames(path, width=432):
    cap = cv2.VideoCapture(path)
    frames = []
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        h, w = fr.shape[:2]
        nh = max(1, int(round(h * width / w)))
        frames.append(cv2.resize(fr, (width, nh), interpolation=cv2.INTER_AREA))
    cap.release()
    return frames, fps


def analyze(frames):
    n = len(frames)
    grays = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]
    H, W = grays[0].shape
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    energy, div, coh, edge_iou, area = [], [], [], [], []
    cx, cy, dirang = [], [], []
    k3 = np.ones((3, 3), np.uint8)
    for i in range(n - 1):
        g0, g1 = grays[i], grays[i + 1]
        d = cv2.absdiff(g1, g0).astype(np.float32)
        energy.append(float(d.mean() / 255.0))
        m = d > 12
        area.append(float(m.mean()))
        if m.sum() > 0:
            ys, xs = np.nonzero(m)
            wgt = d[ys, xs]
            cx.append(float((xs * wgt).sum() / wgt.sum()) / W)
            cy.append(float((ys * wgt).sum() / wgt.sum()) / H)
        else:
            cx.append(cx[-1] if cx else 0.5)
            cy.append(cy[-1] if cy else 0.5)
        flow = dis.calc(g0, g1, None)
        fx, fy = flow[..., 0], flow[..., 1]
        gx = np.gradient(fx, axis=1) + np.gradient(fy, axis=0)
        div.append(float(np.mean(np.abs(gx))))
        mag = np.hypot(fx, fy)
        big = mag > 0.5
        if big.sum() > 10:
            wgt = mag > max(0.5, float(np.percentile(mag, 75)))
            mx, my = float(fx[wgt].mean()), float(fy[wgt].mean())
            ang = np.arctan2(my, mx)
            dirang.append(ang)
            a = np.arctan2(fy, fx)
            diff = np.abs(np.angle(np.exp(1j * (a - ang))))
            coh.append(float((diff[big] < np.pi / 4).mean()))
        else:
            dirang.append(dirang[-1] if dirang else 0.0)
            coh.append(1.0)
        e0 = cv2.Canny(g0, 60, 160) > 0
        e1 = cv2.Canny(g1, 60, 160) > 0
        e0d = cv2.dilate(e0.astype(np.uint8), k3) > 0
        e1d = cv2.dilate(e1.astype(np.uint8), k3) > 0
        inter = float((e0 & e1d).sum() + (e1 & e0d).sum())
        denom = float(e0.sum() + e1.sum() + 1e-6)
        edge_iou.append(inter / denom)
    energy = np.array(energy)
    edge_iou = np.array(edge_iou)
    area = np.array(area)
    if len(energy) >= 3:
        d2 = np.abs(energy[1:-1] - 0.5 * (energy[:-2] + energy[2:]))
        flicker_max, flicker_t = float(d2.max()), int(np.argmax(d2) + 1)
    else:
        flicker_max, flicker_t = 0.0, 0
    med_area = float(np.median(area)) or 1e-6
    area_spike_max = float(area.max() / med_area)
    cxs, cys = np.array(cx), np.array(cy)
    jumps = np.hypot(np.diff(cxs), np.diff(cys)) if len(cxs) > 1 else np.array([0.0])
    flips = 0
    for a, b in zip(dirang[:-1], dirang[1:]):
        if abs(np.angle(np.exp(1j * (b - a)))) > np.deg2rad(120):
            flips += 1
    t_peak = int(np.argmax(energy))
    lo, hi = max(0, t_peak - 2), min(len(edge_iou), t_peak + 3)
    peak_stab = float(edge_iou[lo:hi].mean() / (np.median(edge_iou) + 1e-6)) if len(edge_iou) else 1.0
    return {
        "n_frames": n, "size": [W, H],
        "motion_energy_mean": round(float(energy.mean()), 4),
        "motion_energy_peak": round(float(energy.max()), 4),
        "motion_peak_pos": round(t_peak / max(1, len(energy) - 1), 3),
        "flow_div_p95": round(float(np.percentile(div, 95)), 4),
        "flow_coherence_mean": round(float(np.mean(coh)), 3),
        "dir_flip_count": int(flips),
        "edge_iou_p05": round(float(np.percentile(edge_iou, 5)), 3),
        "edge_iou_mean": round(float(edge_iou.mean()), 3),
        "edge_iou_min": round(float(edge_iou.min()), 3),
        "flicker_max": round(flicker_max, 4), "flicker_t": flicker_t,
        "area_spike_max": round(area_spike_max, 2),
        "centroid_jump_max": round(float(jumps.max()), 3),
        "peak_stability": round(peak_stab, 3),
        "_series": {"energy": [round(float(x), 4) for x in energy],
                    "edge_iou": [round(float(x), 3) for x in edge_iou],
                    "area": [round(float(x), 4) for x in area],
                    "div": [round(float(x), 3) for x in div],
                    "coherence": [round(float(x), 3) for x in coh]},
    }


def make_sheet(images, path, times):
    from PIL import Image, ImageDraw, ImageFont
    cols, rows = 3, 4
    w, h = 288, 162
    im = Image.new("RGB", (w * cols + 8 * (cols + 1), h * rows + 8 * (rows + 1)), (16, 27, 46))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, 15)
    for k, fr in enumerate(images[:DENSE_N]):
        rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB) if fr.shape[2] == 3 else fr
        pil = Image.fromarray(rgb).resize((w, h)) if rgb.shape[1] != w else Image.fromarray(rgb)
        r, c = divmod(k, cols)
        x, y = 8 + c * (w + 8), 8 + r * (h + 8)
        im.paste(pil, (x, y))
        d.text((x + 4, y + 3), f"#{k} t={times[k]:.2f}s", font=f, fill=(255, 220, 120))
    im.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", nargs="*", default=[])
    ap.add_argument("--glob", default=None)
    ap.add_argument("--metrics-out", default="results/motion")
    ap.add_argument("--sheets-out", default="qa/motion")
    ap.add_argument("--no-sheets", action="store_true")
    ap.add_argument("--width", type=int, default=432)
    args = ap.parse_args()
    clips = list(args.clips)
    if args.glob:
        clips += sorted(glob.glob(args.glob))
    os.makedirs(args.metrics_out, exist_ok=True)
    os.makedirs(args.sheets_out, exist_ok=True)
    for p in clips:
        name = clean_name(p)
        frames, fps = read_frames(p, args.width)
        if not frames:
            print("EMPTY", p, flush=True)
            continue
        m = analyze(frames)
        m["clip"] = p
        m["fps"] = fps
        with open(os.path.join(args.metrics_out, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump(m, f, ensure_ascii=False, indent=1)
        if not args.no_sheets:
            n = len(frames)
            idxs = [int(round(i * (n - 1) / (DENSE_N - 1))) for i in range(DENSE_N)]
            times = [i / fps for i in idxs]
            make_sheet([frames[i] for i in idxs], os.path.join(args.sheets_out, f"{name}_dense.png"), times)
            diffs = []
            for fi in idxs:
                a = frames[max(0, fi - 1)].astype(np.int16)
                b = frames[min(n - 1, fi)].astype(np.int16)
                diffs.append(np.clip(np.abs(b - a) * 4, 0, 255).astype(np.uint8))
            make_sheet(diffs, os.path.join(args.sheets_out, f"{name}_diff.png"), times)
        print(f"{name}: energy={m['motion_energy_mean']} edge_p05={m['edge_iou_p05']} "
              f"area_spike={m['area_spike_max']} centroid={m['centroid_jump_max']} "
              f"flicker={m['flicker_max']} peak_stab={m['peak_stability']} "
              f"div95={m['flow_div_p95']} coh={m['flow_coherence_mean']} flips={m['dir_flip_count']}",
              flush=True)


if __name__ == "__main__":
    main()
