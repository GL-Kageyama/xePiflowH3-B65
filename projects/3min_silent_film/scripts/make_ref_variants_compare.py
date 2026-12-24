#!/usr/bin/env python3
"""Stack audit grid sheets into a labelled comparison sheet (PIL only)."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def make_sheet(items: list[tuple[str, Path]], out: Path, width: int | None = None) -> None:
    imgs = []
    for label, path in items:
        im = Image.open(path).convert("RGB")
        imgs.append((label, im))
    if width is None:
        width = max(im.width for _, im in imgs)
    font = ImageFont.truetype(FONT_PATH, 22)
    labels = [(lab, im) for lab, im in imgs]
    height = 36 * len(labels) + sum(im.height for _, im in labels) + 12 * len(labels)
    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)
    y = 0
    for label, im in labels:
        draw.text((8, y + 4), label, fill="black", font=font)
        y += 36
        canvas.paste(im, (0, y))
        y += im.height + 12
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, quality=90)
    print(f"wrote {out} ({canvas.width}x{canvas.height})")


def main() -> None:
    stage = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages")
    cmp_dir = stage / "ref_variants_loop" / "compare"
    prev = cmp_dir / "S12-C3_v1_v2_v3_v4_v5.jpg"
    v6 = stage / "ref_variants_v6" / "sheets" / "S12-C3__v6s02_grid.jpg"
    v7 = stage / "ref_variants_v7" / "sheets" / "S12-C3__v7s02_grid.jpg"
    if prev.exists() and v6.exists() and v7.exists():
        make_sheet([
            ("S12-C3 v1..v5 (s02)", prev),
            ("S12-C3 v6 S12-C3__v6s02 (INVALID: composed arm_ref -> copied layout)", v6),
            ("S12-C3 v7 S12-C3__v7s02 (independent assets only)", v7),
        ], cmp_dir / "S12-C3_v1_v2_v3_v4_v5_v6_v7.jpg")
    v7_grids = [stage / "ref_variants_v7" / "sheets" / f"S12-C3__v7s0{k}_grid.jpg" for k in (1, 2, 3)]
    make_sheet([
        (f"S12-C3 v7s0{k} (independent assets, free composition)", p) for k, p in zip((1, 2, 3), v7_grids)
    ], cmp_dir / "S12-C3_v7_candidates.jpg")
    v6_grids = [stage / "ref_variants_v6" / "sheets" / f"S12-C3__v6s0{k}_grid.jpg" for k in (1, 2, 3)]
    make_sheet([
        (f"S12-C3 v6s0{k} (INVALID: composed arm_ref)", p) for k, p in zip((1, 2, 3), v6_grids)
    ], cmp_dir / "S12-C3_v6_candidates_INVALID.jpg")


if __name__ == "__main__":
    main()
