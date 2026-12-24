#!/usr/bin/env python3
"""Stage-1 loop 1: rebuild R2V refs/prompts for 6 cuts with character canon refs.

Fixes found by the 2-layer inspection (Qwen3-VL-8B + mech + ArtiMuse):
  - S12-C1 / S12-C3: adult hands, missing girl / red dress, boy green shirt
  - S6-C2: girl orange hair + pink dress, whale dark blue, layout
  - S6-C1: dragon/boy/whale identity, script beat
  - S1-C1 / S1-C2: whale color (pale-rainbow watercolor) / leap beat

Adds canonical character references (c01/c02/c10/whale_main) as extra R2V
references and explicit outfit/hand/whale/beat sentences. Reuses the same
seeds as ref_variants s01/s02 for a direct A/B comparison.

Outputs:
  prompts/ref_variants_v3/<Cut>.{txt,spec.json}
  results/ref_variants_v3_base_manifest.json   (cond encode; cond refvar3_<Cut>)
  results/ref_variants_v3_manifest.json        (2 seeds/cut)
  workflows/07_3min_silent_film/loop2/api/<id>.json (+ H3 mirror)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
REPO = PROJECT.parents[1]
sys.path.insert(0, str(HERE))
import build_video_prompts as bp  # noqa: E402
import build_ref_variants as brv  # noqa: E402
import generate_cuts as gen  # noqa: E402
from cut_scene_specs import SCENES  # noqa: E402

OUT_DIR = PROJECT / "prompts" / "ref_variants_v3"
BASE_MANIFEST = PROJECT / "results" / "ref_variants_v3_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "ref_variants_v3_manifest.json"
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = HDD / "xepiflow"
WF_DIR = REPO / "workflows" / "07_3min_silent_film" / "loop2" / "api"
WF_MIRROR = ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film" / "loop2" / "api"
SEEDS = [0, 1000]
LOOP_CUTS = ["S12-C3", "S6-C2", "S1-C1", "S6-C1"]

CHAR_REL = {
    "girl": "film_r2v/characters/c01_girl_watercolor.png",
    "boy": "film_r2v/characters/c02_boy_watercolor.png",
    "dragon": "film_r2v/characters/c10_dragon_watercolor.png",
    "whale": "film_r2v/characters/whale_main.png",
}
CHAR_LINE = {
    "girl": ("<Picture {n}> is the canonical design reference for the girl: a 10-year-old girl with "
             "short brown bob hair, a yellow hair ribbon, a plain yellow dress with a white collar, "
             "white socks and brown shoes. Match her face, hair, colors and outfit; use small child "
             "proportions and small child hands."),
    "boy": ("<Picture {n}> is the canonical design reference for the boy: a 10-year-old boy with short "
            "black hair, a blue T-shirt, beige shorts and sneakers. Match his hair, colors, outfit and "
            "small child proportions."),
    "dragon": ("<Picture {n}> is the canonical design reference for the small dragon: a young teal dragon "
               "with mint-green scales, large pale-cyan wings, short horns and a short tail."),
    "whale": ("<Picture {n}> is the canonical design reference for the whale: a gigantic gentle whale "
              "with a rounded pale-rainbow iridescent body, a single tail fluke, pectoral fins and a "
              "small calm eye. Paint it as a soft translucent pale-rainbow watercolor wash, never a "
              "dark-blue solid or glossy gradient."),
}
PROP_LINE = ("<Picture {n}> is a weak prop hint for the clear rainbow-tinted teardrop water drop; "
             "keep the drop shape and soft rainbow refraction only.")

CUT_REFS = {
    "S12-C1": [("cut_main", "film_r2v/cuts/S12-C1/ref_01.png", None),
               ("cut_extra", "film_r2v/cuts/S12-C1/ref_02.png", None),
               ("character", CHAR_REL["girl"], "girl"),
               ("character", CHAR_REL["boy"], "boy"),
               ("character", CHAR_REL["dragon"], "dragon")],
    "S12-C3": [("prop", "film_r2v/props/prop1_rainbow_drop.png", None),
               ("character", CHAR_REL["girl"], "girl"),
               ("character", CHAR_REL["boy"], "boy"),
               ("character", CHAR_REL["dragon"], "dragon")],
    "S6-C2": [("cut_main", "film_r2v/cuts/S6-C2/ref_01.png", None),
              ("character", CHAR_REL["dragon"], "dragon"),
              ("character", CHAR_REL["whale"], "whale"),
              ("character", CHAR_REL["girl"], "girl"),
              ("character", CHAR_REL["boy"], "boy")],
    "S6-C1": [("cut_main", "film_r2v/cuts/S6-C1/ref_01.png", None),
              ("character", CHAR_REL["dragon"], "dragon"),
              ("character", CHAR_REL["girl"], "girl"),
              ("character", CHAR_REL["boy"], "boy"),
              ("character", CHAR_REL["whale"], "whale")],
    "S1-C1": [("cut_main", "film_r2v/cuts/S1-C1/ref_01.png", None),
              ("character", CHAR_REL["whale"], "whale")],
    "S1-C2": [("cut_main", "film_r2v/cuts/S1-C2/ref_01.png", None),
              ("cut_extra", "film_r2v/cuts/S1-C2/ref_02.png", None),
              ("character", CHAR_REL["girl"], "girl"),
              ("character", CHAR_REL["whale"], "whale")],
}
EXTRA_TEXT = {
    "S12-C1": (" IMPORTANT: the open palms in the foreground belong to the girl — small child hands with "
               "yellow dress sleeves, never an adult hand and not the boy. The girl holds the clear "
               "rainbow-tinted teardrop drop in her palms; the boy leans in to look beside her; the small "
               "teal dragon tilts its head next to them."),
    "S12-C3": (" IMPORTANT: composition — close foreground at the bottom holds one clear rainbow-tinted "
               "teardrop drop resting on the open palm of the girl; the palm is a VERY SMALL child hand "
               "with tiny fingers and a thin child wrist, and a yellow dress cuff/sleeve enters from the "
               "lower right (never a large adult hand, no adult wrist). Beyond the hand, a shallow puddle "
               "mirrors the blue summer sky; behind the puddle the girl (short chin-length brown bob with "
               "straight bangs, yellow hair ribbon, yellow dress), the boy (short black hair, blue T-shirt, "
               "beige shorts) and the small teal dragon with large pale-cyan wings stand still on the "
               "grassy hilltop under a bright summer sky."),
    "S6-C2": (" IMPORTANT: high in the summer sky the small teal dragon flies right beside the gigantic "
              "pale-rainbow watercolor whale, its nose almost touching a small cloud; far below on the "
              "hill path the girl and the boy run beneath them. The girl's hair is a SHORT CHIN-LENGTH "
              "brown bob with straight bangs — definitely not shoulder-length, not long and not wavy — "
              "with a yellow hair ribbon and a yellow dress. The boy has short black hair, a blue T-shirt "
              "and beige shorts. The whale is a soft translucent pale-rainbow watercolor wash, never dark "
              "blue."),
    "S6-C1": (" IMPORTANT: on the rocky hillside path the small teal dragon peeks from behind the rock and "
              "slides beside the girl (brown bob, yellow ribbon, yellow dress) and the boy (black hair, "
              "blue T-shirt, beige shorts); a gigantic pale-rainbow watercolor whale floats in the bright "
              "sky above. The dragon is teal/mint-green with LARGE PALE-CYAN WINGS spread wide (not small, "
              "not dark), not blue."),
    "S1-C1": (" IMPORTANT: the gigantic pale-rainbow whale bursts UP OUT OF the shallow puddle on the town "
              "path — water splashes outward from the puddle as the whale leaps into the air. The clouds "
              "are towering WHITE cumulonimbus clouds (pure white to pale gray, never orange or pastel "
              "sunset clouds). The whale is a soft translucent PALE-RAINBOW watercolor wash with bleeding "
              "pale pink, cyan, lavender and white washes — never a dark-blue or glossy solid gradient."),
    "S1-C2": (" IMPORTANT: the girl (brown bob, yellow hair ribbon, yellow dress) is seen in side profile; "
              "in the bright summer sky at upper left a small pale-rainbow watercolor whale glides with a "
              "faint rainbow trail and its light reflects near her face. The whale is pale translucent "
              "rainbow watercolor, never dark blue."),
}
STYLE_V2 = (brv.STYLE + " Keep the watercolor medium obvious: large bare white paper areas, "
                        "translucent bleeding washes, soft dissolved silhouettes; do not render crisp "
                        "cel-shaded anime, dark solid fills or glossy 3D forms.")


def make_prompt(cid: str, pics: list[dict]) -> str:
    lines = []
    for p in pics:
        n, role = p["picture"], p["kind"]
        if role == "cut_main" and cid == "S1-C1":
            lines.append(
                f"<Picture {n}> is a composition and setting hint for this cut (puddle, town path, sky): "
                "keep that layout, but use the whale design and the soft PALE-RAINBOW translucent "
                "watercolor wash from the character reference; do NOT copy the dark-blue whale color or "
                "the orange/pastel cloud colors of this reference.")
        elif role == "cut_main":
            lines.append(
                f"<Picture {n}> is the PRIMARY composition and motif reference for this cut: follow its "
                "main shapes, character placement, pose/action, setting, framing and palette, while "
                "re-rendering everything as loose bleeding watercolor (do not invent a different layout).")
        elif role == "cut_extra":
            lines.append(
                f"<Picture {n}> is an additional cut reference for pose/action/composition; use it "
                "together with <Picture 1>.")
        elif role == "character":
            lines.append(CHAR_LINE[p["char"]].format(n=n))
        elif role == "prop":
            lines.append(PROP_LINE.format(n=n))
    return (
        "integrated_multimodal_description: [Shot 1] " + STYLE_V2 + " " + " ".join(lines) + " "
        f"Scene/action (from the screenplay): {bp.PROBE_DESC[cid]}" + EXTRA_TEXT[cid] + " "
        f"Camera: {SCENES[cid]['camera']}. "
        f"Loose watercolor motion notes: {brv.MOTION}\n\n"
        f"overall_soundscape: {brv.SOUND}\n\n"
        "non_diegetic_music: None."
    )

def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bp.sync_assets()
    shots = bp.parse_shot_list()
    base_cuts, cand_cuts = [], []
    for cid in LOOP_CUTS:
        idx = bp.CUT_IDS.index(cid) + 1
        pics = [{"kind": k, "rel": rel, "char": ch} for k, rel, ch in CUT_REFS[cid]]
        for i, p in enumerate(pics, start=1):
            p["picture"] = i
        (OUT_DIR / f"{cid}.txt").write_text(make_prompt(cid, pics), encoding="utf-8")
        bp.save_json(OUT_DIR / f"{cid}.spec.json", {
            "prompt_file": f"prompts/ref_variants_v3/{cid}.txt",
            "width": bp.WIDTH, "height": bp.HEIGHT, "length": bp.PROBE_FRAMES,
            "ref_image_size": "match",
            "images": [p["rel"] for p in pics],
            "name": f"refvar3_{cid}", "guides": [],
        })
        base_seed = 7100 + idx
        base = {
            "id": cid, "base_cut": cid, "scene": shots.get(cid, {}).get("scene", idx),
            "frames": bp.PROBE_FRAMES, "seed": base_seed,
            "width": bp.WIDTH, "height": bp.HEIGHT, "fps": bp.FPS,
            "prompt_file": f"prompts/ref_variants_v3/{cid}.txt",
            "spec_file": f"prompts/ref_variants_v3/{cid}.spec.json",
            "cond_name": f"refvar3_{cid}",
            "cond_cache": f"$XEPI_ROOT/cond_r2v/refvar3_{cid}.pt",
            "expected_chars": bp.EXPECTED[cid],
            "pictures": [{"picture": p["picture"], "kind": p["kind"],
                          "rel": p["rel"].split("film_r2v/")[-1], "char": p["char"]} for p in pics],
        }
        base_cuts.append(base)
        for k, off in enumerate(SEEDS, start=1):
            c = dict(base)
            c["id"] = f"{cid}__v2s{k:02d}"
            c["candidate"] = k
            c["variant"] = f"v2s{k:02d}"
            c["seed"] = base_seed + off
            prefix = f"pih3/film_ref_variants_v3/{cid}_v2s{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            c["output_prefix"] = prefix
            c["output"] = f"$XEPI_ROOT/{rel}"
            c["hdd_output_rel"] = rel
            cand_cuts.append(c)
            graph = gen.build_graph(c)
            bp.save_json(WF_DIR / f"{c['id']}.json", graph)
            bp.save_json(WF_MIRROR / f"{c['id']}.json", graph)
    common = {
        "project": "3min_silent_film", "loop": "loop2_character_refs_and_prompt_fixes",
        "generation_mode": "R2V_ref2va_turbo4step_cutref_charrefs",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep", "scheduler": "simple",
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "reference_policy": "cut refs + canonical character refs (c01/c02/c10/whale); script priority",
        "cuts": LOOP_CUTS,
    }
    bp.save_json(BASE_MANIFEST, {**common, "stage": "ref_variants_v3_base",
                                  "cut_count": len(base_cuts), "cuts": base_cuts})
    bp.save_json(CAND_MANIFEST, {**common, "stage": "ref_variants_v3",
                                  "base_cut_count": len(base_cuts),
                                  "candidates_per_cut": len(SEEDS),
                                  "cut_count": len(cand_cuts), "cuts": cand_cuts})
    print(f"wrote {len(base_cuts)} cut prompts/specs -> {OUT_DIR}")
    print(f"wrote {BASE_MANIFEST} (conds refvar3_*)")
    print(f"wrote {CAND_MANIFEST} ({len(cand_cuts)} candidates, seeds {SEEDS})")


if __name__ == "__main__":
    main()


