#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""STEAM HEART の VLM 採点（Qwen3-VL・絶対評価のみ／ペア比較は使わない）。

usage:
    python3 scripts/vlm_sp.py <name> [<name> ...]
    python3 scripts/vlm_sp.py --all

入力: qa/strips/<name>.png（eval_sp.py が作る 4 フレームの進行シート）＋ prompts/.../sp_manifest.json
出力: results/vlm/<name>.json ／ results/vlm/sp_vlm.json
※ VLM は H3 を止めてから実行（VRAM 競合回避）
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, "/home/kage/xePiflowH3-B65/projects/3min_silent_film/scripts")
import vlm_audit as va  # noqa: E402
from PIL import Image  # noqa: E402

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STRIPS = os.path.join(PROJ, "qa", "strips")
VLM_OUT = os.path.join(PROJ, "results", "vlm")
MAN = os.path.join(PROJ, "prompts", "steampunk_parkour", "sp_manifest.json")

ELEM_TEXT = {"1": "two-stage camera (scale change)", "2": "a new element appears in frame",
             "3": "reaction acting", "4": "foreground layer", "5": "insert / eyeline",
             "6": "continuation from previous cut"}

PROMPT = """You are a strict reviewer for a short animated film (steampunk parkour, 2D anime style, night city).
Image 1 is a 4-frame progression strip of ONE generated clip (chronological: top-left t=0.1s, top-right t=1.6s,
bottom-left t=3.2s, bottom-right t=4.8s).

Expected content: {desc}
Expected directing elements: {elems}
{dialogue}

Judge and answer ONLY this JSON (no prose):
{{"who_ok": true/false, "action_ok": true/false, "place_ok": true/false, "camera_ok": true/false,
 "style_integrity": 0-5, "anatomy_ok": true/false, "artifacts": true/false, "blended": true/false,
 "extra_subjects": true/false, "appeal": 0-5, "scale_change": true/false, "new_element": true/false,
 "reaction": true/false, "verdict": "pass"|"retry"|"fix"|"fallback", "notes": "max 20 words"}}

Rules:
- who_ok: the correct character(s) appear (thief with red scarf / old inventor with white mustache / white android
  girl with glowing wings / black-and-white cat / brass orb).
- action_ok: the described single action is clearly performed across the strip.
- place_ok: verdigris-green copper roofs / vapor lamps (amber glass globes) / sea of white steam / brick / chimney
  consistent with the description; no gear wheels.
- camera_ok: the described camera behaviour is visible (wide->close, push-in, snap zoom, tilt, tracking).
- anatomy_ok: no extra limbs, no melting bodies, no duplicated heads.
- artifacts: garbled text, ghosting, flicker, or missing body parts.
- blended: character dissolves into the background (undefined silhouette).
- appeal: 0-5 (0 flat, 5 strong cinematic frame). scale_change: subject size changes clearly across the strip.
- verdict: pass only if who/action/place are ok and anatomy_ok and no artifacts and appeal>=3; retry if random
  breakage (new seed may fix); fix if the prompt/description mismatch; fallback if this cut seems impossible."""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--model", default=None)
    args = ap.parse_args()
    man = json.load(open(MAN, encoding="utf-8"))
    by = {c["name"]: c for c in man["cuts"]}
    names = list(args.names)
    if args.all:
        names = sorted(os.path.basename(p).replace(".png", "")
                       for p in os.listdir(STRIPS) if p.endswith(".png"))
    names = [n for n in dict.fromkeys(names) if n in by]
    os.makedirs(VLM_OUT, exist_ok=True)
    proc, model, dev = va.load_vlm(args.model)
    print("VLM loaded", dev, flush=True)
    agg = {}
    for n in names:
        sp = os.path.join(STRIPS, f"{n}.png")
        if not os.path.exists(sp):
            print("MISSING STRIP", n, flush=True)
            continue
        c = by[n]
        el = ", ".join(ELEM_TEXT[d.strip().lstrip("D")]
                       for d in c["elems"].split(",") if d.strip())
        dlg = "There is a spoken line in this clip." if c["dialogue"] else "No dialogue in this clip."
        im = Image.open(sp).convert("RGB")
        t0 = time.time()
        raw = va.ask(proc, model, dev, [im],
                     PROMPT.format(desc=c["note"], elems=el, dialogue=dlg), max_new_tokens=320)
        p = va.parse_json(raw) or {"raw": raw[:400]}
        p["_sec"] = round(time.time() - t0, 1)
        agg[n] = p
        with open(os.path.join(VLM_OUT, f"{n}.json"), "w", encoding="utf-8") as f:
            json.dump(p, f, ensure_ascii=False, indent=1)
        print(n, json.dumps(p, ensure_ascii=False)[:300], flush=True)
    with open(os.path.join(VLM_OUT, "sp_vlm.json"), "w", encoding="utf-8") as f:
        json.dump(agg, f, ensure_ascii=False, indent=1)
    print("scored", len(agg))


if __name__ == "__main__":
    main()
