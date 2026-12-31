#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""高速モーション検品の閾値校正（汎用・作品非依存）。

既知の合格群・破綻群の metrics json（motion_audit.py の出力）から閾値を計算する。

usage:
    python3 scripts/motion_calibrate.py \
        --good-dir /tmp/cal/good --bad-dir /tmp/cal/bad \
        --out projects/steampunk_parkour/qa/motion/thresholds.json \
        --md projects/steampunk_parkour/qa/motion/CALIBRATION.md

閾値の決め方:
  higher_better … good の p05 × margin_low  (これ未満は破綻)
  higher_worse  … good の p95 × margin_high (これ超は破綻)
  margin は既定 0.90 / 1.10（CLI で変更可）。
  破綻群の値が閾値の内側にある場合は "separation: weak" と警告する。
"""
import argparse
import glob
import json
import os

# metric -> direction
METRICS = {
    "edge_iou_p05": "higher_better",
    "edge_iou_min": "higher_better",
    "peak_stability": "higher_better",
    "flow_coherence_mean": "higher_better",
    "flow_div_p95": "higher_worse",
    "flicker_max": "higher_worse",
    "area_spike_max": "higher_worse",
    "centroid_jump_max": "higher_worse",
    "dir_flip_count": "higher_worse",
}


def pct(vals, q):
    vals = sorted(vals)
    if not vals:
        return None
    k = (len(vals) - 1) * q
    lo, hi = int(k), min(len(vals) - 1, int(k) + 1)
    frac = k - lo
    return vals[lo] * (1 - frac) + vals[hi] * frac


def load_dir(d):
    out = {}
    for p in sorted(glob.glob(os.path.join(d, "*.json"))):
        name = os.path.splitext(os.path.basename(p))[0]
        out[name] = json.load(open(p, encoding="utf-8"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--good-dir", required=True)
    ap.add_argument("--bad-dir", default=None)
    ap.add_argument("--good-glob", default=None)
    ap.add_argument("--bad-glob", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", default=None)
    ap.add_argument("--margin-low", type=float, default=0.90)
    ap.add_argument("--margin-high", type=float, default=1.10)
    args = ap.parse_args()
    good = load_dir(args.good_dir)
    if args.good_glob:
        for p in glob.glob(args.good_glob):
            good[os.path.splitext(os.path.basename(p))[0]] = json.load(open(p, encoding="utf-8"))
    bad = load_dir(args.bad_dir) if args.bad_dir else {}
    if args.bad_glob:
        for p in glob.glob(args.bad_glob):
            bad[os.path.splitext(os.path.basename(p))[0]] = json.load(open(p, encoding="utf-8"))
    if not good:
        raise SystemExit("no good metrics found")

    res = {"meta": {"n_good": len(good), "n_bad": len(bad),
                    "margin_low": args.margin_low, "margin_high": args.margin_high,
                    "good": sorted(good.keys()), "bad": sorted(bad.keys())},
           "metrics": {}}
    rows = []
    for m, direction in METRICS.items():
        gv = [good[k][m] for k in good if m in good[k]]
        bv = [bad[k][m] for k in bad if m in bad[k]] if bad else []
        if not gv:
            continue
        g_p05, g_p50, g_p95 = pct(gv, 0.05), pct(gv, 0.5), pct(gv, 0.95)
        if direction == "higher_better":
            thr = g_p05 * args.margin_low
        else:
            thr = g_p95 * args.margin_high
        sep = "n/a"
        if bv:
            if direction == "higher_better":
                sep = "ok" if min(bv) < thr else "weak"
            else:
                sep = "ok" if max(bv) > thr else "weak"
        res["metrics"][m] = {"direction": direction, "threshold": round(thr, 4),
                             "good_p05": round(g_p05, 4), "good_p50": round(g_p50, 4),
                             "good_p95": round(g_p95, 4),
                             "good_min": round(min(gv), 4), "good_max": round(max(gv), 4),
                             "bad_values": [round(x, 4) for x in bv], "separation": sep}
        rows.append((m, direction, thr, g_p05, g_p95, bv, sep))
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("wrote", args.out)
    if args.md:
        lines = ["# 校正 — 高速モーション検品（thresholds）", "",
                 f"- 合格群 {len(good)} 本 / 破綻群 {len(bad)} 本",
                 f"- margin: higher_better ×{args.margin_low} / higher_worse ×{args.margin_high}",
                 f"- 合格群: {', '.join(sorted(good.keys()))}",
                 f"- 破綻群: {', '.join(sorted(bad.keys())) or '-'}", "",
                 "| 指標 | 向き | 閾値 | good p05 | good p95 | bad 値 | 分離 |",
                 "|---|---|---:|---:|---:|---|---|"]
        for m, direction, thr, p05, p95, bv, sep in rows:
            lines.append(f"| `{m}` | {direction} | **{thr:.4f}** | {p05:.4f} | {p95:.4f} | "
                         f"{', '.join('%.4f' % x for x in bv) if bv else '-'} | {sep} |")
        lines += ["", "判定：higher_better は `値 < 閾値` で NG、higher_worse は `値 > 閾値` で NG。"]
        os.makedirs(os.path.dirname(args.md) or ".", exist_ok=True)
        open(args.md, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print("wrote", args.md)
    for m, direction, thr, p05, p95, bv, sep in rows:
        print(f"{m:24s} {direction:14s} thr={thr:.4f} bad={bv} sep={sep}")


if __name__ == "__main__":
    main()
