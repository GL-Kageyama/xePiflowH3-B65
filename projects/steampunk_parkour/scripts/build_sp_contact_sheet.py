#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全カットの strips を 1 枚のコンタクトシートにまとめる。

usage: python3 scripts/build_sp_contact_sheet.py
出力: qa/SP_contact_sheet.png（5 列 × 4 行・各カットの 4 フレーム進行シート）
"""
import os
from PIL import Image, ImageDraw, ImageFont

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STRIPS = os.path.join(PROJ, "qa", "strips")
ORDER = ["sp01_j1", "sp02_dr_angry", "sp03_lyra_rise", "sp04_zeff_run", "sp05_zeff_sprint",
         "sp19_lyra_glide", "sp06_vault", "sp07_slide", "sp08_balance", "sp28_lyra_dive",
         "sp09_gapjump", "sp30_chase_2shot", "sp10_wallkick_foot", "sp11_wallkick_leap",
         "sp12_drop", "sp13_roll", "sp14_pose", "sp15_slip", "sp16_orb_roll", "sp17_candela"]
CUTNO = {"sp01_j1": "1 / 14", "sp02_dr_angry": "2", "sp03_lyra_rise": "3", "sp04_zeff_run": "4",
         "sp05_zeff_sprint": "5", "sp19_lyra_glide": "5b", "sp06_vault": "6", "sp07_slide": "7",
         "sp08_balance": "8", "sp28_lyra_dive": "8b", "sp09_gapjump": "9", "sp30_chase_2shot": "9b",
         "sp10_wallkick_foot": "10", "sp11_wallkick_leap": "11", "sp12_drop": "12",
         "sp13_roll": "13", "sp14_pose": "15", "sp15_slip": "16", "sp16_orb_roll": "17",
         "sp17_candela": "18"}
FONT = os.path.expanduser("~/.local/share/fonts/manga/ZenMaruGothic-Bold.ttf")
COLS, TW, TH = 5, 400, 225


def main():
    f = ImageFont.truetype(FONT, 17)
    cells = []
    for n in ORDER:
        p = os.path.join(STRIPS, f"{n}.png")
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGB").resize((TW, TH))
        cells.append((n, im))
    rows = (len(cells) + COLS - 1) // COLS
    pad = 8
    W = COLS * (TW + pad) + pad
    H = rows * (TH + 30 + pad) + pad
    sheet = Image.new("RGB", (W, H), (16, 27, 46))
    d = ImageDraw.Draw(sheet)
    for i, (n, im) in enumerate(cells):
        r, c = divmod(i, COLS)
        x = pad + c * (TW + pad)
        y = pad + r * (TH + 30 + pad)
        sheet.paste(im, (x, y))
        d.text((x + 4, y + TH + 5), f"#{CUTNO.get(n, '?')}  {n}", font=f, fill=(255, 210, 120))
    out = os.path.join(PROJ, "qa", "SP_contact_sheet.png")
    sheet.save(out)
    print("wrote", out, sheet.size, "clips", len(cells))


if __name__ == "__main__":
    main()
