#!/usr/bin/env python3
"""Build per-cut reference sheets, an all-cut overview, PDF, and markdown index.

Inputs:
  results/cut_ref_bundles.json   (refs, roles, seeds, coverage, status)
  storyboard/SHOT_LIST.md        (cut action/camera/method)
Outputs:
  assets/cut_contact_sheet.png   (all 28 cuts, ref_01 + ref_02 badge)
  qa/cut_sheets/<Cut>.jpg        (per-cut board: main/extra/supplements + shot info)
  qa/CUT_ASSET_BOOK.pdf          (overview + 28 boards)
  qa/CUT_ASSET_BOOK.md           (index/table + per-cut details)
"""
import json
import math
import os
import re

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
BUNDLES = os.path.join(PROJECT, "results", "cut_ref_bundles.json")
SHOT_LIST = os.path.join(PROJECT, "storyboard", "SHOT_LIST.md")
MANIFEST = os.path.join(PROJECT, "results", "cut_assets_manifest.json")
OUT_DIR = os.path.join(PROJECT, "qa", "cut_sheets")
OVERVIEW = os.path.join(PROJECT, "assets", "cut_contact_sheet.png")
PDF_OUT = os.path.join(PROJECT, "qa", "CUT_ASSET_BOOK.pdf")
MD_OUT = os.path.join(PROJECT, "qa", "CUT_ASSET_BOOK.md")

FONT_REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
BG = (248, 245, 238)
INK = (35, 38, 38)
MUTED = (95, 100, 100)
ACCENT = (47, 111, 106)
BORDER = (196, 188, 172)
PANEL = (255, 253, 248)

ROLE_LABEL = {
    "style": "STYLE  st_water",
    "character:girl": "GIRL  c01",
    "character:boy": "BOY  c02",
    "character:dragon": "DRAGON  c10",
    "character:whale": "WHALE  whale_main",
    "background:bg1": "BG1  waterside puddle",
    "background:bg2": "BG2  hilltop",
    "background:bg3": "BG3  sky cumulonimbus",
    "prop:prop1": "PROP1  rainbow drop",
}


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size, index=0)


def parse_shot_list():
    shots = {}
    pat = re.compile(r"^S\d+-C\d+$")
    if not os.path.exists(SHOT_LIST):
        return shots
    for line in open(SHOT_LIST, encoding="utf-8"):
        s = line.strip()
        if not s.startswith("|"):
            continue
        parts = [p.strip() for p in s.strip("|").split("|")]
        if len(parts) < 8 or not pat.match(parts[0]):
            continue
        shots[parts[0]] = {
            "scene": parts[1], "frames": parts[2], "sec": parts[3],
            "action": parts[4], "camera": parts[5], "method": parts[6], "notes": parts[7],
        }
    return shots


def wrap_text(draw, text, fnt, max_width):
    lines, cur = [], ""
    for ch in str(text):
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        test = cur + ch
        if draw.textlength(test, font=fnt) <= max_width or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def fit_text(draw, text, fnt, max_width):
    s = str(text)
    if draw.textlength(s, font=fnt) <= max_width:
        return s
    while s and draw.textlength(s + "…", font=fnt) > max_width:
        s = s[:-1]
    return s + "…"


def paste_fit(canvas, path, box, border=True):
    x, y, w, h = box
    draw = ImageDraw.Draw(canvas)
    if border:
        draw.rectangle([x, y, x + w - 1, y + h - 1], outline=BORDER, width=1)
    if not os.path.exists(path):
        draw.rectangle([x, y, x + w - 1, y + h - 1], fill=(230, 225, 215))
        draw.text((x + 8, y + 8), "MISSING", font=font(16, True), fill=(150, 40, 40))
        return
    im = Image.open(path).convert("RGB")
    im = ImageOps.contain(im, (w - 2, h - 2), Image.Resampling.LANCZOS)
    px = x + (w - im.width) // 2
    py = y + (h - im.height) // 2
    canvas.paste(im, (px, py))


