# A2 高速モーション検証計画（Fast-Motion Deep Dive）— 2026-12-29 追加

関連: [`THIRD_PARTY_EXT_RESULTS_ja.md`](THIRD_PARTY_EXT_RESULTS_ja.md) §9（A0-4: `tp_a4_base_wushu` / `tp_a4_sing_wushu`） / [`THIRD_PARTY_EXT_PLAN_ja.md`](THIRD_PARTY_EXT_PLAN_ja.md) §0.6（A1） / `../02_expressiveness/EXPRESSIVENESS_RESULTS_ja.md` / `workflows/README.md`

## 1. 目的・背景

- A0-4 の wushu 比較（同一 cond `s2_r2v_wushu`・同一 seed 42・4step + `ref2v_turbo_4step`・864×480/124f）で、**Singularity V3 は base ref2va より速い動きが弱い**ことが分かった:
  - `tp_a4_base_wushu`: lap_var 293.2 / block16 1.0215 / diff_mean 9.368
  - `tp_a4_sing_wushu`: lap_var **153.8（−47.5%）** / block16 1.0041 / diff_mean **5.395（−42.4%）**
  - VLM 8B: base 有利（Singularity は蹴りのフレームで motion blur / smearing と指摘）
- ただしこれは **1 ケースのみ**（成人女性・道場・格闘の蹴り連打・実写・単独）。**被写体（複数・性別・年齢・人以外）、場所、動き、スタイル**を変えたときに同じ減衰が起きるのか、どの条件なら許容できるのかを多次元で確かめる。
- 副次目的: base vs Singularity の **「高速モーション推奨マップ」** を作る（`workflows/08_thirdparty_ext/singularity/h3_tp_singularity_v3_style.json` の注意書き「速い動きには base」を条件別の根拠に格上げする）。
- 余力があれば Omni Turbo（A1）も代表ケースで比較する（F3・任意）。

## 2. 仮説（探索的に検証する問い）

- **H1**: Singularity V3 は base に対して高速モーションのエネルギーを減らす（diff / lap が低下する）。減衰率は条件で変わる。
- **H2**: スタイル（実写・アニメ・水彩・3D）で減衰の出方が変わるか（実写格闘で最大、stylized では目立たない or 逆に強い、など）。
- **H3**: 被写体（男性/子ども/高齢者/複数人/犬/ロボット/ドラゴン）で減衰が異なるか。
- **H4**: 場所（夜のネオン街・海辺の水しぶき・森）や動きの種類（ダッシュ・ジャンプ・スピン・カメラウィップ・布/髪・投擲）でも同様か。
- 仮説は探索前提。結果で棄却・更新してよい。

## 3. 固定条件・素材

| 項目 | 値 |
|---|---|
| 解像度 / 尺 | **864×480 / 124f（5.17s）/ 24fps**（A0-4 と同一） |
| サンプリング | seed 42 / CFG 1 / `res_multistep` + `simple` / **4step** + `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16` |
| モデル A（基準） | `minimax_h3_ref2va_pruned_int8_convrot.safetensors`（base ref2va） |
| モデル B（比較） | **`Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors`**（Singularity V3） |
| cond | 新規 R2V cond `cond_r2v/a2_*.pt`。<Picture 1>（複数人は <Picture 1>/<Picture 2>）に `anime/characters/*_neutral.png`、場所・動き・スタイルはプロンプト文で指定。`scripts/encode_r2v_cond.py` で encode（TE 初回ロード ~200s、以降 ~35s/本） |
| 生成 | `scripts/run_h3_standard.py NAME 864 480 124 42`（`UNET`・`STEPS=4`・`LORA=turbo4step`・`COND_TYPE=r2v`・`COND_NAME=a2_*`） |
| Baseline F00 | A0-4 の既存結果 `tp_a4_base_wushu` / `tp_a4_sing_wushu` を**再利用**（再実行しない） |
| 素材 | character sheets c01–c10（c02 boy, c03 woman, c04 man, c05 oldwoman, c06 oldman, c07 cat, c08 dog, c09 robot, c10 dragon）／スタイルはプロンプト文（実績: 実写, anime2d, watercolor, 3D） |

## 4. マトリクス（1 因子スイープ＋少数クロス）

### 4.1 F1 単一因子スイープ（baseline から 1 因子だけ変更、各ケース A/B 2 本）

