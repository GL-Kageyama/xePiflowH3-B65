#!/usr/bin/env python3
"""Build Stage-5 Wave 3 (9 cuts, full length 124f/209f, 3 candidates/cut).

Wave 3 cuts: S9-C1, S9-C2, S9-C3, S10-C1 (209f), S10-C2, S10-C3, S11-C1, S11-C2, S12-C2 (124f).
Starts from Stage-1 approved rank-1 independent-asset prompts/refs, appends
full-shot action beats, builds prompts/specs/manifests + API workflows.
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

OUT_DIR = PROJECT / "prompts" / "cuts_s5"
BASE_MANIFEST = PROJECT / "results" / "stage5_wave3_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "stage5_wave3_manifest.json"
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = HDD / "xepiflow"
WF_DIR = REPO / "workflows" / "07_3min_silent_film" / "s5_wave3" / "api"
WF_MIRROR = ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film" / "s5_wave3" / "api"
SEEDS = [0, 1000, 2000]

SOURCE = {
    "S9-C1": ("v8", "S9-C1__v8s01", "results/ref_variants_v8_manifest.json"),
    "S9-C2": ("v8", "S9-C2__v8s01", "results/ref_variants_v8_manifest.json"),
    "S9-C3": ("v9", "S9-C3__v9s02", "results/ref_variants_v9_manifest.json"),
    "S10-C1": ("v8", "S10-C1__v8s02", "results/ref_variants_v8_manifest.json"),
    "S10-C2": ("v8", "S10-C2__v8s01", "results/ref_variants_v8_manifest.json"),
    "S10-C3": ("v8", "S10-C3__v8s02", "results/ref_variants_v8_manifest.json"),
    "S11-C1": ("v8", "S11-C1__v8s02", "results/ref_variants_v8_manifest.json"),
    "S11-C2": ("v9", "S11-C2__v9s01", "results/ref_variants_v9_manifest.json"),
    "S12-C2": ("v9", "S12-C2__v9s01", "results/ref_variants_v9_manifest.json"),
}

WAVE3_DESC = {
    "S9-C1": (
        "The gigantic pale-rainbow whale turns and begins to rise higher into the sky. Sunlight catches its "
        "pale rainbow body and its outline softens; one sweep of its tail parts the clouds to the left and "
        "right. On the hilltop below, the girl in the yellow dress, the boy in the blue T-shirt and the small "
        "teal dragon keep looking up and take a small step back; the dragon spreads its wings and floats up "
        "to follow. The camera tilts up from below; the whale slows for a moment just before it rises. "
        "Only the whale, the girl, the boy and the dragon appear."
    ),
    "S9-C2": (
        "High in the sky, the gigantic pale-rainbow whale swims in a long arc, leaving a pale rainbow trail "
        "with droplets of light following it. The small teal dragon tries to fly beside it but cannot keep "
        "up, falls behind and rests its wings. Far below on the hill, the boy raises a small hand. The camera "
        "shifts from side-by-side tracking to pulling back. "
        "Only the whale, the dragon, the girl and the boy appear."
    ),
    "S9-C3": (
        "A high, fixed wide shot of the sky. The gigantic pale-rainbow whale is small now, swimming slowly "
        "above the white clouds; its pale rainbow tint blends with the white clouds while it keeps swimming. "
        "The wind moves the clouds and the grass. On the hilltop the girl and the boy stand still; the small "
        "teal dragon has landed on the hill and folds its wings to rest. The camera is fixed and wide. "
        "Only the whale, the girl, the boy and the dragon appear."
    ),
    "S10-C1": (
        "Telephoto medium shot of the sky with the gigantic pale-rainbow whale centered. The whale draws one "
        "slow circle, and the tip of its tail leaves a soft pale-rainbow ring of light. On the hilltop below, "
        "the girl raises a hand and waves, the boy waves big, and the small teal dragon lifts and lowers its "
        "wings in reply. Only the whale, the girl, the boy and the dragon appear."
    ),
    "S10-C2": (
        "Medium shot of the girl and the boy on the hilltop. The girl waves with small strokes of her hand, "
        "the boy waves big with his whole arm; the girl's yellow ribbon, the boy's blue T-shirt hem and the "
        "dragon's wings flutter in the wind. The whale's pale rainbow light reflects softly on the three "
        "faces. The boy glances at the girl once and waves a little bigger; the girl keeps looking up at the "
        "sky and gives a small nod. The camera holds a medium frame. "
        "Only the girl, the boy, the dragon and the whale appear."
    ),
    "S10-C3": (
        "Close-up of the whale's head and its calm eye. The gigantic pale-rainbow whale turns once toward the "
        "three tiny figures watching from the hilltop below, slowly swings its tail, then turns back toward "
        "the high sky. The camera pans from its eye up toward the open sky. "
        "Only the whale and the three small figures on the hill appear."
    ),
    "S11-C1": (
        "A nearly fixed wide shot from the hilltop. The wind grows stronger; the grass bends, the girl's "
        "yellow dress and ribbon and the boy's blue T-shirt flutter, and the dragon's wings shake. The girl "
        "keeps her hand raised without lowering it; the boy starts to lower his hand and stops halfway. The "
        "small teal dragon folds its wings and stays still, looking up at the sky. Far away in the sky the "
        "gigantic pale-rainbow whale drifts toward the distance and becomes smaller. A long quiet hold. "
        "Only the girl, the boy, the dragon and the whale appear."
    ),
    "S11-C2": (
        "Sky and clouds: the gigantic pale-rainbow whale is small in the distance and only a pale rainbow "
        "glow remains; the wind pushes the clouds, and one pale rainbow-tinted light particle slowly falls "
        "down. On the hilltop the boy lowers his hand, the dragon blinks, and the girl is still looking up at "
        "the sky. The camera tilts down from the sky to the girl's hands. "
        "Only the girl, the boy, the dragon and the whale appear."
    ),
    "S12-C2": (
        "Close-up of the girl's face on the hilltop. She looks down at the drop in her hands, then lifts her "
        "face and looks up at the sky; her expression softens into a small smile. The boy beside her also "
        "looks up at the sky and his mouth relaxes into a smile. The small teal dragon blinks and lifts its "
        "wings a little. The camera is close and gentle. Only the girl, the boy and the dragon appear."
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
        beat = WAVE3_DESC[cid]
        marker = "overall_soundscape:"
        if marker in prompt:
            head, tail = prompt.split(marker, 1)
            prompt = head.rstrip() + "\n\n" + f"Full-shot action beats: {beat}\n\n" + marker + tail
        else:
            prompt = prompt + "\n\n" + f"Full-shot action beats: {beat}"
        prompt_file = f"prompts/cuts_s5/{cid}.txt"
        spec_file = f"prompts/cuts_s5/{cid}.spec.json"
        (PROJECT / prompt_file).write_text(prompt + "\n", encoding="utf-8")
        src_spec = json.loads((PROJECT / src["spec_file"]).read_text(encoding="utf-8"))
        spec = {
            "prompt_file": prompt_file,
            "width": src_spec["width"], "height": src_spec["height"], "length": frames,
            "ref_image_size": src_spec.get("ref_image_size", "match"),
            "images": src_spec["images"],
            "name": f"s5w3_{cid}", "guides": [],
        }
        bp.save_json(PROJECT / spec_file, spec)
        base_seed = 8000 + idx
        base = {
            "id": cid, "base_cut": cid, "scene": shots[cid]["scene"], "frames": frames,
            "seed": base_seed, "width": src_spec["width"], "height": src_spec["height"],
            "fps": bp.FPS, "prompt_file": prompt_file, "spec_file": spec_file,
            "cond_name": f"s5w3_{cid}", "cond_cache": f"$XEPI_ROOT/cond_r2v/s5w3_{cid}.pt",
            "expected_chars": bp.EXPECTED[cid],
            "pictures": src.get("pictures", []),
            "source_tag": tag, "source_candidate": src_id,
        }
        base_cuts.append(base)
        for k, off in enumerate(SEEDS, start=1):
            c = dict(base)
            c["id"] = f"{cid}__s5s{k:02d}"
            c["base_cut"] = cid
            c["candidate"] = k
            c["variant"] = f"s5s{k:02d}"
            c["seed"] = base_seed + off
            prefix = f"pih3/film_s5w3/{cid}_s5s{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            c["output_prefix"] = prefix
            c["output"] = f"$XEPI_ROOT/{rel}"
            c["hdd_output_rel"] = rel
            cand_cuts.append(c)
            graph = gen.build_graph(c)
            bp.save_json(WF_DIR / f"{c['id']}.json", graph)
            bp.save_json(WF_MIRROR / f"{c['id']}.json", graph)
    common = {
        "project": "3min_silent_film", "loop": "stage5_wave3_stage1_approved_refs",
        "generation_mode": "R2V_ref2va_turbo4step_stage5_wave3",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep", "scheduler": "simple",
        "reference_policy": ("Stage-1 approved rank-1 independent-asset prompts/refs + "
                             "full-shot action beats; free composition; no composed cut refs"),
        "cuts": list(SOURCE),
    }
    bp.save_json(BASE_MANIFEST, {**common, "stage": "stage5_wave3_base",
                                  "cut_count": len(base_cuts), "cuts": base_cuts})
    bp.save_json(CAND_MANIFEST, {**common, "stage": "stage5_wave3",
                                  "base_cut_count": len(base_cuts),
                                  "candidates_per_cut": len(SEEDS),
                                  "cut_count": len(cand_cuts),
                                  "frames_total": sum(c["frames"] for c in cand_cuts),
                                  "cuts": cand_cuts})
    print(f"wrote {len(base_cuts)} prompts/specs -> {OUT_DIR}")
    print(f"wrote {BASE_MANIFEST} and {CAND_MANIFEST} ({len(cand_cuts)} candidates)")


if __name__ == "__main__":
    main()

