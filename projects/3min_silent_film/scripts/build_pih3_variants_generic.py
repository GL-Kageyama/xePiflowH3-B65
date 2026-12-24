#!/usr/bin/env python3
"""Build 5 pi-H3 prompt-only interpretation variants for any cut."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import build_video_prompts as bp  # noqa: E402
from cut_scene_specs import SCENES  # noqa: E402

OUT_DIR = PROJECT / "prompts" / "variants_pih3"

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
    "paper. Faces remain recognizable but are softly painted with wet watercolor, not crisp "
    "line art."
)
WHALE_NOTE = (
    " The gigantic pale-rainbow whale is a very soft, translucent bleeding watercolor wash "
    "whose pale rainbow pigments diffuse and fade into the wet paper, never solid or glossy."
)
MOTION_BASE = (
    "Gentle natural secondary motion: a summer breeze moves grass and hair, ribbons and "
    "clothes flutter softly, characters blink and breathe, clouds drift."
)
WHALE_MOTION = " The whale drifts slowly through the sky."
SOUND = (
    "Gentle summer breeze, soft rustling grass, quiet water ripples and a distant calm "
    "town ambience; no voices and no dialogue."
)
SHORT = {
    "girl": "a 10-year-old girl with a short brown bob, a yellow hair ribbon and a yellow dress",
    "boy": "a 10-year-old boy with short black hair, a blue T-shirt and beige shorts",
    "dragon": "a small teal dragon with mint-green scales and pale-cyan wings",
    "whale": "a gigantic pale-rainbow whale with a rounded soft body and a calm eye",
}
def variant_directions(spec: dict) -> list[tuple[str, str]]:
    return [
        ("v01_script", "Script-faithful interpretation. Camera: " + spec["camera"]),
        ("v02_focus", "Focused interpretation emphasizing " + spec["focus"] +
         "; keep the same scripted action, but move closer to this focus and let other elements fall softly out of frame."),
        ("v03_wide", "Wider environmental interpretation: " + spec["wide"] +
         "; keep the scripted action readable within the larger setting."),
        ("v04_alt", "Alternate camera interpretation: " + spec["alt"] +
         "; keep the scripted action and gaze."),
        ("v05_detail", "Foreground-detail interpretation: " + spec["detail"] +
         "; keep the scripted action visible beyond the foreground."),
    ]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", required=True)
    ap.add_argument("--seed-base", type=int, default=0)
    args = ap.parse_args()
    cut = args.cut
    if cut not in bp.CUT_IDS:
        raise SystemExit(f"unknown cut {cut}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    refs_map = bp.load_bundle_refs()
    pics = bp.select_probe_pictures(cut, refs_map.get(cut, []))
    for i, p in enumerate(pics, start=1):
        p["picture"] = i
    desc = bp.PROBE_DESC[cut]
    present = [ch for ch in bp.CHAR_ORDER if ch in bp.EXPECTED[cut] and ch in desc.lower()]
    if not present:
        present = [ch for ch in bp.CHAR_ORDER if ch in bp.EXPECTED[cut]]
    chars = "; ".join(SHORT[ch] for ch in present) + "."
    base_manifest = json.loads((PROJECT / "results" / "probe_manifest.json").read_text(encoding="utf-8"))
    base_seed = next((c["seed"] for c in base_manifest["cuts"] if c["id"] == cut), 7100)
    if args.seed_base:
        base_seed = args.seed_base
    spec = SCENES[cut]
    cands = []
    for i, (tag, comp) in enumerate(variant_directions(spec), start=1):
        has_whale = "whale" in bp.EXPECTED[cut]
        style = STYLE + (WHALE_NOTE if has_whale else "")
        motion = MOTION_BASE + (WHALE_MOTION if has_whale else "")
        prompt = (
            f"integrated_multimodal_description: [Shot 1] {style} "
            f"Scene/action (primary, from the screenplay): {desc} "
            f"Camera/composition: {comp} "
            f"Character design notes: {chars} "
            f"Story/theme takes priority: keep the action, gaze and setting faithful to the "
            f"scene description. Do NOT arrange characters in a posed group lineup; show them "
            f"doing the scripted action in a natural composition. Children's faces visible is "
            f"only a secondary preference. Only the listed characters appear; no extra people, "
            f"children, townspeople, bystanders, animals or background figures. "
            f"{motion}\n\noverall_soundscape: {SOUND}\n\nnon_diegetic_music: None."
        )
        pp = OUT_DIR / f"{cut}_{tag}.txt"
        pp.write_text(prompt, encoding="utf-8")
        prefix = f"pih3/film_variants/{cut}_{tag}"
        rel = f"ComfyUI/output/{prefix}_00001_.mp4"
        cands.append({
            "id": f"{cut}__{tag}", "base_cut": cut, "candidate": i, "variant": tag,
            "frames": bp.PROBE_FRAMES, "seed": base_seed + (i - 1) * 1000,
            "width": bp.WIDTH, "height": bp.HEIGHT, "fps": bp.FPS,
            "prompt_file": f"prompts/variants_pih3/{cut}_{tag}.txt",
            "cond_name": f"variant_{cut}_{tag}",
            "output_prefix": prefix, "output": f"$XEPI_ROOT/{rel}",
            "hdd_output_rel": rel,
            "expected_chars": bp.EXPECTED[cut], "pictures": pics,
        })
    manifest = {
        "project": "3min_silent_film", "stage": f"variant_{cut.lower().replace('-', '')}",
        "generation_mode": "piH3_1_5_DWD_2step_prompt_only_watercolor_variants",
        "model": "minimax_h3_fl2va_pruned_int8_convrot.safetensors",
        "adapter": "pi_h3_1_5_2step_dwd_adapter_int8_convrot.safetensors",
        "steps": 2, "sampler": "euler", "scheduler": "pi-Flow",
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "base_cut": cut, "candidates_per_cut": len(cands), "cut_count": len(cands),
        "reference_policy": "prompt-only; cut refs only in audit reference sheet",
        "content_priority": "story_fidelity_primary; face_visibility_secondary",
        "cuts": cands,
    }
    out = PROJECT / "results" / f"variant_{cut.lower().replace('-', '')}_manifest.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(cands)} prompts for {cut} to {OUT_DIR}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
