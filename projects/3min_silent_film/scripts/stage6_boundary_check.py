#!/usr/bin/env python3
"""Stage 6 spot check: cut-boundary contact sheet from the assembled film.

Extracts the last frame of cut k and the first frame of cut k+1 straight from the
assembled movie (frame numbers from the EDL) for representative boundaries and
tiles them into 06_final/sheets/stage6_boundaries.png.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
STAGE06 = ROOT / "verify_film" / "stages" / "06_final"
EDL = PROJECT / "results" / "stage6_edit_manifest.json"
FILM = STAGE06 / "silent" / "film_v1_silent.mp4"
OUT_PNG = STAGE06 / "sheets" / "stage6_boundaries.png"
OUT_JSON = PROJECT / "results" / "stage6_boundary_check.json"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
# boundaries after cut order # (1-based): chosen across all scenes
AFTER = [1, 4, 8, 12, 17, 20, 24, 27]


def grab(frame_no: int, out: Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(FILM), "-vf",
                    f"select=eq(n\\,{frame_no})", "-frames:v", "1", "-vsync", "0", str(out)],
                   check=True)


def main() -> None:
    edl = json.loads(EDL.read_text(encoding="utf-8"))
    cuts = {r["order"]: r for r in edl["cuts"]}
    tmp = STAGE06 / "sheets" / "_bound_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    tiles, rows = [], []
    for i in AFTER:
        a, b = cuts[i], cuts[i + 1]
        f_last, f_first = b["start_frame"] - 1, b["start_frame"]
        pa, pb = tmp / f"{a['cut']}_last.png", tmp / f"{b['cut']}_first.png"
        if not pa.exists():
            grab(f_last, pa)
        if not pb.exists():
            grab(f_first, pb)
        tiles += [(f"{a['cut']} last f{f_last}", pa), (f"{b['cut']} first f{f_first}", pb)]
        rows.append({"after_cut": a["cut"], "next_cut": b["cut"],
                     "frame_last": f_last, "frame_first": f_first,
                     "time": round(b["start_sec"], 4)})
    cw, ch, head = 432, 240, 22
    cols = 2
    nrows = (len(tiles) + cols - 1) // cols
    canvas = Image.new("RGB", (cw * cols, (ch + head) * nrows), (248, 245, 238))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype(FONT, 15)
    except Exception:
        font = ImageFont.load_default()
    for idx, (label, p) in enumerate(tiles):
        r, c = divmod(idx, cols)
        x, y = c * cw, r * (ch + head)
        if p.exists():
            canvas.paste(Image.open(p).convert("RGB").resize((cw, ch)), (x, y + head))
        d.text((x + 6, y + 3), label, font=font, fill=(35, 38, 38))
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT_PNG)
    OUT_JSON.write_text(json.dumps({"film": str(FILM), "sheet": str(OUT_PNG),
                                    "boundaries": rows}, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print(f"wrote {OUT_PNG} ({len(rows)} boundaries)")


if __name__ == "__main__":
    main()
