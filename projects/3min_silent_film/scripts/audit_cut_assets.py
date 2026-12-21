#!/usr/bin/env python3
"""Caption and audit per-cut reference assets with Qwen3-VL-4B-Instruct.

Default model is the local SSD copy at /home/kage/models/Qwen3-VL-4B-Instruct.
Set VLM_ID (or legacy SMOLVLM_ID) to override.

Usage:
  audit_cut_assets.py --only S1-C1,S2-C2
Outputs results/cut_assets_vlm_captions.json (merged) and optionally
results/cut_assets_vlm_audit.json when --audit is passed.
"""
import argparse
import json
import os
import time

import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
CUTS_ROOT = os.path.join(PROJECT, "assets", "cuts")
CAPTIONS = os.path.join(PROJECT, "results", "cut_assets_vlm_captions.json")
AUDIT = os.path.join(PROJECT, "results", "cut_assets_vlm_audit.json")
EXTRA_CAPTIONS = os.path.join(PROJECT, "results", "cut_extra_assets_vlm_captions.json")
EXTRA_AUDIT = os.path.join(PROJECT, "results", "cut_extra_assets_vlm_audit.json")
MANIFEST = os.path.join(PROJECT, "results", "cut_assets_manifest.json")

EXTRA_EXPECT = {
    "S1-C1": [],
    "S1-C2": [],
    "S2-C1": ["girl"],
    "S2-C2": [],
    "S3-C1": ["girl", "boy"],
    "S3-C2": ["boy"],
    "S4-C1": ["girl", "boy", "whale"],
    "S4-C2": ["girl", "boy"],
    "S5-C2": ["girl", "boy"],
    "S6-C1": ["dragon"],
    "S8-C2": ["girl", "boy"],
    "S9-C2": ["whale", "dragon"],
    "S9-C3": ["dragon"],
    "S10-C2": ["girl", "boy", "dragon"],
    "S11-C2": [],
    "S12-C2": ["girl"],
    "S6-C2": ["dragon", "whale"],
    "S6-C3": ["girl", "boy", "dragon"],
    "S7-C2": ["dragon"],
    "S8-C1": ["girl", "boy", "dragon"],
    "S10-C1": ["girl", "boy", "dragon"],
    "S11-C1": ["girl", "boy"],
    "S12-C1": [],
    "S12-C3": [],
}

EXTRA_CUT_EXTRA = {
    "S1-C1": ["splash_rainbow"],
    "S1-C2": ["whale_reflection", "eye_closeup"],
    "S2-C1": ["girl_crouching", "reaching_water"],
    "S2-C2": ["whale_tail_visible"],
    "S3-C1": ["boy_running", "children_running"],
    "S3-C2": ["boy_pointing"],
    "S4-C1": ["children_running"],
    "S5-C2": ["looking_up"],
    "S6-C1": ["dragon_peeking"],
    "S8-C2": ["girl_hand_forward", "hand_reaching"],
    "S9-C2": [],
    "S9-C3": ["dragon_on_ground"],
    "S10-C2": [],
    "S11-C2": ["light_particle"],
    "S12-C2": ["single_drop", "drop_rainbow", "palm_leaves"],
    "S12-C1": ["single_drop", "palm_leaves", "hand_child", "drop_rainbow"],
    "S12-C3": ["puddle_reflection"],
}
LOCAL_VLM = "/home/kage/models/Qwen3-VL-4B-Instruct"
MODEL_ID = (
    os.environ.get("VLM_ID")
    or os.environ.get("SMOLVLM_ID")
    or (LOCAL_VLM if os.path.isdir(LOCAL_VLM) else "Qwen/Qwen3-VL-4B-Instruct")
)

