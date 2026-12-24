#!/usr/bin/env python3
"""Stage-1 loop 9 (v10): extra S12-C1 seeds using the clean v2 independent hand/drop recipe.

v2 S12-C1 used standalone hand+drop (ref_01) and drop (ref_02) design refs plus
canonical characters; re-inspection under checklist v3 shows v2s01 clean (only
ref_composition). Reuse the existing cond (refvar2_S12-C1) with extra seeds to
obtain 3 patterns for S12-C1 without a new encode.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
REPO = PROJECT.parents[1]
sys.path.insert(0, str(HERE))
import build_video_prompts as bp  # noqa: E402
import build_ref_variants_v9 as v9  # noqa: E402
import generate_cuts as gen  # noqa: E402

BASE_MANIFEST = PROJECT / "results" / "ref_variants_v10_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "ref_variants_v10_manifest.json"
WF_DIR = REPO / "workflows" / "07_3min_silent_film" / "loop9" / "api"
WF_MIRROR = v9.ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film" / "loop9" / "api"
SEEDS = [9126, 10126, 11126]


def main() -> None:
    v2 = __import__("json").loads((PROJECT / "results" / "ref_variants_v2_base_manifest.json").read_text())
    base = next(c for c in v2["cuts"] if c["id"] == "S12-C1")
    base = dict(base)
    base["cond_name"] = "refvar2_S12-C1"
    base["cond_cache"] = "$XEPI_ROOT/cond_r2v/refvar2_S12-C1.pt"
    bp.save_json(BASE_MANIFEST, {
        "project": "3min_silent_film", "stage": "ref_variants_v10_base", "loop": "loop9_s12c1_extra_seeds_v10",
        "cut_count": 1, "cuts": [base],
        "note": "reuses existing cond refvar2_S12-C1 (no new encode)",
    })
    cands = []
    for k, seed in enumerate(SEEDS, start=1):
        c = dict(base)
        c["id"] = f"S12-C1__v10s{k:02d}"
        c["candidate"] = k
        c["variant"] = f"v10s{k:02d}"
        c["seed"] = seed
        prefix = f"pih3/film_ref_variants_v10/S12-C1_v10s{k:02d}"
        rel = f"ComfyUI/output/{prefix}_00001_.mp4"
        c["output_prefix"] = prefix
        c["output"] = f"$XEPI_ROOT/{rel}"
        c["hdd_output_rel"] = rel
        cands.append(c)
        graph = gen.build_graph(c)
        bp.save_json(WF_DIR / f"{c['id']}.json", graph)
        bp.save_json(WF_MIRROR / f"{c['id']}.json", graph)
    bp.save_json(CAND_MANIFEST, {
        "project": "3min_silent_film", "stage": "ref_variants_v10", "loop": "loop9_s12c1_extra_seeds_v10",
        "cut_count": len(cands), "candidates_per_cut": 3, "cuts": cands,
        "reference_policy": "v2 S12-C1 independent hand+drop assets + canonical characters",
    })
    print("wrote", BASE_MANIFEST, CAND_MANIFEST)


if __name__ == "__main__":
    main()
