#!/usr/bin/env python3
"""Build Stage-2 pilot (6 cuts, full length 124f/209f, 3 candidates/cut).

Starts from the Stage-1 approved (recommended-1) independent-asset prompts and
reference sets, appends full-shot action beats, and builds the full-length
prompts/specs/manifests (cond encode + 18 candidates) and API workflows.

Pilot cuts: S1-C1 (209f), S2-C1 (209f), S3-C2 (124f), S6-C1 (209f),
S12-C1 (209f), S12-C3 (124f).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
REPO = PROJECT.parents[1]
sys.path.insert(0, str(HERE))
import build_video_prompts as bp  # noqa: E402
import build_full_prompts as bfp  # noqa: E402
import generate_cuts as gen  # noqa: E402

OUT_DIR = PROJECT / "prompts" / "cuts_s2"
BASE_MANIFEST = PROJECT / "results" / "stage2_pilot_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "stage2_pilot_manifest.json"
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = HDD / "xepiflow"
WF_DIR = REPO / "workflows" / "07_3min_silent_film" / "s2_pilot" / "api"
WF_MIRROR = ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film" / "s2_pilot" / "api"
SEEDS = [0, 1000, 2000]

# cut -> (source tag, approved candidate id, source manifest)
SOURCE = {
    "S1-C1": ("v9", "S1-C1__v9s03", "results/ref_variants_v9_manifest.json"),
    "S2-C1": ("v8", "S2-C1__v8s01", "results/ref_variants_v8_manifest.json"),
    "S3-C2": ("v9", "S3-C2__v9s03", "results/ref_variants_v9_manifest.json"),
    "S6-C1": ("v8", "S6-C1__v8s01", "results/ref_variants_v8_manifest.json"),
    "S12-C1": ("v2", "S12-C1__v2s01", "results/ref_variants_v2_manifest.json"),
    "S12-C3": ("v8", "S12-C3__v8s02", "results/ref_variants_v8_manifest.json"),
}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bp.sync_assets()
    shots = bp.parse_shot_list()
    base_cuts, cand_cuts = [], []
    for idx, (cid, (tag, src_id, src_manifest)) in enumerate(SOURCE.items(), start=1):
        frames = int(shots[cid]["frames"])
        manifest = json.loads((PROJECT / src_manifest).read_text(encoding="utf-8"))
        src = next(c for c in manifest["cuts"] if c["id"] == src_id)
        prompt = (PROJECT / src["prompt_file"]).read_text(encoding="utf-8").rstrip("\n")
        beat = bfp.FULL_DESC[cid]
        marker = "overall_soundscape:"
        if marker in prompt:
            head, tail = prompt.split(marker, 1)
            prompt = head.rstrip() + "\n\n" + f"Full-shot action beats: {beat}\n\n" + marker + tail
        else:
            prompt = prompt + "\n\n" + f"Full-shot action beats: {beat}"
        prompt_file = f"prompts/cuts_s2/{cid}.txt"
        spec_file = f"prompts/cuts_s2/{cid}.spec.json"
        (PROJECT / prompt_file).write_text(prompt + "\n", encoding="utf-8")
        src_spec = json.loads((PROJECT / src["spec_file"]).read_text(encoding="utf-8"))
        spec = {
            "prompt_file": prompt_file,
            "width": src_spec["width"], "height": src_spec["height"], "length": frames,
            "ref_image_size": src_spec.get("ref_image_size", "match"),
            "images": src_spec["images"],
            "name": f"s2pilot_{cid}", "guides": [],
        }
        bp.save_json(PROJECT / spec_file, spec)
        base_seed = 7500 + idx
        base = {
            "id": cid, "base_cut": cid, "scene": shots[cid]["scene"], "frames": frames,
            "seed": base_seed, "width": src_spec["width"], "height": src_spec["height"],
            "fps": bp.FPS, "prompt_file": prompt_file, "spec_file": spec_file,
            "cond_name": f"s2pilot_{cid}", "cond_cache": f"$XEPI_ROOT/cond_r2v/s2pilot_{cid}.pt",
            "expected_chars": bp.EXPECTED[cid],
            "pictures": src.get("pictures", []),
            "source_tag": tag, "source_candidate": src_id,
        }
        base_cuts.append(base)
        for k, off in enumerate(SEEDS, start=1):
            c = dict(base)
            c["id"] = f"{cid}__s2s{k:02d}"
            c["base_cut"] = cid
            c["candidate"] = k
            c["variant"] = f"s2s{k:02d}"
            c["seed"] = base_seed + off
            prefix = f"pih3/film_s2pilot/{cid}_s2s{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            c["output_prefix"] = prefix
            c["output"] = f"$XEPI_ROOT/{rel}"
            c["hdd_output_rel"] = rel
            cand_cuts.append(c)
            graph = gen.build_graph(c)
            bp.save_json(WF_DIR / f"{c['id']}.json", graph)
            bp.save_json(WF_MIRROR / f"{c['id']}.json", graph)
    common = {
        "project": "3min_silent_film", "loop": "stage2_pilot_stage1_approved_refs",
        "generation_mode": "R2V_ref2va_turbo4step_stage2_pilot",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep", "scheduler": "simple",
        "reference_policy": ("Stage-1 approved independent-asset prompts/refs (source candidate noted) "
                             "+ full-shot action beats; free composition; no composed cut refs"),
        "cuts": list(SOURCE),
    }
    bp.save_json(BASE_MANIFEST, {**common, "stage": "stage2_pilot_base",
                                  "cut_count": len(base_cuts), "cuts": base_cuts})
    bp.save_json(CAND_MANIFEST, {**common, "stage": "stage2_pilot",
                                  "base_cut_count": len(base_cuts), "candidates_per_cut": len(SEEDS),
                                  "cut_count": len(cand_cuts), "frames_total": sum(c["frames"] for c in cand_cuts),
                                  "cuts": cand_cuts})
    print(f"wrote {len(base_cuts)} prompts/specs -> {OUT_DIR}")
    print(f"wrote {BASE_MANIFEST} and {CAND_MANIFEST} ({len(cand_cuts)} candidates)")


if __name__ == "__main__":
    main()
