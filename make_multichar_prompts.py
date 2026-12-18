#!/usr/bin/env python3
"""Generate multi-character (st_sketch) verification prompts and manifest.

Currently implements Phase 0 (method compatibility tests, 12 cases).
usage: python3 make_multichar_prompts.py [--phase p0|all]
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "prompts", "multi_character")
ANIME_BASE = os.path.join(HERE, "prompts", "anime")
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
    with open(os.path.join(HERE, case["prompt_file"]), "w", encoding="utf-8") as f:
        f.write(prompt.strip("\n") + "\n")
    if case.get("spec_file") and not os.path.exists(os.path.join(HERE, case["spec_file"])):
        os.makedirs(SPEC_DIR, exist_ok=True)
        spec = {"prompt_file": case["prompt_file"], "width": case["width"], "height": case["height"],
                "length": case["frames"], "ref_image_size": "match", "images": case["images"],
                "name": case["cond_name"], "guides": case.get("guides", [])}
        with open(os.path.join(HERE, case["spec_file"]), "w", encoding="utf-8") as f:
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="p0")
    args = ap.parse_args()
    all_chars = json.load(open(CHARS, encoding="utf-8"))["characters"]
    cases = []
    if args.phase in ("p0", "all"):
        cases += build_p0(all_chars)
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
