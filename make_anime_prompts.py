#!/usr/bin/env python3
"""Generate anime verification prompts and manifest (Phase 1+).

usage: python3 make_anime_prompts.py [--phase p1|all]
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "prompts", "anime")
CHARS = os.path.join(BASE, "characters.json")
MANIFEST = os.path.join(BASE, "manifest.json")
PROMPT_DIR = os.path.join(BASE, "prompts")
SPEC_DIR = os.path.join(BASE, "specs")

STYLES = {
    "st_cel": {"mode": "pih3", "cond_type": "t2v", "steps": 2, "lora": None, "lora_strength": None,
               "music": "A bright, light J-pop style piano melody."},
    "st_water": {"mode": "pih3", "cond_type": "t2v", "steps": 2, "lora": None, "lora_strength": None,
                 "music": "A delicate solo piano and cello melody."},
    "st_sketch": {"mode": "pih3", "cond_type": "t2v", "steps": 2,
                  "lora": "minimax_h3_looping_sketch_anime_v1.safetensors", "lora_strength": 1.0,
                  "music": "A gentle music-box loop."},
    "st_r2v": {"mode": "standard", "cond_type": "r2v", "steps": 4,
               "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors", "lora_strength": 1.0,
               "music": "A soft, light anime background melody."},
}

IDLE = {
    "c01_girl": "stands cheerfully with hands clasped, swaying gently and looking at the camera with a soft smile.",
    "c02_boy": "stands with hands on hips, bouncing lightly on his heels and grinning at the camera.",
    "c03_woman": "stands calmly, breathing softly and looking toward the camera with a gentle neutral expression, her coat swaying slightly.",
    "c04_man": "stands calmly with hands relaxed at his sides, breathing softly and looking at the camera.",
    "c05_oldwoman": "stands gently with a soft smile, breathing slowly, her cardigan and skirt moving slightly in a breeze.",
    "c06_oldman": "stands calmly holding his wooden cane, breathing slowly and looking at the camera with a serene expression.",
    "c07_cat": "sits calmly on the floor, blinking slowly and swaying its tail gently behind it.",
    "c08_dog": "stands alert, breathing softly, wagging its curled tail slightly and looking at the camera.",
    "c09_robot": "stands upright, its glowing blue eyes blinking softly while its head tilts slightly.",
    "c10_dragon": "stands with folded wings, breathing softly, its tail swaying and eyes blinking.",
}


def load_style_prefix(style_id):
    path = os.path.join(BASE, "styles", style_id + ".txt")
    return open(path, encoding="utf-8").read().strip("\n")


def build_prompt(char, style_id, action, soundscape):
    style = STYLES[style_id]
    if style["cond_type"] == "r2v":
        tpl = open(os.path.join(BASE, "styles", "st_r2v.txt"), encoding="utf-8").read()
        return (tpl.replace("{character}", char["h3"])
                   .replace("{action}", action)
                   .replace("{soundscape}", soundscape)
                   .replace("{music}", style["music"]))
    prefix = load_style_prefix(style_id)
    return (f"integrated_multimodal_description: [Shot 1] {prefix} {action}\n\n"
            f"overall_soundscape: {soundscape}\n\n"
            f"non_diegetic_music: {style['music']}")


def make_case(cid, phase, group, name, char, style_id, prompt, extra=None):
    style = STYLES[style_id]
    case = {
        "id": cid, "phase": phase, "group": group, "name": name,
        "char": char["id"] if char else None, "style": style_id,
        "prompt_file": f"prompts/anime/prompts/{cid}.txt",
        "width": 864, "height": 480, "frames": 124, "seed": 42,
        "steps": style["steps"], "cond_type": style["cond_type"],
        "cond_name": None, "mode": style["mode"],
        "lora": style["lora"], "lora_strength": style["lora_strength"],
        "lora2": None, "lora2_strength": None, "frame_inputs": None,
    }
    if style["cond_type"] == "r2v":
        case["cond_name"] = f"anime_{cid}"
        case["spec_file"] = f"prompts/anime/specs/{cid}.json"
        case["ref_images"] = ["anime/styles/style_ref_r2v.png", f"anime/characters/{char['id']}_neutral.png"]
    if extra:
        case.update(extra)
    os.makedirs(PROMPT_DIR, exist_ok=True)
    with open(os.path.join(HERE, case["prompt_file"]), "w", encoding="utf-8") as f:
        f.write(prompt.strip("\n") + "\n")
    if style["cond_type"] == "r2v":
        os.makedirs(SPEC_DIR, exist_ok=True)
        spec = {"prompt_file": case["prompt_file"], "width": case["width"], "height": case["height"],
                "length": case["frames"], "ref_image_size": "match", "images": case["ref_images"],
                "name": case["cond_name"]}
        with open(os.path.join(BASE, "specs", cid + ".json"), "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=1)
    return case


def build_p1(chars):
    cases = []
    for char in chars:
        for style_id in ("st_cel", "st_water", "st_sketch", "st_r2v"):
            cid = f"p1_{char['id']}__{style_id}"
            action_core = IDLE[char["id"]]
            sound = f"Soft ambient room tone with {char['nonverbal']} and gentle air movement."
            if style_id == "st_r2v":
                action = f"Medium shot of <Subject 1>. The subject {action_core} The camera stays steady with a very slow, subtle push-in."
            else:
                action = f"Medium shot of {char['h3']}. The subject {action_core} The camera stays steady with a very slow, subtle push-in."
            prompt = build_prompt(char, style_id, action, sound)
            cases.append(make_case(cid, "p1", "character_style", f"{char['id']}__{style_id}", char, style_id, prompt))
    return cases


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="p1")
    args = ap.parse_args()
    chars = json.load(open(CHARS, encoding="utf-8"))["characters"]
    cases = []
    if args.phase in ("p1", "all"):
        cases += build_p1(chars)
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
