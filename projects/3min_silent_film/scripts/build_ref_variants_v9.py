#!/usr/bin/env python3
"""Stage-1 loop 8 (v9): targeted fixes for cuts with no clean v8 candidate.

Uses the same independent-assets policy as v8:
  - characters / detail crops / empty background plates / props only
  - no composed scene frame or previous candidate frame
For S12-C1 the cut asset ref_01 (standalone small-child-hand+drop close-up, no
humans/scene) and ref_02 (standalone drop) are used as independent hand/prop
design references.
Prompt wording avoids negative color words ("never dark-blue" etc.) that can
prime the unwanted color in a positive-only R2V model; colors/descriptions are
stated positively.

Outputs:
  prompts/ref_variants_v9/<Cut>.{txt,spec.json}
  results/ref_variants_v9_base_manifest.json
  results/ref_variants_v9_manifest.json (3 seeds/cut)
  workflows/07_3min_silent_film/loop8/api/<id>.json (+ H3 mirror)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
REPO = PROJECT.parents[1]
sys.path.insert(0, str(HERE))
import build_video_prompts as bp  # noqa: E402
import build_ref_variants as brv  # noqa: E402
import build_ref_variants_v8 as v8  # noqa: E402
import generate_cuts as gen  # noqa: E402
from cut_scene_specs import SCENES  # noqa: E402

OUT_DIR = PROJECT / "prompts" / "ref_variants_v9"
BASE_MANIFEST = PROJECT / "results" / "ref_variants_v9_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "ref_variants_v9_manifest.json"
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = HDD / "xepiflow"
WF_DIR = REPO / "workflows" / "07_3min_silent_film" / "loop8" / "api"
WF_MIRROR = ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film" / "loop8" / "api"
SEEDS = [0, 1000, 2000]
LOOP_CUTS = [
    "S1-C1", "S2-C1", "S2-C2", "S3-C1", "S3-C2", "S4-C2", "S6-C3", "S7-C1",
    "S7-C2", "S8-C2", "S9-C1", "S9-C3", "S10-C3", "S11-C2", "S12-C1", "S12-C2",
]

CHAR_LINE = dict(v8.CHAR_LINE)
CHAR_LINE["whale"] = (
    "<Picture {n}> is a standalone character design sheet (not a scene or layout template) for the "
    "whale: a gigantic gentle whale with a rounded pale-rainbow iridescent body, a single tail "
    "fluke, two pectoral fins and a small calm eye. Paint it as a very light pastel watercolor "
    "wash — milky white paper with soft bleeding pale pink, mint, lavender and light cyan — low "
    "saturation, soft edges, translucent like wet watercolor.")
EXTRA_LINE = {
    "cut_hand": ("<Picture {n}> is a standalone close-up design reference of a small child's open "
                 "palm holding a clear rainbow-tinted water drop (no people or scene): use it only "
                 "for the SMALL child hand size, palm shape and drop design; do not copy its "
                 "background or layout."),
    "cut_prop": ("<Picture {n}> is a standalone prop design reference of a single rainbow-tinted "
                 "teardrop water drop (no scene): use only its drop shape and soft rainbow "
                 "refraction."),
}
SPECIAL_REFS = {
    "S12-C1": [
        {"kind": "cut_hand", "rel": "film_r2v/cuts/S12-C1/ref_01.png", "char": None},
        {"kind": "cut_prop", "rel": "film_r2v/cuts/S12-C1/ref_02.png", "char": None},
        {"kind": "character", "rel": v8.CHAR_REL["girl"], "char": "girl"},
        {"kind": "character", "rel": v8.CHAR_REL["boy"], "char": "boy"},
        {"kind": "character", "rel": v8.CHAR_REL["dragon"], "char": "dragon"},
        {"kind": "character", "rel": v8.CHAR_REL["girl_head"], "char": "girl_head"},
        {"kind": "character", "rel": v8.CHAR_REL["girl_hands"], "char": "girl_hands"},
    ],
}

NOTES = {
    "S1-C1": (" IMPORTANT: the gigantic whale bursts UP OUT of the shallow puddle on the town path "
              "with a sparkling splash; from the first frame its whole rounded body, tail fluke and "
              "pectoral fins are clearly visible above the puddle. Paint the whale as a very light "
              "milky-white pastel watercolor wash with soft pale pink, mint, lavender and light cyan "
              "bleeding washes, low saturation. The sky has towering pure-white cumulonimbus clouds "
              "with pale gray shading."),
    "S2-C1": (" IMPORTANT: low angle across a shallow puddle that clearly mirrors blue summer sky "
              "and white clouds; the gigantic pale-rainbow whale appears ONLY as a soft hovering "
              "reflection inside the puddle water (its rounded body, eye, fins and tail visible in "
              "the reflection; no physical whale body rising above the water surface). The girl "
              "crouches at the water's edge and reaches ONE small child hand in a yellow sleeve "
              "toward the water, stopping just above the surface. She is the only girl."),
    "S2-C2": (" IMPORTANT: close-up of the puddle surface that clearly mirrors blue sky and white "
              "clouds; the gigantic pale-rainbow whale appears as a reflection in the puddle (its "
              "rounded pale-rainbow body visible in the reflection, with its tail fluke crossing and "
              "breaking the sky reflection into ripples; no whale body above the water surface). The "
              "girl in a yellow dress stands at the right edge, head tilted UP toward the sky. Only "
              "the reflection and the girl are in this shot."),
    "S3-C1": (" IMPORTANT: the boy (short black hair, blue T-shirt, beige shorts) has just run up "
              "beside the girl (short brown bob, yellow ribbon, yellow dress) and is now STOPPED, "
              "standing still beside her; both children stand still side by side and look UP toward "
              "the bright sky together. A medium two-shot of the girl and boy; only these two "
              "children."),
    "S3-C2": (" IMPORTANT: the boy (blue T-shirt) stands beside the girl (yellow dress, short brown "
              "bob, yellow ribbon) and points UP at the sky with one small child hand; the girl nods "
              "and looks up; a gigantic pale-rainbow whale is clearly visible ABOVE them in the "
              "bright sky (whole rounded body, fins and tail visible). Show the children from the "
              "front/side so their faces and outfits are clearly recognizable; only these two "
              "children."),
    "S4-C2": (" IMPORTANT: low-angle view of a gigantic pale-rainbow whale crossing in front of "
              "towering pure-white cumulonimbus clouds; the whale's whole body, tail fluke and fins "
              "are visible and painted as a very light milky-white pastel watercolor wash. The two "
              "children run along the path in the lower part of the frame: though small, they are "
              "clearly recognizable — the girl in a yellow dress with yellow ribbon, the boy in a "
              "blue T-shirt and beige shorts; only these two children."),
    "S6-C3": (" IMPORTANT: the small teal dragon LANDS on the grassy hill beside the girl and boy; "
              "the three stand together facing the camera-side, and the dragon's large pale-cyan "
              "wings are spread and clearly visible. Behind them in the bright sky the whale is "
              "visible with its whole rounded pale-rainbow body and tail (pale milky-white pastel "
              "watercolor). Girl short brown bob/yellow ribbon/yellow dress; boy blue T-shirt/beige "
              "shorts; only these three characters."),
    "S7-C1": (" IMPORTANT: a towering pure-white cumulonimbus cloud blocks the path of the gigantic "
              "pale-rainbow whale (whole rounded body and tail visible, light milky-white pastel "
              "watercolor). The small teal dragon with large pale-cyan wings pushes at the cloud with "
              "its nose and both wings and tumbles in a roll. Far below on the grassy hill, the boy "
              "(blue T-shirt) points up at the cloud and the girl (yellow dress, short bob, yellow "
              "ribbon) watches; only these three characters plus the whale."),
}


NOTES.update({
    "S7-C2": (" IMPORTANT: the small teal dragon with large pale-cyan wings hovers at the edge of the "
              "white cloud and pushes the cloud edge with its wings; a clear gap opens there with "
              "bright sun rays pouring through; the gigantic pale-rainbow whale glides INTO that "
              "light gap (whole rounded body and tail visible, light milky-white pastel watercolor). "
              "Below on the grassy hill the girl (yellow dress, short bob, yellow ribbon) and boy "
              "(blue T-shirt) watch; only these three characters plus the whale."),
    "S8-C2": (" IMPORTANT: the girl (short brown bob, yellow ribbon, yellow dress) is in clear side "
              "profile in the left/center of the frame, her own small child hand reaching up toward "
              "the sky and STOPPING in mid-air well BELOW the whale's tail, fingers open and arm in "
              "a yellow sleeve connected to her shoulder. The boy in a blue T-shirt and beige shorts "
              "watches her hand; the small teal dragon with large pale-cyan wings tilts its head "
              "behind them; the tail of the giant pale-rainbow whale rests high in the sky. Exactly "
              "one girl, one boy and one dragon."),
    "S9-C1": (" IMPORTANT: low on the grassy hilltop, the girl (short brown bob, yellow ribbon, "
              "yellow dress), the boy (blue T-shirt, beige shorts) and the small teal dragon with "
              "large pale-cyan wings are ALL clearly visible in the foreground, watching from below "
              "as the gigantic pale-rainbow whale turns and rises into the high summer sky, its "
              "whole body and tail visible, sweeping white clouds apart. Light milky-white pastel "
              "watercolor whale."),
    "S9-C3": (" IMPORTANT: fixed wide view high in the sky: the pale-rainbow whale is small in the "
              "distance above the white clouds (its whole body still visible, light pale watercolor); "
              "on the grassy hilltop below the girl (yellow dress, short bob, yellow ribbon) and boy "
              "(blue T-shirt, beige shorts) stand clearly recognizable, and the small teal dragon "
              "with large pale-cyan wings LANDS on the grass beside them, wings still spread and feet "
              "touching the grass."),
    "S10-C3": (" IMPORTANT: close-up of the gigantic gentle whale's head and calm bright eye — the "
               "whale head fills most of the upper frame; below on the green hill the tiny girl "
               "(short brown bob, yellow ribbon, yellow dress), boy (blue T-shirt, beige shorts) and "
               "small teal dragon stand clearly recognizable under the bright sky. Whale is a light "
               "milky-white pastel watercolor wash."),
    "S11-C2": (" IMPORTANT: high summer sky with white clouds; a SMALL distant pale-rainbow whale "
               "with its whole rounded body and tail is clearly visible in the high sky (light "
               "milky-white pastel watercolor), and ONE small glowing rainbow-tinted light particle "
               "drifts downward below it. On the grassy hilltop below, the girl (short brown bob, "
               "yellow ribbon, yellow dress), the boy (blue T-shirt, beige shorts) and the small "
               "teal dragon with large pale-cyan wings stand clearly visible, watching the sky."),
    "S12-C1": (" IMPORTANT: close-up on the hilltop: the girl (short brown bob, yellow ribbon, "
               "yellow dress) is visible crouching in the frame; BOTH of her own small child hands "
               "in yellow dress sleeves reach forward with open cupped palms holding one clear "
               "teardrop-shaped rainbow-tinted water drop (match the small-child-hand reference: "
               "short fingers, small palm, thin wrist). Show her yellow sleeves and connected arms "
               "clearly — the hands belong to this one girl. The boy (short black hair, blue "
               "T-shirt, beige shorts) leans in beside her to look at the drop; the small teal "
               "dragon with large pale-cyan wings tilts its head next to them. Exactly one girl, one "
               "boy and one dragon."),
    "S12-C2": (" IMPORTANT: medium view of the girl on the hilltop (short brown bob, yellow ribbon, "
               "yellow dress): she holds the clear rainbow-tinted water drop in her own cupped SMALL "
               "child hands with yellow sleeves (drop clearly visible above her palms near her "
               "chest), looks at it, then lifts her face and smiles up at the sky. The boy (blue "
               "T-shirt, beige shorts) stands beside her and LOOKS UP at the sky too; behind them the "
               "small teal dragon lifts its large pale-cyan wings visibly. Exactly one girl, one boy "
               "and one dragon."),
})



def cut_pictures(cid: str) -> list[dict]:
    if cid in SPECIAL_REFS:
        pics = [dict(p) for p in SPECIAL_REFS[cid]]
    else:
        pics = v8.cut_pictures(cid)
    for i, p in enumerate(pics, start=1):
        p["picture"] = i
    return pics


def make_prompt(cid: str, pics: list[dict]) -> str:
    lines = []
    for p in pics:
        n, kind, ch = p["picture"], p["kind"], p["char"]
        if kind == "character":
            lines.append(CHAR_LINE[ch].format(n=n))
        elif kind == "background":
            lines.append(v8.BG_LINE[ch].format(n=n))
        elif kind == "prop":
            lines.append(v8.PROP_LINE.format(n=n))
        elif kind in EXTRA_LINE:
            lines.append(EXTRA_LINE[kind].format(n=n))
    return (
        "integrated_multimodal_description: [Shot 1] " + v8.STYLE_V2 + " " + " ".join(lines) + " "
        f"Scene/action (from the screenplay): {bp.PROBE_DESC[cid]}" + NOTES[cid] + " "
        f"Camera: {SCENES[cid]['camera']}. {v8.NO_EXTRA} "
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
        pics = cut_pictures(cid)
        (OUT_DIR / f"{cid}.txt").write_text(make_prompt(cid, pics), encoding="utf-8")
        bp.save_json(OUT_DIR / f"{cid}.spec.json", {
            "prompt_file": f"prompts/ref_variants_v9/{cid}.txt",
            "width": bp.WIDTH, "height": bp.HEIGHT, "length": bp.PROBE_FRAMES,
            "ref_image_size": "match",
            "images": [p["rel"] for p in pics],
            "name": f"refvar9_{cid}", "guides": [],
        })
        base_seed = 7100 + idx
        base = {
            "id": cid, "base_cut": cid, "scene": shots.get(cid, {}).get("scene", idx),
            "frames": bp.PROBE_FRAMES, "seed": base_seed,
            "width": bp.WIDTH, "height": bp.HEIGHT, "fps": bp.FPS,
            "prompt_file": f"prompts/ref_variants_v9/{cid}.txt",
            "spec_file": f"prompts/ref_variants_v9/{cid}.spec.json",
            "cond_name": f"refvar9_{cid}",
            "cond_cache": f"$XEPI_ROOT/cond_r2v/refvar9_{cid}.pt",
            "expected_chars": bp.EXPECTED[cid],
            "pictures": [{"picture": p["picture"], "kind": p["kind"],
                          "rel": p["rel"].split("film_r2v/")[-1], "char": p["char"]} for p in pics],
        }
        base_cuts.append(base)
        for k, off in enumerate(SEEDS, start=1):
            c = dict(base)
            c["id"] = f"{cid}__v9s{k:02d}"
            c["candidate"] = k
            c["variant"] = f"v9s{k:02d}"
            c["seed"] = base_seed + off
            prefix = f"pih3/film_ref_variants_v9/{cid}_v9s{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            c["output_prefix"] = prefix
            c["output"] = f"$XEPI_ROOT/{rel}"
            c["hdd_output_rel"] = rel
            cand_cuts.append(c)
            graph = gen.build_graph(c)
            bp.save_json(WF_DIR / f"{c['id']}.json", graph)
            bp.save_json(WF_MIRROR / f"{c['id']}.json", graph)
    common = {
        "project": "3min_silent_film", "loop": "loop8_targeted_fixes_v9",
        "generation_mode": "R2V_ref2va_turbo4step_independent_assets",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep", "scheduler": "simple",
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "reference_policy": ("independent design assets only (characters/detail crops/empty backgrounds/"
                             "props; S12-C1 standalone hand+drop and drop assets); no composed scenes; "
                             "positive-only color wording"),
        "cuts": LOOP_CUTS,
    }
    bp.save_json(BASE_MANIFEST, {**common, "stage": "ref_variants_v9_base",
                                  "cut_count": len(base_cuts), "cuts": base_cuts})
    bp.save_json(CAND_MANIFEST, {**common, "stage": "ref_variants_v9",
                                  "base_cut_count": len(base_cuts),
                                  "candidates_per_cut": len(SEEDS),
                                  "cut_count": len(cand_cuts), "cuts": cand_cuts})
    print(f"wrote {len(base_cuts)} cut prompts/specs -> {OUT_DIR}")
    print(f"wrote {BASE_MANIFEST} (conds refvar9_*)")
    print(f"wrote {CAND_MANIFEST} ({len(cand_cuts)} candidates, seeds {SEEDS})")


if __name__ == "__main__":
    main()

