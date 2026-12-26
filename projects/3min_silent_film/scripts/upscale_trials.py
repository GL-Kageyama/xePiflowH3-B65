#!/usr/bin/env python3
"""Stage 7 trial: upscale patterns (Real-ESRGAN / UltraSharp) + grid metrics + crop sheets.

Runs scripts/upscale_video.py (spandrel on XPU) for each pattern on sample cuts, measures the
16px-grid boundary excess (p16/p32/p64), sharpness and size, and builds crop sheets.

  ~/ComfyUI/.venv/bin/python scripts/upscale_trials.py --cuts S12-C3,S9-C3,S1-C1
Outputs:
  $XEPI_ROOT/verify_film/stages/06_final/upscale_trials/<Cut>/<pattern>.mp4
  $XEPI_ROOT/verify_film/stages/06_final/sheets/upscale_trial_<Cut>.png
  results/stage7_upscale_trials.json, qa/STAGE7_UPSCALE_TRIALS.md
"""
from __future__ import annotations

import argparse
import json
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
ROOT = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow")
STAGE06 = ROOT / "verify_film" / "stages" / "06_final"
TRIALS = STAGE06 / "upscale_trials"
SHEETS = STAGE06 / "sheets"
EDL = PROJECT / "results" / "stage6_edit_manifest.json"
OUT_JSON = PROJECT / "results" / "stage7_upscale_trials.json"
OUT_MD = PROJECT / "qa" / "STAGE7_UPSCALE_TRIALS.md"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
VENV_PY = "/home/kage/ComfyUI/.venv/bin/python"

PATTERNS = [
    # name, model, target (WxH; "" = native 4x), post filter
    ("anime6b_2x", "RealESRGAN_x4plus_anime_6B.safetensors", "1728x960", ""),
    ("anime6b_2x_gb03", "RealESRGAN_x4plus_anime_6B.safetensors", "1728x960", "gblur=sigma=0.3"),
    ("anime6b_4x", "RealESRGAN_x4plus_anime_6B.safetensors", "", ""),
    ("x4plus_2x", "RealESRGAN_x4plus.pth", "1728x960", ""),
    ("ultra_2x", "4x-UltraSharp.pt", "1728x960", ""),
]
PERIODS = [16, 32, 64]
CRF = 16


def run_upscale(src: Path, out: Path, model: str, target: str, post: str, stats: Path) -> dict:
    if out.exists() and out.stat().st_size > 0:
        print(f"reuse {out.name}", flush=True)
        return {}
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [VENV_PY, str(HERE / "upscale_video.py"), "--video", str(src), "--model", model,
           "--out", str(out), "--half", "--batch", "4", "--crf", str(CRF), "--stats", str(stats)]
    if target:
        cmd += ["--target", target]
    if post:
        cmd += ["--post", post]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"FAIL {out.name}: {r.stderr[-300:]}", flush=True)
    print(f"  {out.name}: wall={time.time() - t0:.1f}s {(r.stdout.strip().splitlines() or [''])[-1]}", flush=True)
    return {}


def crop_tile(video: Path, t: float, scale_factor: int, out: Path) -> None:
    """Same field of view (216x216 of the 864x480 source) shown as 432x432."""
    if scale_factor == 1:
        vf = "crop=216:216:216:120,scale=432:432:flags=neighbor"
    elif scale_factor == 2:
        vf = "crop=432:432:432:240"
    else:  # 4x
        vf = "crop=864:864:864:480,scale=432:432:flags=lanczos"
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video),
                    "-frames:v", "1", "-vf", vf, str(out)], check=True)


