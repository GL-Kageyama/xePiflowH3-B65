#!/usr/bin/env python3
"""Stage 7 report: upscale (Real-ESRGAN anime_6B) + grid analysis.

Consolidates results/stage7_upscale_trials.json, stage7_upscale_post_tests.json,
stage7_grid_notch_test.json, stage7_grid_metric_upscaled_films.json and the full-film
outputs under 06_final/upscaled/ into:
  results/stage7_upscale_final_media.json (paths + sha256 + ffprobe + grid)
  qa/STAGE7_UPSCALE_REPORT.md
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
OUT_JSON = PROJECT / "results" / "stage7_upscale_final_media.json"
OUT_MD = PROJECT / "qa" / "STAGE7_UPSCALE_REPORT.md"

FILMS = [
    ("film_v1_anime6b_2x_with_audio.mp4", "2x 1728x960, with generated audio",
     STAGE06 / "upscaled/anime6b_2x/film_v1_anime6b_2x_with_audio.mp4"),
    ("film_v1_anime6b_2x_silent.mp4", "2x 1728x960, silent",
     STAGE06 / "upscaled/anime6b_2x/film_v1_anime6b_2x_silent.mp4"),
    ("film_v1_anime6b_4x_with_audio.mp4", "4x 3456x1920, with generated audio",
     STAGE06 / "upscaled/anime6b_4x/film_v1_anime6b_4x_with_audio.mp4"),
    ("film_v1_anime6b_4x_silent.mp4", "4x 3456x1920, silent",
     STAGE06 / "upscaled/anime6b_4x/film_v1_anime6b_4x_silent.mp4"),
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
    for v in (load(PROJECT / "results/stage7_grid_metric_upscaled_films.json", {}) or {}).get("videos", []):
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
            "fps": info.get("fps"), "duration": info.get("duration"), "has_audio": info.get("has_audio"),
            "size_mb": info.get("size_mb"), "bit_rate": info.get("bit_rate"),
            "grid": {k: g.get(k) for k in ("p16_x_med", "p16_y_med", "p16_x_p90", "p16_y_p90",
                                           "p16_x_max", "p16_y_max",
                                           "p32_x_med", "p32_y_med", "p64_x_med", "p64_y_med",
                                           "sharpness_med") if g.get(k) is not None},
        })
    base = load(PROJECT / "results/stage6_final_media.json", {}) or {}
    base_grid = next((f.get("grid") for f in base.get("films", []) if f["name"] == "film_v1_silent.mp4"), {})
    doc = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "stage": "stage7_upscale",
           "model": "RealESRGAN_x4plus_anime_6B.safetensors (spandrel, XPU, fp16, batch 4)",
           "baseline_864x480": {"name": "film_v1_silent.mp4", "grid": base_grid},
           "films": films,
           "stats": {"2x": load(PROJECT / "results/stage7_upscale_film_2x.json", {}),
                     "4x": load(PROJECT / "results/stage7_upscale_film_4x.json", {})},
           "media_note": ("Upscaled films are stored on the HDD under 06_final/upscaled/; repo holds reports only "
                          "(Git LFS uploads to this public fork are rejected).")}
    OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return doc


def write_md(doc: dict) -> None:
    trials = load(PROJECT / "results/stage7_upscale_trials.json", {}) or {}
    post = load(PROJECT / "results/stage7_upscale_post_tests.json", {}) or {}
    notch = load(PROJECT / "results/stage7_grid_notch_test.json", {}) or {}
    L = ["# Stage 7 アップスケール＋格子低減 レポート（2026-12-26）", "",
         f"- モデル: **{doc['model']}**（`scripts/upscale_video.py`、fp16・batch 4）",
         "- 指標: p16/p32/p64 = 格子境界超過率（中央値 x/y、1.0=格子なし）。2x出力では元16px格子は p32 に、4xでは p64 に移る。",
         "- 詳細データ: `results/stage7_upscale_trials.json`（モデル比較）/ `stage7_upscale_post_tests.json`（後処理）/ "
         "`stage7_grid_notch_test.json`（FFTノッチ）/ `stage7_upscale_final_media.json`（完成メディア）",
         "", "## 1. 結論（推奨）", "",
         "- **推奨: anime_6B → 2x（1728×960）**。3カットすべてで最もシャープ（sharp: S12-C3 502→601、S9-C3 464→558、S1-C1 953→899 ※解像度2x）",
         "  かつ格子はやや減（p16 y: S12-C3 1.150→1.102、S1-C1 1.118→1.074、S9-C3 1.080→1.074）。",
         "- **最大解像度: anime_6B → 4x（3456×1920）**。ディテールは増えるが、4xで p16 1.13〜1.15 / p64 1.14〜1.21 の微細周期が残る（ESRGAN固有）。",
         "- **格子低減の後処理は効果なし**: gblur(0.6〜1.2)・hqdn3d・4x→2x ダウンスケール・4xブラーはいずれも p16/p32 を改善せず、シャープネスだけ低下。",
         "- **FFTコム（ノッチ）フィルタは逆効果**（p16 1.10→1.27、p32 1.14→1.38）。リンギングが新たな周期を作るため不採用。",
         "- 他モデル（RealESRGAN_x4plus / 4x-UltraSharp）は格子は同等だがシャープネスが大幅低（sharp 316〜327 vs 601）。",
         "", "## 2. モデル比較（サンプル3カット、`stage7_upscale_trials.json`）", ""]
    for cut, cd in (trials.get("cuts") or {}).items():
        L += [f"### {cut}（{cd.get('candidate')}）", "",
              "| pattern | 解像度 | p16 x/y | p32 x/y | p64 x/y | sharp | size MB |", "|---|---|---:|---:|---:|---:|---:|"]
        for name, m in cd["patterns"].items():
            L.append(f"| {name} | {m['width']}×{m['height']} | {m['p16_x_med']} / {m['p16_y_med']} | "
                     f"{m['p32_x_med']} / {m['p32_y_med']} | {m['p64_x_med']} / {m['p64_y_med']} | "
                     f"{m['sharpness_med']} | {m['size_mb']} |")
        L.append("")
    L += ["## 3. 後処理テスト（ESRGAN出力への ffmpeg フィルタ、`stage7_upscale_post_tests.json`）", "",
          "| cut | variant | p16 x/y | p32 x/y | sharp |", "|---|---|---:|---:|---:|"]
    for cut, rows in (post.get("cuts") or {}).items():
        for name, m in rows.items():
            if name.startswith("anime6b_4x") or name in ("anime6b_2x", "2x_gb06", "2x_gb09",
                                                         "4x_down2", "4x_down2_gb03", "4x_gb05"):
                L.append(f"| {cut} | {name} | {m['p16_x_med']}/{m['p16_y_med']} | "
                         f"{m['p32_x_med']}/{m['p32_y_med']} | {m['sharpness_med']} |")
    L += ["", "※ 2x_gb09/2x_gb12/4x_down2_gb06/4x_gb10 はさらに悪化または同等のため表を省略（JSON参照）。", ""]
    if notch:
        L += ["## 4. FFTコム（ノッチ）テスト（不採用、`stage7_grid_notch_test.json`）", "",
              "| variant | p16 x/y | p32 x/y | sharp |", "|---|---:|---:|---:|"]
        for name, m in (notch.get("variants") or {}).items():
            L.append(f"| {name} | {m['p16_x_med']}/{m['p16_y_med']} | {m['p32_x_med']}/{m['p32_y_med']} | {m['sharpness_med']} |")
        L.append("")
    L += ["## 5. フル尺出力（`06_final/upscaled/`）", "",
          "| ファイル | 解像度 | frames | 尺 | 音声 | サイズ | p16 x/y | p32 x/y | p64 x/y | sharp | sha256 |",
          "|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|"]
    bg = doc.get("baseline_864x480", {}).get("grid", {})
    if bg:
        L.append(f"| （基準）film_v1_silent.mp4 | 864×480 | 4322 | 180.0837s | なし | 73.3MB | "
                 f"{bg.get('p16_x_med')}/{bg.get('p16_y_med')} | {bg.get('p32_x_med')}/{bg.get('p32_y_med')} | - | "
                 f"{bg.get('sharpness_med')} | - |")
    for f in doc["films"]:
        g = f["grid"]
        gm_ = (lambda k: g.get(k) if g.get(k) is not None else "—")
        L.append(f"| `{f['name']}` | {f['width']}×{f['height']} | {f['frames']} | {f['duration']}s | "
                 f"{'あり' if f['has_audio'] else 'なし'} | {f['size_mb']}MB | {gm_('p16_x_med')}/{gm_('p16_y_med')} | "
                 f"{gm_('p32_x_med')}/{gm_('p32_y_med')} | {gm_('p64_x_med')}/{gm_('p64_y_med')} | "
                 f"{gm_('sharpness_med')} | `{f['sha256'][:16]}` |")
    L += ["",
          "- フル尺は H3 ComfyUI を停止して実行（VRAM確保）。anime_6B 2x ≒ 0.26秒/f（4322f で約19分）、4x も推論時間は同等＋エンコード増。",
          "- **batch 8 は XPU でハング**（100% CPU のまま進まない）→ batch 4 固定。fp16 で 0.85→0.35 秒/f。",
          "- 生成コマンド: `bash scripts/upscale_full_film.sh`（2x→4x を順に実行、`--with-audio` で音声コピー、silent は ffmpeg `-c:v copy -an` で派生）",
          "- 再現: `~/ComfyUI/.venv/bin/python scripts/upscale_video.py --video <in> --model RealESRGAN_x4plus_anime_6B.safetensors "
          "--out <out> --target 1728x960 --half --batch 4 --with-audio`",
          "- 試作比較シート: `06_final/sheets/upscale_trial_<Cut>.png`（orig / anime6b_2x / anime6b_2x_gb03 / anime6b_4x / x4plus_2x / ultra_2x）",
          "- メディアは LFS 不可のため HDD 保管（`results/stage7_upscale_final_media.json` に sha256）。",
          ""]
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")


def main() -> None:
    doc = collect()
    write_md(doc)
    print(f"wrote {OUT_JSON} and {OUT_MD} ({len(doc['films'])} films)")


if __name__ == "__main__":
    main()
