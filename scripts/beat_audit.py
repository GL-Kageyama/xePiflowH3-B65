#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L8 構成検品（1/4）: 各カットのビート/キャラ/小物/カメラ/切迫度を VLM でラベル付け（汎用）。

usage:
    python3 scripts/beat_audit.py --strips qa/strips --names a b c --out results/beat.json
    python3 scripts/beat_audit.py --strips qa/strips --all --out results/beat.json --md qa/beat.md

出力: {name: {"characters": [...], "orb_visible": bool, "action": "...", "camera": "...",
              "urgency": 0-5, "notes": "..."}}
※ VLM は H3/ComfyUI を停止してから。
"""
import argparse
import json
import os
import re

CHARS = ["zeff", "dr_puffington", "lyra", "candela", "none"]

PROMPT = """You are labelling ONE cut of a short animated film for a STRUCTURE audit.
Image 1: 4 frames of this cut (chronological: top-left -> top-right -> bottom-left -> bottom-right).

Answer ONLY JSON:
{{"characters": ["zeff"|"dr_puffington"|"lyra"|"candela"|"none", ...],
 "orb_visible": true/false,
 "action": "3-8 words (what happens)",
 "camera": "static"|"slow-push-in"|"push-in"|"snap-zoom"|"tilt"|"tracking"|"whip",
 "urgency": 0-5,
 "notes": "max 12 words"}}

Rules:
- characters: only list who is VISIBLE in this cut (multiple allowed). Use "none" if no character is visible
  (e.g. empty city view or an object-only shot).
- orb_visible: the glowing brass orb (steam heart) is visible.
- urgency: how urgent / tense the shot feels (0 = calm still, 5 = maximum action).
- action: the single main action in plain words."""


def load_vlm(model_id):
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor
    dev = "xpu" if torch.xpu.is_available() else "cpu"
    proc = AutoProcessor.from_pretrained(model_id)
    model = AutoModelForImageTextToText.from_pretrained(model_id, dtype=torch.bfloat16,
                                                        low_cpu_mem_usage=True).to(dev)
    model.eval()
    return proc, model, dev


def ask(proc, model, dev, images, text, max_new_tokens=220):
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
    ap.add_argument("--strips", required=True)
    ap.add_argument("--names", nargs="*", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", default=None)
    ap.add_argument("--model", default="/home/kage/models/Qwen3-VL-8B-Instruct")
    args = ap.parse_args()
    from PIL import Image
    names = list(args.names)
    if args.all:
        names = sorted(f[:-4] for f in os.listdir(args.strips) if f.endswith(".png"))
    proc, model, dev = load_vlm(args.model)
    print("VLM loaded", dev, flush=True)
    out = {}
    for n in names:
        p = os.path.join(args.strips, f"{n}.png")
        if not os.path.exists(p):
            print("MISSING", n, flush=True)
            continue
        im = Image.open(p).convert("RGB")
        r = parse_json(ask(proc, model, dev, [im], PROMPT)) or {}
        out[n] = r
        print(n, json.dumps(r, ensure_ascii=False)[:170], flush=True)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if args.md:
        L = ["# ビート/キャラ ラベル（L8）", "", "| 素材 | キャラ | orb | 行動 | カメラ | 切迫度 | メモ |",
             "|---|---|---|---|---|---:|---|"]
        for n, r in out.items():
            L.append(f"| `{n}` | {', '.join(r.get('characters') or [])} | {r.get('orb_visible')} | "
                     f"{r.get('action')} | {r.get('camera')} | {r.get('urgency')} | {r.get('notes')} |")
        os.makedirs(os.path.dirname(args.md) or ".", exist_ok=True)
        open(args.md, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("labelled", len(out))


if __name__ == "__main__":
    main()
