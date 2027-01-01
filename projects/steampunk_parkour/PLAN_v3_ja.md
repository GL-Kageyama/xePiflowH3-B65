# v3 計画書 — 短編「STEAM HEART」**構成の再構築**（約 118 秒・38 カット）

作成: 2027-01-01 ／ 状態: **計画**（これから実行）
前版: v2（108.5 秒・33 カット）[`results/RESULTS_v2_ja.md`](results/RESULTS_v2_ja.md)／v1（75.04 秒）[`results/RESULTS_ja.md`](results/RESULTS_ja.md)
**診断（全体検品の結果）**: [`qa/STRUCTURE_AUDIT_v2_ja.md`](qa/STRUCTURE_AUDIT_v2_ja.md)（`results/structure_v2.json`・`review_8b.json`・`review_32b.json`・`consistency.json`・`beat.json`）

---

## 0. v3 の観点（テーマ）

v2 は「ショットの質（3 軸・モーション）」「つながり（I2V 8 境界 32–34 dB）」「緩急（動静比 3.14）」を達成した。**残る荒は「物語の因果・情報の提示順・感情の弧・テンポの波形・反復と変奏」＝構成のレベル**にある。
→ v3 は **構成を測る検品 L8（新規 4 ツール）を正式化**し、**生成 → 検品 → 修正のループ**で下記 P1〜P10 を潰す。

## 1. v2 の診断（要点・詳細は上記レポート）

| # | 問題 | 根拠（実測） |
|---|---|---|
| P1 | **動機の不在**：ゼフがなぜ盗むのかが 0 カット | VLM missing_beats／ACT1 に盗み以前の段がない |
| P2 | **猫の予兆ゼロ**：カンテラ初出が 87% 地点（#28） | `late_first_appearance:candela` |
| P3 | **因果の飛躍**：orb 転がる→リラの手→猫がくわえてる。**猫が取る瞬間がない** | orb 可視の並び |
| P4 | **ACT2 が単調**：30 秒ほぼ無言・同屋上・同方向・orb が 6 カット消える | urgency_flat=10／orb_absent=6／intense_run=8 |
| P5 | **台詞の空白 47.1 秒** | dialogue_mid_gap=47.1s |
| P6 | **終盤が無音・無報い**：ACT4 −62.5 dB・静 4 連・18 秒 | VLM ending 2/5 |
| P7 | **主人公の出番が薄い**：ゼフ 16% ＜ リラ 28% | character_share |
| P8 | **博士が置き去り**：怒った後 0 カット | ACT2 以降のキャラ一覧 |
| P9 | **反復**：#18–#20／#24–#26 が類似、カメラ連続率 0.38 | VLM repetition |
| P10 | **検品ツールの穴**：cat→candela 誤集計・手元/シルエットの人物誤判定 | beat.json と EDL の突合が必要 |

VLM 全体評価：**score 3/10・setup_payoff 2・ending 2・clarity 3・pacing 3**。

## 2. v3 の目標（S1〜S8・検品で合否を出す）

| # | 目標 | v2 実測 | **v3 合否ライン** |
|---|---|---|---|
| **S1** | 因果の穴ゼロ | orb 不在 6 連 | **orb 不在の連続 ≤ 2**、**「猫が orb を得る瞬間」のカットが 1 本存在** |
| **S2** | 動機の提示 | 0 カット | ACT1 に**忍び込み＋狙う目**のカット ≥1 |
| **S3** | 猫の予兆 | 初出 87% 地点 | **candela の初出 ≤ 45% 地点**、かつ ACT1〜2 にゼフと猫の接点 ≥1（エサ伏線） |
| **S4** | 対話の分散 | 空白 47.1 秒・ACT2 と 3 が各 1 本 | **各幕 ≥1 本、最大空白 ≤ 20 秒** |
| **S5** | 切迫度の波形 | 平坦 10 連・range 2 | **urgency の range ≥3**、平坦連続 **≤4**、**山 ≥3**（ACT2 中盤・ACT3 頭・ACT3 末） |
| **S6** | 感情の弧 | リラの変化が 2 点のみ | **4 キャラ各 2 段以上の変化**（下表） |
| **S7** | 画面時間 | ゼフ 16%／リラ 28%／博士 12%／猫 0%（誤集計含む） | **ゼフ ≥25%**／リラ 15–25%／博士 10–15%／**カンテラ ≥6%** |
| **S8** | テンポと反復 | ACT4 18 秒/全静、同種カメラ 0.38 | **各幕 25–35 秒**、ACT4 に**小さい山**、平均ショット長 3.2–3.6 秒、**同種カメラ連続 ≤2** |
| **S9** | **orb の意義**の提示 | 台詞は「最新作」のみ・説明なし | 博士の台詞 or 1 カットで**「世界にひとつの…」**（誰も見たことない青＝世界観 v2 の設定）を明示 |
| **S10** | 終わり方 | エンドカードは orb のみ | **最後の画は「猫が orb を持っている」**（`sp48_endcard_cat`） |
| — | VLM 総合（8B/32B） | score 3・4／setup_payoff 2・2／ending 2・2 | **両モデルで score ≥6・setup_payoff ≥4・ending ≥3** |

