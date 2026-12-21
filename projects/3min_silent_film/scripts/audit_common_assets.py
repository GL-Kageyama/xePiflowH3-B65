#!/usr/bin/env python3
"""Audit common reference assets with Qwen3-VL-4B-Instruct (same VLM as audit_cut_assets).

Outputs results/common_assets_vlm_audit.json. The per-cut bundle builder uses
this file to verify common character/background/prop coverage as well.
"""
import json
import os
import sys
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import audit_cut_assets as aca  # noqa: E402

ASSETS = os.path.join(PROJECT, "assets")
OUT = os.path.join(PROJECT, "results", "common_assets_vlm_audit.json")

COMMON_AUDIT = {
    "characters/whale_main.png": ["whale", "rainbow_body", "whale_tail_visible", "multiple_whales"],
    "characters/c01_girl_watercolor.png": ["girl", "girl_long_hair", "girl_wings"],
    "characters/c02_boy_watercolor.png": ["boy", "boy_shorts", "boy_adult"],
    "characters/c10_dragon_watercolor.png": ["dragon", "dragon_young", "dragon_teal", "dragon_single", "dragon_fullbody"],
    "props/prop1_rainbow_drop.png": ["single_drop", "drop_rainbow"],
}


def main():
    processor, model, device = aca.load_model()
    out = {}
    for rel, keys in COMMON_AUDIT.items():
        path = os.path.join(ASSETS, rel)
        if not os.path.exists(path):
            print("MISSING", rel)
            continue
        image = Image.open(path).convert("RGB")
        image.thumbnail((768, 768))
        res = {}
        for key in keys:
            t0 = time.time()
            ans = aca.ask(processor, model, device, image, aca.QUESTIONS[key], max_new_tokens=8)
            res[key] = ans
            print(f"{rel} {key} -> {ans} ({time.time()-t0:.1f}s)", flush=True)
        out[rel] = res
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
