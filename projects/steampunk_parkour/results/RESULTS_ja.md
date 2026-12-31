# 結果（RESULTS）— 短編「STEAM HEART」75 秒版 v1（2027-01-01・自律実行）

計画: [`../PLAN_ja.md`](../PLAN_ja.md) ／ 台本: [`../screenplay/README.md`](../screenplay/README.md) ／ 絵コンテ: [`../storyboard/README.md`](../storyboard/README.md) ／ QA: [`../qa/SP_QA.md`](../qa/SP_QA.md)

## 1. 結論

- **本編 75.04 秒の mp4 が完成**：`results/steamheart_75s_v1.mp4`（864×480 / 24fps / H.264 + AAC / 24.9MB / 21 カット＝台本 §12 の 75 秒版）。
- **生成 20/20 PASS**（観測ループで 1 本も落ちず、代替カットは未使用）。VLM（Qwen3-VL-8B）の 3 軸判定：S 成立 20/20、B 成立 20/20、A 平均 4.5/5、appeal 4–5、`anatomy_ok`/`artifacts`/`blended`/`extra_subjects` すべて良好。
- **パイロット（P3）で 6 リスクを全てクリア → 分岐 A**（`PLAN §5`）：
  - **R1 アニメ背景×アニメキャラ** = OK（style_integrity 4–5・blended なし）
  - **R2 日本語台詞** = whisper-small が日本語として認識（sp15 は sim **1.00**、sp03 0.64、sp02 0.42、sp04 0.41＝カタカナ/固有名詞の誤聴き含む）→ **台詞ありで採用**（聴取は人間確認待ち・`NEEDS_REVIEW.md`）
  - **R5 急寄り＋台詞** = OK（push-in 版/静止版とも pass → 設計どおり push-in 採用）
  - **R6 2 人＋飛行（`sp30_chase_2shot`）** = OK → チェイスの 2 ショット採用
  - **R7 パルクール×2段カメラ（`sp09_gapjump`）** = OK → 2 段カメラ版を採用（静止版も保存）
- **演出は 1 カット複数演出（09/10 検証の語彙 D1〜D6）** で設計し、全カットで実効（scale_change / new_element が全件 true、反応・前景・insert も VLM が確認）。

## 2. 実測（時間）

| 項目 | 実測 |
|---|---|
| cond encode（R2V・25 本） | 初回 **243 s**（TE ロード込み）＋ 以降 **8〜10 s/本**、合計 433 s |
| パイロット 7 本 | 初回 **340 s**（DiT ロード込み）＋ 6 本 122〜127 s＝05:58→06:16（約 18 分） |
| 残り 15 本 | 117〜126 s/本（＋先頭 197 s）＝06:39→06:55（約 17 分） |
| 生成合計（22 本・比較版 2 本含む） | **2964 s / mean 134 s** |
| eval（strips＋指標 20 本） | 30 s |
| VLM 採点（20 本・Qwen3-VL-8B） | 約 4 分（load 40 s＋1 本 8〜25 s） |
| ASR（whisper-small・4 本） | 約 40 s（モデル DL 込み） |
| 編集（EDL 21 カット→ ffmpeg） | 約 25 s |
| **総時間** | **05:40 着手 → 07:05 完了（約 1 時間 25 分）** |

## 3. 生成・採用カット（20 本）

