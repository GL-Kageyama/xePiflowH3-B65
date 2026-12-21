#!/usr/bin/env python3
"""Evaluate all historical and current cut reference candidates with Qwen3-VL.

Collects unique images from /tmp/cuts_before_* backups and assets/cuts, then
applies a consistent audit set (characters, age, consistency, cut actions).
Current adopted refs reuse existing captions/audits; missing questions are asked.

Output: results/ref_candidate_eval.json
"""
import collections
import glob
import hashlib
import json
import os
import sys
import time

import torch
from PIL import Image
from transformers import AutoProcessor, AutoModelForImageTextToText

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import audit_cut_assets as aca  # noqa: E402

MODEL = "/home/kage/models/Qwen3-VL-4B-Instruct"
ASSETS = os.path.join(PROJECT, "assets", "cuts")
OUT = os.path.join(PROJECT, "results", "ref_candidate_eval.json")
CAPTIONS = os.path.join(PROJECT, "results", "cut_assets_vlm_captions.json")
AUDIT = os.path.join(PROJECT, "results", "cut_assets_vlm_audit.json")
EXTRA_CAPTIONS = os.path.join(PROJECT, "results", "cut_extra_assets_vlm_captions.json")
EXTRA_AUDIT = os.path.join(PROJECT, "results", "cut_extra_assets_vlm_audit.json")

