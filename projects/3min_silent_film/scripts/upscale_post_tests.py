#!/usr/bin/env python3
"""Stage 7 follow-up: ffmpeg-only post variants on top of the ESRGAN outputs.

Tests (no new inference - reuses upscale_trials/<Cut>/anime6b_2x.mp4 and anime6b_4x.mp4):
  2x_gb06 / 2x_gb09 / 2x_gb12 : light blur at 1728x960 (grid smoothing tradeoff)
  4x_down2 / 4x_down2_gb03    : 4x output downscaled to 1728x960
  4x_gb05                     : mild blur at 3456x1920
Measures grid periods (p16/p32/p64; plus p4/p8 for 4x outputs).

  ~/ComfyUI/.venv/bin/python scripts/upscale_post_tests.py
Outputs: results/stage7_upscale_post_tests.json, qa/STAGE7_UPSCALE_POST_TESTS.md
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import grid_metric as gm  # noqa: E402

HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
STAGE06 = HDD / "xepiflow/verify_film/stages/06_final"
TRIALS = STAGE06 / "upscale_trials"
OUT_JSON = PROJECT / "results" / "stage7_upscale_post_tests.json"
OUT_MD = PROJECT / "qa" / "STAGE7_UPSCALE_POST_TESTS.md"
CRF = 16

VARIANTS_2X = [
    ("2x_gb06", "gblur=sigma=0.6"),
    ("2x_gb09", "gblur=sigma=0.9"),
    ("2x_gb12", "gblur=sigma=1.2"),
    ("4x_down2", "scale=1728:960:flags=lanczos"),
    ("4x_down2_gb03", "scale=1728:960:flags=lanczos,gblur=sigma=0.3"),
    ("4x_down2_gb06", "scale=1728:960:flags=lanczos,gblur=sigma=0.6"),
]
VARIANTS_4X = [
    ("4x_gb05", "gblur=sigma=0.5"),
    ("4x_gb10", "gblur=sigma=1.0"),
]


def encode(src: Path, out: Path, vf: str) -> None:
    if out.exists() and out.stat().st_size > 0:
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-an", "-vf", vf,
           "-c:v", "libx264", "-preset", "medium", "-crf", str(CRF), "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("FAIL", out.name, r.stderr[-200:], flush=True)


def main() -> None:
    cuts = ["S12-C3", "S9-C3", "S1-C1"]
    doc = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "crf": CRF, "cuts": {}}
    for cut in cuts:
        cdir = TRIALS / cut
        src2 = cdir / "anime6b_2x.mp4"
        src4 = cdir / "anime6b_4x.mp4"
        rows = {}
        if src2.exists():
            rows["anime6b_2x"] = gm.measure(src2, [16, 32, 64])
            for name, vf in VARIANTS_2X:
                out = cdir / f"post_{name}.mp4"
                encode(src2, out, vf)
                if out.exists():
                    rows[name] = gm.measure(out, [16, 32, 64])
        if src4.exists():
            rows["anime6b_4x"] = gm.measure(src4, [4, 8, 16, 32, 64])
            for name, vf in VARIANTS_4X:
                out = cdir / f"post_{name}.mp4"
                encode(src4, out, vf)
                if out.exists():
                    rows[name] = gm.measure(out, [4, 8, 16, 32, 64])
        doc["cuts"][cut] = rows
        for name, m in rows.items():
            print(f"{cut} {name}: {m['width']}x{m['height']} p16={m['p16_x_med']}/{m['p16_y_med']} "
                  f"p32={m['p32_x_med']}/{m['p32_y_med']} sharp={m['sharpness_med']} size={m['size_mb']}MB",
                  flush=True)
        OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    L = ["# Stage 7 後処理テスト（ESRGAN出力への軽いブラー／4x→2x）", "",
         f"- 実施: {doc['date']} / CRF {CRF}",
         "- 2x系 = 1728×960 / 4x系 = 3456×1920。p4/p8 は 4x 出力の細かい周期チェック用。", ""]
    for cut, rows in doc["cuts"].items():
        L += [f"## {cut}", "", "| variant | 解像度 | p16 x/y | p32 x/y | sharp | size MB |", "|---|---|---:|---:|---:|---:|"]
        for name, m in rows.items():
            L.append(f"| {name} | {m['width']}×{m['height']} | {m['p16_x_med']} / {m['p16_y_med']} | "
                     f"{m['p32_x_med']} / {m['p32_y_med']} | {m['sharpness_med']} | {m['size_mb']} |")
        L.append("")
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT_JSON} and {OUT_MD}")


if __name__ == "__main__":
    main()
