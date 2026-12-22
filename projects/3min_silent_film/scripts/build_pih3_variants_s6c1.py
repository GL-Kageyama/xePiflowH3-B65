#!/usr/bin/env python3
"""Build 5 pi-H3 prompt-only interpretation variants for S6-C1.

S6-C1 theme: rocky hillside path; girl, boy, small teal dragon and giant
pale-rainbow whale all visible; children's faces visible.
Style: pale white-paper watercolor, dissolved character outlines, low saturation.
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

OUT_DIR = PROJECT / "prompts" / "variants_pih3"
MANIFEST = PROJECT / "results" / "variant_s6c1_manifest.json"
CUT = "S6-C1"
SEEDS = [17111, 18111, 19111, 20111, 21111]

STYLE = (
    "Traditional watercolor illustration style, visible paper texture and soft bleeding "
    "pigments, gentle hand-painted animation, delicate brush strokes and blooming colors. "
    "Extremely loose, soft-focus watercolor sketch on white watercolor paper: the background "
    "is mostly blank unpainted white paper with only a few very pale, blurred wet washes and "
    "tiny hints of pale green and pale blue; no detailed grass, no detailed rocks, no drawn "
    "clouds, no crisp background lines. Characters are painted with very wet, diluted, pale "
    "watercolor: their outlines dissolve and bleed into the white paper, with soft blurred "
    "edges, low contrast and muted low-saturation pastel colors; no ink lines, no hard "
    "contours, no cel shading; let parts of hair, clothes and dragon wings dissolve into the "
    "paper. The gigantic pale-rainbow whale is a very soft, translucent bleeding watercolor "
    "wash whose pale rainbow pigments diffuse and fade into the wet paper, never solid or "
    "glossy. Faces remain recognizable but are softly painted with wet watercolor, not crisp "
    "line art."
)
MOTION = (
    "Gentle natural secondary motion: a summer breeze moves grass and hair, ribbons and "
    "clothes flutter softly, characters blink and breathe, the whale drifts and clouds move."
)
SOUND = (
    "Gentle summer breeze, soft rustling grass, quiet water ripples and a distant calm "
    "town ambience; no voices and no dialogue."
)
FACES = (
    "All four characters — the girl, the boy, the small teal dragon and the gigantic "
    "pale-rainbow whale — are clearly visible in the same shot, and the children's faces "
    "(the girl's face and the boy's face) are visible and readable although softly painted "
    "with wet watercolor. Only these four characters appear; no extra people, children, "
    "townspeople, bystanders, animals or background figures."
)

VARIANTS = [
    ("v01_medium_group",
     "Medium shot on a rocky hillside path: the girl in a yellow dress with a yellow ribbon "
     "and the boy in a blue T-shirt stand in the foreground with their faces clearly visible; "
     "the small teal dragon peeks out beside them, and the gigantic pale-rainbow whale floats "
     "in the pale watercolor sky behind them. The camera holds a gentle medium composition."),
    ("v02_low_angle",
     "Low-angle view from the rocky hillside path: the girl and the boy are seen from a "
     "three-quarter FRONT angle with their faces clearly visible as they look up toward the sky "
     "(they are NOT seen from behind); the small teal dragon stands beside them, and the gigantic "
     "pale-rainbow whale fills the pale sky above them. The camera slowly tilts up from the "
     "children's faces to the whale."),
    ("v03_over_shoulder_dragon",
     "Over-the-shoulder view from behind the small teal dragon: the dragon in the foreground "
     "turns its head toward the girl and the boy, whose faces are clearly visible in three-quarter "
     "view on the rocky hillside path; the gigantic pale-rainbow whale drifts in the pale sky "
     "beyond them. All four characters are in the same frame."),
    ("v04_wide_airy",
     "Medium-wide, airy view of the rocky hillside path with unpainted white-paper space and pale "
     "watercolor washes: the girl, the boy and the small teal dragon are large enough that both "
     "children's faces are clearly visible and readable, and the gigantic pale-rainbow whale "
     "floats in the pale sky above; all four characters are visible in one open composition."),
    ("v05_close_trio_sky_whale",
     "Intimate medium-close view: the girl, the boy and the small teal dragon are grouped on the "
     "rocky hillside path with all three faces clearly visible, while the gigantic pale-rainbow "
     "whale curves softly through the pale sky behind them; all four characters are clearly "
     "visible, with pale white-paper watercolor breathing room around them."),
]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    refs_map = bp.load_bundle_refs()
    pics = bp.select_probe_pictures(CUT, refs_map.get(CUT, []))
    for i, p in enumerate(pics, start=1):
        p["picture"] = i
    chars = ("a 10-year-old girl with a short brown bob, a yellow hair ribbon and a yellow dress; "
             "a 10-year-old boy with short black hair, a blue T-shirt and beige shorts; "
             "a small teal dragon with mint-green scales and pale-cyan wings; "
             "a gigantic pale-rainbow whale with a rounded soft body and a calm eye.")
    cands = []
    for i, (tag, desc) in enumerate(VARIANTS, start=1):
        prompt = (
            f"integrated_multimodal_description: [Shot 1] {STYLE} Characters: {chars} "
            f"{FACES} Shot: {desc} {MOTION}\n\n"
            f"overall_soundscape: {SOUND}\n\n"
            f"non_diegetic_music: None."
        )
        pp = OUT_DIR / f"{CUT}_{tag}.txt"
        pp.write_text(prompt, encoding="utf-8")
        prefix = f"pih3/film_variants/{CUT}_{tag}"
        rel = f"ComfyUI/output/{prefix}_00001_.mp4"
        cands.append({
            "id": f"{CUT}__{tag}", "base_cut": CUT, "candidate": i,
            "variant": tag, "frames": bp.PROBE_FRAMES,
            "seed": SEEDS[i - 1], "width": bp.WIDTH, "height": bp.HEIGHT, "fps": bp.FPS,
            "prompt_file": f"prompts/variants_pih3/{CUT}_{tag}.txt",
            "cond_name": f"variant_{CUT}_{tag}",
            "output_prefix": prefix, "output": f"$XEPI_ROOT/{rel}",
            "hdd_output_rel": rel,
            "expected_chars": bp.EXPECTED[CUT], "pictures": pics,
        })
    manifest = {
        "project": "3min_silent_film", "stage": "variant_s6c1",
        "generation_mode": "piH3_1_5_DWD_2step_prompt_only_watercolor_variants",
        "model": "minimax_h3_fl2va_pruned_int8_convrot.safetensors",
        "adapter": "pi_h3_1_5_2step_dwd_adapter_int8_convrot.safetensors",
        "steps": 2, "sampler": "euler", "scheduler": "pi-Flow",
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "base_cut": CUT, "candidates_per_cut": len(cands),
        "cut_count": len(cands),
        "reference_policy": "prompt-only; cut refs only in audit reference sheet",
        "cuts": cands,
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(cands)} variant prompts to {OUT_DIR}")
    print(f"wrote {MANIFEST}")


if __name__ == "__main__":
    main()
