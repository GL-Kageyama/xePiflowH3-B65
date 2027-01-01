#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L8 構成検品（2/4）: 完成フィルムの全カットを 1 枚のシートにして VLM に構成レビューさせる（汎用）。

usage:
    python3 scripts/film_review_vlm.py --film results/steamheart_105s_v2.mp4 \
        --edl results/edit_v2/edl_v2.json --out results/review.json --md qa/review.md \
        --model /home/kage/models/Qwen3-VL-8B-Instruct /home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32

入力: 最終 mp4 ＋ EDL（cuts[].start/clip/type）。各カットの「頭から 0.4 秒」のフレームを
      並べたコンタクトシートを作って渡す（時系列: 左上→右下、各セルに #idx と時間を焼く）。
出力: {model: {"review": {...}, "raw": "..."}}
"""
import argparse
import json
import os
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

FONT = os.path.expanduser("~/.local/share/fonts/manga/ZenMaruGothic-Bold.ttf")


def make_sheet(film, cuts, out_path, offset=0.4, cols=6, w=256, h=144):
    tiles = []
    with tempfile.TemporaryDirectory() as td:
        for c in cuts:
            t = c["start"] + offset
            p = os.path.join(td, f"f{c['idx']}.png")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t}", "-i", film,
                            "-frames:v", "1", p], capture_output=True)
            if os.path.exists(p):
                tiles.append((c, Image.open(p).convert("RGB").resize((w, h))))
    rows = (len(tiles) + cols - 1) // cols
    bar = 26
    sheet = Image.new("RGB", (cols * (w + 6) + 6, rows * (h + bar + 6) + 6), (16, 27, 46))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(FONT, 17)
    for i, (c, im) in enumerate(tiles):
        r, col = divmod(i, cols)
        x = 6 + col * (w + 6)
        y = 6 + r * (h + bar + 6)
        sheet.paste(im, (x, y))
        d.text((x + 3, y + h + 3), f"#{c['idx']} {c['start']:.1f}s {c['type'][:1].upper()}",
               font=f, fill=(255, 210, 120))
    sheet.save(out_path)
    return len(tiles), sheet.size


PROMPT = """You are a film editor reviewing the STRUCTURE of a {secs}-second animated short film.
Image 1 shows ALL {n} shots in order (left-to-right, top-to-bottom), each labelled "#shot time tier"
(H = intense, C = calm). Every tile is the FIRST frame of one shot.

Story: at night in a steampunk city, a young thief steals a glowing steam-heart orb from an old inventor,
a flying android girl chases him across the rooftops, he slips and drops the orb, and a street cat takes it.

Review the film's STRUCTURE and answer ONLY JSON:
{{"top_problems": ["...x5"], "missing_beats": ["..."], "repetition": ["..."],
 "clarity_who_what_why": 0-5, "setup_payoff": 0-5, "pacing": 0-5, "ending": 0-5,
 "score": 0-10, "advice": "max 30 words"}}

Rules: be harsh and specific, name shot numbers when relevant.
missing_beats = story beats a viewer expects but the film never shows.
repetition = spots where consecutive shots feel interchangeable."""


def load_vlm(model_id):
    import sys
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor
    if "sdnq" in model_id.lower():
        try:
            import sdnq  # noqa: F401
        except ImportError:
            sys.path.insert(0, "/home/kage/models/sdnq_pkg")
            import sdnq  # noqa: F401
    dev = "xpu" if torch.xpu.is_available() else "cpu"
    proc = AutoProcessor.from_pretrained(model_id)
    model = AutoModelForImageTextToText.from_pretrained(model_id, dtype=torch.bfloat16,
                                                        low_cpu_mem_usage=True).to(dev)
    model.eval()
    return proc, model, dev


def ask(proc, model, dev, images, text, max_new_tokens=800):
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
        s = s.replace("```json", "").replace("```", "")
    a, b = s.find("{"), s.rfind("}")
    if a >= 0 and b > a:
        try:
            return json.loads(s[a:b + 1])
        except Exception:
            return None
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", required=True)
    ap.add_argument("--edl", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", default=None)
    ap.add_argument("--sheet", default=None)
    ap.add_argument("--model", nargs="+", default=["/home/kage/models/Qwen3-VL-8B-Instruct"])
    ap.add_argument("--offset", type=float, default=0.4)
    args = ap.parse_args()
    edl = json.load(open(args.edl, encoding="utf-8"))
    cuts = edl["cuts"]
    secs = int(edl.get("total", 0))
    sheet = args.sheet or os.path.join(os.path.dirname(args.out), "review_sheet.png")
    n, size = make_sheet(args.film, cuts, sheet, args.offset)
    print("sheet", sheet, size, "tiles", n, flush=True)
    res = {}
    for mid in args.model:
        proc, model, dev = load_vlm(mid)
        im = Image.open(sheet).convert("RGB")
        raw = ask(proc, model, dev, [im], PROMPT.format(n=n, secs=secs))
        res[mid] = {"review": parse_json(raw), "raw": raw[:4000]}
        print("###", mid, "\n", raw[:1500], flush=True)
        del model
        try:
            import torch
            torch.xpu.empty_cache()
        except Exception:
            pass
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    json.dump(res, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if args.md:
        L = ["# 全体構造レビュー（L8・VLM）", ""]
        for mid, r in res.items():
            L += [f"## {os.path.basename(mid)}", "", "```json",
                  json.dumps(r["review"], ensure_ascii=False, indent=1), "```", ""]
        os.makedirs(os.path.dirname(args.md) or ".", exist_ok=True)
        open(args.md, "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()

