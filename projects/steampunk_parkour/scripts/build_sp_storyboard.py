#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""STEAM HEART 絵コンテシート（v1・参照ベースのプレースホルダ）を作る。

draft の世界観画像（W1–W7）を各カットの環境プレースホルダとして並べ、
カット番号・画面尺・素材ID・カメラ記号・内容を焼き込む。
人物は入っていない（参照画像ベースの仮絵コンテ）。

使い方:
    python3 scripts/build_sp_storyboard.py          # -> storyboard/sp_storyboard_v1.png
    python3 scripts/build_sp_storyboard.py --out /tmp/x.png

本生成のあと、各カットの代表フレームに差し替えた v2 を作る場合は
CUTS の img 差し替え（または別スクリプト）で対応する。
"""
import argparse
import os
import unicodedata

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DRAFT = os.path.join(PROJ, "draft")

FONT_B = os.path.expanduser("~/.local/share/fonts/manga/ZenMaruGothic-Bold.ttf")
FONT_M = os.path.expanduser("~/.local/share/fonts/manga/KiwiMaru-Medium.ttf")

BG = (16, 27, 46)        # #101B2E 深い藍
BAR = (26, 42, 68)
INK = (230, 238, 245)    # #E6EEF5
AMBER = (255, 182, 92)   # #FFB65C
CYAN = (70, 224, 255)    # #46E0FF
CRIMSON = (208, 49, 45)  # #D0312D
ROOF = (79, 133, 120)    # #4F8578 緑青

PANEL_W, PANEL_H = 480, 270
BAR_H = 66
GAP = 14
COLS, ROWS = 4, 6

# W3（屋上エレメント集）の 6 パネル: 0 railing, 1 steam pipe, 2 iron beam,
#                                    3 brick wall, 4 chimney, 5 copper roof
W3_X = [(0.02, 0.325), (0.34, 0.645), (0.66, 0.975)]
W3_Y = [(0.075, 0.405), (0.50, 0.895)]  # シート見出し(上)とラベル(下)を避ける

W = {"W1": "W1_月明かりに浮かぶ蒸気都市.png",
     "W2": "W2_月夜の蒸気都市ルーフトップ眺景.png",
     "W3": "W3_スチームパンク屋上エレメント集.png",
     "W4": "W4_輝く満月と幻想的な夜空.png",
     "W5": "W5_月夜の天空スチーム工房.png",
     "W6": "W6_蒸気に包まれた月夜の街路.png",
     "W7": "W7_蒸気ランプ設計図：正面・側面・詳細.png",
     "KV": "蒸気都市の月夜大冒険.png"}

# (cut, 画面, 秒, 素材ID, カメラ, 内容, 画像キー, W3パネル番号 or None)
CUTS = [
    (1, "0:00-0:04", 4, "sp01", "A",  "大ジャンプ（シルエット）", "W4", None),
    (2, "0:04-0:09", 5, "sp02", "B'", "博士(1) 怒る", "W5", None),
    (3, "0:09-0:14", 5, "sp03", "A'", "リラ(1) 翼展開→上昇", "W4", None),
    (4, "0:14-0:19", 5, "sp04", "A'", "ゼフ(4) 抱えて走る", "W2", None),
    (5, "0:19-0:22", 3, "sp05", "A",  "(1) スプリント", "W2", None),
    (6, "0:22-0:25", 3, "sp06", "A",  "(2) レールヴォルト", "W3", 0),
    (7, "0:25-0:28", 3, "sp07", "A",  "(3) スライド", "W3", 1),
    (8, "0:28-0:31", 3, "sp08", "A",  "(4) レールバランス", "W3", 2),
    (9, "0:31-0:35", 4, "sp09", "A",  "(5) ギャップジャンプ", "W2", None),
    (10, "0:35-0:37", 2, "sp10", "A'", "(6a) 壁キック（足元）", "W3", 3),
    (11, "0:37-0:39", 2, "sp11", "A",  "(6b) 壁から跳ぶ", "W3", 3),
    (12, "0:39-0:43", 4, "sp12", "A",  "(7) ドロップ", "W3", 4),
    (13, "0:43-0:46", 3, "sp13", "A",  "(8) ランディングロール(挑戦)", "W2", None),
    (14, "0:46-0:50", 4, "sp01再", "A", "(9) 大ジャンプ（再使用）", "W4", None),
    (15, "0:50-0:54", 4, "sp14", "A'", "ゼフ(2) 決めポーズ(挑戦)", "W2", None),
    (16, "0:54-0:59", 5, "sp15", "A'", "ゼフ(3) ズッコケ", "W2", None),
    (17, "0:59-1:02", 3, "sp16", "A'", "E1 転がるハート+前足", "W3", 5),
    (18, "1:02-1:06", 4, "sp17", "B'", "カンテラ(1) ドヤ顔", "W3", 0),
]

# チェイス・レイヤー（台本 §12）: パルクール区間に挿す追跡カット（+9秒 → 75秒版）
CHASE = [
    ("5b", "0:22-0:25", 3, "sp19", "A",  "リラ(2) 滑空（追跡）", "W4", None),
    ("8b", "0:34-0:37", 3, "sp28", "A'", "リラ 降下・接近（追跡）", "W2", None),
    ("9b", "0:41-0:44", 3, "sp30", "A",  "2ショット追走（要検証）", "KV", None),
]

# 演出要素（09/10 検証の語彙）: 1=2段カメラ 2=新要素の出現 3=反応の演技
#                              4=前景レイヤー 5=insert/視線 6=前カットからの継続
ELEMS = {1: "1,2,4", 2: "1,2,3,4", 3: "1,2,3", 4: "2,3,4", 5: "1,4,6",
         "5b": "1,2,5", 6: "1,4,6", 7: "1,2,4", 8: "1,3,4", "8b": "1,2,3",
         9: "1,2,4", "9b": "1,2,3", 10: "1,4,5", 11: "1,2,6", 12: "1,2",
         13: "1,3,6", 14: "1,2,4", 15: "1,3,4", 16: "1,2,3,4", 17: "1,2,5",
         18: "1,2,3,4"}


def nfc(s):
    return unicodedata.normalize("NFC", s)


# 同じ画像を複数カットで使う時の重複感よけ（cut -> (hshift, vshift, zoom)）
OPTS = {3: (0.38, 0.30, 1.45),
        5: (-0.30, 0.0, 1.0),
        9: (0.30, 0.0, 1.0),
        13: (-0.30, 0.0, 1.0),
        16: (0.30, 0.0, 1.0),
        # チェイス（同じ画像の使い回しを避ける）
        "5b": (-0.42, 0.20, 1.30),
        "8b": (0.30, 0.0, 1.25),
        "9b": (0.0, 0.0, 1.0)}


def find_draft(subdir=None):
    """draft/ 配下の 'スチームパンクパルクール' フォルダを NFC 正規化で探す。"""
    base = DRAFT
    for e in os.listdir(base):
        if nfc(e) == "スチームパンクパルクール":
            p = os.path.join(base, e)
            return os.path.join(p, subdir) if subdir else p
    raise SystemExit("draft folder not found")


def index_pngs(root):
    idx = {}
    for r, _d, files in os.walk(root):
        for f in files:
            if nfc(f).lower().endswith(".png"):
                idx[nfc(f)] = os.path.join(r, f)
    return idx


def load_cut_image(idx, key, panel):
    """W#（世界観画像）を読み、必要なら W3 のパネルを切り出す。"""
    path = idx[nfc(W[key])]
    im = Image.open(path).convert("RGB")
    if panel is not None:
        x0, x1 = W3_X[panel % 3]
        y0, y1 = W3_Y[panel // 3]
        w, h = im.size
        im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    return im


def fit(im, w, h, shift=(0.0, 0.0), zoom=1.0):
    """crop で w×h にフィル。

    zoom > 1 でタイトにクロップし、shift=(hshift, vshift) で
    -0.5..0.5 の範囲でクロップ位置をずらす（同じ画像を別カットで使う時の重複感よけ）。
    """
    sw, sh = im.size
    if zoom > 1.0:
        cw, ch2 = sw / zoom, sh / zoom
        hx = min(max(0.5 + shift[0], 0.0), 1.0)
        vy = min(max(0.5 + shift[1], 0.0), 1.0)
        left = round((sw - cw) * hx)
        top = round((sh - ch2) * vy)
        im = im.crop((left, top, round(left + cw), round(top + ch2)))
        sw, sh = im.size
    scale = max(w / sw, h / sh)
    nw, nh = max(1, int(sw * scale + 0.5)), max(1, int(sh * scale + 0.5))
    im = im.resize((nw, nh), Image.LANCZOS)
    left = int((nw - w) * min(max(0.5 + shift[0], 0.0), 1.0))
    top = (nh - h) // 2
    return im.crop((left, top, left + w, top + h))


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(PROJ, "storyboard", "sp_storyboard_v1.png"))
    args = ap.parse_args()

    root = find_draft()
    idx = index_pngs(root)

    cell_w, cell_h = PANEL_W + 12, PANEL_H + BAR_H + 12
    sheet_w = GAP + COLS * (cell_w + GAP)
    sheet_h = GAP + ROWS * (cell_h + GAP)
    sheet = Image.new("RGB", (sheet_w, sheet_h), BG)
    draw = ImageDraw.Draw(sheet)
    f_big = font(FONT_B, 30)
    f_mid = font(FONT_B, 21)
    f_small = font(FONT_M, 16)
    f_tiny = font(FONT_M, 14)

    cells = [None] * (COLS * ROWS)
    cells[0] = "TITLE"
    for i, cut in enumerate(CUTS, start=1):
        cells[i] = cut
    for j, ch in enumerate(CHASE):
        cells[19 + j] = ch
    cells[22] = "LEGEND"
    cells[23] = "CHASEINFO"

    for ci, cell in enumerate(cells):
        r, c = divmod(ci, COLS)
        x = GAP + c * (cell_w + GAP)
        y = GAP + r * (cell_h + GAP)
        if cell is None:
            continue
        if cell == "TITLE":
            draw.rectangle([x, y, x + cell_w, y + cell_h], fill=(22, 35, 58), outline=AMBER, width=2)
            draw.text((x + 22, y + 18), "STEAM HEART", font=f_big, fill=AMBER)
            draw.text((x + 22, y + 62), "絵コンテ v1 ／ 参照ベース・プレースホルダ", font=f_mid, fill=INK)
            lines = ["66秒・18カット ／ チェイス挿入で 75秒（864x480 / 124f = 5.17秒 / 24fps）",
                     "素材 sp01-sp17（sp01 は #1 と #14 で再利用）",
                     "チェイス: #5b リラ滑空 / #8b リラ降下 / #9b 2ショット追走",
                     "カメラ: A 静止プロフィール / A' 静止 / B' 急寄り",
                     "R2V 4step / seed42 / 生成 1本 約124秒",
                     "※世界観画像による仮絵コンテ（人物なし）"]
            ty = y + 104
            for t in lines:
                draw.text((x + 22, ty), t, font=f_tiny, fill=INK)
                ty += 24
            swatches = [(ROOF, "緑青"), (AMBER, "琥珀"), (CYAN, "シアン"), (CRIMSON, "クリムソン")]
            sx = x + 22
            for col, name in swatches:
                draw.rectangle([sx, ty + 8, sx + 26, ty + 30], fill=col, outline=INK)
                draw.text((sx + 32, ty + 12), name, font=f_tiny, fill=INK)
                sx += 108
            continue
        if cell == "LEGEND":
            draw.rectangle([x, y, x + cell_w, y + cell_h], fill=(22, 35, 58), outline=ROOF, width=2)
            draw.text((x + 18, y + 16), "凡例 ／ 参照画像", font=f_mid, fill=INK)
            lines = ["zeff = ゼフ / dr = 博士 / lyra = リラ",
                     "candela = カンテラ / heart = ステームハート",
                     "sky = env_night_sky (W4)",
                     "lab = env_roof_lab (W5)",
                     "roofs = env_course_panorama (W2)",
                     "railing / pipe / beam / brick / chimney / copper",
                     "  = W3 の 6 パネル -> env_detail_*",
                     "assets/ 配置後に R2V cond を encode"]
            dlines = ["D1 2段カメラ / D2 新要素 / D3 反応",
                      "D4 前景レイヤー / D5 insert / D6 継続",
                      "（09/10 検証の演出語彙・1カット2〜4要素）"]
            ty = y + 58
            for t in lines:
                draw.text((x + 18, ty), t, font=f_tiny, fill=INK)
                ty += 22
            ty += 6
            for t in dlines:
                draw.text((x + 18, ty), t, font=f_tiny, fill=CYAN)
                ty += 20
            continue

        if cell == "CHASEINFO":
            draw.rectangle([x, y, x + cell_w, y + cell_h], fill=(34, 26, 34), outline=CRIMSON, width=2)
            draw.text((x + 18, y + 14), "チェイス・レイヤー（台本 §12）", font=f_mid, fill=CRIMSON)
            lines = ["パルクール区間はゼフのソロのまま、",
                     "間にリラの追跡カットを挿す（+9秒 → 75秒版）",
                     "",
                     "#3 宣言 → #5b 滑空 → #8b 降下(接近)",
                     "     → #9b 同時(2ショット) → sp22 猫で決着(任意)",
                     "",
                     "sp30(2人+飛行)は未検証 → パイロットで確認",
                     "NG なら sp30 を落として sp19/sp28/sp29 のソロ挿入",
                     "",
                     "番号の b = 挿入カット（#5 の後 → #5b）"]
            ty = y + 52
            for t in lines:
                draw.text((x + 18, ty), t, font=f_tiny, fill=INK)
                ty += 24
            continue

        num, span, sec, sp, cam, desc, key, panel = cell
        hs, vs, zm = OPTS.get(num, (0.0, 0.0, 1.0))
        im = fit(load_cut_image(idx, key, panel), PANEL_W, PANEL_H, (hs, vs), zm)
        px, py = x + 6, y + 6
        sheet.paste(im, (px, py))
        draw.rectangle([px, py, px + PANEL_W, py + PANEL_H], outline=(90, 110, 140), width=1)
        chip = f"#{num}"
        tw = draw.textlength(chip, font=f_mid)
        is_chase = isinstance(num, str)
        chip_fg = CRIMSON if is_chase else AMBER
        chip_bg = (40, 18, 20) if is_chase else (16, 27, 46)
        draw.rectangle([px + 6, py + 6, px + 18 + tw, py + 36], fill=chip_bg)
        draw.text((px + 12, py + 8), chip, font=f_mid, fill=chip_fg)
        by = py + PANEL_H
        draw.rectangle([px, by, px + PANEL_W, by + BAR_H], fill=BAR)
        draw.text((px + 8, by + 4), f"{span}  |  {sp}  [{cam}]", font=f_mid, fill=INK)
        draw.text((px + 8, by + 34), f"{sec}秒 ・ {desc}", font=f_small, fill=AMBER)
        elem = ELEMS.get(num)
        if elem:
            etxt = f"D{elem}"
            ew = draw.textlength(etxt, font=f_tiny)
            draw.text((px + PANEL_W - ew - 8, by + 10), etxt, font=f_tiny, fill=CYAN)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    sheet.save(args.out)
    print("wrote", args.out, sheet.size)


if __name__ == "__main__":
    main()
