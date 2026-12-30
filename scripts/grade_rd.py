#!/usr/bin/env python3
"""10 shot-direction grading: verdicts (anchor-relative depth), aggregates, WF pick (--set-wf)."""
import argparse
import json
import os
from collections import defaultdict
from pathlib import Path

REPO = Path("/home/kage/xePiflowH3-B65")
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
R = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
EV = Path(R) / "verify_thirdparty" / "eval"
MAN = REPO / "prompts" / "shot_direction" / "rd_manifest.json"
RES = Path(R) / "verify_thirdparty" / "rd_results.jsonl"


def num(d, k):
    try:
        return int(d.get(k))
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set-wf", action="store_true")
    a = ap.parse_args()
    man = json.load(open(MAN, encoding="utf-8"))
    vlm = json.load(open(EV / "rd_vlm.json", encoding="utf-8"))
    met = json.load(open(EV / "rd_metrics.json", encoding="utf-8")) if (EV / "rd_metrics.json").exists() else {}
    walls = {}
    if RES.exists():
        for line in open(RES, encoding="utf-8"):
            line = line.strip()
            if line.startswith("{"):
                try:
                    j = json.loads(line)
                except Exception:
                    continue
                if j.get("step") != "encode":
                    walls[j.get("name")] = j

    anchor_depths = [num((vlm.get(k) or {}).get("parsed") or {}, "staging_depth") for k in ("anchor_c3", "anchor_c4")]
    anchor_depths = [x for x in anchor_depths if x is not None]
    anchor = round(sum(anchor_depths) / len(anchor_depths), 2) if anchor_depths else None
    depth_floor = max(6, (anchor - 1) if anchor is not None else 6)

    rows = []
    for c in man:
        cid = c["id"]
        p = (vlm.get(cid) or {}).get("parsed") or {}
        m = met.get(cid) or {}
        mc, sb, sg = num(p, "motion_complete"), num(p, "structural_break"), num(p, "smear_ghost")
        sep, dep = num(p, "style_separation"), num(p, "staging_depth")
        if mc is None or sb is None or sg is None:
            v = "unknown"
        elif mc <= 2 or sb >= 4:
            v = "fail"
        elif mc >= 3 and sb <= 2 and sg <= 2 and (sep or 0) >= 3 and dep is not None and dep >= depth_floor:
            v = "pass"
        else:
            v = "conditional"
        w = (walls.get(f"rd_{cid}") or {}).get("wall")
        rows.append({"id": cid, "group": c["group"], "mode": c["mode"], "world": c["world"], "bg": c["bg"],
                     "chars": ",".join(c["chars"]), "elements": c.get("elements", ""), "verdict": v,
                     "depth": dep, "mc": mc, "sb": sb, "sg": sg, "sep": sep,
                     "reveal": num(p, "reveal_clarity"), "react": num(p, "reaction_acting"),
                     "camdyn": num(p, "camera_dynamics"),
                     "wall": w, "diff_mean": m.get("diff_mean"), "lap_p95": m.get("lap_p95"), "block16": m.get("block16"),
                     "notes": (p.get("notes") or "")[:240] if isinstance(p.get("notes"), str) else ""})
    json.dump({"anchor_depths": anchor_depths, "anchor_mean": anchor, "depth_floor": depth_floor, "rows": rows},
              open(EV / "rd_rows.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    def agg(key):
        out = defaultdict(lambda: {"n": 0, "pass": 0, "conditional": 0, "fail": 0, "unknown": 0,
                                   "depth": [], "mc": [], "sb": [], "sg": []})
        for r in rows:
            g = out[r[key] or "?"]
            g["n"] += 1
            g[r["verdict"]] += 1
            for k in ("depth", "mc", "sb", "sg"):
                if r[k] is not None:
                    g[k].append(r[k])
        res = {}
        for k, v in out.items():
            res[k] = {"n": v["n"], "pass": v["pass"], "conditional": v["conditional"], "fail": v["fail"],
                      "unknown": v["unknown"],
                      "avg_depth": round(sum(v["depth"]) / len(v["depth"]), 2) if v["depth"] else None,
                      "avg_mc": round(sum(v["mc"]) / len(v["mc"]), 2) if v["mc"] else None,
                      "avg_sb": round(sum(v["sb"]) / len(v["sb"]), 2) if v["sb"] else None,
                      "avg_sg": round(sum(v["sg"]) / len(v["sg"]), 2) if v["sg"] else None}
        return res

    by_el = defaultdict(lambda: {"n": 0, "pass": 0, "conditional": 0, "fail": 0, "depth": []})
    for r in rows:
        for e in [x.strip() for x in (r["elements"] or "").split(",") if x.strip()]:
            g = by_el[e]
            g["n"] += 1
            g[r["verdict"]] += 1
            if r["depth"] is not None:
                g["depth"].append(r["depth"])
    el_summary = {k: {"n": v["n"], "pass": v["pass"], "conditional": v["conditional"], "fail": v["fail"],
                      "avg_depth": round(sum(v["depth"]) / len(v["depth"]), 2) if v["depth"] else None}
                  for k, v in sorted(by_el.items())}

    pair = {}
    if (EV / "rd_vlm_pair.json").exists():
        try:
            pj = json.load(open(EV / "rd_vlm_pair.json", encoding="utf-8"))
            first = 0
            for v in pj.values():
                r1 = (v.get("rounds") or {}).get("ref_first", {}).get("prefer")
                r2 = (v.get("rounds") or {}).get("cand_first", {}).get("prefer")
                if r1 == "1" and r2 == "1":
                    first += 1
            pair = {"n": len(pj), "always_image1": first,
                    "note": "pairwise comparison vs reference; %d/%d picked image 1 in BOTH orders -> positional bias, unusable" % (first, len(pj))}
        except Exception:
            pair = {}

    summary = {"n": len(rows), "pairwise": pair,
               "verdict": {k: sum(1 for r in rows if r["verdict"] == k) for k in ("pass", "conditional", "fail", "unknown")},
               "anchor_depths": anchor_depths, "anchor_mean": anchor, "depth_floor": depth_floor,
               "by_group": agg("group"), "by_world": agg("world"), "by_char": agg("chars"),
               "by_elements": el_summary, "rows": rows}
    json.dump(summary, open(EV / "rd_judgment.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("rows", len(rows), "verdict", summary["verdict"], "anchor", anchor_depths, anchor, "floor", depth_floor)
    for g, v in summary["by_group"].items():
        print("  %-3s n=%2d P/C/F=%d/%d/%d depth=%s" % (g, v["n"], v["pass"], v["conditional"], v["fail"], v["avg_depth"]))

    if a.set_wf:
        picks = []
        for g, limit in (("R", 3), ("I", 2), ("F", 2)):
            xs = [r for r in rows if r["group"] == g and r["verdict"] == "pass"]
            xs.sort(key=lambda r: (-(r["depth"] or 0), (r["sb"] or 0) + (r["sg"] or 0), -(r["mc"] or 0)))
            picks += xs[:limit]
            # tier B: conditional but depth == anchor_mean - 1 (near-reference staging)
            if len(xs) < limit:
                ys = [r for r in rows if r["group"] == g and r["verdict"] == "conditional"
                      and r["depth"] is not None and anchor is not None and r["depth"] >= anchor - 1]
                ys.sort(key=lambda r: (-(r["depth"] or 0), (r["sb"] or 0) + (r["sg"] or 0), -(r["mc"] or 0)))
                picks += ys[:limit - len(xs)]
        xs = [r for r in rows if r["group"].startswith("C") and r["mode"] == "r2v" and r["verdict"] == "pass"]
        picks += xs
        pick_ids = {r["id"] for r in picks}
        for c in man:
            r = next((x for x in picks if x["id"] == c["id"]), None)
            if r:
                tier = "pass(参照級)" if r["verdict"] == "pass" else "near(参照−1)"
                c["wf"] = True
                c["wf_name"] = f"h3_rd_{c['id']}.json"
                w = (walls.get(f"rd_{c['id']}") or {}).get("wall")
                c["rec"] = {"status": "success", "wall": w, "denoise_s": None, "output": f"rd_{c['id']}_00001_.mp4"}
                c["note"] = (f"10 shot-direction ({c['group']}) [{tier}]: world={c['world']}, chars={','.join(c['chars'])}, "
                             f"elements={c.get('elements','')} / {c['action']} / camera: {c['camera']} / "
                             f"depth={r['depth']} mc={r['mc']} sb={r['sb']} sg={r['sg']} sep={r['sep']} "
                             f"reveal={r['reveal']} react={r['react']} camdyn={r['camdyn']} / "
                             f"864x480 124f seed42 4step+turbo4step Singularity V3")
            else:
                c["wf"] = False
        json.dump(man, open(MAN, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("WF picks", sorted(pick_ids))


if __name__ == "__main__":
    main()