**S6 感情の弧（4 キャラ×2 段以上）**
| キャラ | 段 1 | 段 2 | 段 3 |
|---|---|---|---|
| ゼフ | 強がり（盗み・余裕） | 焦り（追われる） | 敗北の受容（肩をすくめて笑う） |
| リラ | 義務（追跡） | 興味（「速い」） | 人間味（猫に止まる・首かしげ） |
| 博士 | 愛着（自慢） | 怒り（叫ぶ） | **安堵**（最後に orb を見て） |
| カンテラ | 観察（物陰から） | 横取り（くわえて振り返る） | 満足（去る） |

---

## 3. 物語 v3（4 幕・約 118 秒・38 カット）

### ACT1「忍び込み」（30 秒）— 動機と予兆を入れる
| # | 内容 | 素材 | 種別 |
|---|---|---|---|
| 0 | 街の俯瞰＋タイトル | `sp32_city_establish` | 静 |
| 1 | **ゼフが屋根の縁を這って忍び込み、狙う目** | **`sp43_zeff_sneak`（新）** | 静 |
| 2 | **柵の上で物陰から見ているカンテラ** | **`sp44_cat_watch`（新）** | 静 |
| 3 | 台座の orb が脈打つ | `sp18_heart_glow` | 静 |
| 4 | 博士が orb を掲げて自慢（台詞） | `sp33_dr_pride` | 静 |
| 5 | 手が orb を掴む | `sp34_steal` | 動 |
| 6 | 博士激怒（台詞） | `sp02_dr_angry` | 動 |
| 7 | リラ起動（目・コア） | `sp35_lyra_boot` | 静 |
| 8 | リラ翼展開→宣言（台詞） | `sp03_lyra_rise` | 動 |
| 9 | **ゼフが猫にエサ（伏線）** | **`sp21_zeff_feed`（新）** | 静 |

> v2 の `sp01_j1`（跳躍）は **ACT2 頭へ移動**（ACT1 は「盗み」に集中）。台詞 3 本（`sp33`・`sp02`・`sp03`）。動機は映像（`sp43`）で語る。
> **S9 対応**：`sp33_dr_pride` の台詞を **「見たか！これが世界にたったひとつの最新作、ステームハートじゃ！」** に改訂（再 encode → 再生成）し、orb の価値を言葉でも示す。

### ACT2「追跡」（30 秒）— 進展と抑揚
| # | 内容 | 素材 | 種別 |
|---|---|---|---|
| 10 | ゼフ逃走（台詞） | `sp04_zeff_run` | 動 |
| 11 | 大ジャンプ（旧 #1） | `sp01_j1`（移動） | 動 |
| 12 | リラ滑空 | `sp19_lyra_glide`（i2v） | 動 |
| 13 | vault | `sp06_vault` | 動 |
| 14 | slide | `sp07_slide` | 動 |
| 15 | **真上にリラの影が落ちる** | **`sp50_lyra_close`（新）** | 動 |
| 16 | **リラの独白「……速い。」** | **`sp51_lyra_line`（新・台詞）** | 静 |
| 17 | gapjump | `sp09_gapjump`（ランプ） | 動 |
| 18 | 2 ショット追走 | `sp30_chase_2shot` | 動 |
| 19 | ゼフの振り返り（焦り） | `sp29_zeff_glance` | 動 |
| 20 | 壁キック足元→跳躍 | `sp10_wallkick_foot`→`sp11_wallkick_leap`（i2v） | 動 |
| 21 | ドロップ→ロール | `sp12_drop`→`sp13_roll`（i2v） | 動 |

> **削除**：`sp08_balance`（反復）／`sp28_lyra_dive`（`sp50` と重複）。**台詞 2 本**（`sp51` 新規）で空白 ≤20 秒。`sp19`/`sp30` で orb が見えるので**orb 不在 6 連が消える**。

