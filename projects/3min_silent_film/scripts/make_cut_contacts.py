#!/usr/bin/env python3
"""Build contact sheets for the per-cut reference assets.

Outputs qa/cut_contacts/cuts_N.jpg (3 columns x 2 rows per sheet).
"""
import json
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
CUTS_ROOT = os.path.join(PROJECT, "assets", "cuts")
OUT_DIR = os.path.join(PROJECT, "qa", "cut_contacts")
MANIFEST = os.path.join(PROJECT, "results", "cut_assets_manifest.json")

CUTS = [
    "S1-C1", "S1-C2", "S2-C1", "S2-C2",
    "S3-C1", "S3-C2", "S4-C1", "S4-C2",
    "S5-C1", "S5-C2", "S6-C1", "S6-C2",
    "S6-C3", "S7-C1", "S7-C2", "S8-C1",
    "S8-C2", "S9-C1", "S9-C2", "S9-C3",
    "S10-C1", "S10-C2", "S10-C3", "S11-C1",
    "S11-C2", "S12-C1", "S12-C2", "S12-C3",
]

CELL_W, CELL_H = 500, 286
LABEL_H = 22
COLS, ROWS = 3, 2


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    per_sheet = COLS * ROWS
    for sheet_idx in range(0, len(CUTS), per_sheet):
        ids = CUTS[sheet_idx:sheet_idx + per_sheet]
        rows = (len(ids) + COLS - 1) // COLS
        sheet = Image.new("RGB", (COLS * CELL_W, rows * (CELL_H + LABEL_H)), "white")
        draw = ImageDraw.Draw(sheet)
        for i, cid in enumerate(ids):
            path = os.path.join(CUTS_ROOT, cid, "ref_01.png")
            im = Image.open(path).convert("RGB")
            im.thumbnail((CELL_W, CELL_H))
            x = (i % COLS) * CELL_W
            y = (i // COLS) * (CELL_H + LABEL_H)
            draw.rectangle([x, y, x + CELL_W - 1, y + LABEL_H - 1], fill="white")
            draw.text((x + 6, y + 4), cid, fill="black")
            sheet.paste(im, (x + (CELL_W - im.width) // 2, y + LABEL_H + (CELL_H - im.height) // 2))
        out = os.path.join(OUT_DIR, f"cuts_{sheet_idx // per_sheet + 1}.jpg")
        sheet.save(out, quality=88)
        print(out)
    if os.path.exists(MANIFEST):
        try:
            extras = json.load(open(MANIFEST, encoding="utf-8")).get("extra_assets", [])
        except Exception:
            extras = []
        for sheet_idx in range(0, len(extras), per_sheet):
            items = extras[sheet_idx:sheet_idx + per_sheet]
            rows = (len(items) + COLS - 1) // COLS
            sheet = Image.new("RGB", (COLS * CELL_W, rows * (CELL_H + LABEL_H)), "white")
            draw = ImageDraw.Draw(sheet)
            for i, r in enumerate(items):
                path = r.get("path", "")
                if not os.path.exists(path):
                    continue
                im = Image.open(path).convert("RGB")
                im.thumbnail((CELL_W, CELL_H))
                x = (i % COLS) * CELL_W
                y = (i // COLS) * (CELL_H + LABEL_H)
                draw.rectangle([x, y, x + CELL_W - 1, y + LABEL_H - 1], fill="white")
                draw.text((x + 6, y + 4), f"{r['id']} {r['filename']}", fill="black")
                sheet.paste(im, (x + (CELL_W - im.width) // 2, y + LABEL_H + (CELL_H - im.height) // 2))
            out = os.path.join(OUT_DIR, f"extras_{sheet_idx // per_sheet + 1}.jpg")
            sheet.save(out, quality=88)
            print(out)


if __name__ == "__main__":
    main()
