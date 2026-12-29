#!/usr/bin/env python3
"""Collect Stage 6 deliverables: ffprobe + sha256 + grid metrics -> media manifest & QA report.

Writes:
  results/stage6_final_media.json
  $XEPI_ROOT/verify_film/stages/06_final/reports/media_manifest.json
  qa/STAGE6_FINAL_EDIT_REPORT.md
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
STAGE06 = ROOT / "verify_film" / "stages" / "06_final"
OUT_JSON = PROJECT / "results" / "stage6_final_media.json"
OUT_MD = PROJECT / "qa" / "STAGE6_FINAL_EDIT_REPORT.md"

FILMS = [
    ("film_v1_with_audio.mp4", "baseline with generated audio", STAGE06 / "with_audio" / "film_v1_with_audio.mp4"),
    ("film_v1_silent.mp4", "baseline silent (no audio stream)", STAGE06 / "silent" / "film_v1_silent.mp4"),
    ("film_v1_silent_up2down_trial.mp4", "trial: 2x upscale->downscale (grid fix, light)",
     STAGE06 / "trials" / "film_v1_silent_up2down_trial.mp4"),
    ("film_v1_silent_up2_blur05_down_trial.mp4", "trial: 2x upscale + gblur0.5 + downscale (grid fix, stronger)",
     STAGE06 / "trials" / "film_v1_silent_up2_blur05_down_trial.mp4"),
    ("film_v1_up2x_trial_silent.mp4", "trial: 2x upscale 1728x960 (silent)", STAGE06 / "trials" / "film_v1_up2x_trial_silent.mp4"),
    ("film_v1_up2x_trial_with_audio.mp4", "trial: 2x upscale 1728x960 (with audio)", STAGE06 / "trials" / "film_v1_up2x_trial_with_audio.mp4"),
]


def load(p: Path, default=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def build_manifest() -> dict:
    sys.path.insert(0, str(HERE))
    import assemble_film as af  # noqa: E402
    grid = {}
    for p in ("results/stage6_grid_metric_film_v1.json", "results/stage6_grid_metric_film_trials.json"):
        for v in (load(PROJECT / p, {}) or {}).get("videos", []):
            grid[v["name"]] = v
    films = []
    for name, role, path in FILMS:
        if not path.exists():
            print(f"SKIP missing {name}")
            continue
        info = af.ffprobe(path)
        g = grid.get(name) or {}
        films.append({
            "name": name, "role": role, "path": str(path), "sha256": sha256(path),
            "size_mb": info.get("size_mb"), "width": info.get("width"), "height": info.get("height"),
            "frames": info.get("nb_frames"), "duration": info.get("duration"),
            "has_audio": info.get("has_audio"), "audio": info.get("audio"),
            "video_codec": info.get("video_codec"), "pix_fmt": info.get("pix_fmt"),
            "grid": {k: g.get(k) for k in ("p16_x_med", "p16_y_med", "p16_x_p90", "p16_y_p90",
                                           "p32_x_med", "p32_y_med", "p32_x_p90", "p32_y_p90",
                                           "sharpness_med") if g.get(k) is not None},
        })
    edl = load(PROJECT / "results" / "stage6_edit_manifest.json", {})
    doc = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "stage": "06_final",
           "title": edl.get("title"), "cut_count": edl.get("cut_count"),
           "total_frames": edl.get("total_frames"), "duration_sec": edl.get("duration_sec"),
           "edl": "results/stage6_edit_manifest.json",
           "selection_table": "results/stage6_cut_selection_table.md",
           "swap_pool": "results/stage6_swap_candidates.json",
           "media_note": ("Final mp4 media live on the HDD under 06_final/. Git LFS uploads to this public fork "
                          "are rejected (see .gitattributes note); media stays on HDD and is referenced by "
                          "path + sha256 here. Repo holds EDL/table/reports only."),
           "films": films}
    OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (STAGE06 / "reports").mkdir(parents=True, exist_ok=True)
    (STAGE06 / "reports" / "media_manifest.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return doc


def write_markdown(doc: dict) -> None:
    trials = load(PROJECT / "results" / "stage6_postprocess_trials.json", {}) or {}
    L = ["# Stage 6 最終編集レポート（2026-12-26）", "",
         f"- 作品: {doc['title']} / {doc['cut_count']}カット / {doc['total_frames']}f / {doc['duration_sec']}秒 @ 24fps / 864×480",
         "- EDL（差し替え可能）: `results/stage6_edit_manifest.json`",
         "- **採用表（カット別・タイムコード付き）: `results/stage6_cut_selection_table.md`**",
         "- 差し替え候補プール（全候補のHDDパス）: `results/stage6_swap_candidates.json`",
         "- 生成スクリプト: `scripts/assemble_film.py`（`--make-edl` / `--build` / `--swap Cut=path` / 試作 `--vf`）",
         "", "## 1. 最終動画（ベースライン）", "",
         "| ファイル | 内容 | frames | 尺 | 解像度 | 音声 | サイズ | sha256 |", "|---|---|---:|---:|---|---|---:|---|"]
    for f in doc["films"]:
        if "baseline" in f["role"]:
            L.append(f"| `{f['path']}` | {f['role']} | {f['frames']} | {f['duration']}s | {f['width']}×{f['height']} | "
                     f"{'あり' if f['has_audio'] else 'なし'} | {f['size_mb']}MB | `{f['sha256'][:16]}` |")
    L += ["",
          "- 連結は ffmpeg concat demuxer の**ストリームコピー**（再エンコードなし）。",
          "- 音声付きは生成音声（AAC 32kHz stereo）を保持（無声化前の素材）。無声版は音声ストリームなし。",
          "- 両版とも 4322 frames・28カット順を確認（`results/stage6_ffprobe_report.json`）。",
          "", "## 2. 後処理トライアル（格子低減・2xアップスケール）", "",
          "16px 格子は VAE 構造由来でワークフロー回避不可（`docs/verification/07_3min_silent_film/H3_VAE_GRID_NOTE_ja.md`）。",
          "サンプル3カット（S12-C3 / S9-C3 / S1-C1）とフル尺で後処理の効果を実測した。",
          "詳細: `qa/STAGE6_POSTPROCESS_TRIALS.md`、`results/stage6_postprocess_trials.json`、",
          "クロップ比較: `$XEPI_ROOT/verify_film/stages/06_final/sheets/trial_<Cut>_crops.png`。",
          "", "### 2.1 サンプル3カット（orig 比）", "",
          "| variant | 内容 | p16 x/y（3カット平均） | sharp 比 |", "|---|---|---:|---:|"]
    desc = {"orig": "無加工", "gblur04": "gblur σ=0.4", "hqdn3d_light": "hqdn3d 弱め",
            "up2down": "2x lanczos→ダウン", "up2down_gblur02": "2x→ダウン→gblur 0.2",
            "up2_blur05_down": "2x→gblur 0.5→ダウン", "up2_blur08_down": "2x→gblur 0.8→ダウン",
            "up2": "2x lanczos 出力 1728×960"}
    if trials:
        cuts = list(trials["cuts"].values())
        b_sh = sum(c["variants"]["orig"]["sharpness_med"] for c in cuts) / len(cuts)
        for v, d in desc.items():
            vals = [c["variants"][v] for c in cuts if v in c["variants"]]
            if not vals:
                continue
            p16 = sum((m["p16_x_med"] + m["p16_y_med"]) / 2 for m in vals) / len(vals)
            sh = sum(m["sharpness_med"] for m in vals) / len(vals)
            L.append(f"| {v} | {d} | {p16:.3f} | {sh / b_sh:.2f} |")
    L += ["", "### 2.2 フル尺トライアル", "",
          "| フィルム | 解像度 | p16 x/y med | p16 x/y p90 | p32 x/y med | sharp | サイズ |", "|---|---|---:|---:|---:|---:|---:|"]
    for f in doc["films"]:
        if "trial" in f["role"] and f["grid"]:
            g = f["grid"]
            L.append(f"| `{f['name']}` | {f['width']}×{f['height']} | {g.get('p16_x_med')} / {g.get('p16_y_med')} | "
                     f"{g.get('p16_x_p90')} / {g.get('p16_y_p90')} | {g.get('p32_x_med')} / {g.get('p32_y_med')} | "
                     f"{g.get('sharpness_med')} | {f['size_mb']}MB |")
    L += ["", "### 2.3 結論（提案・人間確認待ち）", "",
          "- 格子低減は**限定的**: フル尺 p16 y は baseline 1.119 → `up2down` 1.104 / `up2_blur05_down` 1.099。",
          "  シャープネスは `up2down` 340→311（−8.5%）、`up2_blur05_down` 340→268（−21%）。",
          "- `gblur04` / `hqdn3d_light` は p16 がわずかに増え、シャープネス減が大きい（非推奨）。",
          "- 2x アップスケール単独（`up2`）は格子を**増幅**（1728×960 で p16 1.26/1.24、p32 1.30/1.28）。",
          "  2x を正式採用するなら格子対策との併用か、学習ベース（Real-ESRGAN 等）の別検討が必要。",
          "- 推奨: 正式版はベースライン `film_v1`（with_audio / silent）。格子が気になる場合の選択肢として",
          "  `film_v1_silent_up2down_trial.mp4`（軽い低減）と `film_v1_silent_up2_blur05_down_trial.mp4`（強め・ソフト）を用意。",
          "  2x 版（`film_v1_up2x_trial_*`）は試作として保持（正式採用は未定）。",
          "", "## 3. カット差し替え（再編集）手順", "",
          "1. `results/stage6_cut_selection_table.md` で対象カットの現行採用とタイムコードを確認。",
          "2. `results/stage6_swap_candidates.json` から差し替え候補のHDDパスを選ぶ。",
          "3. `python3 scripts/assemble_film.py --swap S9-C3=<mp4の絶対パス> --make-edl`（EDL・採用表を更新）。",
          "4. `python3 scripts/assemble_film.py --build`（約0.3秒/本、ストリームコピーで再連結）。",
          "5. `python3 scripts/stage6_report.py` で本レポート・メディアマニフェストを再生成。", "",
          "## 4. メディアの保存", "",
          "- 最終メディアは HDD: `$XEPI_ROOT/verify_film/stages/06_final/{with_audio,silent,trials,sheets,reports}/`。",
          "- Git LFS はこの公開フォークではアップロード不可（`.gitattributes` の注記）。リポジトリには",
          "  EDL・採用表・レポート・指標JSON のみをコミットし、メディアはパスと sha256（`results/stage6_final_media.json`）で参照。",
          ""]
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")


def main() -> None:
    doc = build_manifest()
    write_markdown(doc)
    print(f"wrote {OUT_JSON} and {OUT_MD} ({len(doc['films'])} films)")


if __name__ == "__main__":
    main()
