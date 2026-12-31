#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""高速モーション検品の合否判定（汎用・作品非依存）。

usage:
    python3 scripts/motion_grade.py --metrics results/motion --vlm results/motion/vlm_motion.json \
        --thresholds qa/motion/thresholds.json --out results/motion/verdicts_motion.json \
        --md qa/motion/MOTION_QA.md --names a b c

判定ルール（PLAN §6-5b・2027-01-01 校正で改訂）:
  * 校正で「カメラ自体が速い」合格カット（pk_cam_pushin / pk_cam_whip）が
    指標だけでは誤検出されることが分かったため、**指標はスクリーニング**、
    **VLM の sb/sg・dir_ok・one_action が確定**という 2 段階にした。
  1. VLM  sb >= 2 or sg >= 2                  -> NG（再生成）
  2. VLM  dir_ok=false or one_action=false    -> NG（再生成）
  3. VLM  verdict == "fallback"               -> NG（代替カット）
  4. VLM が無い場合: 指標違反があれば CHECK、無ければ PASS
  5. VLM が pass でも指標違反が 2 つ以上（合計）-> CHECK（要目視・再生成候補）
  6. それ以外                                  -> PASS（advisory は記録のみ）
"""
import argparse
import json
import os

METRIC_KEYS = ["edge_iou_p05", "edge_iou_min", "peak_stability", "flow_coherence_mean",
               "flow_div_p95", "flicker_max", "area_spike_max", "centroid_jump_max",
               "dir_flip_count"]


def breach(value, spec):
    if spec["direction"] == "higher_better":
        return value < spec["threshold"]
    return value > spec["threshold"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--metrics", required=True)
    ap.add_argument("--vlm", default=None)
    ap.add_argument("--thresholds", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", default=None)
    ap.add_argument("--names", nargs="*", default=[])
    args = ap.parse_args()
    th = json.load(open(args.thresholds, encoding="utf-8"))["metrics"]
    vlm = json.load(open(args.vlm, encoding="utf-8")) if args.vlm and os.path.exists(args.vlm) else {}
    names = args.names or sorted(os.path.splitext(f)[0] for f in os.listdir(args.metrics)
                                 if f.endswith(".json") and f != "verdicts_motion.json")
    res = {}
    rows = []
    for n in names:
        p = os.path.join(args.metrics, f"{n}.json")
        if not os.path.exists(p):
            continue
        m = json.load(open(p, encoding="utf-8"))
        v = vlm.get(n)
        ok_breaches, weak_breaches, detail = [], [], {}
        for k in METRIC_KEYS:
            if k not in th or k not in m:
                continue
            spec = th[k]
            b = breach(m[k], spec)
            if b:
                detail[k] = {"value": m[k], "threshold": spec["threshold"],
                             "direction": spec["direction"], "separation": spec["separation"]}
                (ok_breaches if spec["separation"] == "ok" else weak_breaches).append(k)
        reasons = []
        if v:
            if (v.get("sb") or 0) >= 2:
                reasons.append("vlm:sb")
            if (v.get("sg") or 0) >= 2:
                reasons.append("vlm:sg")
            if v.get("dir_ok") is False:
                reasons.append("vlm:dir")
            if v.get("one_action") is False:
                reasons.append("vlm:one_action")
            if (v.get("verdict") or "").lower() == "fallback":
                reasons.append("vlm:fallback")
        metric_breaches = ok_breaches + weak_breaches
        advisory = [f"{k}({m[k]})" for k in metric_breaches]
        if reasons:
            verdict = "NG"
        elif not v:
            verdict = "CHECK" if metric_breaches else "PASS"
        elif len(metric_breaches) >= 2:
            verdict = "CHECK"
            reasons = [f"metric:{k}" for k in metric_breaches]
        else:
            verdict = "PASS"
        res[n] = {"verdict": verdict, "reasons": reasons, "advisory": advisory,
                  "ok_breaches": ok_breaches, "weak_breaches": weak_breaches,
                  "detail": detail, "vlm": v,
                  "metrics": {k: m.get(k) for k in METRIC_KEYS}}
        rows.append((n, verdict, reasons, v, m, detail))
        print(f"{n:22s} {verdict:5s} reasons={','.join(reasons) or '-'} "
              f"vlm(mc/sb/sg)={'-' if not v else (v.get('mc'), v.get('sb'), v.get('sg'))} "
              f"coh={m.get('flow_coherence_mean')} div95={m.get('flow_div_p95')}", flush=True)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    if args.md:
        L = ["# 高速モーション検品 — MOTION_QA", "",
             "指標: `scripts/motion_audit.py`（全フレーム解析）／VLM: `scripts/motion_vlm.py`（12 コマ密シート）／"
             "判定: `scripts/motion_grade.py`（`qa/motion/thresholds.json`）", "",
             "| 素材 | 判定 | 理由 | VLM mc/sb/sg | coherence | div_p95 | edge_p05 | peak_stab | area_spike | centroid |",
             "|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
        for n, verdict, reasons, v, m, detail in rows:
            vv = "-" if not v else f"{v.get('mc')}/{v.get('sb')}/{v.get('sg')}"
            L.append(f"| `{n}` | **{verdict}** | {', '.join(reasons) or '-'} | {vv} | "
                     f"{m.get('flow_coherence_mean')} | {m.get('flow_div_p95')} | {m.get('edge_iou_p05')} | "
                     f"{m.get('peak_stability')} | {m.get('area_spike_max')} | {m.get('centroid_jump_max')} |")
        npass = sum(1 for r in rows if r[1] == "PASS")
        L += ["", f"**PASS {npass} / {len(rows)}**", ""]
        os.makedirs(os.path.dirname(args.md) or ".", exist_ok=True)
        open(args.md, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