CUTS = [
    "S1-C1", "S1-C2", "S2-C1", "S2-C2", "S3-C1", "S3-C2", "S4-C1", "S4-C2",
    "S5-C1", "S5-C2", "S6-C1", "S6-C2", "S6-C3", "S7-C1", "S7-C2", "S8-C1",
    "S8-C2", "S9-C1", "S9-C2", "S9-C3", "S10-C1", "S10-C2", "S10-C3", "S11-C1",
    "S11-C2", "S12-C1", "S12-C2", "S12-C3",
]

# Expected characters per cut (for attribute audit)
EXPECT = {
    "S1-C1": ["whale"],
    "S1-C2": ["girl", "whale"],
    "S2-C1": ["girl"],
    "S2-C2": [],
    "S3-C1": ["girl", "boy"],
    "S3-C2": ["girl", "boy"],
    "S4-C1": ["girl", "boy"],
    "S4-C2": ["whale", "girl", "boy"],
    "S5-C1": ["girl", "boy"],
    "S5-C2": ["girl", "boy"],
    "S6-C1": ["girl", "boy", "dragon"],
    "S6-C2": ["dragon", "whale"],
    "S6-C3": ["girl", "boy", "dragon"],
    "S7-C1": ["dragon"],
    "S7-C2": ["dragon", "whale"],
    "S8-C1": ["girl", "boy", "dragon", "whale"],
    "S8-C2": [],
    "S9-C1": ["whale"],
    "S9-C2": ["whale"],
    "S9-C3": ["whale"],
    "S10-C1": ["whale"],
    "S10-C2": ["girl", "boy"],
    "S10-C3": ["whale"],
    "S11-C1": ["girl", "boy", "dragon"],
    "S11-C2": [],
    "S12-C1": [],
    "S12-C2": ["girl", "boy"],
    "S12-C3": [],
}

QUESTIONS = {
    "girl": "Is there a young girl with short brown hair wearing a yellow dress? Answer Yes or No.",
    "boy": "Is there a young boy with short dark hair wearing a blue t-shirt and light brown or khaki shorts? Answer Yes or No.",
    "dragon": "Is there a small teal or mint green dragon with wings? Answer Yes or No.",
    "whale": "Is there a large whale, not a dolphin or fish, with a rainbow-colored body? Answer Yes or No.",
    "rainbow_body": "Does the whale have pastel rainbow colors (pink, yellow, green, blue) on its body rather than plain blue? Answer Yes or No.",
    "dragon_young": "Is the dragon small and young rather than giant or adult? Answer Yes or No.",
    "dragon_teal": "Is the dragon teal, mint green, or blue-green in color? Answer Yes or No.",
    "dragon_single": "Is there exactly one dragon in the image? Answer Yes or No.",
    "dragon_fullbody": "Is the dragon shown as a full body with wings, not just a head? Answer Yes or No.",
    "boy_shorts": "Is the boy wearing short pants (shorts) rather than long pants? Answer Yes or No.",
    "hand_child": "Does the hand look like a small child's hand rather than an adult's large hand? Answer Yes or No.",
    "drop_rainbow": "Is the water droplet rainbow-colored (pink, yellow, green, blue) rather than plain blue? Answer Yes or No.",
    "girl_long_hair": "Does the girl have long hair reaching her shoulders? Answer Yes or No.",
    "girl_wings": "Does the girl have wings or fairy wings? Answer Yes or No.",
    "boy_adult": "Does the boy look like an adult or teenager rather than a child? Answer Yes or No.",
    "girl_adult": "Does the girl look like a teenager or adult rather than a young child around 10-12? Answer Yes or No.",
    "any_teen_adult": "Does this image show any human character who looks like a teenager or adult rather than a child around 10-12 years old? Answer Yes or No.",
    "extra_people": "Are there any background people or a crowd in the image? Answer Yes or No.",
    "bad_accessory": "Does the girl wear a red bandana, hat, glasses, backpack, or red ribbon? Answer Yes or No.",
    "multiple_whales": "Are there more than one whale in the image? Answer Yes or No.",
    "whale_from_puddle": "Is the whale coming out of a puddle on a street? Answer Yes or No.",
    "puddle_reflection": "Is this a reflection of the blue sky and white clouds in a water puddle with ripples? Answer Yes or No.",
    "whale_tail": "Is a whale tail visible in the water or reflection? Answer Yes or No.",
    "whale_tail_visible": "Is the whale's tail visible in the image? Answer Yes or No.",
    "boy_pointing": "Is the boy pointing up at the sky? Answer Yes or No.",
    "girl_crouching": "Is the girl crouching or squatting? Answer Yes or No.",
    "reaching_water": "Is the girl reaching a hand toward the water? Answer Yes or No.",
    "boy_running": "Is the boy running? Answer Yes or No.",
    "children_running": "Are the two children running? Answer Yes or No.",
    "looking_up": "Are the children looking up at the sky? Answer Yes or No.",
    "dragon_peeking": "Is the dragon peeking from behind a rock? Answer Yes or No.",
    "dragon_landing": "Is the dragon landing on the ground? Answer Yes or No.",
    "dragon_on_ground": "Is the dragon on the ground rather than flying? Answer Yes or No.",
    "girl_hand_forward": "Is the girl extending one hand forward? Answer Yes or No.",
    "whale_reflection": "Is a whale reflected in the girl's eye? Answer Yes or No.",
    "eye_closeup": "Is this a close-up of a single eye? Answer Yes or No.",
    "light_particle": "Is there a single glowing light particle falling in the sky? Answer Yes or No.",
    "splash_rainbow": "Is there a splashing water with rainbow-colored droplets? Answer Yes or No.",
    "single_drop": "Is there exactly one water droplet in the image? Answer Yes or No.",
    "whale_body_rainbow": "Does the whale's skin itself have pink, yellow, green, or purple colors on it, not just a rainbow in the background? Answer Yes or No.",
    "palm_leaves": "Are there palm leaves or tropical plants in the image? Answer Yes or No.",
    "hand_reaching": "Is a hand reaching up toward the sky? Answer Yes or No.",
}

