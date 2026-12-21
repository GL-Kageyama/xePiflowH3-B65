#!/usr/bin/env python3
"""Generate qa/CUT_ASSET_REVIEW.md from the cut asset manifest."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
MANIFEST = os.path.join(PROJECT, "results", "cut_assets_manifest.json")
OUT = os.path.join(PROJECT, "qa", "CUT_ASSET_REVIEW.md")


def short(s, n=90):
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n - 1] + "…"


def audit_str(a):
    parts = []
    for k, v in a.items():
        v = str(v).strip().rstrip(".")
        parts.append(f"{k}={v}")
    return ", ".join(parts)


def supp_name(x):
    if x.startswith("cuts/"):
        return x[len("cuts/"):]
    return x.split("/")[-1]


def main():
    m = json.load(open(MANIFEST, encoding="utf-8"))
    extras = m.get("extra_assets", [])
    L = []
    L.append("# カット別参照アセット 検品記録")
    L.append("")
    L.append("- 最終更新: 2026-12-21")
    L.append("- 生成: `scripts/make_cut_assets.py`（ComfyUI 8188 / Animagine XL 4.0、1344×768、水彩・現代ファンタジー）")
    L.append("- 検品: Qwen3-VL-4B-Instruct のキャプション＋キャラクター設定yes/no監査（`scripts/audit_cut_assets.py`：ドラゴンの色・単数・若さ、少年の短パン、子どもの手、しずくの虹色、少女の短髪を含む）、コンタクトシート目視（`scripts/make_cut_contacts.py`）")
    L.append("- VLM更新: SmolVLM-500M-Instruct → Qwen3-VL-4B-Instruct（`/home/kage/models/Qwen3-VL-4B-Instruct`）。旧監査結果は `results/smolvlm500/` に退避")
    L.append("- 過去生成の再評価: 94候補をQwen3-VLで順位付けし5件を再採用（S2-C1主参照、S3-C1追加、S4-C1追加、S9-C2主参照、S12-C1追加）。詳細 `qa/REF_CANDIDATE_RANKING.md` / `qa/HISTORY_SELECTION.md`")
    L.append("- 正本設定: `assets/characters/CHARACTER_SETTINGS.md`")
    L.append("- 最終判定: **28/28カット採用**。カット内に描かれていないキャラクターは `supplement_refs` の共通参照で補完。")
    L.append(f"- 追加アセット: 必要な{len(extras)}カットに `ref_02.png` を追加（`extra_assets`）。詳細は「追加アセット」節。")
    L.append("- カット別参照バンドル: `qa/CUT_REF_BUNDLES.md` / `results/cut_ref_bundles.json`（1カット複数参照の束・カバレッジ・SHA256）")
    L.append("- マニフェスト: `results/cut_assets_manifest.json`（cuts / extra_assets、qc / vlm_caption / char_audit / supplement_refs / qc_note）")
    L.append("")
    L.append("## 最終検品一覧")
    L.append("")
    L.append("| Cut | 判定 | VLMキャプション（要旨） | 監査要点 | 補完参照 | 備考 |")
    L.append("|---|---|---|---|---|---|")
    for r in m["cuts"]:
        supp = ", ".join(supp_name(x) for x in r.get("supplement_refs", [])) or "—"
        L.append(
            f"| {r['id']} | {r.get('qc','')} | {short(r.get('vlm_caption',''), 95)} | "
            f"{audit_str(r.get('char_audit', {}))} | {supp} | {r.get('qc_note','')} |"
        )
    L.append("")
    extras = m.get("extra_assets", [])
    if extras:
        L.append("## 追加アセット（カット別 ref_02 等）")
        L.append("")
        L.append("カット内に不足するキャラクター・視点・動作を補うため、必要なカットのみ追加アセットを用意しました。")
        L.append("")
        L.append("| Cut | File | 判定 | VLMキャプション（要旨） | 監査要点 | 補完参照 | 備考 |")
        L.append("|---|---|---|---|---|---|---|")
        for r in extras:
            supp = ", ".join(supp_name(x) for x in r.get("supplement_refs", [])) or "—"
            L.append(
                f"| {r['id']} | {r.get('filename','')} | {r.get('qc','')} | {short(r.get('vlm_caption',''), 95)} | "
                f"{audit_str(r.get('char_audit', {}))} | {supp} | {r.get('qc_note','')} |"
            )
        L.append("")
    L.append("## 再生成・復元履歴")
    L.append("")
    L.append("- 初回生成（前段）: seed 4001〜4028 → タグ式プロンプトへ変更 → seed 7001〜7027 / 8001〜8027 / 8201〜8210 → seed 9001〜9028 / 9201〜9219 / 9301〜9309")
    L.append("- キャラクター設定正本化後のループ:")
    L.append("  - Pass 1（seed base 11001）: 22カット再生成（不一致の抽出）")
    L.append("  - Pass 2（seed base 12001）: 16カット再生成（クジラ虹色・ドラゴン小型化・余分な人物排除・しずく形状）")
    L.append("  - Pass 3（seed base 13001）: 9カット再生成（S1-C1, S2-C2, S3-C2, S6-C1, S7-C2, S8-C1, S11-C1, S12-C1, S12-C3）")
    L.append("  - Pass 4（seed base 14001）: 6カット再生成（S1-C1, S6-C1, S7-C2, S8-C1, S11-C1, S12-C1）")
    L.append("  - Pass 5（seed base 15001）: 2カット再生成（S6-C1, S11-C1）")
    L.append("  - Pass 6（seed base 16001）: 8カット再生成（S3-C2, S6-C2, S6-C3, S7-C1, S7-C2, S11-C1, S12-C1, S12-C3）。うち S12-C1 / S12-C3 は旧版へ復元")
    L.append("  - Pass 7（seed base 17001）: 3カット再生成（S7-C1, S12-C1, S12-C3）。S7-C1 は全身の青緑ドラゴンへ改善、S12-C1 / S12-C3 は旧版へ復元")
    L.append("- 追加アセット（ref_02.png）: seed base 18001 / 20001 / 22001 / 24001 / 26001 で11カット分を生成・監査し、7カット分を採用（S4-C2, S6-C2, S6-C3, S7-C2, S8-C1, S10-C1, S11-C1）")
    L.append("- 追加アセット再試行（seed base 28001 / 30001）: S3-C2（少年の指さし）と S12-C1（手＋虹色しずく）を追加採用し、追加アセットは計9カット。S2-C2 / S6-C1 / S12-C3 は不採用（既存 ref_01＋共通参照で補完）")
    L.append("- 追加アセット追加ループ（seed base 32001 / 34001 / 36001 / 38001）: S2-C1（しゃがみ＋水面へ手）、S3-C1（少年が走る）、S5-C2（二人で見上げる）を追加採用し計12カット。S4-C1 は不採用（S3-C1/ref_02 と S5-C1/ref_01 で走行、whale_main でクジラを補完）")
    L.append("- 追加アセット追加ループ2（seed base 40001 / 43001）: S6-C1（岩陰のドラゴン）と S8-C2（手を上げる二人）を追加採用し計14カット。S2-C2（全身クジラ）と S12-C2（虹色しずく・少年欠落）は不採用")
    L.append("- 追加アセット追加ループ3（seed base 45001 / 47001）: S1-C2（瞳にクジラの反射）を追加採用し計15カット。S9-C2（ドラゴン欠落）・S11-C2（光の粒なし）・S12-C2（単体しずく未達）は不採用")
    L.append("- 追加アセット追加ループ4（seed base 49001 / 51001 / 53001）: S9-C3（丘に降りるドラゴン）を追加採用し計16カット。S1-C1（クラゲ状の抽象）・S10-C2（ドラゴン欠落）・S12-C3（水たまりが空のみ）は不採用")
    L.append("- 旧版へ復元したカット:")
    L.append("  - S4-C2 ← キャラ設定パス前の旧版（クジラ＋虹色。子どもは共通参照で補完）")
    L.append("  - S12-C1 ← Pass 1版（手のひら＋単体のしずく。虹色は PROP1 で補完）")
    L.append("  - S12-C3 ← Pass 1版（手＋単体しずく＋空。水面と虹色は BG1/PROP1 で補完）")
    L.append("")
    L.append("## 補完参照（共通素材）")
    L.append("")
    L.append("- `assets/style/style_ref_water.png`")
    L.append("- `assets/characters/c01_girl_watercolor.png` / `c02_boy_watercolor.png` / `c10_dragon_watercolor.png` / `whale_main.png`")
    L.append("- `assets/backgrounds/bg1_waterside_puddle.png` / `bg2_hilltop.png` / `bg3_sky_cumulonimbus.png`")
    L.append("- `assets/props/prop1_rainbow_drop.png`")
    L.append("- 各カットの補完参照はマニフェストの `supplement_refs` に記録")
    L.append("")
    L.append("## 検品上の注意")
    L.append("")
    L.append("- Qwen3-VL-4B-Instruct は詳細キャプションを返すが、厳格な複合質問では過検出・誤判定もある。キャプション、監査、プロンプト、補完参照を併用して判定。旧SmolVLMの誤認（クジラをdolphin/fish等）は `results/smolvlm500/` に退避。")
    L.append("- yes/no 監査は細部（少年の有無、余分な人物、虹色の付き方）で不安定な項目がある。キャプション、プロンプト、補完参照を併用して判定。")
    L.append("- 複数キャラクターを1枚に収めるカットは、モデルが片方を落とすことがあるため、描かれたキャラクターを主対象とし、不足分を共通参照で補完する。")
    L.append("- 再生成は 7 巡＋追加アセット6巡で打ち切り、28/28＋追加16/16を採用。1カットにつき複数参照（主参照＋追加＋共通＋カット間参照）を許可し、`qa/CUT_REF_BUNDLES.md` でカバレッジを検証（28/28 pass）。")
    L.append("")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
