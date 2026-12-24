#!/usr/bin/env python3
"""Stage-1 loop 6 (v7): independent assets + free composition, arm continuity by prompt.

Correction after v6 (loop5): v6 added the approved v5s01 frame
(`film_r2v/loop6/S12-C3_v5s01_arm_continuity.png`) as an `arm_ref` R2V
reference. Because that image is a COMPOSED frame (characters + background +
arm already laid out), every v6 seed copied the v5s01 layout and lost free
composition. That is NOT the intended workflow.

Policy (user direction):
  - Reference materials stay independent (character/prop/hand close-up design
    sheets only; never a composed scene frame or a previous candidate frame).
  - Each cut composes its own layout freely from those materials.
  - Arm/character structure must still be correct: the girl's arm is one
    continuous limb (shoulder -> elbow -> wrist -> small hand) and there is
    only ONE girl.

So v7 reuses the v5 independent-asset ref set (prop + c01/c02/c10 +
girl_small_hands) and enforces arm continuity with explicit geometry wording
instead of a composed reference image.

Outputs:
  prompts/ref_variants_v7/<Cut>.{txt,spec.json}
  results/ref_variants_v7_base_manifest.json   (cond encode; cond refvar7_<Cut>)
  results/ref_variants_v7_manifest.json        (3 seeds)
  workflows/07_3min_silent_film/loop6/api/<id>.json (+ H3 mirror)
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

OUT_DIR = PROJECT / "prompts" / "ref_variants_v7"
BASE_MANIFEST = PROJECT / "results" / "ref_variants_v7_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "ref_variants_v7_manifest.json"
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = HDD / "xepiflow"
WF_DIR = REPO / "workflows" / "07_3min_silent_film" / "loop6" / "api"
WF_MIRROR = ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film" / "loop6" / "api"
SEEDS = [0, 1000, 2000]
LOOP_CUTS = ["S12-C3"]

CHAR_REL = {
    "girl": "film_r2v/characters/c01_girl_watercolor.png",
    "boy": "film_r2v/characters/c02_boy_watercolor.png",
    "dragon": "film_r2v/characters/c10_dragon_watercolor.png",
    "whale": "film_r2v/characters/whale_main.png",
    "girl_head": "film_r2v/loop3/girl_head_bob.png",
    "girl_hands": "film_r2v/loop3/girl_small_hands.png",
}
CHAR_LINE = {
    "girl": ("<Picture {n}> is a standalone character design sheet (not a scene, pose or layout "
             "template) for the girl: a 10-year-old girl with short brown bob hair, a yellow hair "
             "ribbon, a plain yellow dress with a white collar, white socks and brown shoes. Use it "
             "only for her identity, hair, outfit, colors and small child proportions; compose this "
             "shot freely."),
    "boy": ("<Picture {n}> is a standalone character design sheet (not a scene, pose or layout "
            "template) for the boy: a 10-year-old boy with short black hair, a blue T-shirt, beige "
            "shorts and sneakers. Use it only for his identity, hair, outfit, colors and small child "
            "proportions; compose this shot freely."),
    "dragon": ("<Picture {n}> is a standalone character design sheet (not a scene, pose or layout "
               "template) for the small dragon: a young teal dragon with mint-green scales, large "
               "pale-cyan wings, short horns and a short tail. Use it only for its design; compose "
               "this shot freely."),
    "whale": ("<Picture {n}> is a standalone character design sheet for the whale: a gigantic gentle "
              "whale with a rounded pale-rainbow iridescent body, a single tail fluke, pectoral fins "
              "and a small calm eye. Paint it as a soft translucent pale-rainbow watercolor wash, "
              "never a dark-blue solid or glossy gradient."),
    "girl_head": ("<Picture {n}> is a standalone close-up design reference of the girl's head and hair "
                  "(not a scene): a SHORT chin-length brown bob with straight bangs and slightly "
                  "curled ends, plus a yellow ribbon/bow headband. Use this exact short bob hair "
                  "(never shoulder-length, long or wavy)."),
    "girl_hands": ("<Picture {n}> is a standalone close-up design reference of the girl's hands and "
                   "sleeves (not a scene or layout template): very small child hands with short "
                   "fingers, a thin child wrist, and yellow dress sleeves with a white collar. Use "
                   "small child hand proportions (never a large adult hand)."),
}
PROP_LINE = ("<Picture {n}> is a standalone prop design hint for the clear rainbow-tinted teardrop "
             "water drop (not a scene): keep only the drop shape and soft rainbow refraction.")

CUT_REFS = {
    # Independent design assets only. NO composed scene/candidate frame.
    "S12-C3": [("prop", "film_r2v/props/prop1_rainbow_drop.png", None),
               ("character", CHAR_REL["girl"], "girl"),
               ("character", CHAR_REL["boy"], "boy"),
               ("character", CHAR_REL["dragon"], "dragon"),
               ("character", CHAR_REL["girl_hands"], "girl_hands")],
}
EXTRA_TEXT = {
    "S12-C3": (" IMPORTANT composition — over-the-shoulder from behind/beside the girl; compose the "
               "framing freely from the independent design references above (they are NOT layout "
               "templates). The girl (short chin-length brown bob, yellow hair ribbon, yellow dress) "
               "crouches at the edge of the puddle; HER OWN right arm in the yellow dress sleeve must "
               "appear as ONE CONTINUOUS, UNBROKEN LIMB: shoulder -> visible elbow -> forearm -> thin "
               "child wrist -> SMALL open palm (short fingers, small palm; match the girl_hands "
               "design) holding one clear rainbow-tinted teardrop water drop in the foreground. "
               "Show the arm in a clear side/profile view with the elbow visible, not heavily "
               "foreshortened; the hand MUST sit directly at the end of that same yellow sleeve on "
               "the SAME arm. NEVER draw a detached hand or wrist; NO hand or arm entering alone from "
               "any frame edge (no hand from the bottom-left corner, no hand from the side). She is "
               "the ONLY girl in the entire frame — do NOT draw a second girl in the background (her "
               "arm and her body belong to that one girl). Beyond the puddle, the boy (short black "
               "hair, blue T-shirt, beige shorts) and the small teal dragon with large pale-cyan "
               "wings stand at the water's edge; the shallow puddle mirrors the blue summer sky on "
               "the grassy hilltop."),
}
_STYLE_BASE = brv.STYLE.split("<Picture 1>")[0].strip()
STYLE_V2 = (_STYLE_BASE + " Keep the watercolor medium obvious: large bare white paper areas, "
                         "translucent bleeding washes, soft dissolved silhouettes; do not render crisp "
                         "cel-shaded anime, dark solid fills or glossy 3D forms.")


def make_prompt(cid: str, pics: list[dict]) -> str:
    lines = []
    for p in pics:
        n, role = p["picture"], p["kind"]
        if role == "character":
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
            "prompt_file": f"prompts/ref_variants_v7/{cid}.txt",
            "width": bp.WIDTH, "height": bp.HEIGHT, "length": bp.PROBE_FRAMES,
            "ref_image_size": "match",
            "images": [p["rel"] for p in pics],
            "name": f"refvar7_{cid}", "guides": [],
        })
        base_seed = 7100 + idx
        base = {
            "id": cid, "base_cut": cid, "scene": shots.get(cid, {}).get("scene", idx),
            "frames": bp.PROBE_FRAMES, "seed": base_seed,
            "width": bp.WIDTH, "height": bp.HEIGHT, "fps": bp.FPS,
            "prompt_file": f"prompts/ref_variants_v7/{cid}.txt",
            "spec_file": f"prompts/ref_variants_v7/{cid}.spec.json",
            "cond_name": f"refvar7_{cid}",
            "cond_cache": f"$XEPI_ROOT/cond_r2v/refvar7_{cid}.pt",
            "expected_chars": bp.EXPECTED[cid],
            "pictures": [{"picture": p["picture"], "kind": p["kind"],
                          "rel": p["rel"].split("film_r2v/")[-1], "char": p["char"]} for p in pics],
        }
        base_cuts.append(base)
        for k, off in enumerate(SEEDS, start=1):
            c = dict(base)
            c["id"] = f"{cid}__v7s{k:02d}"
            c["candidate"] = k
            c["variant"] = f"v7s{k:02d}"
            c["seed"] = base_seed + off
            prefix = f"pih3/film_ref_variants_v7/{cid}_v7s{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            c["output_prefix"] = prefix
            c["output"] = f"$XEPI_ROOT/{rel}"
            c["hdd_output_rel"] = rel
            cand_cuts.append(c)
            graph = gen.build_graph(c)
            bp.save_json(WF_DIR / f"{c['id']}.json", graph)
            bp.save_json(WF_MIRROR / f"{c['id']}.json", graph)
    common = {
        "project": "3min_silent_film", "loop": "loop6_independent_assets_free_composition",
        "generation_mode": "R2V_ref2va_turbo4step_independent_assets",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep", "scheduler": "simple",
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "reference_policy": ("independent design assets only (prop + c01/c02/c10 + girl_small_hands); "
                             "no composed frame refs; free composition per seed; script priority"),
        "cuts": LOOP_CUTS,
    }
    bp.save_json(BASE_MANIFEST, {**common, "stage": "ref_variants_v7_base",
                                  "cut_count": len(base_cuts), "cuts": base_cuts})
    bp.save_json(CAND_MANIFEST, {**common, "stage": "ref_variants_v7",
                                  "base_cut_count": len(base_cuts),
                                  "candidates_per_cut": len(SEEDS),
                                  "cut_count": len(cand_cuts), "cuts": cand_cuts})
    print(f"wrote {len(base_cuts)} cut prompts/specs -> {OUT_DIR}")
    print(f"wrote {BASE_MANIFEST} (conds refvar7_*)")
    print(f"wrote {CAND_MANIFEST} ({len(cand_cuts)} candidates, seeds {SEEDS})")


if __name__ == "__main__":
    main()