### ACT3「崩壊」（30 秒）
| # | 内容 | 素材 |
|---|---|---|
| 22 | 大ジャンプ | `sp01_j1`（i2v 再使用） |
| 23 | 決めポーズ | `sp14_pose` |
| 24 | ズッコケ（台詞） | `sp15_slip` |
| 25 | orb が転がる | `sp16_orb_roll`（i2v） |
| 26 | **猫が orb をくわえる瞬間** | **`sp45_cat_snatch`（新）** |
| 27 | リラの手が届かない | `sp37_lyra_hand` |
| 28 | カンテラのドヤ顔（3.0 秒に短縮） | `sp17_candela` |

### ACT4「収束」（28 秒）— 報いと余韻
| # | 内容 | 素材 |
|---|---|---|
| 29 | ゼフがリラを見上げる | `sp38_zeff_look` |
| 30 | **ゼフ肩をすくめて笑う（受容）** | **`sp47_zeff_shrug`（新）** |
| 31 | リラ首かしげ | `sp39_lyra_look`（i2v） |
| 32 | リラが猫に止まる（台詞） | `sp22_lyra_cat`（i2v） |
| 33 | **博士の安堵（ラボの窓／orb を見て）** | **`sp46_dr_relief`（新）** |
| 34 | カンテラが去る | `sp20_candela_away`（生成済・未使用） |
| 35 | **エンドカード（猫のシルエット＋タイトル）** | **`sp48_endcard_cat`（新）** |

> ACT4 は**無音にしない**（`sp41_endcard` のミュート廃止）。**小さい山**＝`sp17`（snap zoom）と `sp20`。

---

## 4. カット差分（新規 9 本＋削除 2＋移動 1）

| ID | 種別 | 内容 | 参照 | 秒 | 台詞 | 狙い |
|---|---|---|---|---:|---|---|
| `sp43_zeff_sneak` | **新** | 屋根の縁を這って忍び込み、orb の灯りを覗く | zeff_full＋env_night_sky | 4.0 | — | **動機**（S2） |
| `sp44_cat_watch` | **新** | 柵の上で物陰から見ているカンテラ | candela_full＋env_detail_railing | 3.0 | — | **猫の予兆**（S3） |
| `sp21_zeff_feed` | **新** | ゼフが猫にエサ（2 人） | zeff_full＋candela_full＋env_course_panorama | 4.0 | ゼフ「ほら、食えよ」 | 伏線の回収（S3） |
| `sp50_lyra_close` | **新** | 真上にリラ、影が落ちる | lyra_full＋env_course_panorama | 2.5 | — | ACT2 の圧（S5） |
| `sp51_lyra_line` | **新** | リラが走るゼフを見て「……速い。」 | lyra_full＋lyra_face＋env_course_panorama | 2.5 | リラ | 台詞分散（S4） |
| `sp45_cat_snatch` | **新** | 猫が orb をくわえる（因果の補完） | candela_full＋ref_heart_full＋env_detail_copper_roof | 2.5 | — | **S1** |
| `sp47_zeff_shrug` | **新** | ゼフが肩をすくめて笑う（受容） | zeff_full＋zeff_face＋env_course_panorama | 3.0 | — | S6 |
| `sp46_dr_relief` | **新** | ラボの窓／博士が orb を見て安堵 | dr_full＋dr_face＋env_roof_lab | 3.0 | — | S6（博士の 3 段目） |
| `sp48_endcard_cat` | **新** | 猫のシルエット＋orb の光＋タイトル | candela_full＋ref_heart_full＋env_night_sky | 4.0 | — | 余韻 |
| `sp08_balance` | 削除 | 反復のため ACT2 から外す | — | — | — | S8 |
| `sp28_lyra_dive` | 削除 | `sp50` と役割重複 | — | — | — | S8 |
| `sp41_endcard` | 差替 | `sp48_endcard_cat` に置換 | — | — | — | S8 |
| `sp01_j1` | 移動 | ACT1 → ACT2 頭 | — | 2.5 | — | 情報順 |

**新規生成 9 本**（既存 28 本は再利用）。**追加 I2V（8→11 境界）**：`sp43→sp44`、`sp04→sp01`、`sp01→sp19`、`sp19→sp06`、`sp06→sp07`、`sp07→sp50`、`sp09→sp30`、`sp45→sp37`、`sp47→sp39`、`sp20→sp48`（+既存 8 のうち再利用分）。

---

## 5. 検品の拡張（**L8 構成検品**を正式化）

