#!/usr/bin/env python3
"""Build pi-H3 prompt-only Stage-1 probe prompts + 2-candidate manifest.

Matches the loose st_water look of anime_p1_c01_girl__st_water /
anime_p1_c02_boy__st_water: pi-H3 1.5 DWD 2-step, prompt-only, no reference
images in conditioning (cut refs remain for the audit reference sheet).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import build_video_prompts as bp  # noqa: E402

OUT_DIR = PROJECT / "prompts" / "probe_pih3"
MANIFEST = PROJECT / "results" / "probe_pih3_candidates_manifest.json"
COUNT = 2
SEED_STEP = 1000

STYLE_PIH3 = (
    "Traditional watercolor illustration style, visible paper texture and soft "
    "bleeding pigments, gentle hand-painted animation, delicate brush strokes and "
    "blooming colors. Loose, wet watercolor on white watercolor paper: generous "
    "wet-on-wet pigment bleeding, bare unpainted white paper areas, pigment "
    "blooming and soft dissolving edges, translucent uneven washes, visible brush "
    "marks; no hard black outlines, no cel shading, no glossy solid gradients. "
    "The gigantic pale-rainbow whale is painted as a soft translucent watercolor "
    "wash whose rainbow pigments bleed and dissolve into the wet paper."
)
MOTION = (
    "Gentle natural secondary motion: a summer breeze moves grass and hair, "
    "ribbons and clothes flutter softly, characters blink and breathe, water "
    "ripples and distant clouds drift."
)
SOUND = (
    "Gentle summer breeze, soft rustling grass, quiet water ripples and a "
    "distant calm town ambience; no voices and no dialogue."
)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    shot = bp.parse_shot_list()
    base = json.loads((PROJECT / "results" / "probe_manifest.json").read_text(encoding="utf-8"))
    seeds = {c["id"]: c["seed"] for c in base["cuts"]}
    refs_map = bp.load_bundle_refs()
    cands = []
    for idx, cid in enumerate(bp.CUT_IDS, start=1):
        chars = [bp.CHAR_DESC[ch] for ch in bp.CHAR_ORDER if ch in bp.EXPECTED[cid]]
        chars_txt = "; ".join(chars) + "."
        desc = bp.PROBE_DESC[cid]
        if cid == "S1-C1":
            desc = ("High-angle view of a quiet summer waterside town path, completely empty of "
                    "people: no townspeople, no children, no bystanders and no background figures; "
                    "only a large shallow puddle reflecting the blue sky and one gigantic pale-rainbow "
                    "whale leaping out of the puddle. " + desc)
        prompt = (
            f"integrated_multimodal_description: [Shot 1] {STYLE_PIH3} "
            f"Characters: {chars_txt} "
            f"Only these characters appear; do not add any extra people, children, townspeople, "
            f"bystanders, animals or background figures. "
            f"Shot: {desc} {MOTION}\n\n"
            f"overall_soundscape: {SOUND}\n\n"
            f"non_diegetic_music: None."
        )
        pp = OUT_DIR / f"{cid}.txt"
        pp.write_text(prompt, encoding="utf-8")
        pics = bp.select_probe_pictures(cid, refs_map.get(cid, []))
        for i, p in enumerate(pics, start=1):
            p["picture"] = i
        base_seed = seeds.get(cid, 7100 + idx)
        for k in range(1, COUNT + 1):
            seed = base_seed + (k - 1) * SEED_STEP
            prefix = f"pih3/film_probe_pih3/{cid}_c{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            cands.append({
                "id": f"{cid}__c{k:02d}", "base_cut": cid, "candidate": k,
                "scene": shot.get(cid, {}).get("scene", idx),
                "frames": bp.PROBE_FRAMES, "seed": seed,
                "width": bp.WIDTH, "height": bp.HEIGHT, "fps": bp.FPS,
                "prompt_file": f"prompts/probe_pih3/{cid}.txt",
                "cond_name": f"pih3_{cid}",
                "output_prefix": prefix, "output": f"$XEPI_ROOT/{rel}",
                "hdd_output_rel": rel,
                "expected_chars": bp.EXPECTED[cid], "pictures": pics,
                "expected_neg": [],
            })
    manifest = {
        "project": "3min_silent_film", "stage": "probe_pih3_candidates",
        "generation_mode": "piH3_1_5_DWD_2step_prompt_only_watercolor",
        "model": "minimax_h3_fl2va_pruned_int8_convrot.safetensors",
        "adapter": "pi_h3_1_5_2step_dwd_adapter_int8_convrot.safetensors",
        "steps": 2, "sampler": "euler", "scheduler": "pi-Flow",
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "candidates_per_cut": COUNT, "seed_step": SEED_STEP,
        "cut_count": len(cands), "base_cut_count": len(bp.CUT_IDS),
        "reference_policy": "prompt-only; cut refs used only in audit reference sheet",
        "cuts": cands,
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(bp.CUT_IDS)} prompts to {OUT_DIR}")
    print(f"wrote {MANIFEST}: {len(cands)} candidates")


if __name__ == "__main__":
    main()
