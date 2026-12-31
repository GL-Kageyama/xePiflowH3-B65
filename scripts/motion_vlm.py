#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""高速モーション検品 L3：VLM による動きの判定（汎用・作品非依存）。

usage:
    python3 scripts/motion_vlm.py --sheets qa/motion --names sp06_vault sp13_roll \
        --desc-json desc.json --out results/motion/vlm.json
    python3 scripts/motion_vlm.py --sheets qa/motion --all --out results/motion/vlm.json

desc.json: {"<name>": {"desc": "何の動きか", "direction": "left to right", "dialogue": false}}
入力シート: <sheets>/<name>_dense.png（12 コマ・3 列 × 4 行・左上→右下の時系列）
出力: --out に JSON（{name: {mc, sb, sg, dir_ok, one_action, verdict, notes}}）
※ VLM は H3/ComfyUI を停止してから実行（VRAM 競合回避）。ペア比較はしない（位置バイアス）。
"""
import argparse
import json
import os
import re

PROMPT = """You are a strict motion reviewer for a short animated clip (2D anime style).
Image 1 is a DENSE 12-frame progression sheet of ONE clip: 3 columns x 4 rows, chronological
(left-to-right, then top-to-bottom); each tile is labelled with its frame number and time in seconds.

Clip description: {desc}
Expected screen direction: {direction}

Judge the MOTION itself (not just the stills) and answer ONLY this JSON:
{{"mc": 0-5, "sb": 0-5, "sg": 0-5, "dir_ok": true/false, "one_action": true/false,
 "verdict": "pass"|"retry"|"fallback", "notes": "max 20 words"}}

Definitions:
- mc (motion correctness): the described action is performed correctly and reads clearly
  (5 = clean; 0-1 = wrong/missing action).
- sb (structure breakage): extra/merging limbs, melted torso, duplicated head, warped body
  (0 = none, 5 = severe).
- sg (smear / ghosting): double images, smeared or trailing silhouettes, motion blur artifacts
  that destroy the outline (0 = none, 5 = severe).
- dir_ok: the subject moves in the expected screen direction and does not flip/mirror.
- one_action: exactly one action completes within the clip (no start-stop-restart, no teleport).
- verdict: pass only if mc>=3 and sb<=1 and sg<=1 and dir_ok and one_action;
  retry if the problem looks random (a new seed may fix it);
  fallback if this motion seems too hard for the model."""


def load_vlm(model_id):
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor
    dev = "xpu" if torch.xpu.is_available() else "cpu"
    proc = AutoProcessor.from_pretrained(model_id)
    model = AutoModelForImageTextToText.from_pretrained(model_id, dtype=torch.bfloat16,
                                                        low_cpu_mem_usage=True).to(dev)
    model.eval()
    return proc, model, dev


def ask(proc, model, dev, images, text, max_new_tokens=300):
    import torch
    content = [{"type": "image"} for _ in images] + [{"type": "text", "text": text}]
    msgs = [{"role": "user", "content": content}]
    prompt = proc.apply_chat_template(msgs, add_generation_prompt=True)
    inputs = proc(text=prompt, images=images, return_tensors="pt").to(dev)
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    return proc.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()


def parse_json(raw):
    s = raw.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    try:
        return json.loads(s)
    except Exception:
        a, b = s.find("{"), s.rfind("}")
        if a >= 0 and b > a:
            try:
                return json.loads(s[a:b + 1])
            except Exception:
                return None
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheets", required=True)
    ap.add_argument("--names", nargs="*", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--desc-json", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="/home/kage/models/Qwen3-VL-8B-Instruct")
    args = ap.parse_args()
    from PIL import Image
    names = list(args.names)
    if args.all:
        names = sorted(f[:-len("_dense.png")] for f in os.listdir(args.sheets)
                       if f.endswith("_dense.png"))
    descs = {}
    if args.desc_json:
        descs = json.load(open(args.desc_json, encoding="utf-8"))
    proc, model, dev = load_vlm(args.model)
    print("VLM loaded", dev, flush=True)
    out = {}
    for n in names:
        p = os.path.join(args.sheets, f"{n}_dense.png")
        if not os.path.exists(p):
            print("MISSING", n, flush=True)
            continue
        d = descs.get(n, {})
        im = Image.open(p).convert("RGB")
        raw = ask(proc, model, dev, [im],
                  PROMPT.format(desc=d.get("desc", n), direction=d.get("direction", "left to right")))
        r = parse_json(raw) or {"raw": raw[:300]}
        out[n] = r
        print(n, json.dumps(r, ensure_ascii=False)[:220], flush=True)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("scored", len(out))


if __name__ == "__main__":
    main()
