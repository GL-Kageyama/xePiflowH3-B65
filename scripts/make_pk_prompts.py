#!/usr/bin/env python3
"""Generate 09 fast-motion-short catalog: design prompts, 36 case prompts, R2V specs and manifest."""
import json
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO_ROOT, "prompts", "film_steam")
SPECS = os.path.join(OUT, "pk_specs")

BG = {
    "a1": ("W-A", "rooftops of a steampunk city (brass pipes, water tanks, chimneys, railings, high above the streets)",
           "photorealistic live-action cinematic steampunk city rooftops with brass pipes, water tanks, chimneys, railings; high above the streets; daytime clear light"),
    "a2": ("W-A", "a steampunk market street (canopies, shops, steam vents)",
           "photorealistic live-action cinematic steampunk market street with canopies, shopfronts, brass pipes and steam vents; daytime"),
    "a3": ("W-A", "the interior of a giant clock tower (huge brass gears, shafts, steam pipes)",
           "photorealistic live-action cinematic interior of a giant clock tower with enormous brass gears, rotating shafts and steam pipes; dramatic shafts of light"),
    "a4": ("W-A", "steel beams and a hanging crane high between towers",
           "photorealistic live-action cinematic steel beams and a hanging crane high between steampunk towers; city far below"),
    "b1": ("W-B", "a wet cobblestone street at night lit by gas lamps (steam vents, red brick shops)",
           "photorealistic live-action cinematic wet cobblestone street at night lit by gas lamps, steam vents and red brick shops; steampunk"),
    "b2": ("W-B", "an old train station platform and iron viaduct at night (steam locomotive)",
           "photorealistic live-action cinematic old train station platform and iron viaduct at night with a steam locomotive and gas lamps; steampunk"),
    "b3": ("W-B", "an airship dock at night (moored airships, brass gangways, gas lamps)",
           "photorealistic live-action cinematic airship dock at night with moored airships, brass gangways and gas lamps; steampunk"),
    "c1": ("W-C", "stone steps of a Japanese shrine with a torii gate (cherry blossoms, steam machinery)",
           "photorealistic live-action cinematic Japanese shrine stone steps with a torii gate, cherry blossoms, steam machinery and brass pipes; wa-steampunk"),
    "c2": ("W-C", "tiled rooftops of a Japanese castle town (cherry blossoms, steam vents, brass pipes)",
           "photorealistic live-action cinematic Japanese castle-town tiled rooftops with cherry blossoms, steam vents and brass pipes; wa-steampunk"),
    "c3": ("W-C", "a narrow onsen-town street at dusk (wooden buildings, lanterns, steam vents)",
           "photorealistic live-action cinematic narrow onsen-town street at dusk with wooden buildings, lanterns, steam vents and brass pipes; wa-steampunk"),
}

CHAR = {
    "ch1": ("young courier girl with short black hair, brass goggles, worn brown leather jacket, satchel",
             "character sheet, anime style, full body front, side and back views plus 2 action poses, a young courier girl with short black hair, brass goggles on forehead, worn brown leather jacket, satchel, sturdy boots, cel-shaded 2D anime, clean line art, plain white background"),
    "ch2": ("young male mechanic with short brown hair, work overalls, tool belt, goggles pushed up",
             "character sheet, anime style, full body front, side and back views plus 2 action poses, a young male mechanic, short brown hair, work overalls, tool belt, goggles pushed up, cel-shaded 2D anime, clean line art, plain white background"),
    "ch3": ("elderly inventor man with white beard, round glasses, long coat, cane",
             "character sheet, anime style, full body front, side and back views plus 2 action poses, an elderly inventor man with white beard and round glasses, long coat, cane, cel-shaded 2D anime, clean line art, plain white background"),
    "ch4": ("small child explorer wearing a cap and backpack",
             "character sheet, anime style, full body front, side and back views plus 2 action poses, a small child explorer wearing a cap and backpack, cel-shaded 2D anime, clean line art, plain white background"),
    "ch5": ("brass clockwork android girl with visible gears at joints and porcelain face",
             "character sheet, anime style, full body front, side and back views plus 2 action poses, a brass clockwork android girl with visible gears at joints and a porcelain face, cel-shaded 2D anime, clean line art, plain white background"),
    "ch6": ("clever cat wearing brass goggles and a collar",
             "character sheet, anime style, three views plus 2 action poses, a clever cat wearing brass goggles and a collar, cel-shaded 2D anime, clean line art, plain white background"),
}

