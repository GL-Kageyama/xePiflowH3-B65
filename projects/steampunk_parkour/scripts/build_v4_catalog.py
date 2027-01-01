#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4 カタログの選別シート（人間が使えるカットを選ぶための 1 画面）を作る。

usage: python3 scripts/build_v4_catalog.py
入力: prompts/steampunk_parkour_v4/catalog_v4.json, results/motion/<name>.json, results/v4_audit.json
出力: qa/catalog/index.md, qa/catalog/{duel,p1,p2,p3}.png
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = os.path.join(PROJ, "prompts", "steampunk_parkour_v4", "catalog_v4.json")
MOT = os.path.join(PROJ, "results", "motion")
AUD = os.path.join(PROJ, "results", "v4_audit.json")
STRIPS = os.path.join(PROJ, "qa", "strips")
OUT = os.path.join(PROJ, "qa", "catalog")
FONT = os.path.expanduser("~/.local/share/fonts/manga/ZenMaruGothic-Bold.ttf")


def load(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def verdict(a, it=None):
    """a = VLM 採点。人物が写らない B-roll は match を判定に使わない。"""
    if not a or a.get("match_reference") is None:
        return "?"
    chars = (a.get("characters") or [])
    broll = (len(chars) == 0) or (it is not None and not any(r.startswith("ref_") for r in it.get("refs", [])))
    art = a.get("artifacts") or 0
    sm = a.get("smear") or 0
    mt = a.get("match_reference") or 5
    if art >= 4 or (not broll and mt <= 2):
        return "NG"
    if art >= 3 or sm >= 4 or (not broll and mt <= 3):
        return "CHECK"
    return "OK"


def sheet(items, aud, mot, out_png, title, cols=3, tw=384, th=216):
    rows = (len(items) + cols - 1) // cols
    W, H = cols * (tw + 8) + 8, rows * (th + 40) + 34
    im = Image.new("RGB", (W, H), (12, 18, 28))
    d = ImageDraw.Draw(im)
    try:
        f1 = ImageFont.truetype(FONT, 15)
        f2 = ImageFont.truetype(FONT, 12)
    except Exception:
        f1 = f2 = ImageFont.load_default()
    d.text((10, 8), title, fill=(255, 214, 140), font=f1)
    for i, it in enumerate(items):
        n = it["name"]
        sp = os.path.join(STRIPS, n + ".png")
        x = 8 + (i % cols) * (tw + 8)
        y = 34 + (i // cols) * (th + 40)
        if os.path.exists(sp):
            s = Image.open(sp).convert("RGB").resize((tw, th))
            im.paste(s, (x, y))
        a = aud.get(n) or {}
        m = mot.get(n) or {}
        v = verdict(a, it)
        col = {"OK": (120, 255, 160), "CHECK": (255, 220, 120), "NG": (255, 120, 120)}.get(v, (170, 180, 190))
        d.rectangle([x, y + th, x + tw - 1, y + th + 36], fill=(8, 12, 20))
        d.text((x + 4, y + th + 2), f"{n}  {it['frames']}f/{it['seconds']}s  [{v}]", fill=col, font=f2)
        d.text((x + 4, y + th + 18),
               f"match {a.get('match_reference')} art {a.get('artifacts')} smear {a.get('smear')} "
               f"drama {a.get('drama')} E {m.get('motion_energy_mean', m.get('energy'))}", fill=(200, 210, 220), font=f2)
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    im.save(out_png)
    jp = out_png.replace(".png", ".jpg")
    w0, h0 = im.size
    im.convert("RGB").resize((1400, int(h0 * 1400 / w0))).save(jp, quality=78)
    return jp


def main():
    cat = load(CAT)["items"]
    aud = load(AUD, {}) or {}
    mot = {}
    for it in cat:
        mot[it["name"]] = load(os.path.join(MOT, it["name"] + ".json"), {}) or {}
    os.makedirs(OUT, exist_ok=True)
    lines = ["# v4 カタログ — 選別シート（人間が使えるカットを選ぶ）", "",
             "- 生成: `prompts/steampunk_parkour_v4/catalog_v4.json`（60 本）＋ v3 の 38 本（P0）",
             "- 判定: OK / CHECK / NG（NG = 破綻 ≥4 or 参照一致 ≤2）",
             "- サムネ: `qa/strips/<name>.png`（4 コマ）／グループ別シート: `qa/catalog/{duel,p1,p2,p3}.png`", ""]
    order = [("duel", "対決（逃走者×追跡者）"), ("p1", "P1 別演出"), ("p2", "P2 長尺"), ("p3", "P3 新機軸")]
    for grp, gname in order:
        items = [x for x in cat if x["group"] == grp]
        if not items:
            continue
        png = sheet(items, aud, mot, os.path.join(OUT, grp + ".png"),
                    f"{gname} — {len(items)} 本")
        lines += [f"## {gname}（{len(items)} 本）", "", f"![{grp}]({grp}.jpg)", "",
                  "| カット | 尺 | 内容 | 人物一致 | 破綻 | にじみ | 迫力 | energy | 判定 |",
                  "|---|---:|---|---:|---:|---:|---:|---:|---|"]
        for it in items:
            n = it["name"]
            a = aud.get(n) or {}
            m = mot.get(n) or {}
            lines.append(f"| `{n}` | {it['seconds']}s | {it['note']} | {a.get('match_reference')} | "
                         f"{a.get('artifacts')} | {a.get('smear')} | {a.get('drama')} | {(m.get('motion_energy_mean', m.get('energy')) or 0):.4f} | "
                         f"**{verdict(a, it)}** |")
        lines.append("")
    open(os.path.join(OUT, "index.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    nv = {"OK": 0, "CHECK": 0, "NG": 0, "?": 0}
    for it in cat:
        nv[verdict(aud.get(it["name"]), it)] += 1
    print("catalog:", len(cat), nv)


if __name__ == "__main__":
    main()