| # | 素材 | 採用ファイル | 秒（画面） | 速度 | 演出要素 |
|---|---|---|---|---|---|
| 1 / 14 | `sp01_j1` | `sp01_j1_00001_.mp4` | 4.0 ×2 | 1.0 | D1,D2,D4 |
| 2 | `sp02_dr_angry` | 〃 | 5.0 | 1.0 | D1,D2,D3,D4（push-in） |
| 3 | `sp03_lyra_rise` | 〃 | 5.0 | 1.0 | D1,D2,D3（縦追従） |
| 4 | `sp04_zeff_run` | 〃 | 5.0 | 1.0 | D2,D3,D4（低角バック） |
| 5 | `sp05_zeff_sprint` | 〃 | 3.0 | 1.3 | D1,D4,D6 |
| 5b | `sp19_lyra_glide` | 〃 | 3.0 | 1.3 | D1,D2,D5 |
| 6 | `sp06_vault` | 〃 | 3.0 | 1.3 | D1,D4,D6 |
| 7 | `sp07_slide` | 〃 | 3.0 | 1.3 | D1,D2,D4 |
| 8 | `sp08_balance` | 〃 | 3.0 | 1.3 | D1,D3,D4（俯瞰） |
| 8b | `sp28_lyra_dive` | 〃 | 3.0 | 1.3 | D1,D2,D3 |
| 9 | `sp09_gapjump` | 〃 | 4.0 | 1.0 | D1,D2,D4（俯瞰→横） |
| 9b | `sp30_chase_2shot` | 〃 | 3.0 | 1.3 | D1,D2,D3（2 人） |
| 10 | `sp10_wallkick_foot` | 〃 | 2.0 | 1.5 | D1,D4,D5（insert） |
| 11 | `sp11_wallkick_leap` | 〃 | 2.0 | 1.5 | D1,D2,D6 |
| 12 | `sp12_drop` | 〃 | 4.0 | 1.0 | D1,D2（ティルト down） |
| 13 | `sp13_roll` | 〃 | 3.0 | 1.3 | D1,D3,D6 |
| 15 | `sp14_pose` | 〃 | 4.0 | 1.0 | D1,D3,D4（snap zoom） |
| 16 | `sp15_slip` | 〃 | 5.0 | 1.0 | D1,D2,D3,D4（push-in・台詞） |
| 17 | `sp16_orb_roll` | 〃 | 3.0 | 1.3 | D1,D2,D5 |
| 18 | `sp17_candela` | 〃 | 4.0 | 1.0 | D1,D2,D3,D4（snap zoom） |

**比較版（保存のみ）**: `sp02_dr_angry_static`（静止・VLM pass）／`sp09_gapjump_static`（静止・VLM pass）。
**未使用の代替**: `sp24_orb_only` / `sp25_land_crouch` / `sp26_pose_noheart`（cond は encode 済み＝必要になれば即生成可）。

## 4. 生成物・置き場

| 種別 | 場所 |
|---|---|
| クリップ（mp4） | `$XEPI_ROOT/ComfyUI/output/pih3/sp*_00001_.mp4`（20 本＋比較 2 本） |
| cond（消さない） | `$XEPI_ROOT/cond_r2v/sp*.pt`（**25 本**） |
| 参照画像 | `assets/`（22 枚）＋ `$XEPI_ROOT/ComfyUI/input/steamheart/`（コピー） |
| プロンプト/spec | `prompts/steampunk_parkour/*.txt`（25）・`specs/*.json`（25）・`sp_manifest.json` |
| strips / コンタクトシート | `qa/strips/*.png`（20）・`qa/SP_contact_sheet.png` |
| 指標 / VLM / ASR / 判定 | `results/metrics/*.json`・`results/vlm/*.json`・`results/asr/*.json`・`results/verdicts.json` |
| 編集 | `results/edit/`（カット別 mp4 21＋`concat.txt`＋`cuts.md` EDL） |
| 本編 | **`results/steamheart_75s_v1.mp4`**（75.04 s） |

## 5. 再現手順

```bash
cd ~/xePiflowH3-B65/projects/steampunk_parkour
# P0: 参照画像（assets/ は同梱済み）。入力へコピー
cp assets/*.png "$XEPI_ROOT/ComfyUI/input/steamheart/"
# P1: プロンプト＋spec 生成
python3 scripts/make_sp_prompts.py
# P2: H3 起動 → cond encode
~/xePiflowH3-B65/scripts/start_h3.sh
for n in $(ls prompts/steampunk_parkour/specs/*.json | xargs -n1 basename | sed 's/.json//'); do
  python3 ~/xePiflowH3-B65/scripts/encode_r2v_cond.py $n prompts/steampunk_parkour/specs/$n.json
done
# P4: 生成（1 本の例）
UNET=Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors \
LORA=minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors \
STEPS=4 COND_TYPE=r2v COND_NAME=sp01_j1 \
  python3 ~/xePiflowH3-B65/scripts/run_h3_standard.py sp01_j1 864 480 124 42
# P5: 観測（H3 を止めてから VLM/ASR）
python3 scripts/eval_sp.py --all
pkill -f 'main.py --listen 127.0.0.1 --port 8189'
python3 scripts/vlm_sp.py --all
python3 scripts/asr_sp.py --all-dialogue
python3 scripts/grade_sp.py --all
python3 scripts/make_sp_qa_md.py
# P6: 編集 → 75 秒
python3 scripts/edit_sp.py
```