DESIGN_EXTRA = {
    "char_ch1_watercolor": ("watercolor", "character sheet, anime style, full body front, side and back views plus 2 action poses, a young courier girl with short black hair, brass goggles, brown leather jacket, satchel, 2D anime in loose watercolor style washes, soft paper texture, plain white background"),
    "char_ch1_rgba": ("rgba", "a single young courier girl with short black hair, brass goggles, brown leather jacket and satchel, full body standing pose, 2D cel-shaded anime style, clean line art, isolated on transparent background, alpha channel, no background"),
}

FIXED_MIX = ("STYLE RULE: the character <Subject 1> is rendered in 2D cel-shaded anime style with clean line art; "
             "the environment and background are photorealistic live-action cinematic steampunk. Keep these two looks separate.")
FIXED_MIX_NOREF = ("STYLE RULE: the character is rendered in 2D cel-shaded anime style with clean line art; "
                   "the environment and background are photorealistic live-action cinematic steampunk. Keep the two looks separate.")

# (id, group, bg, char, method, action, camera, sound)
CASES = [
    ("sm_a_wa", "stylemix", "a1", "ch1", "a", "bursts into a sprint across the rooftop walkway, coat flapping", "a fast tracking shot follows her from behind", "Quick footsteps and wind."),
    ("sm_b_wa", "stylemix", "a1", "ch1", "b", "bursts into a sprint across the rooftop walkway, coat flapping", "a fast tracking shot follows her from behind", "Quick footsteps and wind."),
    ("sm_c_wa", "stylemix", "a1", "ch1", "c", "bursts into a sprint across the rooftop walkway, coat flapping", "a fast tracking shot follows her from behind", "Quick footsteps and wind."),
    ("sm_a_wb", "stylemix", "b1", "ch1", "a", "sprints down the wet night street, splashing through puddles", "a fast tracking shot follows her", "Splashing footsteps and distant steam."),
    ("sm_b_wb", "stylemix", "b1", "ch1", "b", "sprints down the wet night street, splashing through puddles", "a fast tracking shot follows her", "Splashing footsteps and distant steam."),
    ("sm_c_wb", "stylemix", "b1", "ch1", "c", "sprints down the wet night street, splashing through puddles", "a fast tracking shot follows her", "Splashing footsteps and distant steam."),
    ("cam_pushin", "camera", "a1", "ch1", "a", "stands on a rooftop and turns toward the camera", "the camera makes a very fast crash push-in toward her face", "Wind and a sharp whoosh."),
    ("cam_snapzoom", "camera", "a1", "ch1", "a", "looks over her shoulder", "the camera performs a sudden snap zoom onto her face", "A sharp zoom whoosh."),
    ("cam_whip", "camera", "a1", "ch1", "a", "a brass drone flies past; she turns", "the camera whips rapidly across the rooftop and lands on her", "Quick whip whoosh and steam hiss."),
    ("cam_tilt", "camera", "a1", "ch1", "a", "leaps upward off the rooftop", "the camera tilts up quickly following her jump", "A fast upward whoosh and landing thud."),
    ("cam_lowtrack", "camera", "a2", "ch1", "a", "runs through the market", "the camera tracks low near the ground following her", "Fast footsteps and market ambience."),
    ("cam_overhead", "camera", "a2", "ch1", "a", "runs through the market", "the camera looks down from overhead and tracks her from above", "Footsteps and steam vents."),
    ("mv_vault", "parkour", "a1", "ch1", "a", "vaults over a brass railing in one swift motion", "a side tracking shot", "A quick hand plant and landing."),
    ("mv_leap", "parkour", "a1", "ch1", "a", "leaps across a wide gap between rooftops", "a wide side tracking shot", "A rush of wind and a firm landing."),
    ("mv_wallrun", "parkour", "a1", "ch1", "a", "runs along a brick wall and kicks off to the next roof", "tracking alongside", "Scuffing shoes and wind."),
    ("mv_slide", "parkour", "a2", "ch1", "a", "slides under a burst of steam from a pipe", "a low fixed shot then a quick pan", "Steam hiss and sliding cloth."),
    ("mv_roll", "parkour", "a2", "ch1", "a", "lands, rolls forward and springs up running", "a low tracking shot", "A roll and quick footsteps."),
    ("mv_climb", "parkour", "a1", "ch1", "a", "climbs a brass pipe ladder quickly toward the roof edge", "a slow upward tilt", "Clanking metal and effort."),
    ("sb1_c1", "sb1", "a1", "ch1", "a", "starts sprinting across the rooftop", "a tracking shot", "Fast footsteps."),
    ("sb1_c2", "sb1", "a1", "ch1", "a", "vaults over brass pipes and leaps to the next roof", "a wide tracking shot", "A whoosh and a landing."),
    ("sb1_c3", "sb1", "a1", "ch1", "a", "a clockwork pursuer rises behind her; she turns in alarm", "the camera whips to the pursuer and snaps into a fast crash push-in on her face", "Mechanical clanks and a sharp whoosh."),
    ("sb1_c4", "sb1", "a1", "ch1", "a", "makes a huge leap to the far rooftop and escapes", "a wide tracking shot", "A rush of wind and a landing."),
    ("sb2_c1", "sb2", "a3", "ch3", "a", "the old inventor examines giant brass gears and notices a glowing steam core", "a slow push-in", "Steady ticking gears."),
    ("sb2_c2", "sb2", "a3", "ch3", "a", "reaches out and lifts the steam core, examining it closely", "a close-up", "A soft hum."),
    ("sb2_c3", "sb2", "a3", "ch3", "a", "the machinery suddenly starts moving; the steam core flashes", "the camera snaps into a rapid zoom on the flashing core then his startled face", "Grinding gears and a sharp clang."),
    ("sb2_c4", "sb2", "a3", "ch3", "a", "he slides under the moving gears and dashes out", "a fast low tracking shot", "Rushing footsteps and whirring gears."),
    ("sb3_c1", "sb3", "b1", "ch2", "a", "the young mechanic faces a clockwork robot silhouette on the wet street", "a low angle slow push-in", "Rain and a low mechanical hum."),
    ("sb3_c2", "sb3", "b1", "ch2", "a", "both dash and vault over crates in a fast exchange", "a whip pan between them", "Fast footsteps and creaking wood."),
    ("sb3_c3", "sb3", "b1", "ch2", "a", "a pipe bursts and he slips, falling", "the camera crashes into a rapid push-in on his strained face", "A steam burst and a sharp whoosh."),
    ("sb3_c4", "sb3", "b1", "ch2", "a", "he rolls, springs up and leaps to safety", "the camera pulls back wide", "A landing and relief."),
    ("cw_ch1", "charworld", "a1", "ch1", "a", "dashes across the rooftop walkway", "a tracking shot", "Quick footsteps and wind."),
    ("cw_ch2", "charworld", "b2", "ch2", "a", "vaults over a station bench and railing", "a side tracking shot", "Footsteps and station ambience."),
    ("cw_ch3", "charworld", "a3", "ch3", "a", "climbs up a chain between the big gears", "an upward tilt shot", "Gears clanking."),
    ("cw_ch4", "charworld", "c1", "ch4", "a", "leaps up the stone steps in one bound", "a low tracking shot", "Wind chimes and landing."),
    ("cw_ch5", "charworld", "b3", "ch5", "a", "slides under a moored airship's brass gangway", "a low tracking shot", "Steam hiss and metallic slide."),
    ("cw_ch6", "charworld", "a2", "ch6", "a", "rolls under a stall and sprints away", "a low tracking shot", "Soft paws and market noise."),
]


