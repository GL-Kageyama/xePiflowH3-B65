#!/usr/bin/env python3
"""Stage 6 trial: post-processing variants for the 16px VAE grid + 2x upscale.

For a few sample cuts (default S12-C3, S9-C3, S1-C1) build and measure:
  orig            : approved file as-is
  gblur04         : gblur=sigma=0.4
  hqdn3d_light    : hqdn3d=1.5:1.0:2.0:1.5
  up2down         : 2x lanczos upscale -> 864x480
  up2             : 2x lanczos upscale (output 1728x960; grid would sit at p=32)
  up2_blur08_down : 2x upscale -> gblur 0.8 at 2x -> 864x480

Outputs:
  $XEPI_ROOT/verify_film/stages/06_final/trials/cut_<Cut>/<variant>.mp4
  $XEPI_ROOT/verify_film/stages/06_final/sheets/trial_<Cut>_crops.png
  results/stage6_postprocess_trials.json
  qa/STAGE6_POSTPROCESS_TRIALS.md
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import grid_metric as gm  # noqa: E402

HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
STAGE06 = ROOT / "verify_film" / "stages" / "06_final"
EDL_PATH = PROJECT / "results" / "stage6_edit_manifest.json"
OUT_JSON = PROJECT / "results" / "stage6_postprocess_trials.json"
OUT_MD = PROJECT / "qa" / "STAGE6_POSTPROCESS_TRIALS.md"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"

VARIANTS = [
    ("orig", ""),
    ("gblur04", "gblur=sigma=0.4"),
    ("hqdn3d_light", "hqdn3d=1.5:1.0:2.0:1.5"),
    ("up2down", "scale=1728:960:flags=lanczos,scale=864:480:flags=lanczos"),
    ("up2", "scale=1728:960:flags=lanczos"),
    ("up2_blur08_down", "scale=1728:960:flags=lanczos,gblur=sigma=0.8,scale=864:480:flags=lanczos"),
    ("up2_blur05_down", "scale=1728:960:flags=lanczos,gblur=sigma=0.5,scale=864:480:flags=lanczos"),
    ("up2down_gblur02", "scale=1728:960:flags=lanczos,scale=864:480:flags=lanczos,gblur=sigma=0.2"),
]
CRF = 16


def encode(src: Path, out: Path, vf: str) -> float:
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-an"]
    if vf:
        cmd += ["-vf", vf]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(CRF), "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(out)]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-400:])
    return round(time.time() - t0, 1)


def crop_png(video: Path, t: float, out: Path, upscaled: bool) -> None:
    """216x216 crop at native 864x480 coords (or 432x432 crop for 1728x960) -> 432x432."""
    if upscaled:
        vf = "crop=432:432:432:240"
    else:
        vf = "crop=216:216:216:120,scale=432:432:flags=neighbor"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video),
                    "-frames:v", "1", "-vf", vf, str(out)], check=True)


def make_sheet(cut: str, crops: list[tuple[str, Path]], out_png: Path) -> None:
    cw, ch, head = 432, 432, 36
    canvas = Image.new("RGB", (cw * len(crops), ch + head), (248, 245, 238))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype(FONT, 20)
    except Exception:
        font = ImageFont.load_default()
    for i, (name, p) in enumerate(crops):
        if p.exists():
            canvas.paste(Image.open(p).convert("RGB"), (i * cw, head))
        d.text((i * cw + 8, 6), name, font=font, fill=(35, 38, 38))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--cuts", default="S12-C3,S9-C3,S1-C1")
    ap.add_argument("--variants", default="")
    args = ap.parse_args()
    cuts = [c.strip() for c in args.cuts.split(",") if c.strip()]
    variants = [v for v in VARIANTS if (not args.variants or v[0] in args.variants.split(","))]
    edl = json.loads(EDL_PATH.read_text(encoding="utf-8"))
    by_cut = {r["cut"]: r for r in edl["cuts"]}
    doc = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "crf": CRF,
           "variants": [{"name": n, "vf": vf} for n, vf in variants], "cuts": {}}
    for cut in cuts:
        r = by_cut[cut]
        src = Path(r["approved_file"])
        tri_dir = STAGE06 / "trials" / f"cut_{cut}"
        tri_dir.mkdir(parents=True, exist_ok=True)
        t_mid = r["duration_sec"] * 0.5
        crops = []
        rows = {}
        for name, vf in variants:
            out = tri_dir / f"{name}.mp4"
            if name == "orig":
                out = src
                wall = 0.0
            elif out.exists():
                wall = -1.0
            else:
                wall = encode(src, out, vf)
            m = gm.measure(out, [16, 32])
            m["encode_wall"] = wall
            rows[name] = m
            cp = tri_dir / f"crop_{name}.png"
            crop_png(out, t_mid, cp, upscaled=(name == "up2"))
            crops.append((name, cp))
            print(f"{cut} {name}: p16={m['p16_x_med']}/{m['p16_y_med']} p32={m['p32_x_med']}/{m['p32_y_med']} "
                  f"sharp={m['sharpness_med']} size={m['size_mb']}MB wall={wall}", flush=True)
        sheet = STAGE06 / "sheets" / f"trial_{cut}_crops.png"
        make_sheet(cut, crops, sheet)
        doc["cuts"][cut] = {"candidate": r["candidate"], "file": str(src), "t_mid": round(t_mid, 3),
                            "sheet": str(sheet), "variants": rows}
    OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # markdown
    lines = ["# Stage 6 後処理トライアル（格子低減・2xアップスケール）", "",
             f"- 実施: {doc['date']} / CRF {CRF} (libx264 medium) / 対象: {', '.join(cuts)}",
             "- 指標: p16/p32 = 格子境界超過率（中央値 x/y、1.0=格子なし、大きいほど格子が強い）。"
             "`up2` は1728×960出力なので格子は p32 で測る。sharp = Laplacian分散（大きいほどシャープ）。", ""]
    for cut, cd in doc["cuts"].items():
        v = cd["variants"]
        lines += [f"## {cut}（{cd['candidate']}、t_mid={cd['t_mid']}s）", "",
                  "| variant | 解像度 | p16 x/y | p32 x/y | sharp | size MB | encode s |",
                  "|---|---|---:|---:|---:|---:|---:|"]
        for name, m in v.items():
            lines.append(f"| {name} | {m['width']}×{m['height']} | {m['p16_x_med']:.3f} / {m['p16_y_med']:.3f} | "
                         f"{m['p32_x_med']:.3f} / {m['p32_y_med']:.3f} | {m['sharpness_med']:.0f} | "
                         f"{m['size_mb']} | {m['encode_wall']} |")
        lines += ["", f"- クロップ比較シート: `{cd['sheet']}`", ""]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT_JSON} and {OUT_MD}")


if __name__ == "__main__":
    main()
