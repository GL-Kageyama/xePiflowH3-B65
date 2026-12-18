#!/usr/bin/env python3
"""Generate multi-character (st_sketch) verification prompts and manifest.

Currently implements Phase 0 (method compatibility tests, 12 cases).
usage: python3 make_multichar_prompts.py [--phase p0|all]
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
BASE = os.path.join(REPO_ROOT, "prompts", "multi_character")
ANIME_BASE = os.path.join(REPO_ROOT, "prompts", "anime")
CHARS = os.path.join(ANIME_BASE, "characters.json")
MANIFEST = os.path.join(BASE, "manifest.json")
PROMPT_DIR = os.path.join(BASE, "prompts")
SPEC_DIR = os.path.join(BASE, "specs")
SKETCH_LORA = "minimax_h3_looping_sketch_anime_v1.safetensors"
TURBO = "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"
STYLE_REF = "anime/styles/style_ref_sketch.png"


def sketch_prefix():
    return open(os.path.join(ANIME_BASE, "styles", "st_sketch.txt"), encoding="utf-8").read().strip("\n")


def char_ref(cid):
    return f"anime/characters/{cid}_neutral.png"


def char_desc(chars, cid):
    return chars[cid]["h3"]


def build_pi_prompt(chars, cids, action, sound, music="A gentle sketchy background melody."):
    prefix = sketch_prefix()
    return (f"integrated_multimodal_description: [Shot 1] {prefix} {action}\n\n"
            f"overall_soundscape: {sound}\n\nnon_diegetic_music: {music}")


def build_multi_r2v_prompt(chars, cids, action, sound, use_style_ref, music="A gentle sketchy background melody."):
    subject_lines = []
    retention = []
    pic_idx = 1
    if use_style_ref:
        subject_lines.append("<Picture 1> is the style reference only: a rough hand-drawn 2D anime sketch illustration with loose textured outlines, flat minimal colors and white outline accents. Do not copy its subject or scene.")
        retention.append("<Picture 1>: reference - style only (rough lines, white outline, flat minimal colors); its subject is not copied.")
        pic_idx = 2
    for j, cid in enumerate(cids, start=1):
        subject_lines.append(f"<Picture {pic_idx}> is the character reference for <Subject {j}>: a character design sheet with the same appearance, outfit, color palette and species.")
        retention.append(f"<Picture {pic_idx}>: reference - identity, outfit and color palette of <Subject {j}>.")
        pic_idx += 1
    for j, cid in enumerate(cids, start=1):
        subject_lines.append(f"<Subject {j}> is {char_desc(chars, cid)}.")
    for j in range(1, len(cids) + 1):
        retention.append(f"<Subject {j}>: new - appears in the scene with the referenced identity.")
    if use_style_ref:
        summary = "[style reference + character references + new content] Render all subjects in the exact visual style of <Picture 1>, using <Picture 1> only for style and the character reference pictures only for the identity and outfit of each subject."
    else:
        summary = "[character references + new content] Render all subjects in a rough hand-drawn 2D anime sketch style with loose textured outlines, flat minimal colors and white outline accents, using the character reference pictures for each subject's identity and outfit."
    tpl = open(os.path.join(BASE, "styles", "st_sketch_multi_r2v.txt"), encoding="utf-8").read()
    return (tpl.replace("{subject_defs}", "\n".join(subject_lines))
               .replace("{summary}", summary)
               .replace("{retention}", "\n".join(retention))
               .replace("{action}", action)
               .replace("{soundscape}", sound)
               .replace("{music}", music))


def write_case(cid, phase, group, name, cids, prompt, extra=None):
    case = {
        "id": cid, "phase": phase, "group": group, "name": name, "chars": cids,
        "prompt_file": f"prompts/multi_character/prompts/{cid}.txt",
        "width": 864, "height": 480, "frames": 124, "seed": 42,
        "steps": 2, "cond_type": "t2v", "cond_name": None, "mode": "pih3",
        "lora": SKETCH_LORA, "lora_strength": 1.0,
        "lora2": None, "lora2_strength": None, "frame_inputs": None,
    }
    if extra:
        case.update(extra)
    os.makedirs(PROMPT_DIR, exist_ok=True)
    with open(os.path.join(REPO_ROOT, case["prompt_file"]), "w", encoding="utf-8") as f:
        f.write(prompt.strip("\n") + "\n")
    if case.get("spec_file") and not os.path.exists(os.path.join(REPO_ROOT, case["spec_file"])):
        os.makedirs(SPEC_DIR, exist_ok=True)
        spec = {"prompt_file": case["prompt_file"], "width": case["width"], "height": case["height"],
                "length": case["frames"], "ref_image_size": "match", "images": case["images"],
                "name": case["cond_name"], "guides": case.get("guides", [])}
        with open(os.path.join(REPO_ROOT, case["spec_file"]), "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=1)
    return case


def build_p0(all_chars):
    chars = {c["id"]: c for c in all_chars}
    cids2 = ["c01_girl", "c02_boy"]
    cids3 = ["c01_girl", "c02_boy", "c07_cat"]
    cids5 = ["c01_girl", "c02_boy", "c03_woman", "c04_man", "c05_oldwoman"]
    sound2 = "A soft room tone with light footsteps and cheerful children's voices."
    sound3 = "A soft room tone with light footsteps, a child's laugh and a soft cat meow."
    sound5 = "A soft room tone with gentle movement and overlapping friendly voices."
    act2_r2v = ("Medium two-shot of <Subject 1> and <Subject 2> facing each other in a simple room. "
                "<Subject 2> raises his hand for a high-five, and <Subject 1> smiles brightly and raises her hand to meet his. "
                "The camera holds a steady medium two-shot with no cuts.")
    act2_pi = ("Medium two-shot of a cheerful 10-to-12-year-old girl with short brown hair, a yellow dress, white socks and a hair ribbon, "
               "and a cheerful 10-to-12-year-old boy with short black hair, a blue t-shirt, beige shorts and sneakers, "
               "facing each other in a simple room. The boy raises his hand for a high-five, and the girl smiles brightly and raises her hand to meet his. "
               "The camera holds a steady medium two-shot with no cuts.")
    act3 = ("Medium group shot of <Subject 1>, <Subject 2> and <Subject 3> in a simple room. "
            "The two children kneel and smile at the orange cat, which walks between them and sways its tail. "
            "The camera holds a steady medium group shot with no cuts.")
    act5 = ("Wide group shot of <Subject 1>, <Subject 2>, <Subject 3>, <Subject 4> and <Subject 5> standing together in a simple room. "
            "They face the camera and give small friendly waves and nods. The camera holds a steady wide shot with no cuts.")
    cases = []
    p_m0 = build_pi_prompt(chars, cids2, act2_pi, sound2)
    cases.append(write_case("mc_p0_m0_2p", "p0", "methods", "m0_2p", cids2, p_m0))
    cases.append(write_case("mc_p0_m0_2p_4step", "p0", "methods", "m0_2p_4step", cids2, p_m0, {"steps": 4}))
    p_m1a = build_multi_r2v_prompt(chars, cids2, act2_r2v, sound2, use_style_ref=True)
    cases.append(write_case("mc_p0_m1a_2p", "p0", "methods", "m1a_2p", cids2, p_m1a, {
        "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": "mc_p0_m1a_2p",
        "spec_file": "prompts/multi_character/specs/mc_p0_m1a_2p.json",
        "images": [STYLE_REF, char_ref("c01_girl"), char_ref("c02_boy")],
        "lora": TURBO, "lora_strength": 1.0, "lora2": None, "lora2_strength": None,
    }))
    p_m1b = build_multi_r2v_prompt(chars, cids2, act2_r2v, sound2, use_style_ref=False)
    cases.append(write_case("mc_p0_m1b_2p", "p0", "methods", "m1b_2p", cids2, p_m1b, {
        "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": "mc_p0_m1b_2p",
        "spec_file": "prompts/multi_character/specs/mc_p0_m1b_2p.json",
        "images": [char_ref("c01_girl"), char_ref("c02_boy")],
        "lora": SKETCH_LORA, "lora_strength": 1.0, "lora2": TURBO, "lora2_strength": 1.0,
    }))
    p_m1c = build_multi_r2v_prompt(chars, cids2, act2_r2v, sound2, use_style_ref=True)
    cases.append(write_case("mc_p0_m1c_2p", "p0", "methods", "m1c_2p", cids2, p_m1c, {
        "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": "mc_p0_m1c_2p",
        "spec_file": "prompts/multi_character/specs/mc_p0_m1c_2p.json",
        "images": [STYLE_REF, char_ref("c01_girl"), char_ref("c02_boy")],
        "lora": SKETCH_LORA, "lora_strength": 1.0, "lora2": TURBO, "lora2_strength": 1.0,
    }))
    p_m1b_3 = build_multi_r2v_prompt(chars, cids3, act3, sound3, use_style_ref=False)
    cases.append(write_case("mc_p0_m1b_3p", "p0", "methods", "m1b_3p", cids3, p_m1b_3, {
        "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": "mc_p0_m1b_3p",
        "spec_file": "prompts/multi_character/specs/mc_p0_m1b_3p.json",
        "images": [char_ref(x) for x in cids3],
        "lora": SKETCH_LORA, "lora_strength": 1.0, "lora2": TURBO, "lora2_strength": 1.0,
    }))
    p_m1b_5 = build_multi_r2v_prompt(chars, cids5, act5, sound5, use_style_ref=False)
    cases.append(write_case("mc_p0_m1b_5p", "p0", "methods", "m1b_5p", cids5, p_m1b_5, {
        "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": "mc_p0_m1b_5p",
        "spec_file": "prompts/multi_character/specs/mc_p0_m1b_5p.json",
        "images": [char_ref(x) for x in cids5],
        "lora": SKETCH_LORA, "lora_strength": 1.0, "lora2": TURBO, "lora2_strength": 1.0,
    }))
    # M2 AddGuide (style-ref M1a base + guides)
    p_m2 = build_multi_r2v_prompt(chars, cids2, act2_r2v, sound2, use_style_ref=True)
    cases.append(write_case("mc_p0_m2_addguide_2p", "p0", "methods", "m2_addguide_2p", cids2, p_m2, {
        "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": "mc_p0_m2_addguide_2p",
        "spec_file": "prompts/multi_character/specs/mc_p0_m2_addguide_2p.json",
        "images": [STYLE_REF, char_ref("c01_girl"), char_ref("c02_boy")],
        "guides": [{"image": char_ref("c01_girl"), "frame_idx": 0}, {"image": char_ref("c02_boy"), "frame_idx": 60}],
        "lora": TURBO, "lora_strength": 1.0, "lora2": None, "lora2_strength": None,
    }))
    # M3 ControlNet (shared R2V cond mc_p0_cn_2p)
    p_cn = build_multi_r2v_prompt(chars, cids2, act2_r2v, sound2, use_style_ref=True)
    cn_common = {
        "mode": "controlnet", "cond_type": "r2v", "steps": 4, "cond_name": "mc_p0_cn_2p",
        "prompt_file": "prompts/multi_character/prompts/mc_p0_cn_2p.txt",
        "spec_file": "prompts/multi_character/specs/mc_p0_cn_2p.json",
        "images": [STYLE_REF, char_ref("c01_girl"), char_ref("c02_boy")],
        "lora": None, "lora_strength": None, "lora2": None, "lora2_strength": None, "strength": 1.0,
    }
    for suffix, ctl in (("pose", "multichar/cn_pose_2p_864.mp4"), ("canny", "multichar/cn_canny_2p_v2_864.mp4"), ("depth", "multichar/cn_depth_2p_v2_864.mp4")):
        cases.append(write_case(f"mc_p0_m3_{suffix}_2p", "p0", "methods", f"m3_{suffix}_2p", cids2, p_cn,
                                dict(cn_common, control_file=ctl)))
    # M4 FL2VA first/last (frame cond + pi-H3 sketch LoRA)
    act_fl = ("The two children start standing apart facing each other in a simple room. "
              "Near the end, the boy raises his hand for a high-five and the girl leans in, smiling, as their hands meet. "
              "The camera holds a steady medium two-shot with no cuts.")
    p_fl = build_pi_prompt(chars, cids2, act_fl, sound2)
    cases.append(write_case("mc_p0_m4_fl2va_2p", "p0", "methods", "m4_fl2va_2p", cids2, p_fl, {
        "cond_type": "frame", "cond_name": "mc_fl2_2p",
        "frame_inputs": {"first": "multichar/fl2_2p_first.png", "last": "multichar/fl2_2p_last.png"},
    }))
    return cases


P1_SCENES = [
    ("01", ["c01_girl", "c02_boy"],
     "They stand facing each other in a simple room. The boy gestures with both hands as he tells a story, and the girl laughs and nods.",
     "<Subject 2> gestures with both hands as he tells a story, and <Subject 1> laughs and nods.",
     "A soft room tone with children's cheerful voices and light movement."),
    ("02", ["c03_woman", "c04_man"],
     "They stand facing each other in a simple room. The woman speaks calmly while the man listens and leans in slightly with a nod.",
     "<Subject 1> speaks calmly while <Subject 2> listens and leans in slightly with a nod.",
     "A quiet room tone with soft voices and light footsteps."),
    ("03", ["c05_oldwoman", "c06_oldman"],
     "They stand side by side in a simple room. The old man offers his hand to support the old woman, who smiles and leans gently toward him.",
     "<Subject 2> offers his hand to support <Subject 1>, who smiles and leans gently toward him.",
     "A soft room tone with quiet breathing and gentle footsteps."),
    ("04", ["c01_girl", "c05_oldwoman"],
     "In a simple room, the old woman takes the girl's hand and looks down with a warm smile while the girl looks up happily.",
     "<Subject 2> takes <Subject 1>'s hand and looks down with a warm smile while <Subject 1> looks up happily.",
     "A soft room tone with a gentle chuckle and light footsteps."),
    ("05", ["c02_boy", "c06_oldman"],
     "In a simple room, the old man points with his wooden cane while the boy leans forward curiously and listens.",
     "<Subject 2> points with his wooden cane while <Subject 1> leans forward curiously and listens.",
     "A soft room tone with a low voice, a cane tap and light movement."),
    ("06", ["c03_woman", "c07_cat"],
     "In a simple room, the woman crouches and beckons gently; the orange cat walks closer and rubs against her hand.",
     "<Subject 1> crouches and beckons gently; <Subject 2> the orange cat walks closer and rubs against her hand.",
     "A soft room tone with a gentle voice and a soft cat meow."),
    ("07", ["c04_man", "c08_dog"],
     "In a simple room, the man crouches and offers his hand; the shiba inu wags its tail and places a paw on his hand.",
     "<Subject 1> crouches and offers his hand; <Subject 2> the shiba inu wags its tail and places a paw on his hand.",
     "A soft room tone with a friendly voice, a bark and a wagging tail."),
    ("08", ["c02_boy", "c09_robot"],
     "In a simple room, the boy waves at the small robot, which tilts its head and raises a hand in reply.",
     "<Subject 1> waves at <Subject 2> the small robot, which tilts its head and raises a hand in reply.",
     "A soft room tone with a cheerful voice and soft electronic beeps."),
    ("09", ["c01_girl", "c10_dragon"],
     "In a simple room, the girl cautiously reaches out a hand while the young dragon lowers its head toward her and blinks.",
     "<Subject 1> cautiously reaches out a hand while <Subject 2> the young dragon lowers its head toward her and blinks.",
     "A soft room tone with a quiet breath and a gentle creature chirp."),
    ("10", ["c07_cat", "c08_dog"],
     "In a simple room, the orange cat arches its back while the shiba inu lowers its front in a playful bow; they face each other.",
     "<Subject 1> the orange cat arches its back while <Subject 2> the shiba inu lowers its front in a playful bow; they face each other.",
     "A soft room tone with a soft meow, a playful bark and light paw taps."),
    ("11", ["c09_robot", "c10_dragon"],
     "In a simple room, the small robot extends a hand toward the young dragon, which brings its snout close and spreads its wings slightly.",
     "<Subject 1> the small robot extends a hand toward <Subject 2> the young dragon, which brings its snout close and spreads its wings slightly.",
     "A soft room tone with electronic beeps, servo hums and a wing flutter."),
    ("12", ["c06_oldman", "c08_dog"],
     "In a simple room, the old man sits on a wooden bench while the shiba inu rests its head on his knee and wags its tail slowly.",
     "<Subject 1> sits on a wooden bench while <Subject 2> the shiba inu rests its head on his knee and wags its tail slowly.",
     "A soft room tone with a quiet sigh, a low woof and a gentle tail wag."),
]
P1_M1_PAIRS = ["01", "02", "03", "04", "06", "07", "08", "11"]
P1_CAMERAS = [
    ("pushin", ["c01_girl", "c02_boy"], "Starting with both children facing each other in a medium two-shot, the camera slowly pushes in toward the girl as she smiles.", "A soft room tone with children's cheerful voices."),
    ("pan", ["c05_oldwoman", "c06_oldman"], "The old man speaks first on the left, then the camera slowly pans from him to the old woman on the right as she replies with a smile.", "A soft room tone with quiet voices."),
    ("arc", ["c03_woman", "c04_man"], "The camera slowly arcs around the two adults as they stand facing each other and talk in a simple room.", "A quiet room tone with soft voices."),
    ("ots", ["c03_woman", "c04_man"], "An over-the-shoulder shot from behind the woman's shoulder as she faces the man; they talk in a simple room.", "A quiet room tone with soft voices."),
]


def build_p1(all_chars):
    chars = {c["id"]: c for c in all_chars}
    cases = []
    for num, cids, pi_body, r2v_body, sound in P1_SCENES:
        action_pi = (f"Medium two-shot of {char_desc(chars, cids[0])} and {char_desc(chars, cids[1])}. "
                     f"{pi_body} The camera holds a steady medium two-shot with no cuts.")
        prompt_pi = build_pi_prompt(chars, cids, action_pi, sound)
        cases.append(write_case(f"mc_p1_m0_p{num}", "p1", "P1A", f"m0_pair_{num}", cids, prompt_pi))
        if num in P1_M1_PAIRS:
            action_r2v = (f"Medium two-shot of <Subject 1> and <Subject 2>. {r2v_body} "
                          f"The camera holds a steady medium two-shot with no cuts.")
            prompt_r2v = build_multi_r2v_prompt(chars, cids, action_r2v, sound, use_style_ref=False)
            cases.append(write_case(f"mc_p1_m1_p{num}", "p1", "P1B", f"m1_pair_{num}", cids, prompt_r2v, {
                "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": f"mc_p1_m1_p{num}",
                "spec_file": f"prompts/multi_character/specs/mc_p1_m1_p{num}.json",
                "images": [char_ref(x) for x in cids],
                "lora": SKETCH_LORA, "lora_strength": 1.0, "lora2": TURBO, "lora2_strength": 1.0,
            }))
    for key, cids, action, sound in P1_CAMERAS:
        cid = f"mc_p1_cam_{key}"
        prompt = build_multi_r2v_prompt(chars, cids, action, sound, use_style_ref=False)
        cases.append(write_case(cid, "p1", "P1C", f"cam_{key}", cids, prompt, {
            "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": cid,
            "spec_file": f"prompts/multi_character/specs/{cid}.json",
            "images": [char_ref(x) for x in cids],
            "lora": SKETCH_LORA, "lora_strength": 1.0, "lora2": TURBO, "lora2_strength": 1.0,
        }))
    return cases


P2_ACTIONS = [
    ("a1", ["c01_girl", "c02_boy"],
     "They stand facing each other in a simple room. The boy raises his hand high and the girl smiles brightly, raising her hand to meet his in a high-five.",
     "<Subject 2> raises his hand high and <Subject 1> smiles brightly, raising her hand to meet his in a high-five.",
     "A soft room tone with a light hand clap and children's cheerful voices.",
     "The camera holds a steady medium two-shot with no cuts.", True),
    ("a2", ["c03_woman", "c04_man"],
     "They walk side by side across a simple room, matching their steps. They turn their heads toward each other and talk as they walk.",
     "<Subject 1> and <Subject 2> walk side by side across a simple room, matching their steps; they turn their heads toward each other and talk as they walk.",
     "A soft room tone with matching footsteps and calm voices.",
     "The camera tracks alongside them with small amplitude at slow speed.", False),
    ("a3", ["c05_oldwoman", "c06_oldman"],
     "The old man supports the old woman with one hand as they take slow steps together in a simple room, both smiling gently.",
     "<Subject 2> supports <Subject 1> with one hand as they take slow steps together in a simple room, both smiling gently.",
     "A soft room tone with slow footsteps and quiet breaths.",
     "The camera holds a steady medium two-shot with no cuts.", False),
    ("a4", ["c01_girl", "c05_oldwoman"],
     "The old woman carries a small paper bag in one hand and holds the girl's hand with the other as they walk slowly together in a simple room.",
     "<Subject 2> carries a small paper bag in one hand and holds <Subject 1>'s hand with the other as they walk slowly together.",
     "A soft room tone with slow footsteps and a light paper rustle.",
     "The camera holds a steady medium two-shot with no cuts.", False),
    ("a5", ["c04_man", "c08_dog"],
     "The man throws a small red ball across the room; the shiba inu runs after it, picks it up in its mouth and trots back toward him.",
     "<Subject 1> throws a small red ball across the room; <Subject 2> the shiba inu runs after it, picks it up in its mouth and trots back toward him.",
     "A soft room tone with a bouncing ball, quick paw taps and a happy bark.",
     "The camera holds a steady wide shot with no cuts.", True),
    ("a6", ["c02_boy", "c09_robot"],
     "The boy throws a slow karate punch toward the small robot; the robot raises its forearm to block it, and they repeat the motion.",
     "<Subject 1> throws a slow karate punch toward <Subject 2> the small robot; <Subject 2> raises its forearm to block it, and they repeat the motion.",
     "A soft room tone with a light whoosh, a mechanical clack and a child's breath.",
     "The camera holds a steady medium two-shot with no cuts.", True),
    ("a7", ["c01_girl", "c10_dragon"],
     "The girl stumbles backward; the young dragon lowers its head and spreads one wing to shield her as she reaches out to touch its snout.",
     "<Subject 1> stumbles backward; <Subject 2> the young dragon lowers its head and spreads one wing to shield her as she reaches out to touch its snout.",
     "A soft room tone with a quick gasp, a wing rustle and a gentle creature chirp.",
     "The camera holds a steady medium two-shot with no cuts.", False),
    ("a8", ["c07_cat", "c08_dog"],
     "The orange cat darts across the room; the shiba inu chases it, and they stop facing each other in a playful standoff with wagging tail and arched back.",
     "<Subject 1> the orange cat darts across the room; <Subject 2> the shiba inu chases it, and they stop facing each other in a playful standoff.",
     "A soft room tone with quick paw taps, a playful bark and a soft meow.",
     "The camera follows the movement with a slow pan.", True),
]
P2_CAMERAS = [
    ("chase", ["c01_girl", "c02_boy"],
     "Starting with the boy chasing the girl across a simple room, the camera pans alongside them as they run and laugh.",
     "A soft room tone with quick footsteps and children's laughter."),
    ("arc", ["c02_boy", "c09_robot"],
     "The boy throws slow karate punches while the small robot blocks them; the camera slowly arcs around the pair.",
     "A soft room tone with a light whoosh and a mechanical clack."),
]


def build_p2(all_chars):
    chars = {c["id"]: c for c in all_chars}
    cases = []
    for key, cids, pi_body, r2v_body, sound, camera, use_m1 in P2_ACTIONS:
        action_pi = (f"Medium two-shot of {char_desc(chars, cids[0])} and {char_desc(chars, cids[1])} in a simple room. "
                     f"{pi_body} {camera}")
        prompt_pi = build_pi_prompt(chars, cids, action_pi, sound)
        cases.append(write_case(f"mc_p2_m0_{key}", "p2", "P2A", f"m0_action_{key}", cids, prompt_pi))
        if use_m1:
            action_r2v = f"Medium two-shot of <Subject 1> and <Subject 2> in a simple room. {r2v_body} {camera}"
            prompt_r2v = build_multi_r2v_prompt(chars, cids, action_r2v, sound, use_style_ref=False)
            cid = f"mc_p2_m1_{key}"
            cases.append(write_case(cid, "p2", "P2B", f"m1_action_{key}", cids, prompt_r2v, {
                "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": cid,
                "spec_file": f"prompts/multi_character/specs/{cid}.json",
                "images": [char_ref(x) for x in cids],
                "lora": SKETCH_LORA, "lora_strength": 1.0, "lora2": TURBO, "lora2_strength": 1.0,
            }))
    for key, cids, action, sound in P2_CAMERAS:
        cid = f"mc_p2_cam_{key}"
        prompt = build_multi_r2v_prompt(chars, cids, action, sound, use_style_ref=False)
        cases.append(write_case(cid, "p2", "P2C", f"cam_{key}", cids, prompt, {
            "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": cid,
            "spec_file": f"prompts/multi_character/specs/{cid}.json",
            "images": [char_ref(x) for x in cids],
            "lora": SKETCH_LORA, "lora_strength": 1.0, "lora2": TURBO, "lora2_strength": 1.0,
        }))
    return cases


P3_GROUPS = [
    ("g01", ["c01_girl", "c02_boy", "c07_cat"],
     "The two children kneel and smile at the orange cat, which walks between them and sways its tail.",
     "<Subject 1> and <Subject 2> kneel and smile at <Subject 3> the orange cat, which walks between them and sways its tail.",
     "A soft room tone with children's gentle voices and a soft cat meow.",
     "The camera holds a steady medium group shot with no cuts."),
    ("g02", ["c03_woman", "c04_man", "c09_robot"],
     "The two adults stand facing each other and talk in a simple room; the small robot stands beside them and offers a small device.",
     "<Subject 1> and <Subject 2> stand facing each other and talk; <Subject 3> the small robot stands beside them and offers a small device.",
     "A quiet room tone with soft voices and soft electronic beeps.",
     "The camera holds a steady medium group shot with no cuts."),
    ("g03", ["c05_oldwoman", "c06_oldman", "c08_dog"],
     "The elderly couple sit side by side on a wooden bench; the shiba inu sits at their feet, wagging its tail.",
     "<Subject 1> and <Subject 2> sit side by side on a wooden bench; <Subject 3> the shiba inu sits at their feet, wagging its tail.",
     "A soft room tone with quiet breathing, a gentle tail wag and a low woof.",
     "The camera holds a steady medium group shot with no cuts."),
    ("g04", ["c01_girl", "c09_robot", "c10_dragon"],
     "The girl points forward; the small robot steps ahead; the young dragon spreads its wings and follows behind them.",
     "<Subject 1> points forward; <Subject 2> the small robot steps ahead; <Subject 3> the young dragon spreads its wings and follows behind them.",
     "A soft room tone with light footsteps, servo hums and a wing flutter.",
     "The camera holds a steady wide group shot with no cuts."),
    ("g05", ["c02_boy", "c07_cat", "c08_dog"],
     "The boy crouches in the center; the orange cat approaches from the left and the shiba inu approaches from the right.",
     "<Subject 1> crouches in the center; <Subject 2> the orange cat approaches from the left and <Subject 3> the shiba inu approaches from the right.",
     "A soft room tone with a soft meow, a playful bark and light paw taps.",
     "The camera holds a steady medium group shot with no cuts."),
    ("g06", ["c03_woman", "c05_oldwoman", "c10_dragon"],
     "The young woman and the old woman talk facing each other; the young dragon watches from behind them with folded wings.",
     "<Subject 1> and <Subject 2> talk facing each other; <Subject 3> the young dragon watches from behind them with folded wings.",
     "A soft room tone with quiet voices and a low creature breath.",
     "The camera holds a steady medium group shot with no cuts."),
]


def build_p3(all_chars):
    chars = {c["id"]: c for c in all_chars}
    cases = []
    for key, cids, pi_body, r2v_body, sound, camera in P3_GROUPS:
        d = [char_desc(chars, x) for x in cids]
        action_pi = f"Medium group shot of {d[0]}, {d[1]} and {d[2]} in a simple room. {pi_body} {camera}"
        prompt_pi = build_pi_prompt(chars, cids, action_pi, sound)
        cases.append(write_case(f"mc_p3_m0_{key}", "p3", "P3A", f"m0_group_{key}", cids, prompt_pi))
        action_r2v = f"Medium group shot of <Subject 1>, <Subject 2> and <Subject 3> in a simple room. {r2v_body} {camera}"
        prompt_r2v = build_multi_r2v_prompt(chars, cids, action_r2v, sound, use_style_ref=False)
        cid = f"mc_p3_m1_{key}"
        cases.append(write_case(cid, "p3", "P3B", f"m1_group_{key}", cids, prompt_r2v, {
            "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": cid,
            "spec_file": f"prompts/multi_character/specs/{cid}.json",
            "images": [char_ref(x) for x in cids],
            "lora": SKETCH_LORA, "lora_strength": 1.0, "lora2": TURBO, "lora2_strength": 1.0,
        }))
    return cases


P4_T01 = ["c01_girl", "c02_boy", "c03_woman", "c04_man", "c05_oldwoman"]
P4_T02 = ["c06_oldman", "c07_cat", "c08_dog", "c09_robot", "c10_dragon"]


def build_p4(all_chars):
    chars = {c["id"]: c for c in all_chars}
    cases = []
    # T01: five humans
    d01 = [char_desc(chars, x) for x in P4_T01]
    t01_pi = ("Wide group shot of " + ", ".join(d01[:-1]) + " and " + d01[-1] + " standing together in a simple room. "
              "They stand in a row facing the camera, smiling and giving small friendly waves and nods. "
              "The camera holds a steady wide shot with no cuts.")
    t01_r2v = ("Wide group shot of <Subject 1>, <Subject 2>, <Subject 3>, <Subject 4> and <Subject 5> standing together in a simple room. "
               "They stand in a row facing the camera, smiling and giving small friendly waves and nods. "
               "The camera holds a steady wide shot with no cuts.")
    sound01 = "A soft room tone with overlapping friendly voices and light movement."
    cases.append(write_case("mc_p4_t01_m0", "p4", "P4A", "t01_m0", P4_T01, build_pi_prompt(chars, P4_T01, t01_pi, sound01)))
    cases.append(write_case("mc_p4_t01_m1", "p4", "P4A", "t01_m1", P4_T01,
                            build_multi_r2v_prompt(chars, P4_T01, t01_r2v, sound01, use_style_ref=False), {
        "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": "mc_p4_t01_m1",
        "spec_file": "prompts/multi_character/specs/mc_p4_t01_m1.json",
        "images": [char_ref(x) for x in P4_T01],
        "lora": SKETCH_LORA, "lora_strength": 1.0, "lora2": TURBO, "lora2_strength": 1.0,
    }))
    # T02: mixed
    d02 = [char_desc(chars, x) for x in P4_T02]
    t02_pi = ("Wide group shot of " + ", ".join(d02[:-1]) + " and " + d02[-1] + " in a simple room. "
              "The old man stands at the center, the orange cat sits beside him, the shiba inu stands on the left, "
              "the small robot stands on the right, and the young dragon spreads its wings behind them. "
              "They face the camera with gentle movements; the camera holds a steady wide shot with no cuts.")
    t02_r2v = ("Wide group shot of <Subject 1>, <Subject 2>, <Subject 3>, <Subject 4> and <Subject 5> in a simple room. "
               "<Subject 1> the old man stands at the center, <Subject 2> the orange cat sits beside him, "
               "<Subject 3> the shiba inu stands on the left, <Subject 4> the small robot stands on the right, "
               "and <Subject 5> the young dragon spreads its wings behind them. "
               "They face the camera with gentle movements; the camera holds a steady wide shot with no cuts.")
    sound02 = "A soft room tone with quiet breathing, soft beeps, a gentle woof and a wing flutter."
    cases.append(write_case("mc_p4_t02_m0", "p4", "P4A", "t02_m0", P4_T02, build_pi_prompt(chars, P4_T02, t02_pi, sound02)))
    cases.append(write_case("mc_p4_t02_m1", "p4", "P4A", "t02_m1", P4_T02,
                            build_multi_r2v_prompt(chars, P4_T02, t02_r2v, sound02, use_style_ref=False), {
        "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": "mc_p4_t02_m1",
        "spec_file": "prompts/multi_character/specs/mc_p4_t02_m1.json",
        "images": [char_ref(x) for x in P4_T02],
        "lora": SKETCH_LORA, "lora_strength": 1.0, "lora2": TURBO, "lora2_strength": 1.0,
    }))
    # Formation + camera
    form01_r2v = ("Wide group shot of <Subject 1>, <Subject 2>, <Subject 3>, <Subject 4> and <Subject 5> standing in a loose semicircle in a simple room. "
                  "They face the camera and give small friendly waves; the camera slowly pans from left to right across the whole group.")
    form02_r2v = ("Wide group shot of <Subject 1>, <Subject 2>, <Subject 3>, <Subject 4> and <Subject 5> standing in a row in a simple room. "
                  "<Subject 1> the old man stands at the center with <Subject 2> the orange cat beside him, <Subject 3> the shiba inu on the left, "
                  "<Subject 4> the small robot on the right, and <Subject 5> the young dragon behind them; the camera slowly pulls back to reveal the whole group.")
    for cid, cids, prompt_text, sound in (
        ("mc_p4_t01_formation", P4_T01, form01_r2v, sound01),
        ("mc_p4_t02_formation", P4_T02, form02_r2v, sound02),
    ):
        cases.append(write_case(cid, "p4", "P4B", cid.replace("mc_p4_", ""), cids,
                                build_multi_r2v_prompt(chars, cids, prompt_text, sound, use_style_ref=False), {
            "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": cid,
            "spec_file": f"prompts/multi_character/specs/{cid}.json",
            "images": [char_ref(x) for x in cids],
            "lora": SKETCH_LORA, "lora_strength": 1.0, "lora2": TURBO, "lora2_strength": 1.0,
        }))
    return cases


def build_p5(all_chars):
    chars = {c["id"]: c for c in all_chars}
    cases = []
    # P5A: AddGuide (2 cases)
    guides = [
        ("mc_p5_guide_p01", ["c01_girl", "c02_boy"],
         "<Subject 2> raises his hand high and <Subject 1> smiles brightly, raising her hand to meet his in a high-five.",
         "A soft room tone with a light hand clap and children's cheerful voices."),
        ("mc_p5_guide_p02", ["c03_woman", "c04_man"],
         "<Subject 1> speaks calmly while <Subject 2> listens and leans in slightly with a nod.",
         "A quiet room tone with soft voices and light footsteps."),
    ]
    for cid, cids, body, sound in guides:
        action = f"Medium two-shot of <Subject 1> and <Subject 2> in a simple room. {body} The camera holds a steady medium two-shot with no cuts."
        prompt = build_multi_r2v_prompt(chars, cids, action, sound, use_style_ref=True)
        cases.append(write_case(cid, "p5", "P5A", cid.replace("mc_p5_", ""), cids, prompt, {
            "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": cid,
            "spec_file": f"prompts/multi_character/specs/{cid}.json",
            "images": [STYLE_REF, char_ref(cids[0]), char_ref(cids[1])],
            "guides": [{"image": char_ref(cids[0]), "frame_idx": 0}, {"image": char_ref(cids[1]), "frame_idx": 60}],
            "lora": TURBO, "lora_strength": 1.0, "lora2": None, "lora2_strength": None,
        }))
    # P5B: ControlNet pair (shared cond) + inpaint
    cids2 = ["c01_girl", "c02_boy"]
    sound2 = "A soft room tone with a light hand clap and children's cheerful voices."
    cn_act = ("Medium two-shot of <Subject 1> and <Subject 2> in a simple room. "
              "<Subject 2> raises his hand high and <Subject 1> smiles brightly, raising her hand to meet his in a high-five. "
              "The camera holds a steady medium two-shot with no cuts.")
    cn_prompt = build_multi_r2v_prompt(chars, cids2, cn_act, sound2, use_style_ref=True)
    cn_common = {
        "mode": "controlnet", "cond_type": "r2v", "steps": 4, "cond_name": "mc_p5_cn_pair",
        "prompt_file": "prompts/multi_character/prompts/mc_p5_cn_pair.txt",
        "spec_file": "prompts/multi_character/specs/mc_p5_cn_pair.json",
        "images": [STYLE_REF, char_ref("c01_girl"), char_ref("c02_boy")],
        "lora": None, "lora_strength": None, "lora2": None, "lora2_strength": None, "strength": 1.0,
    }
    for suffix, ctl in (("pose", "multichar/cn_pose_2p_864.mp4"), ("canny", "multichar/cn_canny_2p_v2_864.mp4"), ("depth", "multichar/cn_depth_2p_v2_864.mp4")):
        cases.append(write_case(f"mc_p5_cn_{suffix}", "p5", "P5B", f"cn_{suffix}", cids2, cn_prompt,
                                dict(cn_common, control_file=ctl)))
    cids_inp = ["c01_girl", "c09_robot"]
    sound_inp = "A soft room tone with a light hand clap and soft electronic beeps."
    tpl = open(os.path.join(BASE, "styles", "st_sketch_multi_r2v.txt"), encoding="utf-8").read()
    inp_action = ("Two-shot in a simple room. On the left <Subject 1> the girl in a yellow dress smiles and raises her hand; "
                  "on the right <Subject 2> the small white robot raises its hand to meet hers in a high-five. "
                  "Keep the left side, the girl and the background unchanged; replace the right side with the robot. "
                  "The camera holds a steady medium two-shot with no cuts.")
    inp_prompt = (tpl
                  .replace("{subject_defs}",
                           "<Picture 1> is the style reference only: a rough hand-drawn 2D anime sketch illustration with loose textured outlines, flat minimal colors and white outline accents. Do not copy its subject or scene.\n"
                           f"<Subject 1> is {char_desc(chars, 'c01_girl')}.\n<Subject 2> is {char_desc(chars, 'c09_robot')}.")
                  .replace("{summary}", "[style reference + new content] Render <Subject 1> and <Subject 2> in the exact visual style of <Picture 1>, using <Picture 1> only for style and not its subject.")
                  .replace("{retention}", "<Picture 1>: reference - style only (rough lines, white outline, flat minimal colors); its subject is not copied.\n<Subject 1>: new - appears in the scene with the described appearance.\n<Subject 2>: new - appears in the scene with the described appearance.")
                  .replace("{action}", inp_action).replace("{soundscape}", sound_inp).replace("{music}", "A gentle sketchy background melody."))
    cases.append(write_case("mc_p5_cn_inpaint", "p5", "P5B", "cn_inpaint", cids_inp, inp_prompt, {
        "mode": "controlnet", "cond_type": "r2v", "steps": 4, "cond_name": "mc_p5_cn_inpaint",
        "spec_file": "prompts/multi_character/specs/mc_p5_cn_inpaint.json",
        "images": [STYLE_REF],
        "lora": TURBO, "lora_strength": 1.0, "lora2": None, "lora2_strength": None, "strength": 1.0,
        "control_file": "multichar/inpaint_mask_2p_864.mp4",
        "mask_file": "multichar/inpaint_mask_2p_864.mp4",
        "source_file": "multichar/inpaint_source_2p_864.mp4",
    }))
    # P5C: FL2VA first/last (2 cases)
    fl_cases = [
        ("mc_p5_fl2va_close", ["c01_girl", "c02_boy"], "multichar/fl2_2p_first.png", "multichar/fl2_2p_last.png",
         "Wide two-shot of a cheerful girl in a yellow dress and a boy in a blue t-shirt in a simple room. They start standing apart facing each other, then smile, step closer and share a high-five."),
        ("mc_p5_fl2va_part", ["c01_girl", "c02_boy"], "multichar/fl2_2p_last.png", "multichar/fl2_2p_first.png",
         "Wide two-shot of a cheerful girl in a yellow dress and a boy in a blue t-shirt in a simple room. They start high-fiving, then lower their hands, smile and step apart facing each other."),
    ]
    for cid, cids, first, last, body in fl_cases:
        prompt = build_pi_prompt(chars, cids, body, sound2)
        cases.append(write_case(cid, "p5", "P5C", cid.replace("mc_p5_", ""), cids, prompt, {
            "cond_type": "frame", "cond_name": cid,
            "frame_inputs": {"first": first, "last": last},
        }))
    # P5D: Camera Motion LoRA 2 cases (R2V style ref + camera LoRA + Turbo4step)
    cam_lora = "camera_motion_h3_lora_v1_3000_pruned.safetensors"
    cams = [
        ("mc_p5_cam_lora_arc", ["c03_woman", "c04_man"],
         "Medium two-shot of <Subject 1> and <Subject 2> in a simple room. They stand facing each other and talk. The camera slowly arcs around the pair.",
         "A quiet room tone with soft voices."),
        ("mc_p5_cam_lora_pan", ["c05_oldwoman", "c06_oldman"],
         "Medium two-shot of <Subject 1> and <Subject 2> in a simple room. <Subject 2> speaks first on the left, then the camera slowly pans from him to <Subject 1> on the right as she replies with a smile.",
         "A soft room tone with quiet voices."),
    ]
    for cid, cids, action, sound in cams:
        prompt = build_multi_r2v_prompt(chars, cids, action, sound, use_style_ref=True)
        cases.append(write_case(cid, "p5", "P5D", cid.replace("mc_p5_", ""), cids, prompt, {
            "mode": "standard", "cond_type": "r2v", "steps": 4, "cond_name": cid,
            "spec_file": f"prompts/multi_character/specs/{cid}.json",
            "images": [STYLE_REF, char_ref(cids[0]), char_ref(cids[1])],
            "lora": cam_lora, "lora_strength": 0.8, "lora2": TURBO, "lora2_strength": 1.0,
        }))
    return cases


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="p0")
    args = ap.parse_args()
    all_chars = json.load(open(CHARS, encoding="utf-8"))["characters"]
    cases = []
    if args.phase in ("p0", "all"):
        cases += build_p0(all_chars)
    if args.phase in ("p1", "all"):
        cases += build_p1(all_chars)
    if args.phase in ("p2", "all"):
        cases += build_p2(all_chars)
    if args.phase in ("p3", "all"):
        cases += build_p3(all_chars)
    if args.phase in ("p4", "all"):
        cases += build_p4(all_chars)
    if args.phase in ("p5", "all"):
        cases += build_p5(all_chars)
    existing = []
    if os.path.exists(MANIFEST):
        try:
            existing = json.load(open(MANIFEST, encoding="utf-8"))
        except Exception:
            existing = []
    keep = [] if args.phase == "all" else [c for c in existing if c.get("phase") != args.phase]
    out = keep + cases
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({"phase": args.phase, "generated": len(cases), "manifest_total": len(out)}))


if __name__ == "__main__":
    main()