def build_case_prompt(case):
    cid, group, bg, ch, method, action, camera, sound = case
    wd_short, wd_long = BG[bg][1], BG[bg][2]
    ch_desc = CHAR[ch][0]
    if method in ("b", "c"):
        subj_def = f"<Subject 1> is a {ch_desc}, drawn as a 2D cel-shaded anime character with clean line art."
        ret = ("<Subject 1>: keep the 2D cel-shaded anime character style (clean line art, cel shading) in every frame; "
               "the environment stays photorealistic live-action.")
        summ = f"[text + action] <Subject 1> {action} in {wd_short}."
        mix = FIXED_MIX_NOREF
    else:
        subj_def = (f"<Picture 1> is the identity reference for <Subject 1>: {ch_desc}, 2D cel-shaded anime character.\n"
                    f"<Picture 2> is the background reference: {wd_short} (photorealistic live-action environment).")
        ret = ("<Picture 1>: reference - identity and 2D cel-shaded anime character style of <Subject 1>.\n"
               "<Picture 2>: reference - photorealistic live-action background and environment.")
        summ = (f"[reference images + action] <Subject 1> {action} in {wd_short}; the character is 2D cel-shaded anime, "
                "the background is photorealistic live-action.")
        mix = FIXED_MIX
    return (
        "pk_fast_motion\n"
        "subject_definitions:\n" + subj_def + "\n\n"
        "summary:\n" + summ + "\n\n"
        "retention_analysis:\n" + ret + "\n\n"
        "detailed_description:\n"
        + mix + "\n"
        f"[Shot 1] <Subject 1> {action}. The setting is {wd_long}. Camera: {camera}.\n\n"
        f"overall_soundscape: {sound}\n"
        "non_diegetic_music: A driving steampunk adventure score.\n"
    )