def role_label(ref):
    role = ref.get("role", "")
    rel = ref.get("rel", "")
    seed = ref.get("seed")
    if role in ("cut_main", "cut_extra"):
        base = "MAIN  ref_01" if role == "cut_main" else "EXTRA  ref_02"
        return f"{base} (seed {seed})" if seed is not None else base
    if role == "cross_ref":
        parts = rel.split("/")
        if len(parts) >= 3:
            return f"CROSS  {parts[1]}/{parts[2]}"
        return "CROSS  " + os.path.basename(rel)
    return ROLE_LABEL.get(role, role or os.path.basename(rel))


def draw_hero(canvas, ref, x, y, w, h):
    draw = ImageDraw.Draw(canvas)
    paste_fit(canvas, os.path.join(PROJECT, ref["path"]), (x, y, w, h))
    lab = fit_text(draw, role_label(ref), font(18, True), w - 4)
    draw.text((x + 2, y + h + 4), lab, font=font(18, True), fill=INK)
    return y + h + 30


def draw_info_panel(canvas, x, y, w, h, bundle, shot, main):
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle([x, y, x + w - 1, y + h - 1], radius=10, fill=PANEL, outline=BORDER, width=2)
    tx = x + 20
    ty = y + 16
    draw.text((tx, ty), "カット情報", font=font(26, True), fill=ACCENT)
    ty += 44
    req = bundle.get("required", {})
    cov = bundle.get("coverage", {})
    rows = [
        ("必須キャラ", ", ".join(req.get("chars", [])) or "—"),
        ("必須背景", ", ".join(req.get("bgs", [])) or "—"),
        ("必須小物", ", ".join(req.get("props", [])) or "—"),
        ("必須アクション", ", ".join(req.get("actions", [])) or "—"),
    ]
    body = font(19)
    for k, v in rows:
        line = f"{k}: {v}"
        for i, ln in enumerate(wrap_text(draw, line, body, w - 40)[:2]):
            draw.text((tx, ty), ln, font=body, fill=INK)
            ty += 26
    ty += 6
    draw.text((tx, ty), f"参照数: {len(bundle.get('refs', []))} / 判定: {bundle.get('status', '')}", font=body, fill=INK)
    ty += 28
    if main and main.get("seed") is not None:
        draw.text((tx, ty), f"メイン seed: {main.get('seed')}", font=body, fill=INK)
        ty += 28
    supp = [role_label(r).split("  ")[0].strip() for r in bundle.get("refs", []) if r.get("role") not in ("cut_main", "cut_extra")]
    text = "補完参照: " + (", ".join(supp) if supp else "—")
    for ln in wrap_text(draw, text, font(17), w - 40)[:4]:
        draw.text((tx, ty), ln, font=font(17), fill=MUTED)
        ty += 23
    cam = shot.get("camera", "")
    if cam:
        ty += 4
        for ln in wrap_text(draw, "カメラ: " + cam, font(17), w - 40)[:2]:
            draw.text((tx, ty), ln, font=font(17), fill=MUTED)
            ty += 23


