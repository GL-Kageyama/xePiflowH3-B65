#!/usr/bin/env python3
"""Build Stage-3 Wave 1 (5 cuts, full length 124f/209f, 3 candidates/cut).

Starts from the Stage-1 approved rank-1 independent-asset prompts and reference
sets, appends full-shot action beats, and builds prompts/specs/manifests
(cond encode + 15 candidates) and API workflows.

Wave 1 cuts: S1-C2 (124f), S2-C2 (124f), S3-C1 (124f), S4-C1 (209f), S4-C2 (124f).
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
import generate_cuts as gen  # noqa: E402

OUT_DIR = PROJECT / "prompts" / "cuts_s3"
BASE_MANIFEST = PROJECT / "results" / "stage3_wave1_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "stage3_wave1_manifest.json"
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = HDD / "xepiflow"
WF_DIR = REPO / "workflows" / "07_3min_silent_film" / "s3_wave1" / "api"
WF_MIRROR = ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film" / "s3_wave1" / "api"
SEEDS = [0, 1000, 2000]

# cut -> (source tag, approved candidate id, source manifest)
SOURCE = {
    "S1-C2": ("v8", "S1-C2__v8s03", "results/ref_variants_v8_manifest.json"),
    "S2-C2": ("v8", "S2-C2__v8s01", "results/ref_variants_v8_manifest.json"),
    "S3-C1": ("v8", "S3-C1__v8s01", "results/ref_variants_v8_manifest.json"),
    "S4-C1": ("v8", "S4-C1__v8s03", "results/ref_variants_v8_manifest.json"),
    "S4-C2": ("v9", "S4-C2__v9s03", "results/ref_variants_v9_manifest.json"),
}

# Full-shot action beats (appended to the Stage-1 prompt; see plan 6.2)
WAVE1_DESC = {
    "S1-C2": (
        "Side-profile close-up of the girl on the waterside path. A gentle breeze moves her short "
        "brown bob and yellow ribbon; her eyes reflect the bright blue sky and the pale-rainbow whale, "
        "and its soft light glints near her face. The whale's pale shadow glides across the puddle at "
        "her feet while the water ripples. She takes one small step closer and looks up toward the sky. "
        "The camera holds on her profile, then pans slightly toward the sky as she looks up. "
        "Only the girl and the whale appear."
    ),
    "S2-C2": (
        "Close view of the puddle surface reflecting the blue summer sky and white clouds. The whale's "
        "tail slowly crosses through the reflection; a breeze sends ripples across the water and the "
        "reflection breaks into wobbling watercolor fragments. The girl rises to her feet at the "
        "puddle's edge, not yet running, and turns her gaze toward the direction of the whale in the "
        "sky. The camera stays on the water surface, then pans toward the girl's eyes as she lifts her "
        "head. Only the girl and the whale appear."
    ),
    "S3-C1": (
        "On the waterside path, the boy in a blue T-shirt runs in from the far end of the path, slowing "
        "to a stop beside the girl in the yellow dress. He notices where she is looking, follows her "
        "gaze and looks up at the sky too. The two stand in a short quiet pause side by side while the "
        "breeze moves hair and grass. The camera tracks sideways following the boy as he runs in, "
        "ending on a medium two-shot of the girl and boy. Only the girl and the boy appear."
    ),
    "S4-C1": (
        "Side tracking shot alongside the two children running side by side through the waterside town: "
        "the boy in a blue T-shirt leaps over a puddle and the girl in a yellow dress follows, weaving "
        "past houses, utility poles, laundry and tree shade. The girl's yellow ribbon and dress hem "
        "flutter. Above them a gigantic pale-rainbow whale glides overhead slightly slower than the "
        "two children. The camera tracks sideways alongside them at running pace. "
        "Only the girl, the boy and the whale appear."
    ),
    "S4-C2": (
        "Low-angle shot looking steeply up: the gigantic pale-rainbow whale glides slowly across the "
        "towering white cumulonimbus clouds in the bright summer sky. Far below at the bottom of the "
        "frame, the two children run along the path as tiny figures. The whale's vast size fills the "
        "sky; the camera is low and nearly still, tilting very slightly to follow the whale. "
        "Only the whale and the two small children appear."
    ),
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
        beat = WAVE1_DESC[cid]
        marker = "overall_soundscape:"
        if marker in prompt:
            head, tail = prompt.split(marker, 1)
            prompt = head.rstrip() + "\n\n" + f"Full-shot action beats: {beat}\n\n" + marker + tail
        else:
            prompt = prompt + "\n\n" + f"Full-shot action beats: {beat}"
        prompt_file = f"prompts/cuts_s3/{cid}.txt"
        spec_file = f"prompts/cuts_s3/{cid}.spec.json"
        (PROJECT / prompt_file).write_text(prompt + "\n", encoding="utf-8")
        src_spec = json.loads((PROJECT / src["spec_file"]).read_text(encoding="utf-8"))
        spec = {
            "prompt_file": prompt_file,
            "width": src_spec["width"], "height": src_spec["height"], "length": frames,
            "ref_image_size": src_spec.get("ref_image_size", "match"),
            "images": src_spec["images"],
            "name": f"s3w1_{cid}", "guides": [],
        }
        bp.save_json(PROJECT / spec_file, spec)
        base_seed = 7600 + idx
        base = {
            "id": cid, "base_cut": cid, "scene": shots[cid]["scene"], "frames": frames,
            "seed": base_seed, "width": src_spec["width"], "height": src_spec["height"],
            "fps": bp.FPS, "prompt_file": prompt_file, "spec_file": spec_file,
            "cond_name": f"s3w1_{cid}", "cond_cache": f"$XEPI_ROOT/cond_r2v/s3w1_{cid}.pt",
            "expected_chars": bp.EXPECTED[cid],
            "pictures": src.get("pictures", []),
            "source_tag": tag, "source_candidate": src_id,
        }
        base_cuts.append(base)
        for k, off in enumerate(SEEDS, start=1):
            c = dict(base)
            c["id"] = f"{cid}__s3s{k:02d}"
            c["base_cut"] = cid
            c["candidate"] = k
            c["variant"] = f"s3s{k:02d}"
            c["seed"] = base_seed + off
            prefix = f"pih3/film_s3w1/{cid}_s3s{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            c["output_prefix"] = prefix
            c["output"] = f"$XEPI_ROOT/{rel}"
            c["hdd_output_rel"] = rel
            cand_cuts.append(c)
            graph = gen.build_graph(c)
            bp.save_json(WF_DIR / f"{c['id']}.json", graph)
            bp.save_json(WF_MIRROR / f"{c['id']}.json", graph)
    common = {
        "project": "3min_silent_film", "loop": "stage3_wave1_stage1_approved_refs",
        "generation_mode": "R2V_ref2va_turbo4step_stage3_wave1",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep", "scheduler": "simple",
        "reference_policy": ("Stage-1 approved rank-1 independent-asset prompts/refs + "
                             "full-shot action beats; free composition; no composed cut refs"),
        "cuts": list(SOURCE),
    }
    bp.save_json(BASE_MANIFEST, {**common, "stage": "stage3_wave1_base",
                                  "cut_count": len(base_cuts), "cuts": base_cuts})
    bp.save_json(CAND_MANIFEST, {**common, "stage": "stage3_wave1",
                                  "base_cut_count": len(base_cuts),
                                  "candidates_per_cut": len(SEEDS),
                                  "cut_count": len(cand_cuts),
                                  "frames_total": sum(c["frames"] for c in cand_cuts),
                                  "cuts": cand_cuts})
    print(f"wrote {len(base_cuts)} prompts/specs -> {OUT_DIR}")
    print(f"wrote {BASE_MANIFEST} and {CAND_MANIFEST} ({len(cand_cuts)} candidates)")


if __name__ == "__main__":
    main()

