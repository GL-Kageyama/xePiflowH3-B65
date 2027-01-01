#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L7 強度ティア検品（汎用・作品非依存）：S/A/B の「強さの期待」に合っているか見る。

usage:
    python3 scripts/intensity_grade.py --tiers qa/intensity_tiers.json \
        --metrics results/motion --vlm results/motion/vlm_motion_all.json \
        --out results/intensity_v1.json --md qa/intensity_v1.md

tiers JSON:
  {"S": ["sp09_gapjump", ...], "A": [...], "B": [...]}
  S=最大（クライマックス） / A=中（パルクール） / B=静（谷）

判定（既定ルール・CLI で上書き可）:
  S: energy >= 0.040 かつ edge_iou_p05 >= 0.30 かつ flow_coherence >= 0.55
     VLM: mc>=4, sb==0, sg<=1
  A: energy >= 0.025 かつ edge_iou_p05 >= 0.25
     VLM: mc>=3, sb==0, sg<=1
  B: energy <= 0.060（静であること）
     VLM: sb==0, sg==0
  * ティア違反（S なのに静かすぎる／B なのに動いている）は CHECK として記録。
  * VLM の sb>=2 / sg>=2 は NG。
"""
import argparse
import json
import os

RULES = {
    "S": {"energy_min": 0.040, "edge_min": 0.30, "coh_min": 0.55, "mc_min": 4, "sb_max": 0, "sg_max": 1},
    "A": {"energy_min": 0.025, "edge_min": 0.25, "coh_min": None, "mc_min": 3, "sb_max": 0, "sg_max": 1},
    "B": {"energy_max": 0.060, "mc_min": None, "sb_max": 0, "sg_max": 0},
}


def clamp01(x):
    return max(0.0, min(1.0, x))


def composite(energy, dur, speed, loud):
    """強度スコア（0〜4）: 動き・カット長・速度・音量の合成。作品非依存の一般則。"""
    parts = {}
    if energy is not None:
        parts["energy"] = clamp01(energy / 0.05)
    if dur is not None:
        parts["dur"] = clamp01((4.5 - dur) / 2.5)      # 4.5s 以上で 0、2.0s で 1
    if speed is not None:
        parts["speed"] = clamp01((speed - 1.0) / 0.5)  # 1.0 で 0、1.5 で 1
    if loud is not None:
        parts["loud"] = clamp01((loud + 28.0) / 12.0)  # -28dB で 0、-16dB で 1
    if not parts:
        return None, parts
    return round(sum(parts.values()), 2), parts


TIER_SCORE = {"S": (2.0, None), "A": (1.3, None), "B": (None, 1.1)}  # (min, max)


def grade(tier, m, v, extra=None):
    r = RULES[tier]
    reasons, checks = [], []
    e = m.get("motion_energy_mean")
    if "energy_min" in r and e is not None:
        checks.append(("energy>=%.3f" % r["energy_min"], e >= r["energy_min"]))
    if "energy_max" in r and e is not None:
        checks.append(("energy<=%.3f" % r["energy_max"], e <= r["energy_max"]))
    if r.get("edge_min") is not None and m.get("edge_iou_p05") is not None:
        checks.append(("edge_p05>=%.2f" % r["edge_min"], m["edge_iou_p05"] >= r["edge_min"]))
    if r.get("coh_min") is not None and m.get("flow_coherence_mean") is not None:
        checks.append(("coh>=%.2f" % r["coh_min"], m["flow_coherence_mean"] >= r["coh_min"]))
    if v:
        if r.get("mc_min") is not None and v.get("mc") is not None:
            checks.append(("mc>=%d" % r["mc_min"], v["mc"] >= r["mc_min"]))
        if v.get("sb") is not None:
            checks.append(("sb<=%d" % r["sb_max"], v["sb"] <= r["sb_max"]))
        if v.get("sg") is not None:
            checks.append(("sg<=%d" % r["sg_max"], v["sg"] <= r["sg_max"]))
    fails = [c for c, ok in checks if not ok]
    score, parts = (None, {})
    if extra:
        score, parts = composite(m.get("motion_energy_mean"), extra.get("dur"),
                                 extra.get("speed"), extra.get("loud"))
    if v and ((v.get("sb") or 0) >= 2 or (v.get("sg") or 0) >= 2):
        return "NG", ["vlm:sb/sg>=2"] + fails, score, parts
    # 合成スコアが使える場合はそちらを主判定（近接アップ等で energy が低くても強度は出る）
    if score is not None:
        lo, hi = TIER_SCORE[tier]
        ok = True
        if lo is not None:
            ok = ok and score >= lo
        if hi is not None:
            ok = ok and score <= hi
        if not ok:
            fails = [f"score{'<' if lo else '>'}{lo if lo else hi} (got {score})"] + fails
        return ("PASS" if ok and not (v and ((v.get('mc') or 0) < (RULES[tier].get('mc_min') or 0)))
                else "CHECK"), fails, score, parts
    if fails:
        return "CHECK", fails, score, parts
    return "PASS", [], score, parts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tiers", required=True)
    ap.add_argument("--metrics", required=True)
    ap.add_argument("--vlm", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", default=None)
    ap.add_argument("--design", default=None, help="cut 長・速度を持つ JSON（合成スコア用）")
    ap.add_argument("--clips-dir", default=None, help="音量計測用のクリップ置き場")
    args = ap.parse_args()
    tiers = json.load(open(args.tiers, encoding="utf-8"))
    vlm = json.load(open(args.vlm, encoding="utf-8")) if args.vlm and os.path.exists(args.vlm) else {}
    dmap = {}
    if args.design and os.path.exists(args.design):
        d = json.load(open(args.design, encoding="utf-8"))
        for c in d.get("cuts", []):
            dmap[c["clip"]] = c
    loud_cache = {}
    if args.clips_dir:
        import sys as _sys
        _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from rhythm_audit import clip_loudness, find_clip
    out = {}
    rows = []
    for tier in ("S", "A", "B"):
        for n in tiers.get(tier, []):
            mp = os.path.join(args.metrics, f"{n}.json")
            if not os.path.exists(mp):
                cand = [f for f in sorted(os.listdir(args.metrics))
                        if f.endswith(f"_{n}.json")]
                if not cand:
                    continue
                mp = os.path.join(args.metrics, cand[0])
            m = json.load(open(mp, encoding="utf-8"))
            v = vlm.get(n)
            extra = None
            if dmap.get(n):
                c = dmap[n]
                extra = {"dur": c.get("dur"), "speed": c.get("speed")}
                if args.clips_dir:
                    if n not in loud_cache:
                        p = find_clip(args.clips_dir, n)
                        loud_cache[n] = clip_loudness(p) if p else None
                    extra["loud"] = loud_cache[n]
            verdict, fails, score, parts = grade(tier, m, v, extra)
            if tier == "B" and score is not None and extra and extra.get("loud") is not None:
                # 静の判定に音量は使わない（台詞のある静カットがあるため）
                e2 = dict(extra)
                e2["loud"] = None
                verdict, fails, score, parts = grade(tier, m, v, e2)
            out[n] = {"tier": tier, "verdict": verdict, "fails": fails, "intensity_score": score,
                      "score_parts": parts,
                      "energy": m.get("motion_energy_mean"), "edge_p05": m.get("edge_iou_p05"),
                      "coherence": m.get("flow_coherence_mean"), "vlm": v}
            rows.append((tier, n, verdict, fails, m, v, score))
            print(f"[{tier}] {n:24s} {verdict:5s} score={score} fails={','.join(fails) or '-'} "
                  f"energy={m.get('motion_energy_mean')} edge={m.get('edge_iou_p05')} "
                  f"vlm={'-' if not v else (v.get('mc'), v.get('sb'), v.get('sg'))}", flush=True)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if args.md:
        L = ["# 強度ティア検品（S/A/B）", "",
             "| ティア | 素材 | 判定 | 強度スコア | 不合格項目 | energy | edge_p05 | coherence | VLM mc/sb/sg |",
             "|---|---|---|---:|---|---:|---:|---:|---|"]
        for tier, n, verdict, fails, m, v, score in rows:
            vv = "-" if not v else f"{v.get('mc')}/{v.get('sb')}/{v.get('sg')}"
            L.append(f"| {tier} | `{n}` | **{verdict}** | {score} | {', '.join(fails) or '-'} | "
                     f"{m.get('motion_energy_mean')} | {m.get('edge_iou_p05')} | "
                     f"{m.get('flow_coherence_mean')} | {vv} |")
        cnt = {}
        for r in rows:
            cnt[r[2]] = cnt.get(r[2], 0) + 1
        L += ["", f"**集計**: {cnt}", ""]
        os.makedirs(os.path.dirname(args.md) or ".", exist_ok=True)
        open(args.md, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
