#!/usr/bin/env python3
"""Export the 28 approved cut clips into ONE directory for hand editing (iMovie etc.).

Output: $XEPI_ROOT/verify_film/stages/06_final/imovie_assets/
    01_S1-C1_8501_s2s02.mp4 ... 28_S12-C3_7506_s2s01.mp4  (film order, zero-padded)
    cut_list.csv                 mapping (order / filename / cut / candidate / seed / loop / tc / sha256)
    CUT_SELECTION_TABLE.md       copy of results/stage6_cut_selection_table.md
    README.txt                   spec + notes
    _reference/                  film_v1_silent.mp4 + stage6_boundaries.png (for comparison)

Usage: python3 scripts/export_imovie_assets.py [--alternatives]
       --alternatives also copies the candidate pool into alternatives/<Cut>/
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
STAGE06 = ROOT / "verify_film" / "stages" / "06_final"
OUT = STAGE06 / "imovie_assets"
EDL = PROJECT / "results" / "stage6_edit_manifest.json"
POOL = PROJECT / "results" / "stage6_swap_candidates.json"
TABLE = PROJECT / "results" / "stage6_cut_selection_table.md"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--alternatives", action="store_true")
    args = ap.parse_args()
    edl = json.loads(EDL.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "_reference").mkdir(exist_ok=True)
    rows = []
    for r in edl["cuts"]:
        src = Path(r["approved_file"])
        variant = r["candidate"].split("__")[-1]
        name = f"{r['order']:02d}_{r['cut']}_{r['seed']}_{variant}.mp4"
        dst = OUT / name
        if not dst.exists() or dst.stat().st_size != src.stat().st_size:
            shutil.copy2(src, dst)
        rows.append({
            "order": r["order"], "filename": name, "cut": r["cut"], "scene": r["scene"],
            "frames": r["frames"], "duration_sec": r["duration_sec"],
            "start_sec": r["start_sec"], "end_sec": r["end_sec"],
            "candidate": r["candidate"], "seed": r["seed"], "loop": r["loop"] or "",
            "stage": r["stage"], "variant": variant,
            "source_approved": str(src), "sha256": r["sha256"],
        })
        print(f"{name}")
    with (OUT / "cut_list.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    if TABLE.exists():
        shutil.copy2(TABLE, OUT / "CUT_SELECTION_TABLE.md")
    for src, name in ((STAGE06 / "silent" / "film_v1_silent.mp4", "film_v1_silent_reference.mp4"),
                      (STAGE06 / "sheets" / "stage6_boundaries.png", "stage6_boundaries.png")):
        if src.exists():
            shutil.copy2(src, OUT / "_reference" / name)
    total = sum(r["frames"] for r in rows)
    readme = [
        "3min_silent_film — 最終編集用クリップ一式（Stage 6 / 2026-12-26）",
        "==================================================================",
        "",
        f"- 本編クリップ: {len(rows)}本（フィルム順に 01_ … 28_ の連番。ファイル名昇順＝本編順）",
        f"- 合計: {total} frames / {total / 24:.4f} 秒（24fps）",
        "- 仕様: H.264 High / 864x480 / 24fps / yuv420p / AAC 32kHz stereo（各クリップに生成音声あり）",
        "  ※ 無声にする場合は iMovie 側で各クリップをミュート（または一括で音量0）。",
        "- 採用内容の対応表: cut_list.csv（Excel/Numbersで開けます）・CUT_SELECTION_TABLE.md",
        "- _reference/: 完成ベースライン film_v1_silent.mp4（順番の確認用）と境界スポットチェック画像",
        "",
        "ファイル名の見方: NN_<Cut>_<seed>_<variant>.mp4",
        "  例: 20_S9-C3_8003_s5v3s01.mp4 = 20番目 S9-C3 / seed 8003 / Loop3候補 s5v3s01",
        "",
        "差し替え候補: alternatives/<Cut>/ に各カットの非採用候補（86本）を同梱（任意で差し替え可）。",
        "  全候補のメタ情報はプロジェクト側 results/stage6_swap_candidates.json を参照。",
        "",
        "本線の並び（Cut 順）:",
    ]
    readme += [f"  {r['order']:02d} {r['cut']:<7} {r['filename']}" for r in rows]
    (OUT / "README.txt").write_text("\n".join(readme) + "\n", encoding="utf-8")
    if args.alternatives and POOL.exists():
        pool = json.loads(POOL.read_text(encoding="utf-8"))
        n = 0
        for r in edl["cuts"]:
            alt_dir = OUT / "alternatives" / r["cut"]
            alt_dir.mkdir(parents=True, exist_ok=True)
            for c in pool.get("cuts", {}).get(r["cut"], []):
                p = Path(c["source_hdd"])
                if c["candidate"] == r["candidate"] or not p.exists():
                    continue
                dst = alt_dir / f"{c['candidate'].replace('__', '_')}_{c['seed']}.mp4"
                if not dst.exists():
                    shutil.copy2(p, dst)
                    n += 1
        print(f"alternatives copied: {n}")
    size_mb = sum((OUT / r["filename"]).stat().st_size for r in rows) / 1048576
    print(f"DONE {len(rows)} clips, {size_mb:.1f}MB -> {OUT}")


if __name__ == "__main__":
    main()
