#!/usr/bin/env python3
"""09 grading: verdicts, catalog aggregates, optional WF representative selection (--set-wf)."""
import argparse
import json
import os
from collections import defaultdict
from pathlib import Path

REPO = Path("/home/kage/xePiflowH3-B65")
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
R = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
EV = Path(R) / "verify_thirdparty" / "eval"
MAN = REPO / "prompts" / "film_steam" / "pk_manifest.json"
RES = Path(R) / "verify_thirdparty" / "pk_results.jsonl"

CAM_PRIO = ["cam_pushin", "cam_snapzoom", "cam_whip", "cam_tilt", "cam_lowtrack", "cam_overhead"]
PK_PRIO = ["mv_vault", "mv_leap", "mv_wallrun", "mv_slide", "mv_roll", "mv_climb"]


def num(d, k):
    v = d.get(k) if isinstance(d, dict) else None
    try:
        return int(v)
    except Exception:
        return None


def is_sb(g):
    return g in ("sb1", "sb2", "sb3")


def verdict(c, p):
    g = c.get("group", "")
    mc, sb, sg = num(p, "motion_complete"), num(p, "structural_break"), num(p, "smear_ghost")
    if mc is None or sb is None or sg is None:
        return "unknown"
    if mc <= 2 or sb >= 4:
        return "fail"
    ok = mc >= 3 and sb <= 2 and sg <= 2
    if g == "stylemix":
        ok = ok and (num(p, "style_separation") or 0) >= 3
    if g == "camera":
        ok = ok and (num(p, "camera_readability") or 0) >= 3
    if is_sb(g):
        ok = ok and (num(p, "beat_legibility") or 0) >= 3
    return "pass" if ok else "conditional"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set-wf", action="store_true")
    a = ap.parse_args()
    man = json.load(open(MAN, encoding="utf-8"))
    vlm = json.load(open(EV / "pk_vlm.json", encoding="utf-8")) if (EV / "pk_vlm.json").exists() else {}
    met = json.load(open(EV / "pk_metrics.json", encoding="utf-8")) if (EV / "pk_metrics.json").exists() else {}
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
        p = (vlm.get(cid) or {}).get("parsed") or {}
        m = met.get(cid) or {}
        rows.append({"id": cid, "group": c["group"], "world": c["world"], "char": c["char"], "method": c["method"],
                     "bg": c["bg"], "verdict": verdict(c, p),
                     "mc": num(p, "motion_complete"), "sp": num(p, "speed_power"), "sb": num(p, "structural_break"),
                     "sg": num(p, "smear_ghost"), "tc": num(p, "temporal_consistency"),
                     "spr": num(p, "subject_preservation"), "sm": num(p, "style_match"),
                     "sep": num(p, "style_separation"), "cr": num(p, "camera_readability"),
                     "beat": num(p, "beat_legibility"),
                     "notes": (p.get("notes") or "")[:220] if isinstance(p.get("notes"), str) else "",
                     "diff_mean": m.get("diff_mean"), "lap_p95": m.get("lap_p95"), "block16": m.get("block16")})
    def agg(key):
        out = defaultdict(lambda: {"n": 0, "pass": 0, "conditional": 0, "fail": 0, "unknown": 0, "mc": [], "sb": [], "sg": []})
        for r in rows:
            g = out[r[key] or "?"]
            g["n"] += 1
            g[r["verdict"]] += 1
            for k in ("mc", "sb", "sg"):
                if r[k] is not None:
                    g[k].append(r[k])
        return {k: {"n": v["n"], "pass": v["pass"], "conditional": v["conditional"], "fail": v["fail"],
                    "unknown": v["unknown"],
                    "avg_mc": round(sum(v["mc"]) / len(v["mc"]), 2) if v["mc"] else None,
                    "avg_sb": round(sum(v["sb"]) / len(v["sb"]), 2) if v["sb"] else None,
                    "avg_sg": round(sum(v["sg"]) / len(v["sg"]), 2) if v["sg"] else None}
                for k, v in out.items()}

    summary = {"n": len(rows),
               "pass": sum(1 for r in rows if r["verdict"] == "pass"),
               "conditional": sum(1 for r in rows if r["verdict"] == "conditional"),
               "fail": sum(1 for r in rows if r["verdict"] == "fail"),
               "unknown": sum(1 for r in rows if r["verdict"] == "unknown"),
               "by_group": agg("group"), "by_world": agg("world"), "by_char": agg("char"),
               "by_method": agg("method"), "rows": rows}
    json.dump(summary, open(EV / "pk_judgment.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: summary[k] for k in ("n", "pass", "conditional", "fail", "unknown")}))

    if a.set_wf:
        picks = []
        sm = [r for r in rows if r["group"] == "stylemix" and r["verdict"] == "pass" and r["sep"] is not None]
        bestm, bestscore = None, -1
        for m in ("a", "b", "c"):
            xs = [r["sep"] for r in sm if r["method"] == m]
            if xs and sum(xs) / len(xs) > bestscore:
                bestm, bestscore = m, sum(xs) / len(xs)
        if bestm:
            picks += [r for r in sm if r["method"] == bestm][:2]
        for cid in CAM_PRIO:
            if len([r for r in picks if r["group"] == "camera"]) >= 3:
                break
            rr = next((r for r in rows if r["id"] == cid and r["verdict"] == "pass"), None)
            if rr:
                picks.append(rr)
        for cid in PK_PRIO:
            if len([r for r in picks if r["group"] == "parkour"]) >= 3:
                break
            rr = next((r for r in rows if r["id"] == cid and r["verdict"] == "pass"), None)
            if rr:
                picks.append(rr)
        for g in ("sb1", "sb2", "sb3"):
            xs = [r for r in rows if r["group"] == g and r["verdict"] == "pass"]
            xs.sort(key=lambda r: (-(r["mc"] or 0), (r["sb"] or 0) + (r["sg"] or 0), -(r["beat"] or 0)))
            if xs:
                picks.append(xs[0])
        xs = [r for r in rows if r["group"] == "charworld" and r["verdict"] == "pass"]
        xs.sort(key=lambda r: (-(r["mc"] or 0), (r["sb"] or 0) + (r["sg"] or 0)))
        if xs:
            picks.append(xs[0])
        pick_ids = {r["id"] for r in picks}
        for c in man:
            if c["id"] in pick_ids:
                r = next(x for x in picks if x["id"] == c["id"])
                w = walls.get(f"pk_{c['id']}") or {}
                c["wf"] = True
                c["wf_name"] = f"h3_pk_{c['id']}.json"
                c["rec"] = {"status": "success", "wall": w.get("wall"), "denoise_s": None,
                            "output": f"pk_{c['id']}_00001_.mp4"}
                c["note"] = (f"09 catalog ({c['group']}): world={c['world']}, char={c['char']}, method={c['method']}, "
                             f"{c['action']} / camera: {c['camera']} / rubric mc={r['mc']} sp={r['sp']} sb={r['sb']} sg={r['sg']}"
                             f" sep={r['sep']} cr={r['cr']} beat={r['beat']} / 864x480 124f seed42 4step+turbo4step Singularity V3")
            else:
                c["wf"] = False
        json.dump(man, open(MAN, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("best_stylemix_method", bestm, "WF picks", sorted(pick_ids))


if __name__ == "__main__":
    main()

