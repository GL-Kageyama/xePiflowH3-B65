#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""同一カットの複数テイク（T1/T2…）を比較して採用を決める（汎用・作品非依存）。

usage:
    python3 scripts/motion_compare.py --metrics-dir results/motion \
        --pairs "sp07_slide=sp07_slide_t2" "sp10_wallkick_foot=sp10_wallkick_foot_t2" \
        --vlm results/motion/vlm_motion.json --vlm-new results/motion/vlm_motion_t2.json \
        --adopted results/motion/adopted.json

スコア（小さいほど良い）:
  vlm: sg*3 + sb*5 + (5 if dir_ok false) + (5 if one_action false)
       + (2 if verdict == "retry") + (6 if verdict == "fallback")
  metric: +2 if area_spike_max が閾値超, +2 if centroid_jump_max 超, +1 if flicker_max 超
  → 採用はスコアが小さい方。同点なら base を維持（保守的）。
--adopted に {"<base_name>": "<suffix>"} を書く（suffix は "_t2" など。base 採用なら ""）。
"""
import argparse
import json
import os


def load(p):
    return json.load(open(p, encoding="utf-8")) if p and os.path.exists(p) else {}


def vlm_score(v):
    if not v:
        return 0
    s = (v.get("sg") or 0) * 3 + (v.get("sb") or 0) * 5
    if v.get("dir_ok") is False:
        s += 5
    if v.get("one_action") is False:
        s += 5
    vd = (v.get("verdict") or "").lower()
    if vd == "retry":
        s += 2
    elif vd == "fallback":
        s += 6
    return s


def metric_score(m, th):
    s = 0
    if not m or not th:
        return 0
    if "area_spike_max" in th and m.get("area_spike_max", 0) > th["area_spike_max"]["threshold"]:
        s += 2
    if "centroid_jump_max" in th and m.get("centroid_jump_max", 0) > th["centroid_jump_max"]["threshold"]:
        s += 2
    if "flicker_max" in th and m.get("flicker_max", 0) > th["flicker_max"]["threshold"]:
        s += 1
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--metrics-dir", required=True)
    ap.add_argument("--pairs", nargs="+", required=True)
    ap.add_argument("--vlm", default=None)
    ap.add_argument("--vlm-new", default=None)
    ap.add_argument("--thresholds", default=None)
    ap.add_argument("--adopted", required=True)
    args = ap.parse_args()
    th = load(args.thresholds)
    th = (th or {}).get("metrics", th or {})
    vb, vn = load(args.vlm), load(args.vlm_new)
    adopted = {}
    for pair in args.pairs:
        base, new = pair.split("=")
        mb = load(os.path.join(args.metrics_dir, f"{base}.json"))
        mn = load(os.path.join(args.metrics_dir, f"{new}.json"))
        sb = vlm_score(vb.get(base)) + metric_score(mb, th)
        sn = vlm_score(vn.get(new)) + metric_score(mn, th)
        pick_new = sn < sb
        adopted[base] = (new[len(base):] if pick_new else "")
        print(f"{base}: base score={sb} {json.dumps(vb.get(base), ensure_ascii=False)[:120]}")
        print(f"{' ' * len(base)}  new  score={sn} {json.dumps(vn.get(new), ensure_ascii=False)[:120]}")
        print(f"{' ' * len(base)}  -> {'ADOPT ' + new if pick_new else 'KEEP base'}")
    os.makedirs(os.path.dirname(args.adopted) or ".", exist_ok=True)
    json.dump(adopted, open(args.adopted, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", args.adopted, adopted)


if __name__ == "__main__":
    main()
