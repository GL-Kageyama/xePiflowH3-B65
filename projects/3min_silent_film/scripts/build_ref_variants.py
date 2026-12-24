#!/usr/bin/env python3
"""Build R2V reference-based variants (3 seeds per cut) using cut ref images."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import build_video_prompts as bp  # noqa: E402
from cut_scene_specs import SCENES  # noqa: E402

OUT_DIR = PROJECT / "prompts" / "ref_variants"
BASE_MANIFEST = PROJECT / "results" / "ref_variants_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "ref_variants_manifest.json"
SEEDS = [0, 1000, 2000]
# Extra seeds for cuts that need another look in the Stage-1 review loop.
EXTRA_SEEDS = {"S11-C1": [3000], "S12-C3": [3000]}

STYLE = (
    "Traditional watercolor illustration style, visible paper texture and soft bleeding "
    "pigments, gentle hand-painted animation, delicate brush strokes and blooming colors. "
    "Loose, wet watercolor on white watercolor paper: pale diluted washes, bare white paper "
    "areas, soft dissolved edges, muted low-saturation pigments; no ink outlines, no cel "
    "shading. <Picture 1> is the PRIMARY composition and motif reference for this cut: follow "
    "its main shapes, character placement, pose/action, setting, framing and palette, while "
    "re-rendering everything as loose bleeding watercolor (do not invent a different layout)."
)
MOTION = (
    "Gentle natural secondary motion: a summer breeze moves grass and hair, ribbons and "
    "clothes flutter softly, characters blink and breathe, water ripples and clouds drift."
)
SOUND = (
    "Gentle summer breeze, soft rustling grass, quiet water ripples and a distant calm "
    "town ambience; no voices and no dialogue."
)
EXTRA_VISIBILITY = {
    "S2-C2": "The pale-rainbow whale's tail and a faint whale reflection must be clearly visible in the puddle's sky reflection.",
    "S5-C1": "The gigantic pale-rainbow whale must be visibly present in the bright sky above the slope.",
    "S6-C3": "The tail of the gigantic pale-rainbow whale must be clearly visible in the bright sky behind the three.",
    "S11-C2": "The faint distant pale-rainbow whale/glow must be visible in the high summer sky.",
}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bp.sync_assets()
    shots = bp.parse_shot_list()
    refs_map = bp.load_bundle_refs()
    base_cuts = []
    cand_cuts = []
    for idx, cid in enumerate(bp.CUT_IDS, start=1):
        spec = SCENES[cid]
        refs = refs_map.get(cid, [])
        by_role = {}
        for r in refs:
            by_role.setdefault(r.get("role"), []).append(r)
        imgs = []
        if by_role.get("cut_main"):
            imgs.append(by_role["cut_main"][0]["rel"])
        if by_role.get("cut_extra"):
            imgs.append(by_role["cut_extra"][0]["rel"])
        if not imgs:
            raise SystemExit(f"{cid}: missing cut refs")
        extra = (" <Picture 2> is an additional cut reference for pose/action/composition; "
                 "use it together with <Picture 1>." if len(imgs) > 1 else "")
        emphasis = EXTRA_VISIBILITY.get(cid, "")
        if emphasis:
            emphasis = " " + emphasis
        prompt = (
            f"integrated_multimodal_description: [Shot 1] {STYLE}{extra} "
            f"Scene/action (from the screenplay): {bp.PROBE_DESC[cid]} "
            f"Camera: {spec['camera']}.{emphasis} "
            f"Loose watercolor motion notes: {MOTION}\n\n"
            f"overall_soundscape: {SOUND}\n\n"
            f"non_diegetic_music: None."
        )
        (OUT_DIR / f"{cid}.txt").write_text(prompt, encoding="utf-8")
        bp.save_json(OUT_DIR / f"{cid}.spec.json", {
            "prompt_file": f"prompts/ref_variants/{cid}.txt",
            "width": bp.WIDTH, "height": bp.HEIGHT, "length": bp.PROBE_FRAMES,
            "ref_image_size": "match",
            "images": [f"film_r2v/{rel}" for rel in imgs],
            "name": f"refvar_{cid}", "guides": [],
        })
        story = shots.get(cid, {})
        base_seed = 7100 + idx
        base = {
            "id": cid, "base_cut": cid, "scene": story.get("scene", idx),
            "frames": bp.PROBE_FRAMES, "seed": base_seed,
            "width": bp.WIDTH, "height": bp.HEIGHT, "fps": bp.FPS,
            "prompt_file": f"prompts/ref_variants/{cid}.txt",
            "spec_file": f"prompts/ref_variants/{cid}.spec.json",
            "cond_name": f"refvar_{cid}",
            "cond_cache": f"$XEPI_ROOT/cond_r2v/refvar_{cid}.pt",
            "expected_chars": bp.EXPECTED[cid],
            "pictures": [{"picture": i + 1, "kind": "cut_main" if i == 0 else "cut_extra",
                          "rel": rel, "char": None} for i, rel in enumerate(imgs)],
        }
        base_cuts.append(base)
        for k, off in enumerate(SEEDS + EXTRA_SEEDS.get(cid, []), start=1):
            c = dict(base)
            c["id"] = f"{cid}__s{k:02d}"
            c["candidate"] = k
            c["variant"] = f"s{k:02d}"
            c["seed"] = base_seed + off
            prefix = f"pih3/film_ref_variants/{cid}_s{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            c["output_prefix"] = prefix
            c["output"] = f"$XEPI_ROOT/{rel}"
            c["hdd_output_rel"] = rel
            cand_cuts.append(c)
    common = {
        "project": "3min_silent_film", "generation_mode": "R2V_ref2va_turbo4step_cutref_composition",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep",
        "scheduler": "simple", "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "reference_policy": "cut refs are primary composition/motif reference; watercolor prompt",
        "content_priority": "story_fidelity_primary; composition_follows_cut_ref",
    }
    bp.save_json(BASE_MANIFEST, {**common, "stage": "ref_variants_base",
                                  "cut_count": len(base_cuts), "cuts": base_cuts})
    bp.save_json(CAND_MANIFEST, {**common, "stage": "ref_variants",
                                  "base_cut_count": len(base_cuts),
                                  "candidates_per_cut": len(SEEDS),
                                  "cut_count": len(cand_cuts), "cuts": cand_cuts})
    print(f"wrote {len(base_cuts)} cut prompts -> {OUT_DIR}")
    print(f"wrote {BASE_MANIFEST} (28 conds)")
    print(f"wrote {CAND_MANIFEST} ({len(cand_cuts)} candidates)")


if __name__ == "__main__":
    main()
