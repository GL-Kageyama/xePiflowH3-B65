#!/usr/bin/env python3
"""Build Stage-4 Wave 2 (8 cuts, full length 124f/209f, 3 candidates/cut).

Wave 2 cuts: S5-C1, S5-C2, S6-C2, S6-C3, S7-C1 (209f), S7-C2, S8-C1, S8-C2.
Starts from Stage-1 approved rank-1 independent-asset prompts and reference sets,
appends full-shot action beats, builds prompts/specs/manifests + API workflows.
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

OUT_DIR = PROJECT / "prompts" / "cuts_s4"
BASE_MANIFEST = PROJECT / "results" / "stage4_wave2_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "stage4_wave2_manifest.json"
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = HDD / "xepiflow"
WF_DIR = REPO / "workflows" / "07_3min_silent_film" / "s4_wave2" / "api"
WF_MIRROR = ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film" / "s4_wave2" / "api"
SEEDS = [0, 1000, 2000]

SOURCE = {
    "S5-C1": ("v8", "S5-C1__v8s02", "results/ref_variants_v8_manifest.json"),
    "S5-C2": ("v8", "S5-C2__v8s01", "results/ref_variants_v8_manifest.json"),
    "S6-C2": ("v8", "S6-C2__v8s01", "results/ref_variants_v8_manifest.json"),
    "S6-C3": ("v9", "S6-C3__v9s02", "results/ref_variants_v9_manifest.json"),
    "S7-C1": ("v9", "S7-C1__v9s03", "results/ref_variants_v9_manifest.json"),
    "S7-C2": ("v9", "S7-C2__v9s03", "results/ref_variants_v9_manifest.json"),
    "S8-C1": ("v8", "S8-C1__v8s03", "results/ref_variants_v8_manifest.json"),
    "S8-C2": ("v9", "S8-C2__v9s01", "results/ref_variants_v9_manifest.json"),
}

WAVE2_DESC = {
    "S5-C1": (
        "Low tracking shot from behind the two children as they climb the narrow grassy hill path toward the "
        "top; the boy in a blue T-shirt leads and the girl in a yellow dress follows. The sky opens up ahead "
        "and a gentle breeze bends the tall grass. High above, the gigantic pale-rainbow whale glides and "
        "slows down, drifting over the hilltop clouds. The camera follows low behind them as they walk up. "
        "Only the girl, the boy and the whale appear."
    ),
    "S5-C2": (
        "Medium-wide, nearly fixed shot on the hillside halfway up. The two children come to a stop and catch "
        "their breath; the girl leans forward with her hands on her knees, then presses her bob hair with one "
        "hand. The boy lifts his face first; the girl follows his gaze and looks up at the sky. Above them "
        "the gigantic pale-rainbow whale turns slowly between the clouds. The camera holds steady for about "
        "two seconds of quiet pause. Only the girl, the boy and the whale appear."
    ),
    "S6-C2": (
        "Sky shot: the small teal dragon with pale-cyan wings flies beside the gigantic pale-rainbow whale, "
        "flapping its wings busily to keep up; its nose almost touches a small drifting cloud while the whale "
        "glides past calmly. Far below on the hill path, the girl and the boy run, seen as small figures. "
        "The camera follows the dragon and whale across the bright sky. "
        "Only the dragon, the whale, the girl and the boy appear."
    ),
    "S6-C3": (
        "The small teal dragon makes a small loop in the air and comes back to settle beside the girl and the "
        "boy on the hill path. The girl gives a small smile, the boy nods. Above, the gigantic pale-rainbow "
        "whale drifts ahead in the sky, and the three of them start running again toward it. The camera "
        "follows them in a medium shot as the dragon floats beside them. "
        "Only the dragon, the girl, the boy and the whale appear."
    ),
    "S7-C1": (
        "The gigantic pale-rainbow whale slows to a stop in front of a big white cloud. The small teal dragon "
        "pushes the cloud with its nose and wings, but the cloud dents and springs back; the dragon loses "
        "balance and tumbles in one full roll, then recovers. Far below on the hill path, the boy points up "
        "at the gap in the cloud while the girl watches. The camera holds on the whale and dragon at cloud "
        "level, tilting slightly to keep them framed. "
        "Only the dragon, the whale, the girl and the boy appear."
    ),
    "S7-C2": (
        "The small teal dragon circles around to the edge of the cloud and flaps its wings in one big sweep. "
        "Far below, the girl clenches a small fist. The cloud opens a gap and a bright shaft of light pours "
        "through; the gigantic pale-rainbow whale slips into the light. The dragon keeps its wings spread, "
        "looking up at the light. The camera follows the opening cloud and the whale entering the light. "
        "Only the dragon, the whale, the girl and the boy appear."
    ),
    "S8-C1": (
        "Wide shot from the side of the three seen from behind on the hilltop: the girl in a yellow dress "
        "with her yellow ribbon, the boy in a blue T-shirt, and the small teal dragon beside them, standing "
        "still and watching the sky. The wind moves the grass, the girl's ribbon and dress hem, the boy's "
        "T-shirt and the dragon's wings in the same direction. High above, the gigantic pale-rainbow whale "
        "sweeps in a large arc, its tail curling up the clouds. The three do not move; the camera is wide "
        "and still. Only the girl, the boy, the dragon and the whale appear."
    ),
    "S8-C2": (
        "Close-up of the girl's hands and upper body on the hilltop. The girl reaches one small hand toward "
        "the whale in the sky, then stops mid-way, her hand hovering. The boy glances at her hand for a "
        "moment and lowers his own hand. The small teal dragon tilts its head, looking at the two. The girl "
        "lowers her hand and looks up at the sky; high above, the whale's tail slowly comes to rest. The "
        "camera holds on her hands for about two seconds of quiet pause. "
        "Only the girl, the boy, the dragon and the whale appear."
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
        beat = WAVE2_DESC[cid]
        marker = "overall_soundscape:"
        if marker in prompt:
            head, tail = prompt.split(marker, 1)
            prompt = head.rstrip() + "\n\n" + f"Full-shot action beats: {beat}\n\n" + marker + tail
        else:
            prompt = prompt + "\n\n" + f"Full-shot action beats: {beat}"
        prompt_file = f"prompts/cuts_s4/{cid}.txt"
        spec_file = f"prompts/cuts_s4/{cid}.spec.json"
        (PROJECT / prompt_file).write_text(prompt + "\n", encoding="utf-8")
        src_spec = json.loads((PROJECT / src["spec_file"]).read_text(encoding="utf-8"))
        spec = {
            "prompt_file": prompt_file,
            "width": src_spec["width"], "height": src_spec["height"], "length": frames,
            "ref_image_size": src_spec.get("ref_image_size", "match"),
            "images": src_spec["images"],
            "name": f"s4w2_{cid}", "guides": [],
        }
        bp.save_json(PROJECT / spec_file, spec)
        base_seed = 7900 + idx
        base = {
            "id": cid, "base_cut": cid, "scene": shots[cid]["scene"], "frames": frames,
            "seed": base_seed, "width": src_spec["width"], "height": src_spec["height"],
            "fps": bp.FPS, "prompt_file": prompt_file, "spec_file": spec_file,
            "cond_name": f"s4w2_{cid}", "cond_cache": f"$XEPI_ROOT/cond_r2v/s4w2_{cid}.pt",
            "expected_chars": bp.EXPECTED[cid],
            "pictures": src.get("pictures", []),
            "source_tag": tag, "source_candidate": src_id,
        }
        base_cuts.append(base)
        for k, off in enumerate(SEEDS, start=1):
            c = dict(base)
            c["id"] = f"{cid}__s4s{k:02d}"
            c["base_cut"] = cid
            c["candidate"] = k
            c["variant"] = f"s4s{k:02d}"
            c["seed"] = base_seed + off
            prefix = f"pih3/film_s4w2/{cid}_s4s{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            c["output_prefix"] = prefix
            c["output"] = f"$XEPI_ROOT/{rel}"
            c["hdd_output_rel"] = rel
            cand_cuts.append(c)
            graph = gen.build_graph(c)
            bp.save_json(WF_DIR / f"{c['id']}.json", graph)
            bp.save_json(WF_MIRROR / f"{c['id']}.json", graph)
    common = {
        "project": "3min_silent_film", "loop": "stage4_wave2_stage1_approved_refs",
        "generation_mode": "R2V_ref2va_turbo4step_stage4_wave2",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep", "scheduler": "simple",
        "reference_policy": ("Stage-1 approved rank-1 independent-asset prompts/refs + "
                             "full-shot action beats; free composition; no composed cut refs"),
        "cuts": list(SOURCE),
    }
    bp.save_json(BASE_MANIFEST, {**common, "stage": "stage4_wave2_base",
                                  "cut_count": len(base_cuts), "cuts": base_cuts})
    bp.save_json(CAND_MANIFEST, {**common, "stage": "stage4_wave2",
                                  "base_cut_count": len(base_cuts),
                                  "candidates_per_cut": len(SEEDS),
                                  "cut_count": len(cand_cuts),
                                  "frames_total": sum(c["frames"] for c in cand_cuts),
                                  "cuts": cand_cuts})
    print(f"wrote {len(base_cuts)} prompts/specs -> {OUT_DIR}")
    print(f"wrote {BASE_MANIFEST} and {CAND_MANIFEST} ({len(cand_cuts)} candidates)")


if __name__ == "__main__":
    main()

