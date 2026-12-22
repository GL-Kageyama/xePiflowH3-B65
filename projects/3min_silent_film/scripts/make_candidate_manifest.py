#!/usr/bin/env python3
"""Build a multi-candidate manifest from the Stage-1 probe manifest.

Candidate 1 is the existing probe output; candidates 2..N reuse the same
cond cache with additional seeds and write to pih3/film_probe_cand/.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="results/probe_manifest.json")
    ap.add_argument("--out", default="results/probe_candidates_manifest.json")
    ap.add_argument("--count", type=int, default=2)
    ap.add_argument("--seed-step", type=int, default=1000)
    args = ap.parse_args()
    base = json.loads((PROJECT / args.base).read_text(encoding="utf-8"))
    cands = []
    for cut in base["cuts"]:
        cid = cut["id"]
        for k in range(1, args.count + 1):
            c = dict(cut)
            c["base_cut"] = cid
            c["candidate"] = k
            c["id"] = f"{cid}__c{k:02d}"
            if k == 1:
                c["seed"] = cut["seed"]
                c["output_prefix"] = cut["output_prefix"]
                c["output"] = cut.get("output", f"$XEPI_ROOT/{cut['hdd_output_rel']}")
                c["hdd_output_rel"] = cut["hdd_output_rel"]
            else:
                seed = cut["seed"] + (k - 1) * args.seed_step
                prefix = f"pih3/film_probe_cand/{cid}_c{k:02d}"
                rel = f"ComfyUI/output/{prefix}_00001_.mp4"
                c["seed"] = seed
                c["output_prefix"] = prefix
                c["output"] = f"$XEPI_ROOT/{rel}"
                c["hdd_output_rel"] = rel
            cands.append(c)
    manifest = {
        "project": base.get("project", "3min_silent_film"),
        "stage": "probe_candidates",
        "generation_mode": "R2V_ref2va_turbo4step_probe_candidates",
        "source_manifest": args.base,
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "base_cut_count": len(base["cuts"]),
        "candidates_per_cut": args.count,
        "seed_step": args.seed_step,
        "cut_count": len(cands),
        "cuts": cands,
    }
    out = PROJECT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}: {len(base['cuts'])} cuts x {args.count} = {len(cands)} candidates")


if __name__ == "__main__":
    main()
