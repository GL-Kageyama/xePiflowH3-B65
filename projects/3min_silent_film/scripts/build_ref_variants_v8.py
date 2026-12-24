#!/usr/bin/env python3
"""Stage-1 loop 7 (v8): all 28 cuts, independent assets + free composition.

Policy: reference materials are independent design sheets only (characters,
detail crops, empty background plates, props). No composed scene frame / cut
reference / previous candidate frame is used. Each cut/seed composes freely;
the shot is described by the prompt (script beat + camera + relation notes).

Outputs:
  prompts/ref_variants_v8/<Cut>.{txt,spec.json}             (28 cuts)
  results/ref_variants_v8_base_manifest.json                (cond encode)
  results/ref_variants_v8_manifest.json                     (3 seeds/cut = 84)
  workflows/07_3min_silent_film/loop7/api/<id>.json (+ H3 mirror)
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

OUT_DIR = PROJECT / "prompts" / "ref_variants_v8"
BASE_MANIFEST = PROJECT / "results" / "ref_variants_v8_base_manifest.json"
CAND_MANIFEST = PROJECT / "results" / "ref_variants_v8_manifest.json"
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = HDD / "xepiflow"
WF_DIR = REPO / "workflows" / "07_3min_silent_film" / "loop7" / "api"
WF_MIRROR = ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film" / "loop7" / "api"
SEEDS = [0, 1000, 2000]
LOOP_CUTS = list(bp.CUT_IDS)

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
               "pale-cyan wings, short horns, bright eyes, a compact body and a short tail. Use it "
               "only for its design; compose this shot freely."),
    "whale": ("<Picture {n}> is a standalone character design sheet (not a scene or layout template) "
              "for the whale: a gigantic gentle whale with a rounded pale-rainbow iridescent body, a "
              "single tail fluke, two pectoral fins and a small calm eye. Paint it as a soft "
              "translucent pale-rainbow watercolor wash (pale pink/cyan/lavender/white bleeding into "
              "paper), never a dark-blue solid or glossy gradient."),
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

BG_REL = {
    "bg1": "film_r2v/backgrounds/bg1_waterside_puddle.png",
    "bg2": "film_r2v/backgrounds/bg2_hilltop.png",
    "bg3": "film_r2v/backgrounds/bg3_sky_cumulonimbus.png",
}
BG_LINE = {
    "bg1": ("<Picture {n}> is a standalone environment design reference (empty waterside town path, "
            "shallow puddle, cottage, trees and summer sky; no characters). Use it only for the "
            "setting, season, light and watercolor palette; do NOT copy its exact framing — compose "
            "this shot freely."),
    "bg2": ("<Picture {n}> is a standalone environment design reference (empty grassy hilltop and "
            "slope, tall grass and summer sky; no characters). Use it only for the setting, season, "
            "light and watercolor palette; do NOT copy its exact framing — compose this shot freely."),
    "bg3": ("<Picture {n}> is a standalone environment design reference (bright summer sky with "
            "towering white cumulonimbus clouds; no characters). Use it only for the sky, season, "
            "light and watercolor palette; do NOT copy its exact framing — compose this shot freely."),
}
BG_FOR = {
    "S1-C1": ["bg1", "bg3"], "S1-C2": ["bg1"], "S2-C1": ["bg1"], "S2-C2": ["bg1"],
    "S3-C1": ["bg1"], "S3-C2": ["bg1", "bg3"], "S4-C1": ["bg1"], "S4-C2": ["bg3"],
    "S5-C1": ["bg2"], "S5-C2": ["bg2", "bg3"], "S6-C1": ["bg2"], "S6-C2": ["bg3"],
    "S6-C3": ["bg2", "bg3"], "S7-C1": ["bg3"], "S7-C2": ["bg3"],
    "S8-C1": ["bg2", "bg3"], "S8-C2": ["bg2", "bg3"], "S9-C1": ["bg3"], "S9-C2": ["bg3"],
    "S9-C3": ["bg3"], "S10-C1": ["bg2", "bg3"], "S10-C2": ["bg2", "bg3"], "S10-C3": ["bg3"],
    "S11-C1": ["bg2", "bg3"], "S11-C2": ["bg3"],
    "S12-C1": ["bg2"], "S12-C2": ["bg2", "bg3"], "S12-C3": ["bg1", "bg2"],
}
HAND_REF_CUTS = {"S2-C1", "S8-C2", "S10-C2", "S12-C1", "S12-C2", "S12-C3"}
PROP_CUTS = {"S12-C1", "S12-C2", "S12-C3"}


CUT_NOTE = {
    "S1-C1": (" IMPORTANT: the gigantic pale-rainbow watercolor whale bursts UP OUT OF the shallow "
              "puddle on the town path with a splash of sparkling water; its whole rounded body, tail "
              "fluke and pectoral fins are visible above the puddle. Paint the whale as soft "
              "translucent pale-rainbow washes, never dark-blue glossy. The clouds are towering WHITE "
              "cumulonimbus clouds (never orange or pastel sunset clouds)."),
    "S1-C2": (" IMPORTANT: the girl is seen in side profile; in the bright sky at upper left a small "
              "pale-rainbow watercolor whale glides with a faint rainbow trail and its light reflects "
              "near her face. The whale is pale translucent rainbow watercolor, never dark blue."),
    "S2-C1": (" IMPORTANT: the girl crouches at the water's edge and reaches ONE small child hand "
              "toward the puddle surface, stopping just above it; her yellow-sleeved arm is visible and "
              "connected to her shoulder. The pale-rainbow whale reflection hovers in the puddle. She "
              "is the only girl; no adult hand and no extra hand."),
    "S2-C2": (" IMPORTANT: close-up of the puddle surface reflecting blue sky and white clouds; the "
              "tail of the gigantic pale-rainbow whale glides through the reflection and breaks it "
              "into ripples. The girl in a yellow dress stands at the right edge and looks toward the "
              "sky. The whale tail/reflection must be clearly visible."),
    "S3-C1": (" IMPORTANT: on the quiet waterside town path the boy (short black hair, blue T-shirt, "
              "beige shorts) runs up beside the girl (short brown bob, yellow ribbon, yellow dress) "
              "and stops; both look up toward the bright sky. Small child proportions; only these two "
              "children."),
    "S3-C2": (" IMPORTANT: on the waterside path the boy points up at the sky with ONE small child "
              "hand while the girl nods; a gigantic pale-rainbow whale drifts above the town. The "
              "pointing hand belongs to that one boy (blue sleeve, connected arm); only these two "
              "children."),
    "S4-C1": (" IMPORTANT: side-tracking view of the boy and girl running through a sunlit waterside "
              "town street; a gigantic pale-rainbow whale glides slowly overhead, with houses, poles "
              "and tree shade behind them. Both children small, correct outfits, only these two."),
    "S4-C2": (" IMPORTANT: low-angle view of a gigantic pale-rainbow whale crossing in front of "
              "towering WHITE cumulonimbus clouds; its whole body, tail fluke and fins are visible. "
              "The two tiny children (girl and boy) run along the path far below. Whale pale-rainbow "
              "watercolor, never dark blue."),
    "S5-C1": (" IMPORTANT: the boy and girl climb a narrow grassy hill path in summer wind, with tall "
              "grass, tree shade and the distant town and water below; a gigantic pale-rainbow whale "
              "is visibly present in the bright sky overhead. Girl short bob/yellow ribbon/yellow "
              "dress; boy blue T-shirt/beige shorts."),
    "S5-C2": (" IMPORTANT: on the grassy hillside the boy and girl stand in the lower foreground "
              "looking up; directly above them a gigantic pale-rainbow whale fills the upper half of "
              "the bright summer sky, curving slowly between white cumulus clouds. Whale pale "
              "translucent rainbow watercolor."),
    "S6-C1": (" IMPORTANT: on the rocky hillside path a small teal dragon with mint-green scales and "
              "LARGE pale-cyan wings peeks from behind a rock and slides beside the girl (short bob, "
              "yellow ribbon, yellow dress) and the boy (blue T-shirt, beige shorts); a gigantic "
              "pale-rainbow whale floats in the bright sky. Dragon is teal/mint, not blue; wings large "
              "and pale-cyan."),
    "S6-C2": (" IMPORTANT: high in the summer sky the small teal dragon flies right beside the "
              "gigantic pale-rainbow whale, its nose almost touching a small cloud; far below on the "
              "hill path the girl and boy run beneath them. The girl's hair MUST be a SHORT "
              "chin-length brown bob with a yellow ribbon/bow headband (never shoulder-length, long or "
              "wavy); she wears a yellow dress. The whale is soft pale-rainbow watercolor, never dark "
              "blue."),
    "S6-C3": (" IMPORTANT: the small teal dragon lands beside the girl and boy on the grassy hill; "
              "the three stand together with the tail of a gigantic pale-rainbow whale clearly "
              "visible in the bright sky behind them. Girl short bob/yellow ribbon/yellow dress; boy "
              "blue T-shirt/beige shorts; dragon teal/mint with large pale-cyan wings. Only these "
              "three characters."),
    "S7-C1": (" IMPORTANT: a towering WHITE cumulonimbus cloud blocks the path of the gigantic "
              "pale-rainbow whale; the small teal dragon pushes at the cloud with its nose and wings "
              "and tumbles in a roll. Far below, the boy points at the cloud and the girl watches from "
              "the grassy hill. Whale pale-rainbow watercolor; children small but correctly dressed."),
    "S7-C2": (" IMPORTANT: the small teal dragon flaps its pale-cyan wings at the edge of the cloud; "
              "a gap opens and sunlight pours through as the gigantic pale-rainbow whale glides into "
              "the light, with the girl and boy on the hill below. White clouds and sun rays; whale "
              "pale watercolor, never dark blue."),
}


CUT_NOTE.update({
    "S8-C1": (" IMPORTANT: seen from behind on a grassy hilltop, the girl (yellow ribbon, yellow "
              "dress), the boy (blue T-shirt, beige shorts) and the small teal dragon stand in a row "
              "facing a gigantic pale-rainbow whale that arcs through the vast bright summer sky. The "
              "girl's hair is a short brown bob. Whale whole body visible, pale-rainbow watercolor. "
              "Only these three characters plus the whale."),
    "S8-C2": (" IMPORTANT: close-up of the girl's small child hand reaching up toward the sky and "
              "stopping in mid-air; her arm in the yellow dress sleeve is visibly connected from her "
              "shoulder to the hand (one continuous limb, no detached hand, no arm entering from a "
              "frame edge). The boy watches her hand, the small teal dragon tilts its head behind "
              "them, and the tail of the gigantic pale-rainbow whale rests high in the sky. Exactly "
              "one girl is present; show her short bob and yellow ribbon profile."),
    "S9-C1": (" IMPORTANT: low on the grassy hilltop, the gigantic pale-rainbow whale turns and rises "
              "into the high summer sky, its tail sweeping white clouds apart; the girl, the boy and "
              "the small teal dragon watch from below and step back. Whale whole body/tail/fins "
              "visible, pale-rainbow watercolor, never dark blue."),
    "S9-C2": (" IMPORTANT: high in the bright sky the gigantic pale-rainbow whale swims along a long "
              "arc with a faint rainbow trail; the small teal dragon lags behind while the girl and "
              "boy stand far below on the hillside. Whale pale-rainbow watercolor; dragon teal with "
              "large pale-cyan wings."),
    "S9-C3": (" IMPORTANT: fixed wide view high in the sky: the pale-rainbow whale is small in the "
              "distance above the white clouds; the girl and boy stand on the grassy hilltop while "
              "the small teal dragon lands on the grass. Whale still pale translucent rainbow; "
              "children tiny but in correct outfits."),
})

CUT_NOTE.update({
    "S11-C1": (" IMPORTANT: wide view on the grassy hilltop: the girl, the boy and the small teal "
               "dragon stand still as the gigantic pale-rainbow whale grows smaller in the distant "
               "bright summer sky. The girl keeps one small child hand raised (yellow sleeve, "
               "connected arm) while the boy lowers his halfway; no detached or extra hands. Whale "
               "visibly pale-rainbow in the distance."),
    "S11-C2": (" IMPORTANT: high summer sky with white clouds, a faint distant pale-rainbow glow of "
               "the whale, and ONE small glowing rainbow-tinted light particle drifting down; the "
               "girl, boy and small teal dragon watch from the hilltop below. No extra people; the "
               "particle is one small glowing drop of light, not a large solid object."),
    "S12-C1": (" IMPORTANT: close-up of the open palms of the girl on the hilltop holding one clear "
               "teardrop-shaped rainbow-tinted water drop; the hands are VERY SMALL child hands with "
               "short fingers, thin wrists and yellow dress sleeves — never large adult hands; the "
               "boy leans in to look and the small teal dragon tilts its head beside them. The "
               "foreground hands belong to the ONE girl in the frame (no second girl); only the "
               "girl's hands are prominent in the foreground."),
    "S12-C2": (" IMPORTANT: medium view of the girl on the hilltop looking at the rainbow water "
               "drop in her cupped SMALL child hands (yellow sleeves) and then up at the sky with a "
               "small smile; the boy looks up beside her and the small teal dragon lifts its "
               "pale-cyan wings behind them. The drop is held in the girl's own small hands; one "
               "girl only, short bob and yellow ribbon."),
    "S12-C3": (" IMPORTANT composition — over-the-shoulder from behind/beside the girl; compose the "
               "framing freely from the independent design references above (they are NOT layout "
               "templates). The girl (short chin-length brown bob, yellow hair ribbon, yellow dress) "
               "crouches at the edge of the puddle; HER OWN right arm in the yellow dress sleeve must "
               "appear as ONE CONTINUOUS, UNBROKEN LIMB: shoulder -> visible elbow -> forearm -> thin "
               "child wrist -> SMALL open palm (short fingers, small palm) holding one clear "
               "rainbow-tinted teardrop water drop in the foreground. Show the arm in a clear "
               "side/profile view with the elbow visible, not heavily foreshortened; the hand MUST sit "
               "directly at the end of that same yellow sleeve on the SAME arm. NEVER draw a detached "
               "hand or wrist; NO hand or arm entering alone from any frame edge. She is the ONLY "
               "girl in the entire frame — do NOT draw a second girl in the background. Beyond the "
               "puddle, the boy (short black hair, blue T-shirt, beige shorts) and the small teal "
               "dragon with large pale-cyan wings stand at the water's edge; the shallow puddle "
               "mirrors the blue summer sky on the grassy hilltop."),
})

CUT_NOTE.update({
    "S10-C1": (" IMPORTANT: telephoto view centered on the sky: the gigantic pale-rainbow whale "
               "circles slowly, its tail drawing a ring of pale rainbow light; the girl (yellow "
               "dress), boy (blue T-shirt) and small teal dragon wave from the hilltop below. Whale "
               "centered in the sky with whole body and light ring visible."),
    "S10-C2": (" IMPORTANT: medium view on the hilltop: the girl with a yellow ribbon waves softly "
               "and the boy in a blue T-shirt waves broadly, while the small teal dragon's pale-cyan "
               "wings flutter in the wind. The waving hands are the children's own small child hands "
               "attached to their sleeves; one girl and one boy only, no extra or adult hands. Girl "
               "short bob."),
    "S10-C3": (" IMPORTANT: close-up of the head of the gigantic gentle pale-rainbow whale, its calm "
               "eye bright; tiny figures of the girl, boy and dragon stand on the green hill below "
               "under the bright sky. Whale pale-rainbow watercolor, never dark blue."),
})


_STYLE_BASE = brv.STYLE.split("<Picture 1>")[0].strip()
STYLE_V2 = (_STYLE_BASE + " Keep the watercolor medium obvious: large bare white paper areas, "
                         "translucent bleeding washes, soft dissolved silhouettes; do not render crisp "
                         "cel-shaded anime, dark solid fills or glossy 3D forms.")
NO_EXTRA = ("Only the listed characters may appear (each exactly once); do not add extra people, "
            "children, townspeople, bystanders, animals or crowds.")


def cut_pictures(cid: str) -> list[dict]:
    pics = []
    for ch in bp.EXPECTED[cid]:
        pics.append({"kind": "character", "rel": CHAR_REL[ch], "char": ch})
    if "girl" in bp.EXPECTED[cid]:
        pics.append({"kind": "character", "rel": CHAR_REL["girl_head"], "char": "girl_head"})
    if cid in HAND_REF_CUTS:
        pics.append({"kind": "character", "rel": CHAR_REL["girl_hands"], "char": "girl_hands"})
    for bg in BG_FOR[cid]:
        pics.append({"kind": "background", "rel": BG_REL[bg], "char": bg})
    if cid in PROP_CUTS:
        pics.append({"kind": "prop", "rel": "film_r2v/props/prop1_rainbow_drop.png", "char": None})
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
            lines.append(BG_LINE[ch].format(n=n))
        elif kind == "prop":
            lines.append(PROP_LINE.format(n=n))
    return (
        "integrated_multimodal_description: [Shot 1] " + STYLE_V2 + " " + " ".join(lines) + " "
        f"Scene/action (from the screenplay): {bp.PROBE_DESC[cid]}" + CUT_NOTE[cid] + " "
        f"Camera: {SCENES[cid]['camera']}. {NO_EXTRA} "
        f"Loose watercolor motion notes: {brv.MOTION}\n\n"
        f"overall_soundscape: {brv.SOUND}\n\n"
        "non_diegetic_music: None."
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bp.sync_assets()
    shots = bp.parse_shot_list()
    base_cuts, cand_cuts = [], []
    for idx, cid in enumerate(LOOP_CUTS, start=1):
        pics = cut_pictures(cid)
        (OUT_DIR / f"{cid}.txt").write_text(make_prompt(cid, pics), encoding="utf-8")
        bp.save_json(OUT_DIR / f"{cid}.spec.json", {
            "prompt_file": f"prompts/ref_variants_v8/{cid}.txt",
            "width": bp.WIDTH, "height": bp.HEIGHT, "length": bp.PROBE_FRAMES,
            "ref_image_size": "match",
            "images": [p["rel"] for p in pics],
            "name": f"refvar8_{cid}", "guides": [],
        })
        base_seed = 7100 + idx
        base = {
            "id": cid, "base_cut": cid, "scene": shots.get(cid, {}).get("scene", idx),
            "frames": bp.PROBE_FRAMES, "seed": base_seed,
            "width": bp.WIDTH, "height": bp.HEIGHT, "fps": bp.FPS,
            "prompt_file": f"prompts/ref_variants_v8/{cid}.txt",
            "spec_file": f"prompts/ref_variants_v8/{cid}.spec.json",
            "cond_name": f"refvar8_{cid}",
            "cond_cache": f"$XEPI_ROOT/cond_r2v/refvar8_{cid}.pt",
            "expected_chars": bp.EXPECTED[cid],
            "pictures": [{"picture": p["picture"], "kind": p["kind"],
                          "rel": p["rel"].split("film_r2v/")[-1], "char": p["char"]} for p in pics],
        }
        base_cuts.append(base)
        for k, off in enumerate(SEEDS, start=1):
            c = dict(base)
            c["id"] = f"{cid}__v8s{k:02d}"
            c["candidate"] = k
            c["variant"] = f"v8s{k:02d}"
            c["seed"] = base_seed + off
            prefix = f"pih3/film_ref_variants_v8/{cid}_v8s{k:02d}"
            rel = f"ComfyUI/output/{prefix}_00001_.mp4"
            c["output_prefix"] = prefix
            c["output"] = f"$XEPI_ROOT/{rel}"
            c["hdd_output_rel"] = rel
            cand_cuts.append(c)
            graph = gen.build_graph(c)
            bp.save_json(WF_DIR / f"{c['id']}.json", graph)
            bp.save_json(WF_MIRROR / f"{c['id']}.json", graph)
    common = {
        "project": "3min_silent_film", "loop": "loop7_allcuts_independent_assets_free_composition",
        "generation_mode": "R2V_ref2va_turbo4step_independent_assets",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep", "scheduler": "simple",
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "reference_policy": ("independent design assets only (characters/detail crops/empty backgrounds/"
                             "props); no composed cut frames; free composition per seed; script priority"),
        "cuts": LOOP_CUTS,
    }
    bp.save_json(BASE_MANIFEST, {**common, "stage": "ref_variants_v8_base",
                                  "cut_count": len(base_cuts), "cuts": base_cuts})
    bp.save_json(CAND_MANIFEST, {**common, "stage": "ref_variants_v8",
                                  "base_cut_count": len(base_cuts),
                                  "candidates_per_cut": len(SEEDS),
                                  "cut_count": len(cand_cuts), "cuts": cand_cuts})
    print(f"wrote {len(base_cuts)} cut prompts/specs -> {OUT_DIR}")
    print(f"wrote {BASE_MANIFEST} (conds refvar8_*)")
    print(f"wrote {CAND_MANIFEST} ({len(cand_cuts)} candidates, seeds {SEEDS})")


if __name__ == "__main__":
    main()

