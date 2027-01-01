#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v5 選別シート: 14 シーン × 3 パターンを横並び比較する。

usage: python3 scripts/build_v5_catalog.py
出力: qa/catalog_v5/index.md, qa/catalog_v5/sheet_csNN.jpg（各シーン 3 パターン横並び）
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = os.path.join(PROJ, "prompts", "steampunk_parkour_v5", "catalog_v5.json")
MOT = os.path.join(PROJ, "results", "motion")
AUD = os.path.join(PROJ, "results", "v5_audit.json")
STRIPS = os.path.join(PROJ, "qa", "strips")
OUT = os.path.join(PROJ, "qa", "catalog_v5")
FONT = os.path.expanduser("~/.local/share/fonts/manga/ZenMaruGothic-Bold.ttf")


def load(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def verdict(a):
    if not a or a.get("extreme") is None:
        return "?"
    art = a.get("artifacts") or 0
    mt = a.get("match_reference") or 5
    sm = a.get("smear") or 0
    if art >= 3 or mt <= 2:
        return "NG"
    if art >= 2 or sm >= 4 or mt <= 3:
        return "CHECK"
    return "OK"


def scene_sheet(items, aud, mot, path):
    n = len(items)
    tw, th = 420, 236
    W, H = n * (tw + 8) + 8, th + 74 + 30
    im = Image.new("RGB", (W, H), (10, 15, 24))
    d = ImageDraw.Draw(im)
    try:
        f1 = ImageFont.truetype(FONT, 18)
        f2 = ImageFont.truetype(FONT, 13)
    except Exception:
        f1 = f2 = ImageFont.load_default()
    d.text((8, 6), f"{items[0]['scene']} — {items[0]['note'].split('（')[0]}", fill=(255, 214, 140), font=f1)
    for i, it in enumerate(items):
        x = 8 + i * (tw + 8)
        sp = os.path.join(STRIPS, it["name"] + ".png")
        if os.path.exists(sp):
            im.paste(Image.open(sp).convert("RGB").resize((tw, th)), (x, 30))
        a = aud.get(it["name"]) or {}
        m = mot.get(it["name"]) or {}
        v = verdict(a)
        col = {"OK": (120, 255, 160), "CHECK": (255, 220, 120), "NG": (255, 120, 120)}.get(v, (170, 180, 190))
        y = 30 + th
        d.rectangle([x, y, x + tw - 1, y + 70], fill=(7, 11, 18))
        d.text((x + 4, y + 2), f"{it['name']}  {it['seconds']}s  [{v}]  {it['xvoc']}", fill=col, font=f2)
        d.text((x + 4, y + 22), f"{it['note']}", fill=(220, 226, 235), font=f2)
        d.text((x + 4, y + 42), f"extreme {a.get('extreme')}  drama {a.get('drama')}  "
                               f"match {a.get('match_reference')}  art {a.get('artifacts')}  "
                               f"E {(m.get('motion_energy_mean') or 0):.4f}",
               fill=(190, 200, 212), font=f2)
    im.convert("RGB").save(path.replace(".png", ".jpg"), quality=80)
    return path.replace(".png", ".jpg")


def main():
    cat = load(CAT)["items"]
    aud = load(AUD, {}) or {}
    mot = {it["name"]: (load(os.path.join(MOT, it["name"] + ".json"), {}) or {}) for it in cat}
    os.makedirs(OUT, exist_ok=True)
    scenes = {}
    for it in cat:
        scenes.setdefault(it["scene"], []).append(it)
    L = ["# v5 選別シート — AI動画でしか実現できない極端な演出（14 シーン × 3 パターン = 42 本）", "",
         "- 尺: A/B = 8.7 秒（209f）／C = 11.5 秒（277f）・`cs13_c` は 12.25 秒（294f）",
         "- 判定: OK / CHECK / NG（NG = 破綻 ≥3 or 参照一致 ≤2）",
         "- 指標: **extreme**（指定した演出語彙が効いているか 0–5）／drama／match／art（破綻）／E（動きの量）",
         "- 各シーンのシート: `qa/catalog_v5/sheet_cs##.jpg`（3 パターン横並び）", ""]
    for sid in sorted(scenes):
        items = scenes[sid]
        jpg = scene_sheet(items, aud, mot, os.path.join(OUT, f"sheet_{sid}.png"))
        L += [f"## {sid} — {items[0]['note'].split('（')[0]}", "",
              f"![{sid}]({os.path.basename(jpg)})", "",
              "| カット | 尺 | 演出語彙 | 内容 | extreme | drama | 一致 | 破綻 | にじみ | energy | 判定 |",
              "|---|---:|---|---|---:|---:|---:|---:|---:|---:|---|"]
        for it in items:
            a = aud.get(it["name"]) or {}
            m = mot.get(it["name"]) or {}
            L.append(f"| `{it['name']}` | {it['seconds']}s | {it['xvoc']} | {it['note']} | {a.get('extreme')} | "
                     f"{a.get('drama')} | {a.get('match_reference')} | {a.get('artifacts')} | {a.get('smear')} | "
                     f"{(m.get('motion_energy_mean') or 0):.4f} | **{verdict(a)}** |")
        L.append("")
    open(os.path.join(OUT, "index.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    nv = {"OK": 0, "CHECK": 0, "NG": 0, "?": 0}
    for it in cat:
        nv[verdict(aud.get(it["name"]))] += 1
    ex = [aud[it["name"]].get("extreme") for it in cat if aud.get(it["name"], {}).get("extreme") is not None]
    print("catalog:", len(cat), nv, "extreme mean",
          round(sum(ex) / len(ex), 2) if ex else None, "n", len(ex))


if __name__ == "__main__":
    main()
