#!/usr/bin/env python3
"""Summarize an inspection round (stage tag) from 8B frame VLM + mech + ArtiMuse.

Usage:
  python scripts/summarize_round.py --tag v8 [--manifest results/ref_variants_v8_manifest.json]
Outputs:
  results/ref_variants_<tag>_summary.json
  qa/ref_variants_<tag>_summary.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
RES = PROJECT / "results"
QA = PROJECT / "qa"
EXPECT_YES = {"script_fidelity", "ref_composition", "hand_ownership", "role_binding", "arm_connection"}
EXPECT_YES_PREFIX = ("character_identity", "outfit")


def expected_yes(key: str) -> bool:
    base = key.split(":")[0]
    return base in EXPECT_YES or base in EXPECT_YES_PREFIX


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True, help="e.g. v8 (uses ref_variants_<tag>_*)")
    ap.add_argument("--manifest", default="")
    ap.add_argument("--out-json", default="")
    ap.add_argument("--out-md", default="")
    args = ap.parse_args()
    tag = args.tag
    manifest_path = PROJECT / (args.manifest or f"results/ref_variants_{tag}_manifest.json")
    vlm_path = RES / f"ref_variants_{tag}_frame_vlm_8b.json"
    mech_path = RES / f"ref_variants_{tag}_mech_checks.json"
    art_path = RES / f"ref_variants_{tag}_artimuse.json"
    if not vlm_path.exists():
        raise SystemExit(f"missing {vlm_path}")
    manifest = json.loads(manifest_path.read_text())
    vlm = json.loads(vlm_path.read_text())
    mech = json.loads(mech_path.read_text()) if mech_path.exists() else {"cuts": []}
    art = json.loads(art_path.read_text()) if art_path.exists() else {"cuts": []}
    mech_by = {c["id"]: c.get("flags", []) for c in mech.get("cuts", [])}
    art_by = {c["id"]: c for c in art.get("cuts", [])}
    info_by = {c["id"]: c for c in manifest["cuts"]}
    cands = []
    for c in vlm["cuts"]:
        cid = c["id"]
        flags, yes = set(), {}
        for fr in c["frames"]:
            for k, v in fr["items"].items():
                if v["answer"] == "yes":
                    yes[k] = yes.get(k, 0) + 1
                ok = v["answer"] == "yes" if expected_yes(k) else v["answer"] == "no"
                if not ok:
                    flags.add(k)
        nonref = sorted(f for f in flags if f != "ref_composition")
        ac = art_by.get(cid)
        art_avg = round(sum(f["score"] for f in ac["frames"]) / len(ac["frames"]), 3) if ac else None
        cands.append({
            "id": cid, "base_cut": info_by.get(cid, {}).get("base_cut", cid.split("__")[0]),
            "seed": info_by.get(cid, {}).get("seed"),
            "flags": sorted(flags), "nonref_flags": nonref,
            "yes_counts": {k: f"{v}/{len(c['frames'])}" for k, v in sorted(yes.items())},
            "artimuse_avg": art_avg, "mech_flags": mech_by.get(cid, []),
        })
    cuts = {}
    for c in cands:
        cuts.setdefault(c["base_cut"], []).append(c)
    for cut, arr in cuts.items():
        arr.sort(key=lambda x: (len(x["nonref_flags"]), len(x["flags"]), -(x["artimuse_avg"] or 0)))
        for i, x in enumerate(arr, start=1):
            x["rank"] = i
    summary = {
        "tag": tag,
        "stage": manifest.get("stage"),
        "count": len(cands),
        "clean_nonref": sum(1 for c in cands if not c["nonref_flags"]),
        "flag_counts": {k: sum(1 for c in cands if k in c["nonref_flags"])
                        for k in sorted({k for c in cands for k in c["nonref_flags"]})},
        "cuts": cuts,
    }
    out_json = PROJECT / (args.out_json or f"results/ref_variants_{tag}_summary.json")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = [f"# Stage 1 inspection summary: {tag}", "",
          f"- candidates: {summary['count']}, clean (no non-ref flags): {summary['clean_nonref']}",
          f"- non-ref flag counts: " + (", ".join(f"{k}={v}" for k, v in summary["flag_counts"].items()) or "none"),
          "", "| cut | rank | id | non-ref flags | other flags | ArtiMuse | mech |",
          "|---|---:|---|---|---|---:|---|"]
    for cut in sorted(cuts, key=lambda s: (int(s.split("-")[0][1:]), int(s.split("-")[1][1:]))):
        for x in cuts[cut]:
            other = [f for f in x["flags"] if f == "ref_composition"]
            md.append(f"| {cut} | {x['rank']} | {x['id']} | {', '.join(x['nonref_flags']) or '-'} | "
                      f"{', '.join(other) or '-'} | {x['artimuse_avg'] if x['artimuse_avg'] is not None else '-'} | "
                      f"{', '.join(x['mech_flags']) or '-'} |")
    out_md = PROJECT / (args.out_md or f"qa/ref_variants_{tag}_summary.md")
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"wrote {out_json} and {out_md}")
    print(f"clean_nonref={summary['clean_nonref']}/{summary['count']} flags={summary['flag_counts']}")


if __name__ == "__main__":
    main()
