#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L6 リズム検品（汎用・作品非依存）：編集後の「緩急」を数値で測る。

usage:
    python3 scripts/rhythm_audit.py --design qa/rhythm_design_v2.json \
        --metrics results/motion --clips-dir "$XEPI_ROOT/ComfyUI/output/pih3" \
        --out results/rhythm_v2.json --md qa/rhythm_v2.md
    python3 scripts/rhythm_audit.py --design none --metrics results/motion \
        --out results/rhythm_v1.json --md qa/rhythm_v1.md      # 設計なしでカーブだけ

design JSON:
  {"targets": {"energy_ratio": 3.0, "loudness_gap_db": 8.0, "length_ratio": 0.6,
               "silence_count": 2, "max_calm_run": 3, "alternations": 10},
   "cuts": [{"idx": 0, "clip": "sp32_city_establish", "dur": 6.0, "speed": 1.0, "type": "calm"}, ...]}
  type は "calm"（静） / "intense"（動）。空なら metrics ディレクトリの全件でカーブのみ算出。
"""
import argparse
import json
import os
import re
import subprocess

METRIC_KEY = "motion_energy_mean"


def clip_loudness(mp4):
    try:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-i", mp4, "-af", "volumedetect",
                              "-f", "null", "-"], capture_output=True, text=True).stderr
        m = re.search(r"mean_volume:\s*(-?[0-9.]+)\s*dB", out)
        return float(m.group(1)) if m else None
    except Exception:
        return None


def find_clip(clips_dir, name):
    for suf in ("", "_t2", "_t3", "_t4"):
        p = os.path.join(clips_dir, f"{name}{suf}_00001_.mp4")
        if os.path.exists(p):
            return p
    return None


def longest(seq):
    best = cur = 0
    for t in seq:
        cur = cur + 1 if t else 0
        best = max(best, cur)
    return best


def design_checks(design, rows, loudness):
    calm = [r for r in rows if r["type"] == "calm"]
    inten = [r for r in rows if r["type"] == "intense"]
    ce = [r["energy"] for r in calm if r["energy"] is not None]
    ie = [r["energy"] for r in inten if r["energy"] is not None]
    cl = [r["loudness_db"] for r in calm if r["loudness_db"] is not None]
    il = [r["loudness_db"] for r in inten if r["loudness_db"] is not None]
    cd = [r["dur"] for r in calm if r["dur"]]
    idur = [r["dur"] for r in inten if r["dur"]]
    got = {}
    if ce and ie:
        got["energy_ratio"] = round((sum(ie) / len(ie)) / (sum(ce) / len(ce)), 2)
    if cl and il:
        got["loudness_gap_db"] = round(sum(il) / len(il) - sum(cl) / len(cl), 1)
    if cd and idur:
        got["length_ratio"] = round((sum(idur) / len(idur)) / (sum(cd) / len(cd)), 2)
    got["silence_count"] = sum(1 for x in loudness if x <= -45)
    types = [r["type"] for r in rows]
    got["max_calm_run"] = longest([t == "calm" for t in types])
    got["max_intense_run"] = longest([t == "intense" for t in types])
    got["alternations"] = sum(1 for a, b in zip(types[:-1], types[1:]) if a != b)
    tg = design.get("targets") or {}
    checks = {}
    for k, op in (("energy_ratio", ">="), ("loudness_gap_db", ">="), ("length_ratio", "<="),
                  ("silence_count", ">="), ("max_calm_run", ">="), ("max_intense_run", "<="),
                  ("alternations", ">=")):
        if k in tg and k in got:
            checks[k] = (got[k] >= tg[k]) if op == ">=" else (got[k] <= tg[k])
    return {"design_metrics": got, "checks": checks, "pass": all(checks.values()) if checks else None}


def write_md(path, res):
    L = ["# リズム検品（緩急）", "", f"- カット数 {res['n_cuts']} / 平均エネルギー {res['energy_mean']}", "",
         "| # | 素材 | 種別 | 秒 | 速度 | エネルギー | 音量 dB |", "|---:|---|---|---:|---:|---:|---:|"]
    for r in res["rows"]:
        L.append(f"| {r['idx']} | `{r['clip']}` | {r['type'] or '-'} | {r['dur'] or '-'} | {r['speed']} | "
                 f"{r['energy']} | {r['loudness_db']} |")
    if "design_metrics" in res:
        L += ["", "## 設計との比較", "", "```json",
              json.dumps(res["design_metrics"], ensure_ascii=False, indent=1), "```", "",
              "## チェック", "", "```json", json.dumps(res.get("checks", {}), ensure_ascii=False),
              "```", "", f"**PASS: {res.get('pass')}**", ""]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True, help="design JSON or 'none'")
    ap.add_argument("--metrics", required=True)
    ap.add_argument("--clips-dir", default=None)
    ap.add_argument("--parts-metrics", default=None,
                    help="編集後のパーツ（results/edit_v2）を motion_audit した metrics ディレクトリ。"
                         "指定時は energy をパーツ実測から取る（速度・トリムが反映される）")
    ap.add_argument("--master-wav", default=None,
                    help="編集後のマスター音声（WAV）。指定時は音量をマスターの区間 RMS から測る（ミュートが反映される）")
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", default=None)
    args = ap.parse_args()
    design = None if args.design.lower() == "none" else json.load(open(args.design, encoding="utf-8"))
    cuts = (design or {}).get("cuts") or []
    if not cuts:
        names = sorted(f[:-5] for f in os.listdir(args.metrics)
                       if f.endswith(".json") and f != "verdicts_motion.json")
        cuts = [{"idx": i, "clip": n, "dur": None, "speed": 1.0, "type": None}
                for i, n in enumerate(names)]
    rows = []
    for c in cuts:
        n = c["clip"]
        mp = os.path.join(args.metrics, f"{n}.json")
        m = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}
        energy_override = None
        if args.parts_metrics and os.path.isdir(args.parts_metrics):
            for fp in sorted(os.listdir(args.parts_metrics)):
                if fp.endswith(".json") and fp[:-5].endswith(n):
                    pm = json.load(open(os.path.join(args.parts_metrics, fp), encoding="utf-8"))
                    energy_override = pm.get(METRIC_KEY)
                    break
        loud = None
        if args.clips_dir:
            p = find_clip(args.clips_dir, n)
            if p:
                loud = clip_loudness(p)
        rows.append({"idx": c.get("idx"), "clip": n, "type": c.get("type"), "dur": c.get("dur"),
                     "speed": c.get("speed"),
                     "energy": energy_override if energy_override is not None else m.get(METRIC_KEY),
                     "loudness_db": loud, "hold": c.get("hold", 0.0)})
    if args.master_wav and os.path.exists(args.master_wav):
        import numpy as _np
        sr = 48000
        raw = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.master_wav,
                              "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                             capture_output=True).stdout
        pcm = _np.frombuffer(raw, dtype=_np.float32)
        tpos = 0.0
        for r in rows:
            d = (r.get("dur") or 0.0) + (r.get("hold") or 0.0)
            if d <= 0:
                continue
            seg = pcm[int(tpos * sr): int((tpos + d) * sr)]
            if len(seg) > 0:
                rms = float(_np.sqrt(_np.mean(seg ** 2)) + 1e-9)
                r["loudness_db"] = round(float(20 * _np.log10(rms)), 1)
            tpos += d
    es = [r["energy"] for r in rows if r["energy"] is not None]
    ls = [r["loudness_db"] for r in rows if r["loudness_db"] is not None]
    ds = [r["dur"] for r in rows if r["dur"] is not None]
    res = {"n_cuts": len(rows), "rows": rows,
           "energy_mean": round(sum(es) / len(es), 4) if es else None,
           "energy_min": round(min(es), 4) if es else None,
           "energy_max": round(max(es), 4) if es else None,
           "loudness_mean_db": round(sum(ls) / len(ls), 1) if ls else None}
    if len(es) >= 2:
        res["contrast_index"] = round(
            sum(abs(a - b) for a, b in zip(es[:-1], es[1:])) / (len(es) - 1) / (sum(es) / len(es)), 3)
        srt = sorted(es)
        med = srt[len(srt) // 2]
        signs = [1 if e >= med else -1 for e in es]
        res["alternations"] = sum(1 for a, b in zip(signs[:-1], signs[1:]) if a != b)
        res["calm_share"] = round(sum(1 for e in es if e < 0.5 * med) / len(es), 3)
        res["median_energy"] = round(med, 4)
    if len(ls) >= 2:
        res["loudness_contrast_db"] = round(
            sum(abs(a - b) for a, b in zip(ls[:-1], ls[1:])) / (len(ls) - 1), 1)
        res["silence_count"] = sum(1 for x in ls if x <= -45)
    if len(ds) >= 2:
        mean = sum(ds) / len(ds)
        var = sum((x - mean) ** 2 for x in ds) / len(ds)
        res["dur_mean"] = round(mean, 2)
        res["dur_cv"] = round((var ** 0.5) / mean, 3)
    if design and any(r["type"] for r in rows):
        res.update(design_checks(design, rows, ls))
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    json.dump(res, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, ensure_ascii=False, indent=1))
    if args.md:
        write_md(args.md, res)


if __name__ == "__main__":
    main()