def make_cut_sheet(cid, bundle, shot, out_path):
    W, M = 1600, 40
    CW = W - 2 * M
    canvas = Image.new("RGB", (W, 1500), BG)
    draw = ImageDraw.Draw(canvas)
    title_f, meta_f, body_f = font(46, True), font(20), font(23)

    draw.text((M, 24), cid, font=title_f, fill=INK)
    meta = f"Scene {shot.get('scene','')}  |  {shot.get('frames','')}  |  {shot.get('sec','')}s  |  {shot.get('method','')}"
    draw.text((W - M - draw.textlength(meta, font=meta_f), 42), meta, font=meta_f, fill=MUTED)
    draw.line([M, 84, W - M, 84], fill=BORDER, width=2)

    action = shot.get("action", "")
    lines = wrap_text(draw, action, body_f, CW)
    y = 98
    for ln in lines[:3]:
        draw.text((M, y), ln, font=body_f, fill=INK)
        y += 31
    y += 10

    refs = bundle.get("refs", [])
    main = next((r for r in refs if r.get("role") == "cut_main"), None)
    extra = next((r for r in refs if r.get("role") == "cut_extra"), None)
    hero_w = (CW - 20) // 2
    hero_h = 420
    hero_y = y
    if main:
        draw_hero(canvas, main, M, hero_y, hero_w, hero_h)
    if extra:
        draw_hero(canvas, extra, M + hero_w + 20, hero_y, hero_w, hero_h)
    else:
        draw_info_panel(canvas, M + hero_w + 20, hero_y, hero_w, hero_h + 28, bundle, shot, main)
    y = hero_y + hero_h + 30 + 18

    supp = [r for r in refs if r.get("role") not in ("cut_main", "cut_extra")]
    draw.text((M, y), "補完参照・共通素材", font=font(22, True), fill=ACCENT)
    y += 32
    cols, gap = 6, 12
    cell_w = (CW - (cols - 1) * gap) // cols
    cell_h, label_h = 135, 24
    if supp:
        for i, r in enumerate(supp):
            col, row = i % cols, i // cols
            x = M + col * (cell_w + gap)
            yy = y + row * (cell_h + label_h + 8)
            paste_fit(canvas, os.path.join(PROJECT, r["path"]), (x, yy, cell_w, cell_h))
            lab = fit_text(draw, role_label(r), font(15, True), cell_w - 4)
            draw.text((x + 2, yy + cell_h + 3), lab, font=font(15, True), fill=INK)
        y += math.ceil(len(supp) / cols) * (cell_h + label_h + 8) + 8
    else:
        draw.text((M, y), "なし（ref_01 / ref_02 と共通参照で構成）", font=font(16), fill=MUTED)
        y += 26

    req = bundle.get("required", {})
    foot = (f"参照 {len(refs)}枚  |  status {bundle.get('status','')}  |  "
            f"必須キャラ: {','.join(req.get('chars', [])) or '—'}  |  "
            f"必須アクション: {','.join(req.get('actions', [])) or '—'}  |  "
            f"出典: results/cut_ref_bundles.json")
    draw.text((M, y), fit_text(draw, foot, font(14), CW), font=font(14), fill=MUTED)
    y += 24
    final = canvas.crop((0, 0, W, y + 16))
    final.save(out_path, quality=90)
    return final.size


def make_overview(bundles, out_path):
    W, M, cols, gap = 1800, 30, 5, 14
    cell_w = (W - 2 * M - (cols - 1) * gap) // cols
    img_h = round(cell_w * 9 / 16)
    label_h = 30
    row_h = img_h + label_h + 10
    rows = math.ceil(len(bundles) / cols)
    H = 106 + rows * row_h + M
    canvas = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((M, 24), "カット別参照アセット 全体一覧（28カット）", font=font(36, True), fill=INK)
    n_extra = sum(1 for b in bundles if any(r.get("role") == "cut_extra" for r in b.get("refs", [])))
    sub = f"ref_01 主参照 28枚 + ref_02 追加参照 {n_extra}枚  |  各カットの詳細は qa/cut_sheets/ と qa/CUT_ASSET_BOOK.pdf"
    draw.text((M, 70), sub, font=font(18), fill=MUTED)
    draw.line([M, 96, W - M, 96], fill=BORDER, width=2)
    for i, b in enumerate(bundles):
        cid = b["cut"]
        refs = b.get("refs", [])
        main = next((r for r in refs if r.get("role") == "cut_main"), None)
        extra = next((r for r in refs if r.get("role") == "cut_extra"), None)
        col, row = i % cols, i // cols
        x = M + col * (cell_w + gap)
        y = 106 + row * row_h
        if main:
            paste_fit(canvas, os.path.join(PROJECT, main["path"]), (x, y, cell_w, img_h))
        lab_y = y + img_h + 4
        draw.text((x + 2, lab_y), cid, font=font(20, True), fill=INK)
        if extra:
            badge = "+ref_02"
            bw = draw.textlength(badge, font=font(14, True))
            draw.text((x + cell_w - bw - 2, lab_y + 4), badge, font=font(14, True), fill=ACCENT)
    canvas.save(out_path)
    print("wrote", out_path)


