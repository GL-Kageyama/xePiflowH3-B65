#!/usr/bin/env python3
"""Select the best 3 Stage-1 patterns per cut from the inspected candidate pool.

Pool: v8 (all 28 cuts, 84), v9 (16 cuts, 48), v10 + v2 S12-C1 recheck (S12-C1).
Ranking: fewer non-ref flags first, then higher ArtiMuse average.
"""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
RES = PROJECT / "results"
QA = PROJECT / "qa"
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
STAGES = HDD / "xepiflow" / "verify_film" / "stages"
EXPECT_YES = {"script_fidelity", "ref_composition", "hand_ownership", "role_binding", "arm_connection"}


def exp_yes(key: str) -> bool:
    b = key.split(":")[0]
    return b in EXPECT_YES or b in ("character_identity", "outfit")


def pool_from_summary(tag: str) -> list[dict]:
    s = json.loads((RES / f"ref_variants_{tag}_summary.json").read_text())
    out = []
    for cut, arr in s["cuts"].items():
        for c in arr:
            out.append({**c, "tag": tag, "base_cut": cut})
    return out


def add_v2_s12c1(pool: list[dict]) -> None:
    vlm = json.loads((RES / "ref_variants_v2_S12-C1_v3check.json").read_text())
    art = json.loads((RES / "ref_variants_v2_artimuse.json").read_text())
    art_by = {c["id"]: round(sum(f["score"] for f in c["frames"]) / len(c["frames"]), 3)
              for c in art["cuts"]}
    mech = json.loads((RES / "ref_variants_v2_mech_checks.json").read_text())
    mech_by = {c["id"]: c.get("flags", []) for c in mech["cuts"]}
    for c in vlm["cuts"]:
        flags, yes = set(), {}
        for fr in c["frames"]:
            for k, v in fr["items"].items():
                if v["answer"] == "yes":
                    yes[k] = yes.get(k, 0) + 1
                ok = v["answer"] == "yes" if exp_yes(k) else v["answer"] == "no"
                if not ok:
                    flags.add(k)
        nonref = sorted(f for f in flags if f != "ref_composition")
        pool.append({
            "id": c["id"], "base_cut": "S12-C1", "seed": c.get("seed"), "tag": "v2",
            "flags": sorted(flags), "nonref_flags": nonref,
            "yes_counts": {k: f"{v}/{len(c['frames'])}" for k, v in sorted(yes.items())},
            "artimuse_avg": art_by.get(c["id"]), "mech_flags": mech_by.get(c["id"], []),
        })


def candidate_details() -> dict[str, dict]:
    det = {}
    for tag, mf in [("v2", "ref_variants_v2_manifest.json"),
                    ("v8", "ref_variants_v8_manifest.json"),
                    ("v9", "ref_variants_v9_manifest.json"),
                    ("v10", "ref_variants_v10_manifest.json")]:
        m = json.loads((RES / mf).read_text())
        for c in m["cuts"]:
            det[c["id"]] = {**c, "tag": tag}
    return det


