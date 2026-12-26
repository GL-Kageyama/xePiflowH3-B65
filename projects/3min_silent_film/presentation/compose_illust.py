#!/usr/bin/env python3
"""Compose slide illustrations using the film's canonical characters (cutouts) + canonical BGs/frames.

Outputs (assets/):
  flow_v2_a.png / flow_v2_b.png   generated character-free flow maps + canonical cast
  illust2_cover.png / illust2_ending.png / illust2_metrics.png / illust2_edit.png
  illust2_check.png / illust2_env.png
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

PRES = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/presentation")
A = PRES / "assets"
CH = A / "chars"
PROJ = Path(__file__).resolve().parent.parent
PAPER = (252, 250, 245)


def load_rgba(p: Path) -> Image.Image:
    return Image.open(p).convert("RGBA")


def place(canvas: Image.Image, cut: Image.Image, cx: float, cy: float, h: int) -> None:
    w = max(1, int(cut.width * h / cut.height))
    im = cut.resize((w, h), Image.LANCZOS)
    x, y = int(cx * canvas.width - w / 2), int(cy * canvas.height - h / 2)
    x = max(0, min(canvas.width - w, x)); y = max(0, min(canvas.height - h, y))
    canvas.alpha_composite(im, (x, y))


def filmstrip(names: list[str], tile_h: int = 170, gap: int = 8) -> Image.Image:
    tiles = []
    for n in names:
        im = Image.open(A / f"hero_{n}.jpg").convert("RGB")
        w = int(im.width * tile_h / im.height)
        tiles.append(im.resize((w, tile_h), Image.LANCZOS))
    W = sum(t.width for t in tiles) + gap * (len(tiles) + 1)
    H = tile_h + 2 * gap
    strip = Image.new("RGBA", (W, H), (252, 250, 245, 255))
    x = gap
    for t in tiles:
        strip.paste(t, (x, gap))
        x += t.width + gap
    return strip


def paste_center(canvas: Image.Image, im: Image.Image, cx: float, cy: float) -> None:
    x, y = int(cx * canvas.width - im.width / 2), int(cy * canvas.height - im.height / 2)
    canvas.alpha_composite(im, (max(0, x), max(0, y)))


def char(name: str) -> Image.Image:
    return load_rgba(CH / f"{name}.png")


def main() -> None:
    whale, girl, boy, dragon, drop = char("whale"), char("girl"), char("boy"), char("dragon"), char("drop")

    # --- flow v2: character-free FLUX map + canonical cast
    for tag in ("a", "b"):
        bgp = A / f"flow_bg_{tag}.png"
        if not bgp.exists():
            print("skip flow_v2", tag); continue
        c = load_rgba(bgp)
        place(c, whale, 0.80, 0.20, 200)
        place(c, girl, 0.09, 0.84, 150)
        place(c, boy, 0.18, 0.84, 148)
        place(c, dragon, 0.28, 0.86, 128)
        c.convert("RGB").save(A / f"flow_v2_{tag}.png")
        print("wrote flow_v2_%s.png" % tag)

    # --- cover: bg2 hilltop + whale + kids + dragon
    c = load_rgba(PROJ / "assets/backgrounds/bg2_hilltop.png")
    place(c, whale, 0.52, 0.27, 300)
    place(c, girl, 0.36, 0.80, 235)
    place(c, boy, 0.47, 0.80, 230)
    place(c, dragon, 0.59, 0.83, 200)
    c.convert("RGB").save(A / "illust2_cover.png")

    # --- ending: bg3 sky + whale + cast + drop
    c = load_rgba(PROJ / "assets/backgrounds/bg3_sky_cumulonimbus.png")
    place(c, whale, 0.50, 0.34, 280)
    place(c, girl, 0.33, 0.80, 225)
    place(c, boy, 0.43, 0.80, 220)
    place(c, dragon, 0.55, 0.84, 190)
    place(c, drop, 0.66, 0.74, 120)
    c.convert("RGB").save(A / "illust2_ending.png")

    # --- metrics: paper + filmstrip + whale (+drop)
    c = Image.new("RGBA", (1024, 1024), PAPER + (255,))
    strip = filmstrip(["leap", "whale", "ring", "drop", "smile"], tile_h=150)
    paste_center(c, strip, 0.5, 0.16)
    place(c, whale, 0.47, 0.60, 360)
    place(c, drop, 0.80, 0.84, 120)
    c.convert("RGB").save(A / "illust2_metrics.png")

    # --- edit: paper + filmstrip + kids + dragon
    c = Image.new("RGBA", (1024, 1024), PAPER + (255,))
    strip = filmstrip(["leap", "whale", "ring", "drop", "smile"], tile_h=140)
    paste_center(c, strip, 0.5, 0.22)
    place(c, girl, 0.28, 0.66, 290)
    place(c, boy, 0.44, 0.66, 280)
    place(c, dragon, 0.66, 0.68, 250)
    c.convert("RGB").save(A / "illust2_edit.png")

    # --- check: paper + whale + 3 small film tiles
    c = Image.new("RGBA", (1024, 1024), PAPER + (255,))
    place(c, whale, 0.40, 0.58, 380)
    strip = filmstrip(["ring", "smile", "drop"], tile_h=150)
    paste_center(c, strip, 0.70, 0.30)
    c.convert("RGB").save(A / "illust2_check.png")

    # --- env: paper + dragon
    c = Image.new("RGBA", (1024, 1024), PAPER + (255,))
    place(c, dragon, 0.5, 0.55, 520)
    c.convert("RGB").save(A / "illust2_env.png")
    print("composed all illust2_*.png")


if __name__ == "__main__":
    main()