今回の診断で作った 4 ツールを正式な検品層にする（汎用・作品非依存）:
| ツール | 役割 |
|---|---|
| `scripts/beat_audit.py` | 各カットのキャラ・orb・行動・カメラ・切迫度ラベル |
| `scripts/film_review_vlm.py` | 完成フィルム全カットのシートで VLM に構成レビュー（8B 高速／32B 最終） |
| `scripts/clip_consistency.py` | CLIP でカットと参照の一致（キャラ一貫性） |
| `scripts/structure_audit.py` | 幕別・キャラ時間・orb 可視・台詞間隔・反復・波形を集計し**問題を自動検出** |

**v3 でのツール改善（P10 対応）**
1. **キャラ名の正規化**：VLM の `cat`→`candela`、`silhouette`/`gloved hand`/`boot`→`zeff`（EDL の想定キャラと突合）→ 画面時間の誤集計を除去。
2. **同義ショット検出**：`カメラ種別が同じ`＋`CLIP 類似 ≥0.9`＋`urgency 差 ≤1` の 3 条件。
3. **合否の自動化**：S1〜S8 の閾値を `structure_audit.py --targets qa/structure_targets_v3.json` で判定。
4. **32B は sdnq パス必須**（`/home/kage/models/sdnq_pkg` を sys.path へ）— 今回の失敗の再発防止。

**L8 の合否**：S1〜S8 すべて PASS かつ `film_review_vlm` の **score ≥6・setup_payoff ≥4・ending ≥3**。既存 L1〜L7（3 軸・モーション・つながり・感情・リズム・ティア）も維持。

---

## 6. 工程（P0〜P8）と所要

| 段 | 作業 | 所要 |
|---|---|---|
| P0 | 台本・絵コンテ v3 の追記、`qa/structure_targets_v3.json` 作成、**全体検品の汎用化（`docs/tools/FILM_AUDIT_PLAN_ja.md` A0–A3 を実施：`film_audit.py` で L1–L8 を 1 コマンド化）** | 3〜4 時間 |
| P1 | 新規 9 本のプロンプト/spec ＋ cond encode | 30 分 |
| P2 | パイロット 3 本（`sp43_zeff_sneak` / `sp45_cat_snatch` / `sp44_cat_watch`）→ L1–L8 | 25 分 |
| P3 | 残り 6 本生成＋観測ループ（T2/T3） | 40 分 |
| P4 | I2V 追加（**fl2va 必須**・8→11 境界） | 60〜75 分 |
| P5 | 再編集（`edit_sp_v3.py`：EDL 38 カット・ACT4 の音・小さい山・エンド差替） | 40 分 |
| P6 | 検品 L1–L8 → S1–S8 判定 | 40 分 |
| P7 | 記録（`RESULTS_v3_ja.md`）・README/PROGRESS 更新 | 20 分 |
| P8 | commit/push | 10 分 |
| 合計 | | **約 5〜6 時間** |

## 7. リスクと対策

| リスク | 対策 |
|---|---|
| 猫の口＋orb（`sp45`）の接触破綻 | 必ず T2 を用意／破綻時は「前足を orb に置く」に変更 |
| 2 人カット（`sp21`）の混合 | 参照 3 枚・1 ショット 1 動作。破綻時は 2 カットに分割（ゼフ→猫） |
| 台詞が 2 本増える（`sp51`,`sp21`） | ASR で確認。NG は字幕＋台詞なし |
| I2V 追加で drift | 連鎖は 2 段まで。`fl2va` 必須 |
| 尺が伸びる | 各幕 30±5 秒で EDL 管理（合計 118±5） |
| 猫ラベルの誤集計が再発 | 正規化ルールを `beat_audit` に実装（P10） |

## 8. 受け入れ条件（v3 完了）

1. **S1〜S10 がすべて PASS**（`structure_audit.py` の issues 0 件を含む）
2. `film_review_vlm`（8B＋32B）：**score ≥6・setup_payoff ≥4・ending ≥3**
3. 既存検品（3 軸・モーション・つながり・感情・リズム・ティア）で **NG 0**
4. 本編 `results/steamheart_v3.mp4`（約 118 秒）と `results/RESULTS_v3_ja.md` をコミット

## 9. 参照

- v2 計画・結果: [`PLAN_v2_ja.md`](PLAN_v2_ja.md)・[`results/RESULTS_v2_ja.md`](results/RESULTS_v2_ja.md)
- **v2 全体検品（診断）**: [`qa/STRUCTURE_AUDIT_v2_ja.md`](qa/STRUCTURE_AUDIT_v2_ja.md)・`qa/structure_v2.md`・`qa/beat.md`・`qa/review.md`・`qa/consistency.md`・`results/{structure_v2,review_8b,review_32b,consistency,beat}.json`
- 汎用検品の手順書: `~/xePiflowH3-B65/docs/tools/MOTION_AUDIT_ja.md`