| ID | 因子 | 変更内容（ref・場所・動き・スタイル） | 動きの主眼 |
|---|---|---|---|
| F-S1 | 性別 | 成人男性 c04・道場・速い蹴り〜パンチ連打・実写 | 蹴り/パンチ |
| F-S2 | 年齢 | 子ども c02(boy)・道場・速い蹴り・実写 | 蹴り |
| F-S3 | 年齢/性別 | 高齢女性 c05・道場・速い蹴り・実写 | 蹴り |
| F-S4 | 年齢/性別 | 高齢男性 c06・道場・速い蹴り・実写 | 蹴り |
| F-S5 | 複数人 | c03 + c04・道場・2 人スパーリング（速い蹴り/パンチ）・実写 | 2 人の動き |
| F-S6 | 人以外（動物） | 犬 c08・道場・疾走→跳躍・実写 | 走り/跳躍 |
| F-S7 | 人以外（機械） | ロボット c09・道場・高速パンチ連打・実写 | パンチ |
| F-S8 | 人以外（幻想） | ドラゴン c10・天井高の道場・急降下→急旋回・実写 | 旋回/突進 |
| F-P1 | 場所 | c03・**夜のネオン街（雨上がり）**・蹴り＋走り・実写 | 蹴り/走り |
| F-P2 | 場所 | c03・**海辺（波・水しぶき）**・蹴り＋水しぶき・実写 | 蹴り/水 |
| F-P3 | 場所 | c03・**森の広場（屋外）**・蹴り・実写 | 蹴り |
| F-M1 | 動き | c03・道場・**全力ダッシュ（画面横切り）**・実写 | 走り |
| F-M2 | 動き | c03・道場・**助走→宙返りジャンプ**・実写 | 跳躍/回転 |
| F-M3 | 動き | c03・道場・**高速 360 スピン（連続回転）**・実写 | 回転 |
| F-M4 | 動き | c03・道場・**カメラ高速ウィップパン→被写体を追う**・実写 | カメラ |
| F-M5 | 動き | c03・道場・**長いマント/髪が激しくなびく＋身ぶり**・実写 | 布/髪 |
| F-M6 | 動き | c03・道場・**重い球を投げる→落下**・実写 | 投擲/落下 |
| F-T1 | スタイル | c03・道場・蹴り・**アニメ 2D（セル）** | 蹴り |
| F-T2 | スタイル | c03・道場・蹴り・**水彩（手描き水彩）** | 蹴り |
| F-T3 | スタイル | c03・道場・蹴り・**3D/CG** | 蹴り |

- **F00 = baseline**: c03（成人女性）・道場・蹴り連打・実写（= `s2_r2v_wushu`、A0-4 結果を再利用）。

### 4.2 F2 クロス（相互作用の確認・4 本）

| ID | 組合せ |
|---|---|
| F-X1 | アニメ 2D × 成人男性 c04 × 蹴り |
| F-X2 | 水彩 × 子ども c02 × ダッシュ |
| F-X3 | 夜の街 × 2 人 c03+c04 × 追走/ダッシュ |
| F-X4 | 3D × ロボット c09 × 高速回転 |

**本数**: cond **24 本**（8+3+6+3+4）、生成 **24×2 = 48 本**（＋既存 baseline 2 本の再利用）。

### 4.3 F3（任意）Omni Turbo 比較

- F00（wushu）/ F-M1（dash）/ F-T1（anime kick）の 3 cond を **Omni Turbo**（`SCHEDULE=turbo`, `COND_CACHE=a2_*` 流用, 864×480）で各 1 本（A1 で cond 流用可を確認済み）。計 3 本。

## 5. 評価（AI 観測ゲート）

- **指標**（新規 `scripts/eval_a2.py`、`a4_eval.py` 系の拡張）:
  - `diff_mean`（フレーム間差分平均＝動きエネルギー）、**`diff_p95`**（速い瞬間の上位数%）
  - **`lap_mean` / `lap_p95`**（動きが速いフレームでのシャープさ＝スメア検出）、`block16`（格子）、`mean/std`
  - **`R_diff = diff(B)/diff(A)`**、**`R_p95 = diff_p95(B)/diff_p95(A)`**、**`R_lap = lap(B)/lap(A)`**
  - 参考: フレーム差分のピーク位置と、その前後数フレームの lap（ピーク部のスメア具合）
- **VLM 8B**（新規 `scripts/vlm_a2.py`）: 各ペアの**高密度 8 フレームシート**（速い区間を中心に抽出）を提示し、
  ①「どちらが指定の動き（例: 蹴り・ダッシュ）を実際に大きく速く行っているか」 ②「スメア/ゴースト/破綻はどちらが多いか」を
  **A/B カウンタバランス 2 回**で質問（A0-4 の右列バイアス対策）。2 回一致を採用、不一致は「不明」。