def build_final():
    pool = []
    for tag in ("v8", "v9", "v10"):
        pool += pool_from_summary(tag)
    add_v2_s12c1(pool)
    det = candidate_details()
    for c in pool:
        d = det.get(c["id"], {})
        c["prompt_file"] = d.get("prompt_file")
        c["spec_file"] = d.get("spec_file")
        c["cond_name"] = d.get("cond_name")
        c["hdd_output_rel"] = d.get("hdd_output_rel")
        c["output_prefix"] = d.get("output_prefix")
    by_cut = {}
    for c in pool:
        by_cut.setdefault(c["base_cut"], []).append(c)
    final = {}
    for cut, arr in by_cut.items():
        arr.sort(key=lambda x: (len(x["nonref_flags"]), len(x["flags"]), -(x["artimuse_avg"] or 0)))
        final[cut] = arr[:3]
    out_sheets = STAGES / "ref_variants_stage1_final3" / "sheets"
    out_sheets.mkdir(parents=True, exist_ok=True)
    for cut, arr in final.items():
        for x in arr:
            src = STAGES / f"ref_variants_{x['tag']}" / "sheets" / f"{x['id']}_grid.jpg"
            if src.exists():
                shutil.copy2(src, out_sheets / f"{x['id']}_grid.jpg")
    pool_stats = {}
    for tag in ("v8", "v9", "v10", "v2"):
        xs = [c for c in pool if c["tag"] == tag]
        pool_stats[tag] = {
            "count": len(xs),
            "clean_nonref": sum(1 for c in xs if not c["nonref_flags"]),
            "nonref_flag_counts": {k: sum(1 for c in xs if k in c["nonref_flags"])
                                   for k in sorted({k for c in xs for k in c["nonref_flags"]})},
        }
    summary = {"date": time.strftime("%Y-%m-%d %H:%M:%S"),
               "adoption": "pending_human_approval", "human_approval_required": True,
               "pool_stats": pool_stats, "cut_count": len(final),
               "final_count": sum(len(v) for v in final.values()), "cuts": final}
    (RES / "ref_variants_stage1_final3.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest_cuts = []
    for cut in sorted(final, key=lambda s: (int(s.split("-")[0][1:]), int(s.split("-")[1][1:]))):
        for rank, x in enumerate(final[cut], start=1):
            manifest_cuts.append({
                "id": x["id"], "base_cut": cut, "rank": rank, "pool": x["tag"],
                "seed": x["seed"], "source_tag": x["tag"],
                "prompt_file": x["prompt_file"], "spec_file": x["spec_file"],
                "cond_name": x["cond_name"], "hdd_output_rel": x["hdd_output_rel"],
                "nonref_flags": x["nonref_flags"], "artimuse_avg": x["artimuse_avg"],
            })
    (RES / "ref_variants_stage1_final3_manifest.json").write_text(
        json.dumps({"stage": "ref_variants_stage1_final3", "cut_count": len(final),
                    "candidates_per_cut": 3, "candidate_count": len(manifest_cuts),
                    "adoption": "pending_human_approval", "cuts": manifest_cuts},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return final, pool_stats



def main():
    final, pool_stats = build_final()
    md = ["# Stage 1 全カット検品・修正ループ レビュー（2026-12-24）", "",
          "- ステータス: **採用可否は保留（人間ゲート待ち）**。Stage 2 には進まない。",
          "- 方針: 参照は独立素材のみ（キャラクター/ディテールクロップ/空の背景/小道具）。複合フレーム・前回候補フレームは不使用。構図は各カット・各シードで自由。",
          "- 検品: Qwen3-VL-8B フレーム1問1答（チェックリストv3: role_binding/duplicate_character/arm_connection含む）＋機械検証（DINOv2/検出器）＋ArtiMuse-8B（参考）。ref_compositionはカット参照を使わないため参考外（非refフラグで集計）。",
          "", "## ラウンド概要", "",
          f"- **v8（全28カット×3シード=84本）**: 独立素材のみ＋自由構図。clean_nonref {pool_stats['v8']['clean_nonref']}/84。",
          f"- **v9（クリーン0の16カット×3シード=48本）**: 否定色語を避けたポジティブ記述、構図/関係の具体化、S12-C1に独立した手＋しずく素材参照を追加。clean_nonref {pool_stats['v9']['clean_nonref']}/48。",
          f"- **v10（S12-C1追加3シード）＋v2 S12-C1のv3再検証**: v2の独立手＋しずく参照レシピを再利用。S12-C1の手/腕/役割質問を通過する候補を確保（v2 clean_nonref {pool_stats['v2']['clean_nonref']}/{pool_stats['v2']['count']}）。",
          "", "## 推奨（各カット上位3パターン）", "",
          "| cut | 推奨1 | 3パターン（推奨順） | 非refフラグ | ArtiMuse |",
          "|---|---|---|---|---|"]
    for cut in sorted(final, key=lambda s: (int(s.split("-")[0][1:]), int(s.split("-")[1][1:]))):
        arr = final[cut]
        ids = " / ".join(f"`{x['id']}`" for x in arr)
        fl = "; ".join(f"{x['id']}:{','.join(x['nonref_flags']) or 'clean'}" for x in arr)
        ar = " / ".join(f"{x['artimuse_avg']:.1f}" if x['artimuse_avg'] is not None else "-" for x in arr)
        md.append(f"| {cut} | `{arr[0]['id']}` | {ids} | {fl} | {ar} |")
    md += ["", "## 推奨の要点", "",
           "- **クリーン/ほぼクリーンで推奨**: S12-C3 (`v8s01`〜`v8s03` 全clean、ArtiMuse 53〜54)、S12-C1 (`v2s01` clean / `v10s01` は少女identityのみ・ArtiMuse 59.0)、S6-C3 (`v9s02` clean、ArtiMuse 57.8)、S7-C2 (`v9s03` clean)、S12-C2 (`v9s01` clean)。",
           "- **既に良好（v8でclean多数）**: S8-C1 (`v8s03` 56.6)、S11-C1 (`v8s02` 52.7)、S6-C1 (`v8s01` 52.9)、S10-C2 (`v8s01` clean)、S10-C1 (`v8s02` clean)、S9-C2 (`v8s01`/`s02` clean)、S6-C2 (`v8s01`/`s03` clean)、S5-C1/S5-C2、S1-C2、S4-C1。",
           "- **残課題（人間判断/別方式）**: S1-C1（クジラが青紫系になり淡い虹色水彩・全身/跳躍の8B判定が全候補で残る。プロンプトのみでは限界。I2V/FL2VA/ControlNet等の別方式または人手選択を推奨）、S2-C1/S2-C2（水面反射の解釈差でscriptフラグ）、S3-C1（停止・見上げの動きが8B判定で残る）、S4-C2/S9-C3/S10-C3（遠景の子ども/クジラのidentity厳格判定）、S8-C2（手が尾に触れる判定）、S11-C2（遠景クジラ＋光の粒）、一部で少女の髪型/遠景identity。",
           "- **採用提案**: Stage 1は上表の各カット3パターンを人間確認用の候補セットとする。第一推奨は各行の「推奨1」。残課題カットは人間目視で許容判断するか、次段階で別方式（I2V/FL2VA/ControlNet等）を検討。**Stage 1の採用確定・Stage 2移行は人間の了承後。**",
           "", "## 成果物", "",
           "- 選定: `results/ref_variants_stage1_final3.json` / `results/ref_variants_stage1_final3_manifest.json`",
           "- 集計: `results/ref_variants_v{8,9,10}_summary.json`、`qa/ref_variants_v{8,9,10}_summary.md`",
           "- データ: `results/ref_variants_v{8,9,10}_{frame_vlm_8b,mech_checks,artimuse}.json`、`results/ref_variants_v2_S12-C1_v3check.json`",
           "- シート: `$XEPI_ROOT/verify_film/stages/ref_variants_v8|v9|v10/sheets/`、最終3パターン `.../ref_variants_stage1_final3/sheets/`",
           "- プロンプト: `prompts/ref_variants_v8/`（28）、`prompts/ref_variants_v9/`（16）、`results/ref_variants_v{8,9,10}_manifest.json`",
           "- ワークフロー: `workflows/07_3min_silent_film/loop7|loop8|loop9/api/`"]
    (QA / "STAGE1_ALL_CUTS_LOOP_REVIEW.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("wrote final3 json/manifest/review; cuts:", len(final), "total:", sum(len(v) for v in final.values()))


if __name__ == "__main__":
    main()

