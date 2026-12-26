#!/usr/bin/env python3
"""Stage 8 report: manual edit (クジラ2.mp4) analysis -> rebuilt film from sources + upscales.

Outputs:
  results/stage8_manual_final_media.json
  qa/STAGE8_MANUAL_EDIT_REPORT.md
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import assemble_film as af  # noqa: E402

HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
STAGE06 = HDD / "xepiflow/verify_film/stages/06_final"
OUT_JSON = PROJECT / "results" / "stage8_manual_final_media.json"
OUT_MD = PROJECT / "qa" / "STAGE8_MANUAL_EDIT_REPORT.md"
M = STAGE06 / "manual_edit"

FILMS = [
    ("film_v2_manual_with_audio.mp4", "rebuilt from sources (with audio)", M / "film_v2_manual_with_audio.mp4"),
    ("film_v2_manual_silent.mp4", "rebuilt from sources (silent)", M / "film_v2_manual_silent.mp4"),
    ("film_v2_manual_anime6b_2x_with_audio.mp4", "2x 1728x960 with audio",
     M / "upscaled/anime6b_2x/film_v2_manual_anime6b_2x_with_audio.mp4"),
    ("film_v2_manual_anime6b_2x_silent.mp4", "2x 1728x960 silent",
     M / "upscaled/anime6b_2x/film_v2_manual_anime6b_2x_silent.mp4"),
    ("film_v2_manual_anime6b_4x_with_audio.mp4", "4x 3456x1920 with audio",
     M / "upscaled/anime6b_4x/film_v2_manual_anime6b_4x_with_audio.mp4"),
    ("film_v2_manual_anime6b_4x_silent.mp4", "4x 3456x1920 silent",
     M / "upscaled/anime6b_4x/film_v2_manual_anime6b_4x_silent.mp4"),
]


def load(p: Path, default=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def collect() -> dict:
    grid = {}
    for v in (load(PROJECT / "results/stage8_grid_metric_upscaled_films.json", {}) or {}).get("videos", []):
        grid[v["name"]] = v
    films = []
    for name, role, path in FILMS:
        if not path.exists():
            print("SKIP missing", name)
            continue
        info = af.ffprobe(path)
        g = grid.get(name) or {}
        films.append({
            "name": name, "role": role, "path": str(path), "sha256": sha256(path),
            "width": info.get("width"), "height": info.get("height"), "frames": info.get("nb_frames"),
            "duration": info.get("duration"), "has_audio": info.get("has_audio"),
            "size_mb": info.get("size_mb"),
            "grid": {k: g.get(k) for k in ("p16_x_med", "p16_y_med", "p32_x_med", "p32_y_med",
                                           "p64_x_med", "p64_y_med", "sharpness_med") if g.get(k) is not None},
        })
    doc = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "stage": "stage8_manual_edit",
           "analysis": load(PROJECT / "results/stage8_manual_edit_analysis.json", {}).get("segments"),
           "edl": "results/stage8_manual_edit_manifest.json",
           "model": "RealESRGAN_x4plus_anime_6B.safetensors",
           "films": films,
           "stats": {"2x": load(PROJECT / "results/stage8_upscale_film_2x.json", {}),
                     "4x": load(PROJECT / "results/stage8_upscale_film_4x.json", {})},
           "media_note": "Media on HDD under 06_final/manual_edit/; repo holds EDL/reports only."}
    OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return doc


def write_md(doc: dict) -> None:
    ana = load(PROJECT / "results/stage8_manual_edit_analysis.json", {}) or {}
    edl = load(PROJECT / "results/stage8_manual_edit_manifest.json", {}) or {}
    L = ["# Stage 8 手動カット割り（クジラ2.mp4）解析・再構成レポート（2026-12-26）", "",
         f"- 入力（Mac/iMovie 書き出し）: `{ana.get('export')}` — "
         f"{ana.get('export_probe', {}).get('width')}×{ana.get('export_probe', {}).get('height')}, "
         f"{ana.get('export_probe', {}).get('fps', 0):.3f}fps, {ana.get('export_probe', {}).get('frames')}f, 131.798s",
         "- 解析: `scripts/analyze_manual_edit.py`（`qa/STAGE8_MANUAL_EDIT_ANALYSIS.md`、"
         "`results/stage8_manual_edit_analysis.json`）", "",
         "## 1. 解析結果", "",
         f"- **{ana.get('segments')} カット**（元28 → 20、**削除 {len(ana.get('dropped_cuts', []))} カット**）、全カット元クリップ全長（トリムなし）、順序変更あり",
         f"- 削除カット: {', '.join(ana.get('dropped_cuts', []))}",
         "- 差し替え: **S2-C1 は承認外候補 `S2-C1__s2s02`**（seed 8502, stage2_pilot、desktopのファイルと sha256 一致）",
         f"- 合計 {ana.get('covered_frames')} フレーム = 24fps で 131.667 秒（Mac 書き出しは 23.976fps で 131.798 秒）",
         "", "| # | Cut | 候補 | seed | frames | 秒 | Mac書き出し時間 | 一致 |", "|---:|---|---|---:|---:|---:|---|---|"]
    for c in ana.get("cuts", []):
        L.append(f"| {c['order']} | {c['cut']} | `{c['candidate']}` | {c['seed']} | {c['src_frames']} | "
                 f"{c['src_duration_sec']:.2f} | {c['export_start_sec']:.2f}–{c['export_end_sec']:.2f}s | "
                 f"{c['match_score_mean']:.3f} |")
    L += ["", "## 2. 再構成（元クリップから再連結、Mac の再エンコードを経由しない）", "",
          f"- EDL: `{doc['edl']}`（20カット, {edl.get('total_frames')}f, {edl.get('duration_sec')}s）",
          "- `python3 scripts/assemble_film.py --edl results/stage8_manual_edit_manifest.json --build "
          "--out-subdir manual_edit --name film_v2_manual --audio-mode both`", "",
          "| ファイル | 内容 | 解像度 | frames | 尺 | 音声 | サイズ | 格子 p16 x/y | 格子 p32 x/y | sharp | sha256 |",
          "|---|---|---|---:|---:|---|---:|---:|---:|---:|---|"]
    for f in doc["films"]:
        g = f["grid"] or {}
        gm_ = (lambda k: g.get(k) if g.get(k) is not None else "—")
        L.append(f"| `{f['name']}` | {f['role']} | {f['width']}×{f['height']} | {f['frames']} | {f['duration']}s | "
                 f"{'あり' if f['has_audio'] else 'なし'} | {f['size_mb']}MB | {gm_('p16_x_med')}/{gm_('p16_y_med')} | "
                 f"{gm_('p32_x_med')}/{gm_('p32_y_med')} | {gm_('sharpness_med')} | `{f['sha256'][:16]}` |")
    L += ["",
          "- 保存先: `$XEPI_ROOT/verify_film/stages/06_final/manual_edit/`（`film_v2_manual_*.mp4`、"
          "`upscaled/anime6b_2x/`、`upscaled/anime6b_4x/`）",
          "- アップスケール: Stage 7 と同じ `RealESRGAN_x4plus_anime_6B`（spandrel, XPU, fp16, batch 4、"
          "`scripts/upscale_manual_film.sh`）。2x 推奨 / 4x は最大解像度版。",
          "- Mac 書き出しは 1280×720/23.976fps かつ再エンコード済みのためスケール・fpsが変わる。"
          "本再構成版は元の 864×480/24fps を維持し、そこからアップスケールしている。",
          "- 境界確認シート: `06_final/sheets/manual_edit_boundaries.png`",
          ""]
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")


def main() -> None:
    doc = collect()
    write_md(doc)
    print(f"wrote {OUT_JSON} and {OUT_MD} ({len(doc['films'])} films)")


if __name__ == "__main__":
    main()