def main():
    os.makedirs(SPECS, exist_ok=True)
    design_manifest = []
    for bid, (w, short, longp) in BG.items():
        pfile = f"prompts/film_steam/design_bg_{bid}.txt"
        open(os.path.join(REPO_ROOT, pfile), "w", encoding="utf-8").write(longp + "\n")
        design_manifest.append({"id": f"bg_{bid}", "kind": "bg", "out_name": f"bg_{bid}",
                                "prompt_file": pfile, "world": w})
    for cid_, (desc, dfull) in CHAR.items():
        pfile = f"prompts/film_steam/design_char_{cid_}.txt"
        open(os.path.join(REPO_ROOT, pfile), "w", encoding="utf-8").write(dfull + "\n")
        design_manifest.append({"id": f"char_{cid_}", "kind": "char", "out_name": f"char_{cid_}",
                                "prompt_file": pfile})
    for did, (kind, dtext) in DESIGN_EXTRA.items():
        pfile = f"prompts/film_steam/design_{did}.txt"
        open(os.path.join(REPO_ROOT, pfile), "w", encoding="utf-8").write(dtext + "\n")
        design_manifest.append({"id": did, "kind": kind, "out_name": did, "prompt_file": pfile})
    json.dump(design_manifest, open(os.path.join(OUT, "design_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    manifest = []
    for case in CASES:
        cid, group, bg, ch, method, action, camera, sound = case
        prompt = build_case_prompt(case)
        pfile = f"prompts/film_steam/pk_{cid}.txt"
        open(os.path.join(REPO_ROOT, pfile), "w", encoding="utf-8").write(prompt)
        images = []
        sfile = None
        if method == "a":
            images = [f"film_steam/char_{ch}.png", f"film_steam/bg_{bg}.png"]
        if method in ("a", "c"):
            sfile = f"prompts/film_steam/pk_specs/pk_{cid}.json"
            spec = {"name": f"pk_{cid}", "prompt_file": pfile, "width": 864, "height": 480, "length": 124,
                    "ref_image_size": "match", "images": images, "guides": []}
            json.dump(spec, open(os.path.join(REPO_ROOT, sfile), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        manifest.append({
            "id": cid, "cond_name": f"pk_{cid}" if method in ("a", "c") else None,
            "prompt_file": pfile, "spec_file": sfile, "group": group,
            "world": BG[bg][0], "bg": bg, "char": ch, "method": method,
            "action": action, "camera": camera,
            "comp": f"film_steam/comp_sm_{cid.split('_',1)[1]}.png" if method == "b" else None,
            "refs": images, "wf": False, "rec": None, "note": "",
        })
    json.dump(manifest, open(os.path.join(OUT, "pk_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("design", len(design_manifest), "cases", len(manifest))


if __name__ == "__main__":
    main()
