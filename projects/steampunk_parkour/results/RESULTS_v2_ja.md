# 結果（RESULTS v2）— 短編「STEAM HEART」約109秒版（2027-01-01）

計画: [`../PLAN_v2_ja.md`](../PLAN_v2_ja.md) ／ v1: [`RESULTS_ja.md`](RESULTS_ja.md)（75.04 秒・第 1 版として固定）
出力: **`results/steamheart_105s_v2.mp4`**（**108.5 秒**・864×480・24fps・33 カット・28.4MB）

## 1. 結論（v1 → v2）

| 目標 | v1 実測 | **v2 実測** | 判定 |
|---|---:|---:|---|
| G1 つながり：I2V 継続 8 境界 | 0/20（全てハードカット） | **8/8 が 31.8–33.9 dB**（合格線 ≥22） | **達成** |
| G1 つながり：全体平均 | 10.7 dB | **15.5 dB**（最大 33.9） | 部分（下記注） |
| G2 緩急：動/静のエネルギー比 | 1.05 | **3.14**（目標 ≥3.0） | **達成** |
| G2 緩急：音量差 | 0.0 dB | **30.3 dB**（目標 ≥8） | **達成** |
| G2 緩急：長さ比（動/静） | 0.80 | **0.58**（目標 ≤0.6） | **達成** |
| G2 緩急：無音カット | 0 | **2**（`sp32` 冒頭・`sp14`） | **達成** |
| G2 緩急：切り替え回数 | 5 | **12**（目標 ≥10） | **達成** |
| G2 緩急：最長の静の連続 | 2 | **4**（目標 ≥3） | **達成** |
| G2 緩急：最長の動の連続 | 14 | 8 | 未達（目標 ≤6・注） |
| G3 話の筋 | 導入 0 | 新規 13 カットで導入・エピローグを追加 | **達成** |
| G4 感情 | 反応単発 | 感情検品 35 カット：**平均強度 3.83・可読性 4.46** | **達成** |
| G5 音 | J/L 0 | **J/L カット 5**（J: `sp05`,`sp03`,`sp09`,`sp15`／L: `sp38`）・無音 2 | **達成** |
| G6 尺・カット数 | 75.0 秒・21 | **108.5 秒・33**（目標 105±5） | **達成** |
| G7 強度ティア検品 | — | **32/32 PASS**（S 2.9／A 2.3／B 0.6 と明確に分離） | **達成** |

> 注：G1「全体平均 ≥20 dB」は 15.5 dB。I2V を 8 境界（各 +22 dB 改善）に入れたが、残り 24 境界は設計上ハードカット（10〜12 dB）のため。20 dB にはさらに 10〜14 境界の I2V 化が必要（v2.1 候補）。
> 注：G2「最長の動の連続 ≤6」は 8（ACT2 の 6 連＋ACT3 頭の 2）。意図的な山だが目標未達として記録。

## 2. 何を作ったか（v1 との差分）

### 2-1. 新規カット 13 本（すべて生成・検品済み）
`sp32_city_establish`（俯瞰・静）/ `sp18_heart_glow`（orb の脈・静）/ `sp33_dr_pride`（博士の自慢・台詞・静）/ `sp34_steal`（盗みの手・動）/ `sp35_lyra_boot`（起動・静）\* / `sp36_lyra_interest`（興味・静・感情の核）/ `sp29_zeff_glance`（振り返り・動）/ `sp37_lyra_hand`（届かない手・静）/ `sp38_zeff_look`（敗北の受容・静）/ `sp39_lyra_look`（首かしげ・静）/ `sp22_lyra_cat`（猫で追跡放棄・台詞・静）/ `sp20_candela_away`（去る・静・未使用）/ `sp41_endcard`（エンド・静）

\* `sp35` は 3 軸検品で VLM が「キャラ判別不能・steampunk 要素なし（appeal 2）」→ **プロンプトを書き直して再生成**（旧版は `sp35_lyra_boot_v1.txt` に退避）。

### 2-2. I2V 継続 8 境界（**fl2va モデルが必要**・最重要の学び）
| 境界 | 前 → 次 | 実測 PSNR |
|---|---|---:|
| 1 | `sp04_zeff_run` → `sp05_zeff_sprint` | **31.8 dB** |
| 2 | `sp05_zeff_sprint` → `sp19_lyra_glide` | **33.9 dB** |
| 3 | `sp10_wallkick_foot` → `sp11_wallkick_leap` | **32.9 dB** |
| 4 | `sp12_drop` → `sp13_roll` | **32.9 dB** |
| 5 | `sp13_roll` → `sp01_j1`（クライマックス再使用） | **33.4 dB** |
| 6 | `sp15_slip` → `sp16_orb_roll` | **32.5 dB** |
| 7 | `sp38_zeff_look` → `sp39_lyra_look` | **32.2 dB** |
| 8 | `sp39_lyra_look` → `sp22_lyra_cat` | **32.3 dB** |

**学び（再発防止）**
- `UNET=Minimax-h3_Singularity_ref2va…`（**ref2va**）で `MODE=i2va` を回すと、**先頭フレームが固定されない**（cont 画像との PSNR 11–19 dB）。
- **`UNET=minimax_h3_fl2va_pruned_int8_convrot.safetensors` ＋ `LORA=minimax_h3_fl2v_turbo_4step_v1.3_768p_comfyui_bf16.safetensors`** なら **32.5 dB**（本来の first-frame 用モデル）。継続は必ず fl2va を使う。
- cont 画像は**編集後パーツの最終フレーム**から取る（トリム/速度で前カットの見える末尾が変わる）。連鎖（sp05→sp19 等）は、前の i2v 生成→再編集→cont 抽出→次の i2v の順で。

