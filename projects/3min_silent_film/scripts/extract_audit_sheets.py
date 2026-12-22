#!/usr/bin/env python3
"""Extract probe/full audit contact sheets and dedicated reference sheets.

Usage:
  ~/ComfyUI/.venv/bin/python scripts/extract_audit_sheets.py \
      --manifest results/probe_manifest.json --stage probe
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PROJECT = Path(__file__).resolve().parents[1]
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
BG = (248, 245, 238)
INK = (35, 38, 38)
BORDER = (196, 188, 172)
FONT_REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
STAGE_DIRS = {"probe": "01_probe", "pilot": "02_pilot", "wave1": "03_wave1",
              "wave2": "04_wave2", "wave3": "05_wave3", "full": "06_final"}


def font(size: int, bold: bool = False):
    path = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(path, size, index=0) if Path(path).exists() else ImageFont.load_default()


def grab(video: Path, t: float, out: Path, w=432, h=240):
    r = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video),
         "-frames:v", "1", "-vf", f"scale={w}:{h}", str(out)],
        capture_output=True, text=True,
    )
    return r.returncode == 0 and out.exists()


def make_grid(cut: dict, video: Path, out: Path, duration: float):
    times = [0.03, duration * 0.34, duration * 0.67, max(0.03, duration - 0.03)]
    frames = []
    with tempfile.TemporaryDirectory() as td:
        for i, t in enumerate(times):
            p = Path(td) / f"{i}.jpg"
            if grab(video, t, p):
                frames.append((t, Image.open(p).convert("RGB").copy()))
    if not frames:
        return False
    fw, fh, head, cols = 432, 240, 30, 2
    rows = (len(frames) + cols - 1) // cols
    canvas = Image.new("RGB", (fw * cols, head + fh * rows), BG)
    d = ImageDraw.Draw(canvas)
    d.text((8, 5), f"{cut['id']}  |  {cut['frames']}f / {duration:.3f}s  |  {cut['seed']}  |  probe frames",
           font=font(17, True), fill=INK)
    for i, (t, im) in enumerate(frames):
        r, c = divmod(i, cols)
        x, y = c * fw, head + r * fh
        canvas.paste(im, (x, y))
        d.rectangle([x, y, x + fw - 1, y + fh - 1], outline=BORDER, width=1)
        d.rectangle([x + 4, y + 4, x + 88, y + 24], fill=(20, 20, 20))
        d.text((x + 8, y + 6), f"#{i+1} {t:.2f}s", font=font(14, True), fill=(255, 255, 255))
    canvas.save(out, quality=93)
    return True


def make_refs(cut: dict, out: Path):
    pics = cut.get("pictures", [])[:7]
    rw, rh, head, cols = 384, 216, 30, 3
    rows = max(1, (len(pics) + cols - 1) // cols)
    canvas = Image.new("RGB", (rw * cols, head + (rh + 20) * rows), BG)
    d = ImageDraw.Draw(canvas)
    d.text((8, 5), f"{cut['id']}  |  reference sheet (loose cut hints + weak prop hint)",
           font=font(16, True), fill=INK)
    names = {"style": "STYLE water", "cut_main": "CUT MAIN ref_01 (loose hint)", "cut_extra": "CUT EXTRA ref_02 (loose hint)",
             "character": "CHAR (weak)", "prop": "PROP drop (weak hint)", "background": "BG (weak)"}
    for i, p in enumerate(pics):
        r, c = divmod(i, cols)
        x, y = c * rw, head + r * (rh + 20)
        fp = PROJECT / "assets" / p["rel"]
        if fp.exists():
            im = Image.open(fp).convert("RGB")
            im.thumbnail((rw - 4, rh - 4))
            canvas.paste(im, (x + (rw - im.width) // 2, y + (rh - im.height) // 2))
        d.rectangle([x, y, x + rw - 1, y + rh - 1], outline=BORDER, width=1)
        label = f"P{p['picture']} {names.get(p['kind'], p['kind'])}"
        if p.get("char"):
            label += f" {p['char']}"
        d.text((x + 4, y + rh + 2), label[:48], font=font(13, True), fill=INK)
    canvas.save(out, quality=93)
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="results/probe_manifest.json")
    ap.add_argument("--stage", default="probe")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    manifest = json.loads((PROJECT / args.manifest).read_text(encoding="utf-8"))
    wanted = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    out_dir = ROOT / "verify_film" / "stages" / STAGE_DIRS.get(args.stage, args.stage) / "sheets"
    out_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    for cut in manifest["cuts"]:
        if wanted and cut["id"] not in wanted:
            continue
        cid = cut["id"]
        video = ROOT / cut["hdd_output_rel"]
        if not video.exists():
            print(f"SKIP {cid}: missing {video}")
            continue
        dur = cut["frames"] / cut["fps"]
        g = make_grid(cut, video, out_dir / f"{cid}_grid.jpg", dur)
        r = make_refs(cut, out_dir / f"{cid}_refs.jpg")
        if g and r:
            n += 1
            print(f"SHEET {cid} -> {out_dir}")
        else:
            print(f"FAIL {cid}: sheet generation failed")
    print(f"DONE {n} cuts; sheets in {out_dir}")
    raise SystemExit(0 if n else 1)


if __name__ == "__main__":
    main()