CUT_EXTRA = {
    "S1-C1": ["whale_from_puddle", "whale_body_rainbow", "whale_tail_visible"],
    "S2-C2": ["puddle_reflection"],
    "S5-C1": ["children_running", "girl_adult", "any_teen_adult"],
    "S8-C2": ["hand_reaching"],
    "S12-C1": ["single_drop", "palm_leaves", "hand_child", "drop_rainbow"],
    "S12-C3": ["single_drop", "palm_leaves", "hand_child", "drop_rainbow"],
}


def load_model():
    device = "xpu" if torch.xpu.is_available() else "cpu"
    processor = AutoProcessor.from_pretrained(MODEL_ID)
    model = AutoModelForImageTextToText.from_pretrained(
        MODEL_ID, dtype=torch.bfloat16, low_cpu_mem_usage=True
    )
    model = model.to(device)
    model.eval()
    return processor, model, device


def ask(processor, model, device, image, text, max_new_tokens=80):
    messages = [{
        "role": "user",
        "content": [{"type": "image"}, {"type": "text", "text": text}],
    }]
    prompt = processor.apply_chat_template(messages, add_generation_prompt=True)
    inputs = processor(text=prompt, images=[image], return_tensors="pt").to(device)
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    return processor.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--audit", action="store_true")
    ap.add_argument("--caption-max-tokens", type=int, default=140)
    ap.add_argument("--extras", action="store_true")
    args = ap.parse_args()
    wanted = {x.strip() for x in args.only.split(",") if x.strip()}
    processor, model, device = load_model()
    print(f"model={MODEL_ID} device={device}", flush=True)
    if args.extras:
        manifest = json.load(open(MANIFEST, encoding="utf-8"))
        entries = manifest.get("extra_assets", [])
        ecaps = json.load(open(EXTRA_CAPTIONS, encoding="utf-8")) if os.path.exists(EXTRA_CAPTIONS) else {}
        eaud = json.load(open(EXTRA_AUDIT, encoding="utf-8")) if os.path.exists(EXTRA_AUDIT) else {}
        for entry in entries:
            cid = entry["id"]
            if wanted and cid not in wanted:
                continue
            key = f"{cid}/{entry['filename']}"
            path = entry["path"]
            if not os.path.exists(path):
                continue
            t0 = time.time()
            image = Image.open(path).convert("RGB")
            image.thumbnail((768, 768))
            cap = ask(processor, model, device, image,
                      "Describe this image in detail. Mention the main subject, action, characters, animal, objects, setting, and style.",
                      max_new_tokens=args.caption_max_tokens)
            ecaps[key] = cap
            print(f"{key} CAPTION ({time.time()-t0:.1f}s): {cap}", flush=True)
            if args.audit:
                keys = list(EXTRA_EXPECT.get(cid, [])) + ["extra_people", "bad_accessory"]
                if "whale" in keys:
                    keys += ["rainbow_body", "multiple_whales"]
                if "dragon" in keys:
                    keys += ["dragon_young", "dragon_teal", "dragon_single", "dragon_fullbody"]
                if "girl" in keys:
                    keys += ["girl_long_hair", "girl_wings"]
                if "boy" in keys:
                    keys += ["boy_adult", "boy_shorts"]
                keys += EXTRA_CUT_EXTRA.get(cid, [])
                res = {}
                for q in keys:
                    if q in res:
                        continue
                    res[q] = ask(processor, model, device, image, QUESTIONS[q], max_new_tokens=8)
                eaud[key] = res
                print(f"{key} AUDIT: {res}", flush=True)
            with open(EXTRA_CAPTIONS, "w", encoding="utf-8") as f:
                json.dump(ecaps, f, ensure_ascii=False, indent=2)
            if args.audit:
                with open(EXTRA_AUDIT, "w", encoding="utf-8") as f:
                    json.dump(eaud, f, ensure_ascii=False, indent=2)
        print("DONE", flush=True)
        return
    caps = json.load(open(CAPTIONS, encoding="utf-8")) if os.path.exists(CAPTIONS) else {}
    audits = json.load(open(AUDIT, encoding="utf-8")) if os.path.exists(AUDIT) else {}
    for cid in CUTS:
        if wanted and cid not in wanted:
            continue
        path = os.path.join(CUTS_ROOT, cid, "ref_01.png")
        if not os.path.exists(path):
            continue
        t0 = time.time()
        image = Image.open(path).convert("RGB")
        image.thumbnail((768, 768))
        cap = ask(processor, model, device, image,
                  "Describe this image in detail. Mention the main subject, action, characters, animal, objects, setting, and style.",
                  max_new_tokens=args.caption_max_tokens)
        caps[cid] = cap
        print(f"{cid} CAPTION ({time.time()-t0:.1f}s): {cap}", flush=True)
        if args.audit:
            keys = list(EXPECT.get(cid, [])) + ["extra_people", "bad_accessory"]
            if "whale" in keys:
                keys += ["rainbow_body", "multiple_whales"]
            if "dragon" in keys:
                keys += ["dragon_young", "dragon_teal", "dragon_single", "dragon_fullbody"]
            if "girl" in keys:
                keys += ["girl_long_hair", "girl_wings"]
            if "boy" in keys:
                keys += ["boy_adult", "boy_shorts"]
            keys += CUT_EXTRA.get(cid, [])
            res = {}
            for key in keys:
                if key in res:
                    continue
                ans = ask(processor, model, device, image, QUESTIONS[key], max_new_tokens=8)
                res[key] = ans
            audits[cid] = res
            print(f"{cid} AUDIT: {res}", flush=True)
        with open(CAPTIONS, "w", encoding="utf-8") as f:
            json.dump(caps, f, ensure_ascii=False, indent=2)
        if args.audit:
            with open(AUDIT, "w", encoding="utf-8") as f:
                json.dump(audits, f, ensure_ascii=False, indent=2)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