BASE_QUESTIONS = [
    "girl", "boy", "dragon", "whale", "extra_people", "bad_accessory",
    "girl_long_hair", "girl_wings", "boy_adult", "boy_shorts",
    "girl_adult", "any_teen_adult",
    "dragon_young", "dragon_teal", "dragon_single", "dragon_fullbody",
    "rainbow_body", "multiple_whales",
]
CUT_ACTIONS = {
    "S1-C1": ["whale_from_puddle", "whale_tail_visible", "whale_body_rainbow"],
    "S1-C2": ["eye_closeup", "whale_reflection"],
    "S2-C1": ["girl_crouching", "reaching_water"],
    "S2-C2": ["puddle_reflection", "whale_tail_visible"],
    "S3-C1": ["boy_running", "children_running"],
    "S3-C2": ["boy_pointing"],
    "S4-C1": ["children_running"],
    "S5-C1": ["children_running"],
    "S5-C2": ["looking_up"],
    "S6-C1": ["dragon_peeking"],
    "S7-C1": ["boy_pointing"],
    "S8-C2": ["hand_reaching", "girl_hand_forward"],
    "S9-C3": ["dragon_on_ground"],
    "S11-C2": ["light_particle"],
    "S12-C1": ["single_drop", "hand_child", "drop_rainbow", "palm_leaves"],
    "S12-C2": ["single_drop", "drop_rainbow", "palm_leaves"],
    "S12-C3": ["single_drop", "hand_child", "drop_rainbow", "palm_leaves", "puddle_reflection"],
}
AGES_Q = "Give approximate apparent ages for any girl or boy in the image (for example: girl 10-12, boy 10-12). Be brief."
CAP_Q = "Describe this image in detail. Mention the main subject, action, characters, animal, objects, setting, and style."
def main():
    device = "xpu" if torch.xpu.is_available() else "cpu"
    processor = AutoProcessor.from_pretrained(MODEL)
    model = AutoModelForImageTextToText.from_pretrained(
        MODEL, dtype=torch.bfloat16, low_cpu_mem_usage=True
    ).to(device)
    model.eval()

    def ask(image, text, max_new_tokens=12):
        messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": text}]}]
        prompt = processor.apply_chat_template(messages, add_generation_prompt=True)
        inputs = processor(text=prompt, images=[image], return_tensors="pt").to(device)
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        return processor.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()

    roots = sorted(glob.glob("/tmp/cuts_before_*")) + [ASSETS]
    pool = collections.defaultdict(dict)
    for root in roots:
        for cid in sorted(os.listdir(root)):
            d = os.path.join(root, cid)
            if not os.path.isdir(d):
                continue
            for p in sorted(glob.glob(os.path.join(d, "ref_*.png"))):
                h = hashlib.sha256(open(p, "rb").read()).hexdigest()
                if h not in pool[cid]:
                    pool[cid][h] = {"sha256": h, "sources": [], "files": []}
                pool[cid][h]["sources"].append(root)
                pool[cid][h]["files"].append(os.path.relpath(p, root))

    current_manifest = json.load(open(os.path.join(PROJECT, "results", "cut_assets_manifest.json"), encoding="utf-8"))
    current_by_hash = {}
    for r in current_manifest["cuts"]:
        h = hashlib.sha256(open(r["path"], "rb").read()).hexdigest()
        current_by_hash[h] = ("cut", r["id"], "ref_01.png")
    for r in current_manifest["extra_assets"]:
        h = hashlib.sha256(open(r["path"], "rb").read()).hexdigest()
        current_by_hash[h] = ("extra", r["id"], r["filename"])

    caps = json.load(open(CAPTIONS, encoding="utf-8")) if os.path.exists(CAPTIONS) else {}
    auds = json.load(open(AUDIT, encoding="utf-8")) if os.path.exists(AUDIT) else {}
    ecaps = json.load(open(EXTRA_CAPTIONS, encoding="utf-8")) if os.path.exists(EXTRA_CAPTIONS) else {}
    eauds = json.load(open(EXTRA_AUDIT, encoding="utf-8")) if os.path.exists(EXTRA_AUDIT) else {}

    out = {}
    total = sum(len(v) for v in pool.values())
    idx = 0
    for cid in sorted(pool):
        for h, info in pool[cid].items():
            idx += 1
            kind_info = current_by_hash.get(h)
            is_current = kind_info is not None
            if is_current:
                kind, cid2, fname = kind_info
                if kind == "cut":
                    cap = caps.get(cid2, "")
                    aud = dict(auds.get(cid2, {}))
                else:
                    key = f"{cid2}/{fname}"
                    cap = ecaps.get(key, "")
                    aud = dict(eauds.get(key, {}))
            else:
                cap = ""
                aud = {}
            if is_current:
                path = os.path.join(ASSETS, cid, fname)
            else:
                path = os.path.join(info["sources"][0], info["files"][0])
            needed = list(dict.fromkeys(BASE_QUESTIONS + CUT_ACTIONS.get(cid, [])))
            missing_q = [q for q in needed if q not in aud]
            need_cap = not cap
            need_ages = "ages" not in aud
            if not need_cap and not missing_q and not need_ages:
                out[f"{cid}/{h[:12]}"] = {
                    "cut": cid, "sha256": h, "is_current": is_current,
                    "sources": info["sources"], "files": info["files"],
                    "caption": cap, "audit": aud,
                }
                continue
            img = Image.open(path).convert("RGB")
            img.thumbnail((768, 768))
            t0 = time.time()
            if need_cap:
                cap = ask(img, CAP_Q, 120)
            if need_ages:
                aud["ages"] = ask(img, AGES_Q, 50)
            for q in missing_q:
                aud[q] = ask(img, aca.QUESTIONS[q], 8)
            out[f"{cid}/{h[:12]}"] = {
                "cut": cid, "sha256": h, "is_current": is_current,
                "sources": info["sources"], "files": info["files"],
                "caption": cap, "audit": aud,
            }
            print(f"{idx}/{total} {cid}/{h[:12]} current={is_current} missing_q={len(missing_q)} cap={need_cap} ({time.time()-t0:.1f}s)", flush=True)
            if idx % 5 == 0:
                with open(OUT, "w", encoding="utf-8") as f:
                    json.dump(out, f, ensure_ascii=False, indent=2)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("wrote", OUT, "candidates", len(out), flush=True)


if __name__ == "__main__":
    main()