- **AI による画像確認**: シート/フレームストリップを AI が確認し、VLM と食い違ったら画像を正とする。
- **判定基準（暫定）**:
  - `R_diff < 0.70` または VLM 2 回とも base 優位 → **Singularity 減衰（base 推奨）**
  - `0.70 ≤ R_diff < 0.90` → 弱減衰（条件次第で base 推奨）
  - `R_diff ≥ 0.90` → 同等
- **集計**: 因子ごとの平均 `R_diff`、VLM の base 勝率、減衰上位/下位ケース一覧 → **推奨マップ**を作る。

## 6. 自律進行プロトコル（A1 と同じ）

- **人間の判断は入れない（完全自走）**: P0 準備 → P1 F1 → P2 F2 →（任意）P3 Omni → P4 評価 → P5 記録 を連続実行。
- **AI 観測ゲート（各フェーズ末）**: status/wall、指標（R_diff / R_p95 / R_lap / block16）、VLM（カウンタバランス 2 回）、AI のシート確認。合否と次フェーズ可否を AI が判定・記録。曖昧なら「条件付き／記録のみ」で先へ進む（止めない）。
- **停止はハード障害のみ**: encode 失敗（再試行 2 回）／ロード不可／同一 XPU エラー 2 回連続／時間枠超過。
- **最後に人間が確認する（一度だけ）**: 最終確認パック = `FAST_MOTION_RESULTS_ja.md`（**推奨マップ**＋判定表）／`eval/a2_metrics.json`・`a2_vlm.json`・コンタクトシート／再現コマンド／コミット。

## 7. スケジュール・資源

| 段階 | 内容 | 目安 |
|---|---|---:|
| P0 | プロンプト/spec 24 本作成（`scripts/make_a2_prompts.py`）＋ encode（TE ロード込み） | 30分 |
| P1 | F1 40 runs（base 群 → Singularity 群にグループ化、モデル切替を最小化） | 90分 |
| P2 | F2 8 runs | 20分 |
| P3 | （任意）Omni 3 runs | 15分 |
| P4 | 評価（metrics・VLM・画像確認・集計） | 30分 |
| P5 | 結果記録・推奨マップ・計画/README 更新・コミット | 20分 |
| — | **合計** | **約 3 時間**（P3 込み ~3.2h） |

- 資源: 新規 DL なし（モデル・ref 画像は既存、HDD 空き 1.4TB）。cond 以外の新規重み不要。XPU エラー時は 10 分待って再起動（`scripts/start_h3.sh`）。1 本ずつ順次実行。
- 注意: 4step の同一 seed でもモデル間で構図は変わる（「同じ題材での動きの質」の A/B）。VLM 右列バイアス既知 → カウンタバランス必須。速い動きの判定は代理指標（フレーム差分・lap・VLM・画像）。

## 8. 成果物

- `prompts/fast_motion/a2_*.txt`＋`prompts/fast_motion/a2_specs/*.json`（`scripts/make_a2_prompts.py` で生成）
- 新規 cond: `cond_r2v/a2_*.pt`（24 本、**消さない**）／出力: `output/pih3/a2_*`
- スクリプト: `scripts/make_a2_prompts.py`、`scripts/eval_a2.py`、`scripts/vlm_a2.py`
- 結果: **`docs/verification/08_thirdparty_ext/FAST_MOTION_RESULTS_ja.md`**（新規、判定表＋推奨マップ＋metrics/VLM サマリ）
- 既存 WF は原則変更なし。推奨マップに応じて `h3_tp_singularity_v3_style.json` や `workflows/README.md` の注意書きを更新（動きの大きい題材は base 等）
- コミット・プッシュ（`GL-Kageyama/xePiflowH3-B65`）

## 9. リスク・未決

- `<Picture 1>` にキャラシート（アニメ調）を使うため、スタイル次元は**プロンプト指定のみで比較**になる（実写→アニメ/水彩が弱い可能性）。P0 で必要ならスタイル用 ref（`express/style_ref_anime.png` 等）を使うかを判断する。
- 「速さ」は物理量ではなく、フレーム差分・lap・VLM による代理指標。
- 4step turbo の結論が 20step/Base 50 に一般化するかは未検証（必要なら F3 で 20step を 1 本だけ追加）。
- 1 因子スイープは交互作用を体系分離しない（F2 で一部確認のみ）。
- 状態: **計画済み（未着手）**。

