#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5 感情検品（汎用・作品非依存）：各カットの感情ラベルを VLM で判定する。

usage:
    python3 scripts/emotion_vlm.py --strips qa/strips --all --out results/emotion.json --md qa/emotion.md
    python3 scripts/emotion_vlm.py --strips qa/strips --names sp33_dr_pride --out /tmp/e.json

入力: qa/strips/<name>.png（4 コマの進行シート）。VLM は H3/ComfyUI を停止してから。
出力: {"<name>": {"emotion": "...", "intensity": 0-5, "readable": 0-5, "notes": "..."}}
"""
import argparse
import json
import os
import re

LABELS = ["cocky", "panic", "sheepish", "defeated_acceptance", "pride_affection", "anger",
          "curiosity", "puzzled", "contentment", "determination", "neutral"]

PROMPT = """You are reviewing 4 frames (chronological, top-left to bottom-right) of ONE cut from a short animated film.
Look at the character's FACE and BODY LANGUAGE and choose the best emotion label for the cut.

Allowed labels: {labels}

Answer ONLY JSON:
{{"emotion": "<one label from the list>", "intensity": 0-5, "readable": 0-5,
 "character": "who is expressing it", "notes": "max 15 words"}}

- intensity: how strongly the emotion is expressed (0 = none, 5 = very strong).
- readable: can a viewer tell the emotion without any sound or dialogue (0 = not at all, 5 = obvious)?
- If the cut has no character (or only an object), use "neutral" and intensity 0."""


def load_vlm(model_id):
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor
    dev = "xpu" if torch.xpu.is_available() else "cpu"
    proc = AutoProcessor.from_pretrained(model_id)
    model = AutoModelForImageTextToText.from_pretrained(model_id, dtype=torch.bfloat16,
                                                        low_cpu_mem_usage=True).to(dev)
    model.eval()
    return proc, model, dev


def ask(proc, model, dev, images, text, max_new_tokens=200):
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
        raw = ask(proc, model, dev, [im], PROMPT.format(labels=", ".join(LABELS)))
        r = parse_json(raw) or {"raw": raw[:200]}
        out[n] = r
        print(n, json.dumps(r, ensure_ascii=False)[:160], flush=True)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if args.md:
        L = ["# 感情検品（L5）", "", "| 素材 | 感情 | 強度 | 可読性 | 誰 | メモ |", "|---|---|---:|---:|---|---|"]
        for n, r in out.items():
            L.append(f"| `{n}` | {r.get('emotion')} | {r.get('intensity')} | {r.get('readable')} | "
                     f"{r.get('character')} | {r.get('notes')} |")
        os.makedirs(os.path.dirname(args.md) or ".", exist_ok=True)
        open(args.md, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("scored", len(out))


if __name__ == "__main__":
    main()
