#!/usr/bin/env python3
"""Export the HTML slide deck to a 16:9 PDF (one page per slide, 15 pages).

Uses headless Chrome screenshots in **PDF mode** (`index.html?pdf#N`: no nav hint, video shown
as its poster + note) at device scale 2 (2560x1440 per page), Pillow to assemble a PDF with
13.333x7.5 in pages (resolution=192 dpi), then pypdf to add a clickable YouTube link over the
QR code on every page.

  python3 presentation/build_pdf.py
Outputs: presentation/slides.pdf  (+ copy: presentation/クジラを追って_LT.pdf)
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from PIL import Image

PRES = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/presentation")
TMP = Path("/tmp/s25_slide_shots")
N_SLIDES = 15
YOUTUBE_URL = "https://youtu.be/5eAICEwfy-0"
PYPDF_PY = "/tmp/qrenv/bin/python"  # temp venv with pypdf (uv pip install pypdf)


def shot(n: int, png: Path) -> bool:
    cmd = ["google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
           "--window-size=1280,720", "--force-device-scale-factor=2",
           f"--screenshot={png}", f"file://{PRES}/index.html?pdf#{n}"]
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    return r.returncode == 0 and png.exists() and png.stat().st_size > 5000


def main() -> None:
    shutil.rmtree(TMP, ignore_errors=True)  # always re-shoot (avoid stale shots from a previous deck)
    TMP.mkdir(parents=True, exist_ok=True)
    imgs = []
    for n in range(1, N_SLIDES + 1):
        png = TMP / f"slide_{n:02d}.png"
        if not (png.exists() and png.stat().st_size > 5000):
            ok = shot(n, png)
            print(f"shot {n}: {'ok' if ok else 'FAIL'}", flush=True)
        imgs.append(Image.open(png).convert("RGB"))
    out = PRES / "slides.pdf"
    imgs[0].save(out, "PDF", save_all=True, append_images=imgs[1:], resolution=192.0)
    # clickable link over the QR box (bottom-right, 104px box + padding) on every page
    linked = PRES / "slides_linked.pdf"
    code = (
        "import sys\n"
        "from pypdf import PdfReader, PdfWriter\n"
        "from pypdf.annotations import Link\n"
        "r = PdfReader(sys.argv[1]); w = PdfWriter()\n"
        "for i, pg in enumerate(r.pages):\n"
        "    w.add_page(pg)\n"
        "    w.add_annotation(page_number=i, annotation=Link(rect=(859.5, 10.5, 948.0, 108.75), url=sys.argv[3]))\n"
        "w.write(sys.argv[2])\n"
    )
    subprocess.run([PYPDF_PY, "-c", code, str(out), str(linked), YOUTUBE_URL], check=True)
    linked.replace(out)
    print(f"wrote {out} ({out.stat().st_size // 1024}KB, {len(imgs)} pages, QR links added)")
    shutil.copy2(out, PRES / "クジラを追って_LT.pdf")
    print("copied -> クジラを追って_LT.pdf")


if __name__ == "__main__":
    main()