def make_sheet(tiles: list[tuple[str, Path]], out_png: Path) -> None:
    cw, ch, head = 432, 432, 34
    canvas = Image.new("RGB", (cw * len(tiles), ch + head), (248, 245, 238))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype(FONT, 19)
    except Exception:
        font = ImageFont.load_default()
    for i, (label, p) in enumerate(tiles):
        if p.exists():
            canvas.paste(Image.open(p).convert("RGB"), (i * cw, head))
        d.text((i * cw + 6, 5), label, font=font, fill=(35, 38, 38))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cuts", default="S12-C3,S9-C3,S1-C1")
    ap.add_argument("--patterns", default="")
    ap.add_argument("--skip-run", action="store_true")
    args = ap.parse_args()
    cuts = [c.strip() for c in args.cuts.split(",") if c.strip()]
    wanted = {p.strip() for p in args.patterns.split(",") if p.strip()} if args.patterns else None
    pats = [p for p in PATTERNS if not wanted or p[0] in wanted]
    edl = json.loads(EDL.read_text(encoding="utf-8"))
    by_cut = {r["cut"]: r for r in edl["cuts"]}
    prev = json.loads(OUT_JSON.read_text(encoding="utf-8")) if OUT_JSON.exists() else {}
    doc = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "crf": CRF, "periods": PERIODS,
           "patterns": [{"name": n, "model": m, "target": t, "post": po} for n, m, t, po in pats],
           "cuts": dict(prev.get("cuts") or {})}
    for cut in cuts:
        r = by_cut[cut]
        src = Path(r["approved_file"])
        t_mid = r["duration_sec"] * 0.5
        cdir = TRIALS / cut
        rows = {"orig": gm.measure(src, PERIODS)}
        tiles = [(f"orig 864x480 (2x nearest)", cdir / f"crop_orig.png")]
        crop_tile(src, t_mid, 1, cdir / "crop_orig.png")
        for name, model, target, post in pats:
            out = cdir / f"{name}.mp4"
            if not args.skip_run:
                run_upscale(src, out, model, target, post, cdir / f"{name}.stats.json")
            if not out.exists():
                print(f"SKIP {cut} {name} (missing)", flush=True)
                continue
            m = gm.measure(out, PERIODS)
            m["target"] = target or "native"
            m["post"] = post
            rows[name] = m
            sf = 2 if m["width"] <= 1728 else 4
            cp = cdir / f"crop_{name}.png"
            crop_tile(out, t_mid, sf, cp)
            tiles.append((f"{name} {m['width']}x{m['height']}", cp))
            print(f"{cut} {name}: {m['width']}x{m['height']} p16={m['p16_x_med']}/{m['p16_y_med']} "
                  f"p32={m['p32_x_med']}/{m['p32_y_med']} p64={m['p64_x_med']}/{m['p64_y_med']} "
                  f"sharp={m['sharpness_med']} size={m['size_mb']}MB", flush=True)
        sheet = SHEETS / f"upscale_trial_{cut}.png"
        make_sheet(tiles, sheet)
        doc["cuts"][cut] = {"source": str(src), "candidate": r["candidate"], "t_mid": round(t_mid, 3),
                            "sheet": str(sheet), "patterns": rows}
        OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # markdown
    L = ["# Stage 7 アップスケール試作（Real-ESRGAN / UltraSharp + 格子指標）", "",
         f"- 実施: {doc['date']} / CRF {CRF} / 対象: {', '.join(cuts)}",
         "- 指標: p16/p32/p64 = 格子境界超過率（中央値 x/y、1.0=格子なし）。2x出力では元16px格子は p32 に現れる。",
         "  sharp = Laplacian分散（同解像度内の比較のみ意味あり）。", ""]
    for cut, cd in doc["cuts"].items():
        L += [f"## {cut}（{cd['candidate']}）", "",
              "| pattern | 解像度 | p16 x/y | p32 x/y | p64 x/y | sharp | size MB |", "|---|---|---:|---:|---:|---:|---:|"]
        for name, m in cd["patterns"].items():
            L.append(f"| {name} | {m['width']}×{m['height']} | {m['p16_x_med']} / {m['p16_y_med']} | "
                     f"{m['p32_x_med']} / {m['p32_y_med']} | {m['p64_x_med']} / {m['p64_y_med']} | "
                     f"{m['sharpness_med']} | {m['size_mb']} |")
        L += ["", f"- 比較シート: `{cd['sheet']}`", ""]
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT_JSON} and {OUT_MD}")


if __name__ == "__main__":
    main()
