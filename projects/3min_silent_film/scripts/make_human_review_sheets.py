#!/usr/bin/env python3
"""Build human-gate contact sheets: 6 frames + cut references + layer flags (13.2).

For each candidate (default: the selected candidate of every cut) this composes
one JPEG with:
  - header: cut, candidate, seed, sheet-VLM verdict, frame-VLM / mech flags
  - 6 frames (0.05/0.20/0.38/0.55/0.75/0.97 of the probe)
  - the cut's dedicated reference images (ref_01/ref_02)
  - the checklist shot text (Japanese) for the human reviewer

Output: $XEPI_ROOT/verify_film/stages/<stage>/human_review/<candidate>.jpg
        results/<stage>_human_review_sheets.json

Usage:
  ~/ComfyUI/.venv/bin/python scripts/make_human_review_sheets.py \
      --stage ref_variants --selection results/ref_variants_selection.json \
      [--multilayer results/ref_variants_multilayer.json] [--only S1-C1]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import mech_checks as mc  # noqa: E402

FONT_REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
BG = (248, 245, 238)
INK = (35, 38, 38)
BORDER = (196, 188, 172)
FW, FH = 432, 240


def font(size: int, bold: bool = False):
    p = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(p, size, index=0) if Path(p).exists() else ImageFont.load_default()


def paste_fit(canvas: Image.Image, path: Path, box: tuple[int, int, int, int]) -> None:
    x, y, w, h = box
    if not path.exists():
        return
    im = Image.open(path).convert("RGB")
    im.thumbnail((w - 4, h - 4))
    canvas.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="ref_variants")
    ap.add_argument("--manifest", default="results/ref_variants_manifest.json")
    ap.add_argument("--selection", default="results/ref_variants_selection.json")
    ap.add_argument("--multilayer", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--out-dir", default="")
    args = ap.parse_args()

    manifest = mc.load_json(PROJECT / args.manifest)
    by_id = {c["id"]: c for c in manifest["cuts"]}
    wanted = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    sel_path = PROJECT / args.selection
    sel_doc = mc.load_json(sel_path) if sel_path.exists() else {}
    targets = [c["selected_candidate"] for c in sel_doc.get("cuts", [])] or list(by_id)
    ml_path = PROJECT / (args.multilayer or f"results/{args.stage}_multilayer.json")
    ml = {r["id"]: r for r in (mc.load_json(ml_path).get("candidates", []) if ml_path.exists() else [])}
    out_dir = Path(args.out_dir) if args.out_dir else \
        mc.ROOT / "verify_film" / "stages" / args.stage / "human_review"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for cid in targets:
        cut = by_id.get(cid)
        if not cut:
            continue
        base = cut.get("base_cut") or cid
        if wanted and base not in wanted and cid not in wanted:
            continue
        video = mc.ROOT / cut["hdd_output_rel"]
        if not video.exists():
            print("SKIP missing", cid)
            continue
        duration = cut["frames"] / cut["fps"]
        frames = mc.extract_frames(video, mc.ROOT / "verify_film" / "stages" / args.stage /
                                   "frames" / cid, duration, 6)
        cl = mc.load_json(PROJECT / "results" / "script_checklists" / f"{base}.json")
        att = (ml.get(cid) or {}).get("attention") or []
        sheet_v = ((ml.get(cid) or {}).get("sheet_vlm") or {}).get("verdict") or "-"
        ar = (ml.get(cid) or {}).get("artimuse") or {}
        ar_txt = (f"ArtiMuse={ar.get('score_mean')} (max {ar.get('score_max')})"
                  if ar else "ArtiMuse=-")
        refs = [PROJECT / "assets" / rel for rel in cl.get("refs", [])][:3]
        head = 46
        cols = 3
        rows = max(1, (len(frames) + cols - 1) // cols)
        width = FW * cols
        height = head + FH * rows + 32 + FH + 30
        canvas = Image.new("RGB", (width, height), BG)
        d = ImageDraw.Draw(canvas)
        d.text((8, 4), f"{base}  |  {cid}  |  seed={cut.get('seed')}  |  sheetVLM={sheet_v}  |  "
                       f"{ar_txt}  |  attention={len(att)}", font=font(18, True), fill=INK)
        d.text((8, 25), cl.get("action_ja", "")[:120], font=font(14), fill=INK)
        y = head
        for i, fr in enumerate(frames):
            r, c = divmod(i, cols)
            x, yy = c * FW, y + r * FH
            paste_fit(canvas, Path(fr["file"]), (x, yy, FW, FH))
            d.rectangle([x, yy, x + FW - 1, yy + FH - 1], outline=BORDER, width=1)
            d.rectangle([x + 4, yy + 4, x + 96, yy + 26], fill=(20, 20, 20))
            d.text((x + 8, yy + 6), f"#{i + 1} {fr['t']:.2f}s", font=font(14, True),
                   fill=(255, 255, 255))
        y += FH * rows + 6
        d.text((8, y), "REFERENCE:", font=font(14, True), fill=INK)
        y += 26
        for i, rp in enumerate(refs):
            x = i * FW
            paste_fit(canvas, rp, (x, y, FW, FH))
            d.rectangle([x, y, x + FW - 1, y + FH - 1], outline=BORDER, width=1)
            d.text((x + 6, y + FH - 20), f"P{i + 1} {rp.name}", font=font(13, True), fill=INK)
        y += FH + 6
        d.text((8, y), ("FLAGS: " + "; ".join(att))[:170] if att else "FLAGS: none",
               font=font(14, True), fill=(150, 30, 30) if att else INK)
        out = out_dir / f"{cid}.jpg"
        canvas.save(out, quality=92)
        results.append({"base_cut": base, "candidate": cid, "sheet": str(out),
                        "attention": att, "sheet_vlm_verdict": sheet_v, "artimuse": ar})
        print(f"SHEET {cid} attention={len(att)} -> {out}")
    mc.save_json(PROJECT / "results" / f"{args.stage}_human_review_sheets.json", {
        "stage": args.stage, "date": mc.time.strftime("%Y-%m-%d %H:%M:%S"),
        "count": len(results), "sheets": results,
    })
    print(f"DONE {len(results)} sheets -> {out_dir}")


if __name__ == "__main__":
    main()

