#!/usr/bin/env python3
"""Check apparent age of human characters in cut reference assets with Qwen3-VL-4B-Instruct.

Outputs:
  results/age_check_qwen3vl.json   (teen/adult yes/no + approximate ages)
  results/age_class_qwen3vl.json   (children / teenagers / adults / not applicable)
"""
import json
import time

import torch
from PIL import Image
from transformers import AutoProcessor, AutoModelForImageTextToText

HERE = __import__("os").path.dirname(__import__("os").path.abspath(__file__))
PROJECT = __import__("os").path.dirname(HERE)
MODEL = "/home/kage/models/Qwen3-VL-4B-Instruct"
MANIFEST = PROJECT + "/results/cut_assets_manifest.json"
OUT_CHECK = PROJECT + "/results/age_check_qwen3vl.json"
OUT_CLASS = PROJECT + "/results/age_class_qwen3vl.json"


def main():
    device = "xpu" if torch.xpu.is_available() else "cpu"
    processor = AutoProcessor.from_pretrained(MODEL)
    model = AutoModelForImageTextToText.from_pretrained(
        MODEL, dtype=torch.bfloat16, low_cpu_mem_usage=True
    ).to(device)
    model.eval()

    def ask(image, text, max_new_tokens=60):
        messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": text}]}]
        prompt = processor.apply_chat_template(messages, add_generation_prompt=True)
        inputs = processor(text=prompt, images=[image], return_tensors="pt").to(device)
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        return processor.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()

    m = json.load(open(MANIFEST, encoding="utf-8"))
    items = []
    for r in m["cuts"]:
        items.append((r["id"] + "/ref_01.png", r["path"]))
    for r in m["extra_assets"]:
        items.append((r["id"] + "/" + r["filename"], r["path"]))
    for name in [
        "characters/c01_girl_watercolor.png",
        "characters/c02_boy_watercolor.png",
        "characters/c10_dragon_watercolor.png",
    ]:
        items.append((name, PROJECT + "/assets/" + name))

    q1 = "Does this image show any human character who looks like a teenager or adult rather than a child around 10-12 years old? Answer Yes or No."
    q2 = "Give approximate apparent ages for any girl or boy in the image (for example: girl 10-12, boy 10-12). Be brief."
    q3 = "If there are two children in this image, do they look like children (around 10-12), teenagers, or adults? Answer with one word or 'not applicable'."
    check = {}
    cls = {}
    for key, path in items:
        img = Image.open(path).convert("RGB")
        img.thumbnail((768, 768))
        t0 = time.time()
        a1 = ask(img, q1, 8)
        a2 = ask(img, q2, 50)
        a3 = ask(img, q3, 12)
        check[key] = {"teen_or_adult": a1, "ages": a2}
        cls[key] = a3
        print(f"{key} | {a1} | {a2} | {a3} ({time.time()-t0:.1f}s)", flush=True)
    with open(OUT_CHECK, "w", encoding="utf-8") as f:
        json.dump(check, f, ensure_ascii=False, indent=2)
    with open(OUT_CLASS, "w", encoding="utf-8") as f:
        json.dump(cls, f, ensure_ascii=False, indent=2)
    print("wrote", OUT_CHECK)
    print("wrote", OUT_CLASS)


if __name__ == "__main__":
    main()
