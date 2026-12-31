#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""STEAM HEART の合否判定（PLAN §6 観測ループの 3 軸ルール）。

usage:
    python3 scripts/grade_sp.py <name> [<name> ...]
    python3 scripts/grade_sp.py --all

入力: results/metrics/<name>.json / results/vlm/<name>.json / results/asr/<name>.json（任意）
出力: results/verdicts.json（追記）＋ 標準出力に表

判定（PLAN §6-2）:
  S: who_ok & action_ok & place_ok（カメラは camera_ok を参考値）
  A: 5 項目（A1 scale_change / A2 new_element / A3 輝度std>=45 / A4 動き>=0.05 / A5 パレット>=0.30）中 3 以上
  B: anatomy_ok かつ not artifacts かつ not blended かつ not extra_subjects
  PASS = S成立 かつ A>=3 かつ B成立
  それ以外: B 不成立 → RETRY(seed変更) / S不成立 → FIX(prompt) / A不足 → FIX(prompt に演出追加)
"""
import argparse
import glob
import json
import os

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MET = os.path.join(PROJ, "results", "metrics")
VLM = os.path.join(PROJ, "results", "vlm")
ASR = os.path.join(PROJ, "results", "asr")
VERD = os.path.join(PROJ, "results", "verdicts.json")


def load(path):
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except Exception:
            return None
    return None


def judge(name):
    m = load(os.path.join(MET, f"{name}.json")) or {}
    v = load(os.path.join(VLM, f"{name}.json")) or {}
    a = load(os.path.join(ASR, f"{name}.json"))
    s_ok = bool(v.get("who_ok") and v.get("action_ok") and v.get("place_ok"))
    b_ok = bool(v.get("anatomy_ok") and not v.get("artifacts") and not v.get("blended")
                and not v.get("extra_subjects"))
    lum = m.get("lum_std") or [0]
    mot = m.get("motion_ratio") or [0]
    pal = m.get("palette_area") or {}
    A1 = bool(v.get("scale_change"))
    A2 = bool(v.get("new_element"))
    A3 = (sum(lum) / max(1, len(lum))) >= 45
    A4 = (sum(mot) / max(1, len(mot))) >= 0.05
    A5 = sum(pal.values()) >= 0.30
    a_cnt = sum([A1, A2, A3, A4, A5])
    appeal = v.get("appeal")
    if s_ok and b_ok and a_cnt >= 3:
        verdict, nxt = "pass", "-"
    elif not b_ok:
        verdict, nxt = "retry", "seed+1 (同 cond)"
    elif not s_ok:
        verdict, nxt = "fix", "prompt 修正 → 再 encode"
    else:
        verdict, nxt = "fix", "演出を 1 文追加（寄り/俯瞰/前景/新要素）→ 再 encode"
    if v.get("verdict") == "fallback":
        verdict, nxt = "fallback", "代替カットへ"
    return dict(name=name, verdict=verdict, next=nxt, s_ok=s_ok, b_ok=b_ok,
                A={"A1_scale": A1, "A2_new": A2, "A3_contrast": A3, "A4_motion": A4,
                   "A5_palette": A5}, a_count=a_cnt, appeal=appeal,
                lum_std=round(sum(lum) / max(1, len(lum)), 1),
                motion=round(sum(mot) / max(1, len(mot)), 3),
                palette=round(sum(pal.values()), 3),
                vlm_verdict=v.get("verdict"), notes=v.get("notes"),
                asr=(a or {}).get("transcript"), asr_sim=(a or {}).get("similarity"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    names = list(args.names)
    if args.all:
        names = sorted(os.path.basename(p).replace(".json", "")
                       for p in glob.glob(os.path.join(MET, "*.json")))
    allv = {}
    if os.path.exists(VERD):
        try:
            allv = json.load(open(VERD, encoding="utf-8"))
        except Exception:
            allv = {}
    for n in names:
        r = judge(n)
        allv[n] = r
        print(f"{n:24s} {r['verdict']:8s} S={int(r['s_ok'])} B={int(r['b_ok'])} A={r['a_count']}/5 "
              f"appeal={r['appeal']} lum={r['lum_std']} mot={r['motion']} pal={r['palette']} "
              f"| {r['next']} | {(r['notes'] or '')[:60]}")
    with open(VERD, "w", encoding="utf-8") as f:
        json.dump(allv, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
