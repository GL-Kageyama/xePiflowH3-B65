#!/usr/bin/env python3
"""Stage-5 Wave 3 regeneration loop v2 (4 cuts: S9-C3, S10-C2, S11-C1, S11-C2).

Fixes from Wave-3 loop1 inspection (8B + 32B single-frame arbitration):
  S9-C3  : whale was large/close instead of small & distant; make sky vast, whale tiny
  S10-C2 : whale body visible behind dragon / girl not waving; keep whale out of frame
  S11-C1 : hand poses & folded dragon wings missing, whale too close; specify poses + distant whale
  S11-C2 : whale too vivid, falling light particle missing; specify faint distant whale + particle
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

OUT_DIR = PROJECT / "prompts" / "cuts_s5_v2"
BASE_MANIFEST = PROJECT / "results" / "stage5_wave3_v2_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "stage5_wave3_v2_manifest.json"
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = HDD / "xepiflow"
WF_DIR = REPO / "workflows" / "07_3min_silent_film" / "s5_wave3_v2" / "api"
WF_MIRROR = ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film" / "s5_wave3_v2" / "api"
SEEDS = [0, 1000, 2000]

SOURCE = {
    "S9-C3": ("v9", "S9-C3__v9s02", "results/ref_variants_v9_manifest.json"),
    "S10-C2": ("v8", "S10-C2__v8s01", "results/ref_variants_v8_manifest.json"),
    "S11-C1": ("v8", "S11-C1__v8s02", "results/ref_variants_v8_manifest.json"),
    "S11-C2": ("v9", "S11-C2__v9s01", "results/ref_variants_v9_manifest.json"),
}
BASE_SEED = {"S9-C3": 8003, "S10-C2": 8005, "S11-C1": 8007, "S11-C2": 8008}

V2_DESC = {
    "S9-C3": (
        "A high, fixed WIDE shot of a vast open summer sky that fills almost the whole frame. The gigantic "
        "pale-rainbow whale is SMALL and far away in the upper part of the frame, a tiny pale-rainbow shape "
        "swimming slowly above the white clouds (it must NOT be large or close). Its pale rainbow tint "
        "blends with the white clouds while it keeps swimming. The wind moves the clouds and the grass. At "
        "the bottom of the frame the grassy hilltop is seen from afar: the girl and the boy stand still and "
        "small, and the small teal dragon has landed on the hill and rests with its wings folded. The camera "
        "is fixed and wide. Only the whale, the girl, the boy and the dragon appear."
    ),
    "S10-C2": (
        "Medium shot of the girl and the boy on the hilltop, with the small teal dragon beside them on the "
        "grass. IMPORTANT: no whale appears in this frame — the gigantic whale stays out of shot; only a "
        "faint pale-rainbow glow of light reflects softly on the three faces. The girl raises her small hand "
        "and waves with small strokes through the shot; the boy waves big with his whole arm. The girl's "
        "yellow ribbon, the boy's blue T-shirt hem and the dragon's wings flutter in the wind. The boy "
        "glances at the girl once and waves a little bigger; the girl keeps looking up at the sky and gives "
        "a small nod. The camera holds a medium frame. Only the girl, the boy and the dragon appear."
    ),
    "S11-C1": (
        "A nearly fixed wide shot from the hilltop. The wind is strong: the grass bends, the girl's yellow "
        "dress and ribbon and the boy's blue T-shirt flutter, and the dragon's wings tremble. The girl "
        "stands with her right hand KEPT RAISED (hand up, not lowered); the boy's hand is HALF-LOWERED, "
        "stopped halfway down at his chest. The small teal dragon sits on the grass with its wings FOLDED "
        "against its body (wings closed) and stays still, looking up at the sky. Far away in the sky the "
        "gigantic pale-rainbow whale is a SMALL distant pale-rainbow shape drifting away toward the far "
        "distance (not large, not close). A long quiet hold. "
        "Only the girl, the boy, the dragon and the whale appear."
    ),
    "S11-C2": (
        "The bright sky and white clouds fill most of the frame. The gigantic pale-rainbow whale is very "
        "SMALL and FAINT in the far distance — only a faint pale-rainbow glow remains, not a vivid close "
        "whale. The wind pushes the clouds, and ONE small glowing pale-rainbow light particle drifts slowly "
        "downward through the middle of the frame (clearly visible). At the bottom of the frame on the "
        "hilltop: the boy lowers his hand, the small teal dragon blinks, and the girl is still looking up "
        "at the sky. The camera tilts down from the sky toward the girl's hands. "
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
        beat = V2_DESC[cid]
        marker = "overall_soundscape:"
        if marker in prompt:
            head, tail = prompt.split(marker, 1)
            prompt = head.rstrip() + "\n\n" + f"Full-shot action beats: {beat}\n\n" + marker + tail
        else:
            prompt = prompt + "\n\n" + f"Full-shot action beats: {beat}"
        prompt_file = f"prompts/cuts_s5_v2/{cid}.txt"
        spec_file = f"prompts/cuts_s5_v2/{cid}.spec.json"
        (PROJECT / prompt_file).write_text(prompt + "\n", encoding="utf-8")
        src_spec = json.loads((PROJECT / src["spec_file"]).read_text(encoding="utf-8"))
        spec = {
            "prompt_file": prompt_file,
            "width": src_spec["width"], "height": src_spec["height"], "length": frames,
            "ref_image_size": src_spec.get("ref_image_size", "match"),
            "images": src_spec["images"],
            "name": f"s5w3v2_{cid}", "guides": [],
        }
        bp.save_json(PROJECT / spec_file, spec)
        base_seed = BASE_SEED[cid]
        base = {
            "id": cid, "base_cut": cid, "scene": shots[cid]["scene"], "frames": frames,
            "seed": base_seed, "width": src_spec["width"], "height": src_spec["height"],
            "fps": bp.FPS, "prompt_file": prompt_file, "spec_file": spec_file,
            "cond_name": f"s5w3v2_{cid}", "cond_cache": f"$XEPI_ROOT/cond_r2v/s5w3v2_{cid}.pt",
            "expected_chars": bp.EXPECTED[cid],
            "pictures": src.get("pictures", []),
            "source_tag": tag, "source_candidate": src_id,
        }
        base_cuts.append(base)
        for k, off in enumerate(SEEDS, start=1):
            c = dict(base)
            c["id"] = f"{cid}__s5v2s{k:02d}"
            c["base_cut"] = cid
            c["candidate"] = k
            c["variant"] = f"s5v2s{k:02d}"
            c["seed"] = base_seed + off
            prefix = f"pih3/film_s5w3_v2/{cid}_s5v2s{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            c["output_prefix"] = prefix
            c["output"] = f"$XEPI_ROOT/{rel}"
            c["hdd_output_rel"] = rel
            cand_cuts.append(c)
            graph = gen.build_graph(c)
            bp.save_json(WF_DIR / f"{c['id']}.json", graph)
            bp.save_json(WF_MIRROR / f"{c['id']}.json", graph)
    common = {
        "project": "3min_silent_film", "loop": "stage5_wave3_v2_fixes",
        "generation_mode": "R2V_ref2va_turbo4step_stage5_wave3_v2",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep", "scheduler": "simple",
        "reference_policy": ("Stage-1 approved rank-1 independent-asset prompts/refs + revised "
                             "full-shot beats (loop v2)"),
        "cuts": list(SOURCE),
    }
    bp.save_json(BASE_MANIFEST, {**common, "stage": "stage5_wave3_v2_base",
                                  "cut_count": len(base_cuts), "cuts": base_cuts})
    bp.save_json(CAND_MANIFEST, {**common, "stage": "stage5_wave3_v2",
                                  "base_cut_count": len(base_cuts),
                                  "candidates_per_cut": len(SEEDS),
                                  "cut_count": len(cand_cuts),
                                  "frames_total": sum(c["frames"] for c in cand_cuts),
                                  "cuts": cand_cuts})
    print(f"wrote {len(base_cuts)} prompts/specs -> {OUT_DIR}")
    print(f"wrote {BASE_MANIFEST} and {CAND_MANIFEST} ({len(cand_cuts)} candidates)")


if __name__ == "__main__":
    main()