### 2-3. 緩急（編集）
- 静（12 カット）は **0.6 倍速**・4.5〜6 秒・環境音のみ（`sp32`/`sp14`/`sp41` は**無音**）。
- 動（21 カット）は 2.0〜2.5 秒・**1.3〜1.5 倍速**＋スピードランプ（`sp09`,`sp01` 再）。
- `sp01` 再の末尾に **0.6 秒ホールド**（`sp14` 前の「間」）。
- J/L カット 5 箇所、音声マスターは numpy ミックス（`results/edit_v2/master_v2.wav`）。
- タイトル「STEAM HEART」（0.8–4.8 秒）/ エンドカード文字（末尾 3.6 秒）。

## 3. 検品（6 層）の結果

| 層 | v1 | **v2** |
|---|---|---|
| 3 軸（S/A/B）VLM | 20/20 pass | **32/35 pass**・fix 3（`sp32` 俯瞰＝キャラ無し／`sp37` 手のみ・appeal 4／`sp35` は再生成で解消） |
| モーション L1–L3 | NG 0・CHECK 3 | v2 新規 13 本：**PASS 8 / CHECK 5**（CHECK は静カットの flicker/coherence 指標・VLM は sb=0/sg=0） |
| **L4 つながり（境界 PSNR）** | 20/20 ハードカット（10.7 dB） | **32 境界：平均 15.5／I2V 8 境界 32.2–33.9 dB（合格）** |
| **L5 感情（VLM）** | — | **35 カット：平均強度 3.83・可読性 4.46**（determination 14／curiosity 9／anger 3／neutral 3／contentment 2／cocky 1／defeated_acceptance 1／panic 1／puzzled 1） |
| **L6 リズム** | 全項目 ✗ | **全項目 PASS**（§1 の表） |
| **L7 強度ティア** | B 合格 0/5 | **32/32 PASS**（S 2.9／A 2.3／B 0.6） |

## 4. ファイル

| 種別 | 場所 |
|---|---|
| 本編 v2 | **`results/steamheart_105s_v2.mp4`**（108.5 秒） |
| EDL | `results/edit_v2/cuts_v2.md`（33 カット・種別・秒・速度・hold・ramp・J/L） |
| 編集パーツ・音声 | `results/edit_v2/cNN_*.mp4`・`master_v2.wav` |
| クリップ | `$XEPI_ROOT/ComfyUI/output/pih3/sp*.mp4`（v1 22＋v2 13＋i2v 8＋予備） |
| cond | `$XEPI_ROOT/cond_r2v/sp*.pt`（v1 25＋v2 13＝**38 本・消さない**） |
| プロンプト/spec | `prompts/steampunk_parkour/`（38 本＋`sp35_lyra_boot_v1.txt`） |
| 検品 | `results/{boundary_v2,rhythm_v2,intensity_v2,emotion}.json`、`qa/{boundary_v2,rhythm_v2,intensity_v2,emotion}.md`、`qa/motion/MOTION_QA_v2.md` |

## 5. 再現手順（v2 追加分）

```bash
cd ~/xePiflowH3-B65/projects/steampunk_parkour
python3 scripts/make_sp_prompts.py                 # 38 本（v1+v2）
~/xePiflowH3-B65/scripts/start_h3.sh
for n in sp32_city_establish sp18_heart_glow sp33_dr_pride sp34_steal sp35_lyra_boot \
         sp36_lyra_interest sp29_zeff_glance sp37_lyra_hand sp38_zeff_look sp39_lyra_look \
         sp22_lyra_cat sp20_candela_away sp41_endcard; do
  python3 ~/xePiflowH3-B65/scripts/encode_r2v_cond.py $n prompts/steampunk_parkour/specs/$n.json
done
# I2V 継続（fl2va 必須）
MODE=i2va FIRST=steamheart/cont_<tgt>.png PROMPT_FILE=$PWD/prompts/steampunk_parkour/<tgt>.txt \
  SCHEDULE=h3 STEPS=4 UNET=minimax_h3_fl2va_pruned_int8_convrot.safetensors \
  LORA=minimax_h3_fl2v_turbo_4step_v1.3_768p_comfyui_bf16.safetensors \
  python3 ~/xePiflowH3-B65/scripts/run_omni.py <tgt>_i2v 864 480 124 42
# 編集・検品
python3 scripts/edit_sp_v2.py
python3 ~/xePiflowH3-B65/scripts/boundary_audit.py --parts-dir results/edit_v2 ...
python3 ~/xePiflowH3-B65/scripts/rhythm_audit.py --design qa/rhythm_design_v2.json ...
python3 ~/xePiflowH3-B65/scripts/intensity_grade.py --tiers qa/intensity_tiers_v2.json ...
```

## 6. 残課題（v2.1 候補）

1. **全体平均 PSNR 20 dB** には I2V 境界をさらに 10〜14 箇所（`sp06`〜`sp28` など）へ拡張。
2. **最長の動の連続 8 → 6**（ACT3 頭の 2 カットのどちらかを静/短く）。
3. **台詞の聴取**：v2 追加 `sp33_dr_pride`（ASR「見たかこれがわしの在新作ステームハートじゃ」）と `sp22_lyra_cat`（ASR「のこです かわいい」）。v1 の 4 本も未聴取。
4. `sp32`（キャラ無し俯瞰）と `sp37`（手のみ）は 3 軸 rubric の対象外 → 判定ルールに「B-roll 例外」を追加するのが望ましい。
5. `sp20_candela_away` は生成済みだが未使用（尺 +4 秒で使える）。

