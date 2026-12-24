#!/usr/bin/env python3
"""Stage-3 Wave 1 regeneration loop v2 (3 cuts: S3-C1, S4-C1, S4-C2).

Fixes from Wave-1 loop-1 inspection (8B + 32B single-frame arbitration):
  S3-C1: children end up facing each other instead of both looking up at the sky
  S4-C1: whale not visible throughout / seen from below as a disc / glossy blue
  S4-C2: children standing in water instead of running on the path; clouds too fluffy

Builds prompts/specs/manifests (cond encode + 9 candidates) and API workflows.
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

OUT_DIR = PROJECT / "prompts" / "cuts_s3_v2"
BASE_MANIFEST = PROJECT / "results" / "stage3_wave1_v2_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "stage3_wave1_v2_manifest.json"
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = HDD / "xepiflow"
WF_DIR = REPO / "workflows" / "07_3min_silent_film" / "s3_wave1_v2" / "api"
WF_MIRROR = ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film" / "s3_wave1_v2" / "api"
SEEDS = [0, 1000, 2000]

SOURCE = {
    "S3-C1": ("v8", "S3-C1__v8s01", "results/ref_variants_v8_manifest.json"),
    "S4-C1": ("v8", "S4-C1__v8s03", "results/ref_variants_v8_manifest.json"),
    "S4-C2": ("v9", "S4-C2__v9s03", "results/ref_variants_v9_manifest.json"),
}

V2_DESC = {
    "S3-C1": (
        "On the waterside path, the girl in the yellow dress stands at the edge of the puddle in side "
        "view, already gazing up at the bright sky. The boy in the blue T-shirt runs in from the far end "
        "of the path and comes to a complete stop beside her; he follows her upward gaze and tilts his "
        "face up toward the sky too. From the middle of the clip to the end, the two children stand side "
        "by side in a quiet pause, both faces turned UP toward the sky, chins lifted, eyes on the sky "
        "(they look up together, not at each other). The breeze moves the girl's yellow ribbon and hair "
        "and the grass. The camera tracks sideways with the running boy, then settles into a medium "
        "two-shot of the two children looking up toward the sky. Only the girl and the boy appear."
    ),
    "S4-C1": (
        "Side tracking shot alongside the two children running side by side through the waterside town: "
        "the boy in a blue T-shirt leaps over a puddle and the girl in a yellow dress follows, weaving "
        "past houses, utility poles, laundry and tree shade. The girl has a SHORT chin-length brown bob "
        "with a yellow ribbon; her yellow dress hem flutters as she runs. Above the rooftops, a gigantic "
        "pale-rainbow whale glides through the sky in full SIDE VIEW for the whole shot, its whole "
        "rounded body, tail fluke, pectoral fins and calm eye clearly visible in profile (side profile, "
        "not seen from directly below); it is painted as a very light pastel rainbow watercolor wash "
        "(pale pink, cyan, lavender and white bleeding into the paper), never a solid dark-blue or glossy "
        "shape. The whale drifts slightly slower than the two children and stays visible in the sky "
        "above the town throughout. The camera tracks sideways alongside the children at running pace. "
        "Only the girl, the boy and the whale appear."
    ),
    "S4-C2": (
        "Low-angle shot looking steeply up. The whole background is the bright summer sky with one "
        "towering white cumulonimbus cloud column rising high and filling most of the sky (a tall, "
        "majestic, bright-white summer thunderhead with billowing edges). The gigantic pale-rainbow "
        "whale glides slowly across in front of that towering white cloud in full SIDE VIEW, its whole "
        "rounded body, tail fluke and pectoral fins visible, painted as a very light milky pastel "
        "rainbow watercolor wash (pale pink, cyan, lavender and white bleeding into the paper). At the "
        "very bottom edge of the frame, on a dry grassy earthen path, the two tiny children run along "
        "the path with legs in running motion; they are small but recognizable: the girl in a yellow "
        "dress with a yellow ribbon, the boy in a blue T-shirt and beige shorts. The whale's vast size "
        "fills the sky; the camera is low and nearly still, tilting very slightly to follow the whale. "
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
        beat = V2_DESC[cid]
        marker = "overall_soundscape:"
        if marker in prompt:
            head, tail = prompt.split(marker, 1)
            prompt = head.rstrip() + "\n\n" + f"Full-shot action beats: {beat}\n\n" + marker + tail
        else:
            prompt = prompt + "\n\n" + f"Full-shot action beats: {beat}"
        prompt_file = f"prompts/cuts_s3_v2/{cid}.txt"
        spec_file = f"prompts/cuts_s3_v2/{cid}.spec.json"
        (PROJECT / prompt_file).write_text(prompt + "\n", encoding="utf-8")
        src_spec = json.loads((PROJECT / src["spec_file"]).read_text(encoding="utf-8"))
        spec = {
            "prompt_file": prompt_file,
            "width": src_spec["width"], "height": src_spec["height"], "length": frames,
            "ref_image_size": src_spec.get("ref_image_size", "match"),
            "images": src_spec["images"],
            "name": f"s3w1v2_{cid}", "guides": [],
        }
        bp.save_json(PROJECT / spec_file, spec)
        base_seed = 7800 + idx
        base = {
            "id": cid, "base_cut": cid, "scene": shots[cid]["scene"], "frames": frames,
            "seed": base_seed, "width": src_spec["width"], "height": src_spec["height"],
            "fps": bp.FPS, "prompt_file": prompt_file, "spec_file": spec_file,
            "cond_name": f"s3w1v2_{cid}", "cond_cache": f"$XEPI_ROOT/cond_r2v/s3w1v2_{cid}.pt",
            "expected_chars": bp.EXPECTED[cid],
            "pictures": src.get("pictures", []),
            "source_tag": tag, "source_candidate": src_id,
        }
        base_cuts.append(base)
        for k, off in enumerate(SEEDS, start=1):
            c = dict(base)
            c["id"] = f"{cid}__s3v2s{k:02d}"
            c["base_cut"] = cid
            c["candidate"] = k
            c["variant"] = f"s3v2s{k:02d}"
            c["seed"] = base_seed + off
            prefix = f"pih3/film_s3w1_v2/{cid}_s3v2s{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            c["output_prefix"] = prefix
            c["output"] = f"$XEPI_ROOT/{rel}"
            c["hdd_output_rel"] = rel
            cand_cuts.append(c)
            graph = gen.build_graph(c)
            bp.save_json(WF_DIR / f"{c['id']}.json", graph)
            bp.save_json(WF_MIRROR / f"{c['id']}.json", graph)
    common = {
        "project": "3min_silent_film", "loop": "stage3_wave1_v2_fixes",
        "generation_mode": "R2V_ref2va_turbo4step_stage3_wave1_v2",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep", "scheduler": "simple",
        "reference_policy": ("Stage-1 approved rank-1 independent-asset prompts/refs + revised "
                             "full-shot beats (loop v2); free composition; no composed cut refs"),
        "cuts": list(SOURCE),
    }
    bp.save_json(BASE_MANIFEST, {**common, "stage": "stage3_wave1_v2_base",
                                  "cut_count": len(base_cuts), "cuts": base_cuts})
    bp.save_json(CAND_MANIFEST, {**common, "stage": "stage3_wave1_v2",
                                  "base_cut_count": len(base_cuts),
                                  "candidates_per_cut": len(SEEDS),
                                  "cut_count": len(cand_cuts),
                                  "frames_total": sum(c["frames"] for c in cand_cuts),
                                  "cuts": cand_cuts})
    print(f"wrote {len(base_cuts)} prompts/specs -> {OUT_DIR}")
    print(f"wrote {BASE_MANIFEST} and {CAND_MANIFEST} ({len(cand_cuts)} candidates)")


if __name__ == "__main__":
    main()

