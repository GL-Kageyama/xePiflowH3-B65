#!/usr/bin/env python3
"""Stage-5 Wave 3 regeneration loop v3 (2 cuts: S9-C3, S11-C1).

Loop2 still rendered the whale large/close in these two shots (32B no), likely
pulled by the whale_main reference (a large leaping whale). v3 removes
whale_main from the reference set (keeping character sheets + backgrounds),
renumbers the <Picture N> references in the prompt, and restates the tiny
far-away whale + (S11-C1) hand/wing poses.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
REPO = PROJECT.parents[1]
sys.path.insert(0, str(HERE))
import build_video_prompts as bp  # noqa: E402
import generate_cuts as gen  # noqa: E402

OUT_DIR = PROJECT / "prompts" / "cuts_s5_v3"
BASE_MANIFEST = PROJECT / "results" / "stage5_wave3_v3_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "stage5_wave3_v3_manifest.json"
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = HDD / "xepiflow"
WF_DIR = REPO / "workflows" / "07_3min_silent_film" / "s5_wave3_v3" / "api"
WF_MIRROR = ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film" / "s5_wave3_v3" / "api"
SEEDS = [0, 1000, 2000]

SOURCE = {
    "S9-C3": ("v9", "S9-C3__v9s02", "results/ref_variants_v9_manifest.json", 8003),
    "S11-C1": ("v8", "S11-C1__v8s02", "results/ref_variants_v8_manifest.json", 8007),
}

V3_DESC = {
    "S9-C3": (
        "A very wide, high fixed shot: the vast bright summer sky fills almost the entire frame, with white "
        "clouds low in the shot and the grassy hilltop small at the very bottom edge. Far, far away in the "
        "upper sky, the pale-rainbow whale is TINY — a small pale-rainbow watercolor silhouette no bigger "
        "than a small cloud, drifting among the distant white clouds (the whale must NOT be large and must "
        "NOT be close to the camera). The wind moves the clouds and the grass. On the small hilltop far "
        "below the girl and the boy stand still, and the small teal dragon rests on the grass with wings "
        "folded. The camera is fixed. Only the girl, the boy, the dragon and the tiny distant whale appear."
    ),
    "S11-C1": (
        "A nearly fixed wide shot from the hilltop. The wind blows: the grass bends and the girl's yellow "
        "dress and ribbon flutter. The girl stands still with her right hand raised in front of her chest "
        "(hand kept up, palm open); the boy stands beside her with his right hand lowered HALFWAY to his "
        "chest (paused mid-way, not resting at his side). The small teal dragon SITS on the grass beside "
        "them with its wings folded closed against its back (wings together, not spread). All three look up "
        "at the sky. Far, far away in the distant sky the whale is a TINY pale-rainbow shape near the "
        "horizon of the clouds — a small distant pale-rainbow watercolor silhouette, not a large whale near "
        "the camera. A long quiet pause. Only the girl, the boy, the dragon and the tiny distant whale appear."
    ),
}


def strip_whale_reference(prompt: str, images: list[str]) -> tuple[str, list[str], int]:
    """Remove the whale_main reference sentence and renumber <Picture N>."""
    k = next(i for i, im in enumerate(images) if "whale_main" in im) + 1
    # drop '<Picture k> is a standalone ... .' up to the next <Picture or Scene/action
    pat = re.compile(rf"<Picture {k}> is a standalone.*?(?=<Picture \d+>|Scene/action \(from the screenplay\))", re.S)
    prompt = pat.sub("", prompt)
    keep = [im for im in images if "whale_main" not in im]
    def renum(m):
        n = int(m.group(1))
        return f"<Picture {n - 1 if n > k else n}>"
    prompt = re.sub(r"<Picture (\d+)>", renum, prompt)
    return prompt, keep, k


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bp.sync_assets()
    shots = bp.parse_shot_list()
    base_cuts, cand_cuts = [], []
    for idx, (cid, (tag, src_id, src_manifest, base_seed)) in enumerate(SOURCE.items(), start=1):
        frames = int(shots[cid]["frames"])
        v2_spec = json.loads((PROJECT / f"prompts/cuts_s5_v2/{cid}.spec.json").read_text(encoding="utf-8"))
        prompt = (PROJECT / f"prompts/cuts_s5_v2/{cid}.txt").read_text(encoding="utf-8").rstrip("\n")
        prompt, images, dropped = strip_whale_reference(prompt, v2_spec["images"])
        prompt = re.sub(r"Full-shot action beats: .*?(?=\n\noverall_soundscape:)",
                        f"Full-shot action beats: {V3_DESC[cid]}", prompt, flags=re.S)
        prompt_file = f"prompts/cuts_s5_v3/{cid}.txt"
        spec_file = f"prompts/cuts_s5_v3/{cid}.spec.json"
        (PROJECT / prompt_file).write_text(prompt + "\n", encoding="utf-8")
        spec = {
            "prompt_file": prompt_file,
            "width": v2_spec["width"], "height": v2_spec["height"], "length": frames,
            "ref_image_size": v2_spec.get("ref_image_size", "match"),
            "images": images,
            "name": f"s5w3v3_{cid}", "guides": [],
        }
        bp.save_json(PROJECT / spec_file, spec)
        # pictures metadata (drop whale entry)
        src_manifest = json.loads((PROJECT / src_manifest).read_text(encoding="utf-8"))
        src = next(c for c in src_manifest["cuts"] if c["id"] == src_id)
        pics = [p for p in (src.get("pictures") or []) if p.get("char") != "whale"]
        base = {
            "id": cid, "base_cut": cid, "scene": shots[cid]["scene"], "frames": frames,
            "seed": base_seed, "width": spec["width"], "height": spec["height"], "fps": bp.FPS,
            "prompt_file": prompt_file, "spec_file": spec_file,
            "cond_name": f"s5w3v3_{cid}", "cond_cache": f"$XEPI_ROOT/cond_r2v/s5w3v3_{cid}.pt",
            "expected_chars": bp.EXPECTED[cid], "pictures": pics,
            "source_tag": tag, "source_candidate": src_id,
            "dropped_whale_ref": dropped,
        }
        base_cuts.append(base)
        for k, off in enumerate(SEEDS, start=1):
            c = dict(base)
            c["id"] = f"{cid}__s5v3s{k:02d}"
            c["base_cut"] = cid
            c["candidate"] = k
            c["variant"] = f"s5v3s{k:02d}"
            c["seed"] = base_seed + off
            prefix = f"pih3/film_s5w3_v3/{cid}_s5v3s{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            c["output_prefix"] = prefix
            c["output"] = f"$XEPI_ROOT/{rel}"
            c["hdd_output_rel"] = rel
            cand_cuts.append(c)
            graph = gen.build_graph(c)
            bp.save_json(WF_DIR / f"{c['id']}.json", graph)
            bp.save_json(WF_MIRROR / f"{c['id']}.json", graph)
    common = {
        "project": "3min_silent_film", "loop": "stage5_wave3_v3_fixes",
        "generation_mode": "R2V_ref2va_turbo4step_stage5_wave3_v3",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep", "scheduler": "simple",
        "reference_policy": ("v3: whale_main reference dropped for distant-whale shots; prompt renumbered; "
                             "tiny far-away whale + poses restated"),
        "cuts": list(SOURCE),
    }
    bp.save_json(BASE_MANIFEST, {**common, "stage": "stage5_wave3_v3_base",
                                  "cut_count": len(base_cuts), "cuts": base_cuts})
    bp.save_json(CAND_MANIFEST, {**common, "stage": "stage5_wave3_v3",
                                  "base_cut_count": len(base_cuts),
                                  "candidates_per_cut": len(SEEDS),
                                  "cut_count": len(cand_cuts),
                                  "frames_total": sum(c["frames"] for c in cand_cuts),
                                  "cuts": cand_cuts})
    print(f"wrote {len(base_cuts)} prompts/specs -> {OUT_DIR}")
    print(f"wrote {BASE_MANIFEST} and {CAND_MANIFEST} ({len(cand_cuts)} candidates)")


if __name__ == "__main__":
    main()

