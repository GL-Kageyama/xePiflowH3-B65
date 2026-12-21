# 過去生成画像からの採用選定（2026-12-21）

- 対象: `/tmp/cuts_before_*` の過去生成＋現行 assets をQwen3-VLで共通監査し、`results/ref_ranking.json` で順位付け
- 評価スクリプト: `scripts/evaluate_ref_candidates.py` / `scripts/rank_ref_candidates.py`
- 詳細ランキング: `qa/REF_CANDIDATE_RANKING.md`
- 採用画像はPNG埋め込みメタデータからseed/prompt/negativeを復元してマニフェストへ反映

| Cut | File | From | Seed | Reason |
|---|---|---|---:|---|
| S2-C1 | ref_01.png | `/tmp/cuts_before_pass12/S2-C1/ref_02.png` | 33001 | historical pass12 ref_02 (seed 33001): crouching/reaching water, yellow bow, no extra people; replaces main with extra_people=Yes |
| S3-C1 | ref_02.png | `/tmp/cuts_before_pass12/S3-C1/ref_02.png` | 33003 | historical pass12 ref_02 (seed 33003): both children running, short hair (girl_long_hair=No), no flags; replaces extra with girl_long_hair=Yes |
| S4-C1 | ref_02.png | `/tmp/cuts_before_pass12/S4-C1/ref_02.png` | 33005 | historical pass12 ref_02 (seed 33005): two children running, ages 6-8, no flags; new per-cut running reference |
| S9-C2 | ref_01.png | `/tmp/cuts_before_charpass/S9-C2/ref_01.png` | 9219 | historical charpass ref_01 (seed 9219): rainbow whale flying, whale=Yes/rainbow_body=Yes; replaces main whale=No |
| S12-C1 | ref_02.png | `/tmp/cuts_before_pass8/S12-C1/ref_02.png` | 21010 | historical pass8 ref_02 (seed 21010): teardrop-shaped single rainbow drop in cupped child hands (all drop audits Yes); replaces soap-bubble extra |