## 6. 制限・注意（人間確認で見てほしい点）

1. **台詞の聴取**（最重要）：ASR は日本語発話を確認したが、whisper-small は「博士→ほかせ」「盗人サン→相忍さん」のように誤聴きする。**4 本（`sp02_dr_angry` / `sp03_lyra_rise` / `sp04_zeff_run` / `sp15_slip`）を耳で確認**してください。NG なら台詞なし版＋後付け音声に差し替え可能（cond 再 encode は 10 秒）。
2. **絵の最終確認**：`qa/SP_contact_sheet.png`（20 カットの 4 フレーム進行シート）と `qa/strips/*.png` を目視で。AI 側は VLM 採点のみ（本セッションでは画像表示が不安定で自分の目視ができなかった）。
3. **音**：BGM なし（設計どおり）。環境音は H3 の同時生成。音量バランスは未調整。
4. **タイトル**：`drawtext` で 0.5〜3.8 秒に「STEAM HEART」（DelaGothicOne）。VLM で表示を確認済み。ロゴ/エフェクトは未制作。
5. **継続（D6）**：本版は全カット R2V 単独生成（#5→#6 等は I2V 継続にしていない）。09/10 検証では継続で PSNR 28–31dB になるため、**v2 で I2V 継続に替えると更に滑らかになる**余地あり。
6. VLM の採点は**絶対スケールが圧縮される**（10 検証）ため、数値は相対比較用。ペア比較は使用していない。

## 6-2. 高速モーション検品（2027-01-01 追加）

激しい動き専用の 3 層検品（`scripts/motion_audit.py` / `motion_vlm.py` / `motion_calibrate.py` / `motion_grade.py` / `motion_compare.py`、汎用・作品非依存）を整備し、**激しい動き 12 本**を検品した。

- 校正：合格群 15 本（`pk_mv_*`・`pk_cam_*`・`rd_r1/r5/r6`）／破綻群 1 本（`rd_f5_birds_flurry`）。**分離が明確なのは `flow_coherence_mean`（<0.518 で NG）と `flow_div_p95`（>0.430 で NG）**、他は weak。**カメラが速い合格カット（push-in・whip）は指標が悪く出る**と分かったので、**指標＝スクリーニング／VLM の sb・sg が確定**の 2 段階にした（`qa/motion/CALIBRATION.md`）。
- **T1 の結果：PASS 9 / CHECK 3 / NG 0**（全 12 本で VLM mc=4・sb=0、sg は 2 本のみ 1）。
- 再生成：`sp07_slide` → **T2（seed 43）で PASS → 採用**（area_spike 8.81→4.69、centroid 0.589→0.385、edge_p05 0.753→0.845）／`sp10_wallkick_foot` → T2・**T3（プロンプト修正＋再 encode）**も CHECK のまま → **T1 維持**／`sp12_drop` → T2 も CHECK（VLM pass） → **T1 維持**。
- 本編は `adopted.json` を反映して再出力済み（75.04 秒・24.9MB）。
- 残課題：`sp10_wallkick_foot` の軽微なスメア（フレーム 7–8・sg=1）は 3 テイクで解消せず → **人間の目視確認**（`NEEDS_REVIEW.md` §2）。
- 詳細：`qa/motion/MOTION_QA.md`・`qa/motion/CALIBRATION.md`、手順書 `docs/tools/MOTION_AUDIT_ja.md`。

## 7. 次の一手（v2 候補）

- 台詞 4 本の聴取 → 必要なら台詞なし＋後付け音声（TTS）
- 継続カットの I2V 化（#5→#6 / #10→#11 / #12→#13）
- BGM・効果音の整音、タイトル/エンドカードのデザイン
- 任意カット：`sp31`（climb でパルクール 6 技コンプリート）・`sp18`（ステームハート導入）・`sp21`（ゼフ⑤猫にエサ＝伏線）