def make_markdown(bundles, shots, out_path):
    L = []
    L.append("# カット別参照アセット ブック")
    L.append("")
    L.append("![all cuts](../assets/cut_contact_sheet.png)")
    L.append("")
    L.append("- 全28カットの主参照（`ref_01`）一覧＋追加参照（`ref_02`）バッジ。各カットの全参照・必須条件・ショット内容は下記ボード参照。")
    L.append("- 個別ボード: `qa/cut_sheets/<Cut>.jpg`、まとめPDF: `qa/CUT_ASSET_BOOK.pdf`")
    L.append("- 元データ: `results/cut_ref_bundles.json`、`storyboard/SHOT_LIST.md`")
    L.append("")
    L.append("## カット一覧")
    L.append("")
    L.append("| Cut | Scene | 秒 | 参照 | 判定 | 内容（要旨） | シート |")
    L.append("|---|---:|---:|---:|---|---|---|")
    for b in bundles:
        cid = b["cut"]
        s = shots.get(cid, {})
        action = s.get("action", "")
        action_short = action if len(action) <= 46 else action[:45] + "…"
        L.append(f"| {cid} | {s.get('scene','')} | {s.get('sec','')} | {len(b.get('refs', []))} | {b.get('status','')} | {action_short} | [jpg](cut_sheets/{cid}.jpg) |")
    L.append("")
    L.append("## カット別詳細")
    L.append("")
    for b in bundles:
        cid = b["cut"]
        s = shots.get(cid, {})
        L.append(f"### {cid}")
        L.append("")
        L.append(f"![{cid}](cut_sheets/{cid}.jpg)")
        L.append("")
        L.append(f"- 内容: {s.get('action','')}")
        L.append(f"- カメラ: {s.get('camera','')}")
        L.append(f"- 記録: Scene {s.get('scene','')} / {s.get('frames','')} / {s.get('sec','')}s / {s.get('method','')} / 背景・備考: {s.get('notes','')}")
        req = b.get("required", {})
        L.append(f"- 必須: キャラ={','.join(req.get('chars', [])) or '—'} / 背景={','.join(req.get('bgs', [])) or '—'} / 小物={','.join(req.get('props', [])) or '—'} / アクション={','.join(req.get('actions', [])) or '—'}")
        L.append(f"- 参照数: {len(b.get('refs', []))} / status: {b.get('status','')}")
        L.append("- 参照一覧:")
        for r in b.get("refs", []):
            seed = f" (seed {r.get('seed')})" if r.get("seed") is not None else ""
            L.append(f"  - {role_label(r)}: `{r.get('path')}`{seed}")
        L.append("")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", out_path)


def make_pdf(overview_path, sheet_paths, out_path):
    pages = [Image.open(overview_path).convert("RGB")]
    for p in sheet_paths:
        pages.append(Image.open(p).convert("RGB"))
    pages[0].save(out_path, save_all=True, append_images=pages[1:], resolution=120.0, quality=85)
    print("wrote", out_path)


def main():
    data = json.load(open(BUNDLES, encoding="utf-8"))
    bundles = data.get("bundles", [])
    shots = parse_shot_list()
    os.makedirs(OUT_DIR, exist_ok=True)
    sheet_paths = []
    for b in bundles:
        cid = b["cut"]
        out = os.path.join(OUT_DIR, f"{cid}.jpg")
        size = make_cut_sheet(cid, b, shots.get(cid, {}), out)
        print("wrote", out, size)
        sheet_paths.append(out)
    make_overview(bundles, OVERVIEW)
    make_markdown(bundles, shots, MD_OUT)
    make_pdf(OVERVIEW, sheet_paths, PDF_OUT)


if __name__ == "__main__":
    main()
