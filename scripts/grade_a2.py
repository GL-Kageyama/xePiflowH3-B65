#!/usr/bin/env python3
"""A2 grading: rubric verdicts, aggregates (map), and optional WF selection into the manifest."""
import argparse
import json
import os
from collections import defaultdict
from pathlib import Path

REPO = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
R = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
EV = Path(R) / "verify_thirdparty" / "eval"
MAN = REPO / "prompts" / "fast_motion" / "a2_manifest.json"
RES = Path(R) / "verify_thirdparty" / "a2_results.jsonl"


def num(d, key, default=None):
    v = d.get(key) if isinstance(d, dict) else None
    try:
        return int(v)
    except Exception:
        return default


def verdict(p):
    mc = num(p, "motion_complete")
    sb = num(p, "structural_break")
    sg = num(p, "smear_ghost")
    if mc is None or sb is None or sg is None:
        return "unknown"
    if mc <= 2 or sb >= 4:
        return "fail"
    if mc >= 3 and sb <= 2 and sg <= 2:
        return "pass"
    return "conditional"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set-wf", action="store_true", help="mark representative pass cases wf=true in manifest")
    ap.add_argument("--max-wf", type=int, default=8)
    a = ap.parse_args()

    man = json.load(open(MAN, encoding="utf-8"))
    met = json.load(open(EV / "a2_metrics.json", encoding="utf-8")) if (EV / "a2_metrics.json").exists() else {}
    vlm = json.load(open(EV / "a2_vlm.json", encoding="utf-8")) if (EV / "a2_vlm.json").exists() else {}
    walls = {}
    if RES.exists():
        for line in open(RES, encoding="utf-8"):
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                j = json.loads(line)
            except Exception:
                continue
            if j.get("step") == "encode":
                continue
            walls[j.get("name")] = j

    rows = []
    for c in man:
        cid = c["id"]
        v = (vlm.get(cid) or {}).get("parsed") or {}
        m = met.get(cid) or {}
        vd = verdict(v) if v else "unknown"
        rows.append({"id": cid, "block": c["block"], "class": c["class"], "style": c["style"],
                     "place": c["place"], "motion": c["motion"], "verdict": vd,
                     "motion_complete": num(v, "motion_complete"), "speed_power": num(v, "speed_power"),
                     "structural_break": num(v, "structural_break"), "smear_ghost": num(v, "smear_ghost"),
                     "temporal_consistency": num(v, "temporal_consistency"),
                     "subject_preservation": num(v, "subject_preservation"), "style_match": num(v, "style_match"),
                     "notes": v.get("notes", "")[:240] if isinstance(v.get("notes"), str) else "",
                     "diff_mean": m.get("diff_mean"), "diff_p95": m.get("diff_p95"),
                     "lap_p95": m.get("lap_p95"), "block16": m.get("block16")})
    def agg(key):
        out = defaultdict(lambda: {"n": 0, "pass": 0, "conditional": 0, "fail": 0, "unknown": 0,
                                   "mc": [], "sb": [], "sg": [], "sp": []})
        for r in rows:
            g = out[r[key] or "?"]
            g["n"] += 1
            g[r["verdict"]] += 1
            for k, kk in (("mc", "motion_complete"), ("sb", "structural_break"),
                          ("sg", "smear_ghost"), ("sp", "speed_power")):
                if r[kk] is not None:
                    g[k].append(r[kk])
        res = {}
        for k, g in out.items():
            res[k] = {"n": g["n"], "pass": g["pass"], "conditional": g["conditional"], "fail": g["fail"],
                      "unknown": g["unknown"],
                      "avg_motion_complete": round(sum(g["mc"]) / len(g["mc"]), 2) if g["mc"] else None,
                      "avg_structural_break": round(sum(g["sb"]) / len(g["sb"]), 2) if g["sb"] else None,
                      "avg_smear_ghost": round(sum(g["sg"]) / len(g["sg"]), 2) if g["sg"] else None,
                      "avg_speed_power": round(sum(g["sp"]) / len(g["sp"]), 2) if g["sp"] else None}
        return res

    summary = {"n": len(rows),
               "pass": sum(1 for r in rows if r["verdict"] == "pass"),
               "conditional": sum(1 for r in rows if r["verdict"] == "conditional"),
               "fail": sum(1 for r in rows if r["verdict"] == "fail"),
               "unknown": sum(1 for r in rows if r["verdict"] == "unknown"),
               "by_block": agg("block"), "by_class": agg("class"), "by_style": agg("style"),
               "by_place": agg("place"), "rows": rows}
    json.dump(summary, open(EV / "a2_judgment.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: summary[k] for k in ("n", "pass", "conditional", "fail", "unknown")}, ensure_ascii=False))

    if a.set_wf:
        picks, seen = [], set()
        cand = [r for r in rows if r["verdict"] == "pass"]
        cand.sort(key=lambda r: (-(r["motion_complete"] or 0), (r["structural_break"] or 0) + (r["smear_ghost"] or 0),
                                 -(r["speed_power"] or 0)))
        for r in cand:
            if r["class"] in seen:
                continue
            seen.add(r["class"]); picks.append(r)
            if len(picks) >= a.max_wf:
                break
        pick_ids = {r["id"] for r in picks}
        for c in man:
            if c["id"] in pick_ids:
                r = next(x for x in picks if x["id"] == c["id"])
                w = walls.get(f"a2_{c['id']}") or {}
                c["wf"] = True
                c["wf_name"] = f"h3_tp_singularity_v3_a2_{c['id']}.json"
                c["rec"] = {"status": "success", "wall": w.get("wall"), "denoise_s": None,
                            "output": f"a2_{c['id']}_00001_.mp4"}
                c["note"] = (f"A2 fast-motion ({r['block']}): {c['style']}, {c['place']}, {c['motion']} [{r['class']}] "
                             f"/ rubric motion_complete={r['motion_complete']} speed={r['speed_power']} "
                             f"break={r['structural_break']} smear={r['smear_ghost']} "
                             f"/ 864x480 124f seed42 4step+turbo4step Singularity V3")
            else:
                c["wf"] = False
        json.dump(man, open(MAN, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("WF picks:", sorted(pick_ids))


if __name__ == "__main__":
    main()

