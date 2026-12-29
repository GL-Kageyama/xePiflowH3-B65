# MiniMax H3 アニメ系 表現・演技・動き 網羅検証計画（2026-12-18）

関連: `../02_expressiveness/EXPRESSIVENESS_PLAN_ja.md` / `../02_expressiveness/EXPRESSIVENESS_RESULTS_ja.md` / `../02_expressiveness/LORA_MATRIX_ja.md` / `workflows/README.md`

## 目的

- アニメ系出力における **表現（表情・感情）**、**演技（台詞・リップシンク・身振り・間）**、**動き（運動・アクション・カメラ・ポーズ）** を、プロンプト指示を中心に体系的に検証する。
- キャラクターを **老若男女（6種）＋動物（2種）＋人外（2種）** に広げ、4つの優良アニメスタイルそれぞれで描けるか・演じられるか・動けるかを確認する。
- 全組み合わせ（4スタイル×10キャラ×8感情×演技×動き）は行わず、**基盤マトリクス＋層別サンプリング**で実用範囲を網羅する。
- 成功した構成は検証直後にワークフロー化し、再現可能な設定・限界・推奨既定値を `ANIME_ACTING_RESULTS_ja.md` に記録する。

## スタイル基準（優良アンカー4本）

既存の優良出力をスタイルの基準として固定し、新規ケースはこの4系統のいずれかで生成する。

| ID | スタイル名 | 基準出力 | 生成経路・プロンプト/LoRA | 基準値（既存実測） |
|---|---|---|---|---|
| `st_cel` | 2Dセルアニメ | `expr_s0_f2_anime2d_00001_.mp4` | pi-H3 FL2VA 2step、`s0_f2_anime2d.txt` のセルアニメprompt（LoRAなし） | wall 42.1s / denoise 38.47s / diff 2.92 |
| `st_water` | 水彩イラスト | `expr_s0_f5_watercolor_00001_.mp4` | pi-H3 FL2VA 2step、`s0_f5_watercolor.txt` の水彩prompt | wall 42.1s / denoise 38.46s / diff 5.19 |
| `st_sketch` | 手描きスケッチアニメ | `expr_s1_l_sketch_10_looping_sketch_1.0_00001_.mp4` | pi-H3 FL2VA 2step、`minimax_h3_looping_sketch_anime_v1.safetensors` 1.0＋`s1_l_sketch.txt` | wall 99.3s / denoise 40.05s / diff 11.39 |
| `st_r2v` | R2Vスタイル参照（セル寄り） | `expr_s2_r2v_style_base_r2v_style_base_00001_.mp4` | Ref2VA＋`minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors` 4step、`<Picture 1>`=`express/style_ref_anime.png`、`s2_r2v_style.txt` 準拠 | wall 114.2s / denoise 74.31s / diff 4.59 |

- `st_cel` / `st_water` / `st_sketch` は **pi-H3 FL2VA**、`st_r2v` は **Ref2VA＋Turbo4step**。速度・解像度は異なるため、スタイル間比較は品質・追従性を主対象とし、時間は別記する。
- 各スタイルのプロンプト先頭テンプレートを `prompts/anime/styles/<style>.txt` に固定化する（ベース文面は上記既存promptを踏襲）。
- `st_r2v` は `<Picture 1>` を「スタイル参照のみ（被写体はコピーしない）」として使い、新規キャラクター・新規シーンを生成する。参照画像の被写体リークが起きた場合は、プロンプトの retention_analysis と style reference を調整して再確認する。
- 感情・演技・動きの指示は **プロンプト主導** を基本とし、既存LoRA/ControlNetは「プロンプト指示の限界を補えるか」のスポット比較として使う。

## 前提・制約

- 環境: Intel Arc Pro B65（XPU、VRAM 32GB）、RAM 30GB＋swap 8GB、`--fast-disk`。H3専用ComfyUI（port 8189）。
- 基本条件: **864×480 / 124f（5.1667s）/ 24fps / seed 42**。音声はH3生成音声（AAC 2ch/32kHz）。
- pi-H3 は FL2VA 専用。R2V/ControlNet/音声参照は Ref2VA。R2V条件付け・フレーム条件付けはTE/VAEロード後に保存→**クリーン再起動**→DiTのみで生成（既存手順）。
- 台詞・演技系は音声品質を優先して **pi-H3 4step** または **Ref2VA Turbo4step** を使う。2step比較は代表1〜2ケースのみ。
- **SDPoseはXPUのVAEエンコードでccsエンジンリセットを起こすため使用しない**。Pose制御は既存の `express/cn_pose_864.mp4`（124f/864×480/24fps）を用いる。
- 追加DLは不要（既存のLoRA/Embedding/参照素材で実施）。`cond/`・`cond_r2v/`・`cond_frame/` は削除しない。
- 重い処理の前後でサーバーをクリーン再起動。cond保存は同じTE/VAEセッション内でバッチ化する。

## キャラクターセット（10種）

| ID | 区分 | キャラクター | 固定ディスクリプタ（要旨） |
|---|---|---|---|
| `c01_girl` | 老若男女・少女 | 10〜12歳の少女 | 明るい色のワンピース、大きな瞳、元気な表情 |
| `c02_boy` | 老若男女・少年 | 10〜12歳の少年 | 半ズボンとTシャツ、短髪、やんちゃな表情 |
| `c03_woman` | 老若男女・青年女性 | 20代女性 | 赤いコート、短い黒髪（既存アンカー準拠） |
| `c04_man` | 老若男女・青年男性 | 20代男性 | 青いジャケット、短髪、落ち着いた表情 |
| `c05_oldwoman` | 老若男女・老女 | 70代女性 | 白髪をまとめた穏やかな老女、和装またはカーディガン |
| `c06_oldman` | 老若男女・老男 | 70代男性 | 白髪・白ひげの老男、杖または作務衣 |
| `c07_cat` | 動物 | オレンジ色の猫 | 小さなオレンジ猫（既存 `st_r2v` アンカー準拠） |
| `c08_dog` | 動物 | 柴犬 | 中型の柴犬、赤い首輪 |
| `c09_robot` | 人外 | 小型ヒューマノイドロボット | 丸みのある白い小型ロボ、発光する目 |
| `c10_dragon` | 人外 | 若いファンタジードラゴン | 翼のある小型ドラゴン、青緑の鱗 |

- 動物・人外は台詞・リップシンクの代わりに **鳴き声・SFX・非言語演技（首かしげ、尻尾、翼、身振り）** を評価する。人間キャラの台詞・声質評価とは分けて記録する。
- 追加候補（拡張枠）: 鳥、精霊/妖精、着ぐるみ/獣人、和風ファンタジー妖怪。まず上記10種を完走する。

## 因子と層別設計

- **Style (S)**: `st_cel`, `st_water`, `st_sketch`, `st_r2v` の4水準。
- **Character (C)**: 上記10水準。
- **Expression (E)**: 喜び / 悲しみ / 怒り / 驚き / 恐怖 / 照れ（赤面） / 決意（真剣） / 困惑 の8感情。
- **Acting (P)**: 日本語台詞、英語台詞、2人会話、身振り付き演技、音声参照、誇張演技、抑制演技、キャラクター別演技。
- **Movement (M)**: 移動・二次運動・アクション、カメラ、ポーズ制御、FL2VA端点補間、既存モーションLoRA比較。
- 全直積（4×10×8×…）は行わず、以下で網羅する:
  1. **Character × Style 基盤**: 10×4＝40本（全キャラを全スタイルで描けるか）。
  2. **Style × Emotion 本軸**: 固定キャラ `c03_woman` で 4×8＝32本。
  3. **Character × Expression スポット**: 10キャラ × 1感情（担当スタイルをラテン方格で割付）＝10本。
  4. **Acting / Movement**: 各4スタイル代表＋キャラクター別担当スタイルで層別サンプリング。

## 検証フェーズとケース数（合計 168本）

> **進捗（2026-12-18）**: Phase 0〜2 完了（Phase1 40/40、Phase2 58/58、検証済みWF 98本）。**Phase 3〜5（演技・動き・統合）は一旦保留・切り上げ**。再開時はこの計画の残りPhaseから継続する。

| Phase | 内容 | 本数 | 目安 | ワークフロー化（各Phase必須） |
|---|---|---:|---|---|
| 0 | 準備・スタイルテンプレート固定・condバッチ保存・評価スクリプト | 0（既存アンカー再利用） | 1〜1.5h | 参照素材・スクリプトのみ（検証WFなし） |
| 1 | キャラクター×スタイル基盤（10×4） | 40 | 45〜60分 | 成功40本を `workflows/05_anime_acting/character_style/` に生成・ミラー |
| 2 | 表現（8感情×4スタイル＋キャラ別＋遷移＋微表情） | 58 | 70〜90分 | 成功各ケースを `workflows/05_anime_acting/expression/` に即時生成・ミラー |
| 3 | 演技（台詞・掛け合い・身振り・音声参照・キャラ別） | 28 | 45〜65分 | 成功各ケースを `workflows/05_anime_acting/acting/` に即時生成・ミラー |
| 4 | 動き（移動・二次運動・アクション・カメラ・ポーズ・LoRA） | 38 | 60〜80分 | 成功各ケースを `workflows/05_anime_acting/movement/` に即時生成・ミラー |
| 5 | 統合ミニシーン（4スタイル） | 4 | 10分 | 成功4本を `workflows/05_anime_acting/integration/` に即時生成・ミラー |
| — | 合計 | **168** | 生成 3〜4h＋評価/WF化 1.5〜2h | 全成功ケースをWF化（失敗は結果ドキュメントのみ） |

- **ワークフロー化は検証直後・必須**: 各ケースの評価・合格判定後、その場で `scripts/make_anime_workflows.py` により対応フォルダへ JSON を生成し、`$XEPI_ROOT/ComfyUI/user/default/workflows/05_anime_acting/...` へ同階層ミラー、`MarkdownNote` に実測値、`workflows/README.md` の本数を更新する。Phase完了時にまとめて作らない。不合格・失敗ケースはWF化しない。

## Phase 0: 準備・基準固定

1. **プロンプトテンプレート化**
   - `prompts/anime/styles/st_cel.txt`: セルアニメのスタイル前置き（`2D-animated, Japanese anime style, hand-drawn cel animation with clean line art and vibrant colors` 系）。
   - `prompts/anime/styles/st_water.txt`: 水彩前置き（`Traditional watercolor illustration style, visible paper texture and soft bleeding pigments...`）。
   - `prompts/anime/styles/st_sketch.txt`: スケッチ前置き＋LoRA `minimax_h3_looping_sketch_anime_v1.safetensors` 1.0。
   - `prompts/anime/styles/st_r2v.txt`: R2V書式（`<Picture 1>` をスタイル参照のみ、`<Subject 1>` を新規キャラとして記述）。`style_ref_anime.png` を固定。
2. **キャラクター定義**: `prompts/anime/characters.json` に10キャラの固定ディスクリプタ（年齢・性別・外見・服装・声質/非言語音）を定義。
3. **条件付け一括保存**:
   - pi-H3用テキストcond（`H3CondSave`）を1回のTEロードセッションでバッチ保存（`$XEPI_ROOT/cond/`）。
   - `st_r2v` 用R2V cond（`scripts/encode_r2v_cond.py`）を、`express/style_ref_anime.png`＋キャラクター/ポーズ指示でバッチ保存（`$XEPI_ROOT/cond_r2v/anime_*`）。テンプレート単位で保存し、被写体記述・演技指示はcondに含める。
   - FL2VA端点用フレームcond（`H3FrameCondSave`）は Phase 4 の2ケース分だけ保存。
4. **評価基盤**: `scripts/verify_anime.py`（manifestを読み、pi-H3/standard/controlnet/frame/i2vを既存runnerで実行）と `eval_anime.py`（客観指標＋コンタクトシート）を準備。
5. **出力規約**: `$XEPI_ROOT/ComfyUI/output/pih3/anime_<phase>_<key>_00001_.mp4`。結果は `$XEPI_ROOT/verify_anime/results.jsonl`。

### Phase 0 追加: 参照画像の事前生成（2026-12-18 実施済み）
H3以外の単純な画像生成として、通常ComfyUI（port 8188、`animagine-xl-4.0-opt.safetensors`）でキャラクター参照シートを事前生成した。H3サーバー（8189）とは同時起動しない。

- スクリプト: `scripts/make_anime_assets.py`（`prompts/anime/characters.json` を読み、1024×1024 / 28step / cfg6.5 / euler normal で生成）
- **キャラクター参照シート10枚**: `$XEPI_ROOT/ComfyUI/input/anime/characters/<id>_neutral.png`
  - 各キャラの正面・側面/背面・表情/カラーパレット入りの三面図シート（c01_girl 〜 c10_dragon）。
  - 確認用コンタクトシート: `$XEPI_ROOT/verify_anime/asset_contact_sheet.png`
- **スタイル参照4枚**: `$XEPI_ROOT/ComfyUI/input/anime/styles/style_ref_{cel,water,sketch,r2v}.png`
  - `cel` / `water` / `sketch` は各アンカー動画の2.0秒フレームから抽出、`r2v` は既存 `express/style_ref_anime.png` をコピー。
- **使い方**:
  - `st_r2v` では `<Picture 1>` をスタイル参照、生成済みキャラシートを **`<Picture 2>` のキャラクター参照** として追加し、キャラクター同一性を固定する（retention_analysisに「identity/outfit reference」と明記）。
  - pi-H3系（cel/water/sketch）はT2V/FL2VAのため、`characters.json` の固定ディスクリプタをプロンプトに使用。必要ならキャラシートをI2V/FL2VAの端点・参照画像としても利用する。
  - 生成済みスタイル参照は、R2V経路で watercolor/sketch のスタイル転送を拡張検証する場合の参照にも使える。
- 参照画像はHDD側（`$XEPI_ROOT/.../input/anime/`）に置き、リポジトリには入れない（定義・生成スクリプトのみコミット）。

## Phase 1: キャラクター×スタイル基盤（40本）

**目的**: 4つの優良スタイルが、老若男女・動物・人外の10キャラ全てで破綻なく成立するかを確認する。

- ケース: `anime_c01_girl__st_cel` のように `<character>__<style>` で40本。
- プロンプト: 各スタイルの前置き＋キャラクター固定ディスクリプタ＋「カメラは正面気味のバスト/ミディアム、穏やかな待機モーション（呼吸・わずかな視線・髪/尻尾の揺れ）」。
- 設定: `st_cel` / `st_water` / `st_sketch` は pi-H3 2step、`st_r2v` は Ref2VA Turbo4step。seed 42、864×480、124f。
- 評価:
  - スタイル一致（線・塗り・テクスチャ・色調がアンカーに近いか）
  - キャラクター属性の維持（年齢・性別・種族・服装）
  - 解剖/造形破綻（手、目、口、関節、顔の崩れ、動物の脚/尾、ロボットの可動部、ドラゴンの翼）
  - 軽微な動きでもフリーズ・過剰変形がないか
- 合格目安: 各キャラ×スタイルで重大破綻がなく、属性とスタイルが判別可能。苦手な組み合わせ（例: 老女×sketch、ロボット×watercolor）は明記する。
- **ワークフロー化（必須）**: 成功した各ケースを即時に `workflows/05_anime_acting/character_style/` へ生成・実環境ミラー（`scripts/make_anime_workflows.py --phase p1`）。失敗は結果ドキュメントのみ。

## Phase 2: 表現（表情・感情） 58本

### E1: 感情スイープ 8感情 × 4スタイル（固定キャラ `c03_woman`）＝32本
- 8感情: 喜び / 悲しみ / 怒り / 驚き / 恐怖 / 照れ・赤面 / 決意・真剣 / 困惑。
- 構図: 顔アップ〜バストの正面寄り。感情を「目・眉・口・頬・涙・赤面」の具体的記述で指示。
- 設定: pi-H3系3スタイルは2step、`st_r2v` は Turbo4step（必要なら代表2件で4step比較）。
- 評価: 感情の読み取り（明確/部分的/不可）、指示感情との一致、表情の強度、顔崩れ、スタイル維持。

### E2: キャラクター別表現スポット 10本
- 10キャラ × 1感情（各キャラに似合う/負荷の高い感情を割付: 例 少女=喜び、老女=悲しみ、猫=驚き、犬=喜び、ロボット=怒り/威嚇、ドラゴン=恐怖→威嚇など）。
- スタイルはラテン方格で各キャラへ割付（4スタイルに偏りなく2〜3本ずつ）。
- 動物・人外は表情＋耳・尾・翼・発光などの非言語表現で評価。

### E3: 感情遷移 4パターン × 2スタイル（`st_cel`, `st_r2v`）＝8本
- 無表情→喜び（2.0秒で笑顔）、平静→怒り（2.0秒で眉を吊り上げる）、無表情→驚き（1.5秒で目を見開く）、笑顔→悲しみ/涙（2.5秒で表情が曇る）。
- 時刻指示（`At 00:02.000 ...`）の効き、遷移の読み取り、感情の残留・戻り、カメラ固定。

### E4: 微表情・視線演技 4パターン × 2スタイル（`st_cel`, `st_r2v`）＝8本
- 視線移動＋まばたき、こらえた怒り（眉・口角の微小変化）、涙ぐみ笑顔、照れ視線（目を逸らす＋赤面）。
- 顔アップ固定。4step vs 2stepの差も代表1件で確認。

- Phase 2 合計: 32＋10＋8＋8＝**58本**。
- 評価: 人間の目視を必須とし、コンタクトシートの0/25/50/75/98%で感情の立ち上がり・持続を確認。可能なら複数評価者で3段階評価。
- **ワークフロー化（必須）**: 成功した各ケースを即時に `workflows/05_anime_acting/expression/` へ生成・実環境ミラー（`scripts/make_anime_workflows.py --phase p2`）。失敗は結果ドキュメントのみ。

## Phase 3: 演技（台詞・リップシンク・身振り・間） 28本

演技系は音声品質とリップシンクを重視し、**pi-H3 4step** または **Ref2VA Turbo4step** を基本とする。

| ID | 内容 | 本数 | スタイル/設定 |
|---|---|---:|---|
| P1 | 日本語1人台詞（感情付き）: 喜び/怒り系の短い台詞、c03_woman | 4 | 4スタイル各1、4step |
| P2 | 英語1人台詞 | 2 | `st_cel`, `st_r2v`、4step |
| P3 | 日本語2人掛け合い（話者交代・時刻指示） | 2 | `st_cel`, `st_r2v`、4step |
| P4 | 身振り付き演技（振り向く・手を振る・目を逸らす＋台詞） | 4 | 4スタイル各1、4step |
| P5 | 音声参照R2V（`voice_ref.wav`）で声質保持 | 2 | `st_r2v`＋`<Audio 1>`、Turbo4step、日本語/英語 |
| P6 | アニメ的誇張演技（漫画的驚き・ツッコミ・赤面パニック） | 2 | `st_cel`, `st_sketch`、4step |
| P7 | 抑制演技・ささやき（顔アップ、間を重視） | 2 | `st_cel`, `st_r2v`、4step |
| P8 | キャラクター別演技（担当スタイルをラテン方格割付） | 10 | 各キャラ1本。人間は短い台詞/感情、動物・人外は鳴き声・SFX・身振り |
| — | 合計 | **28** | |

- P1の代表1件で **2step vs 4step** の音声・リップシンク比較を追加実施（本数外の比較ケース、結果に明記）。
- 評価: 台詞の聞き取り（**日本語・英語とも人間の聴取確認必須**）、リップシンクのタイミング、感情と声の一致、声質保持（P5）、身振りの自然さ、間・視線、手/口の破綻。
- P5は `scripts/encode_r2v_cond.py` で `<Audio 1>` を含む専用condを保存してから生成する。
- **ワークフロー化（必須）**: 成功した各ケースを即時に `workflows/05_anime_acting/acting/` へ生成・実環境ミラー（`scripts/make_anime_workflows.py --phase p3`）。失敗は結果ドキュメントのみ。

## Phase 4: 動き（移動・アクション・カメラ・ポーズ） 38本

プロンプト指示を主軸にし、既存LoRA/ControlNetは補助比較とする。

| ID | 内容 | 本数 | 設定 |
|---|---|---:|---|
| M1 | 基本移動（歩く→振り向く、走る） | 4 | 4スタイル各1、2step/Turbo4step |
| M2 | 二次運動（髪・コート・スカート・マフラー・耳・尻尾の揺れ） | 4 | 4スタイル各1 |
| M3 | アクション（パンチ→キック→回避の連続動作） | 4 | 4スタイル各1 |
| M4 | カメラワーク（4スタイル各1＋cel追加2: Push-in/Pan/Arc） | 6 | 4スタイル＋cel追加2 |
| M5 | キャラクター別移動（10キャラ×1、担当スタイル割付） | 10 | 少女=走る、老女=ゆっくり歩く、猫=飛びつく、犬=走る、ロボ=重量歩行、ドラゴン=離陸・飛行など |
| M6 | ControlNet Pose（`cn_pose_864.mp4`、R2V Anime cond） | 2 | Ref2VA＋Turbo4step＋Union2.0（cel系2プロンプト） |
| M7 | FL2VA first/lastポーズ補間（アニメ端点画像） | 2 | pi-H3 frame cond（cel/sketch系2本） |
| M8 | モーションLoRAスポット比較 | 6 | Anime Motion I2V base vs LoRA=2、Fight Flow 0.8、Wushu Action 0.8、Camera Motion 0.8、360 Orbit 1.0 |
| — | 合計 | **38** | |

- M8はプロンプト指示の限界を補えるかのスポット比較。強度は既存 `../02_expressiveness/LORA_MATRIX_ja.md` の実測推奨値を使う。
- M6はSDPoseを使わず、既存ポーズ動画をControlNet入力にする。ポーズ追従はエッジ相関・フレーム差分・目視で評価。
- M7用のアニメ端点画像は既存アニメ出力から切り出す／必要なら新規生成し、`H3FrameCondSave` で保存する。
- 評価: フレーム差分・オプティカルフロー（平均/最大/終盤）、滑らかさ・加速度・フリーズ、解剖学的破綻（手・関節・尾・翼）、二次運動、カメラ指示追従、Pose追従、端点一致（PSNR）。
- **ワークフロー化（必須）**: 成功した各ケースを即時に `workflows/05_anime_acting/movement/` へ生成・実環境ミラー（`scripts/make_anime_workflows.py --phase p4`）。失敗は結果ドキュメントのみ。

## Phase 5: 統合ミニシーン 4本

- 4スタイル各1本: 「キャラクター＋感情遷移＋身振り/移動＋カメラ」を1本に統合。
- 例: 少女が喜んで振り向き走り出す（cel）、老女が悲しみから微笑んで手を伸ばす（watercolor）、ロボットが怒りで身振り＋発光（sketch）、ドラゴンが驚き→決意して飛び立つ（R2V style）。
- 統合時の破綻（感情と動きの両立、カメラ追従、音声）を確認。必要なら8.7秒（209f）版を1本追加（拡張枠）。
- **ワークフロー化（必須）**: 成功した4本を即時に `workflows/05_anime_acting/integration/` へ生成・実環境ミラー（`scripts/make_anime_workflows.py --phase p5`）。失敗は結果ドキュメントのみ。

## 評価指標・合格基準

### 技術
- 全件 `status=success`、映像＋音声あり、ffprobeでフレーム数・尺一致（音声尺差 ±0.05s以内）、AAC 2ch/32kHz、GPUエラーなし。
- wall / denoise秒 / s/it、VRAM/RAM、再起動有無を記録。

### 客観指標（`eval_anime.py`）
- **動き**: フレーム差分（avg/max/last10）、オプティカルフロー運動量・加速度、フリーズ検出。
- **表現/演技補助**: 顔・口元ROIの動き量、音声RMSエンベロープと口元動きの相関（顔アップ/バストの台詞ケースのみ。補助指標）。
- **スタイル**: 輝度・彩度・エッジ統計のアンカーとの近さ、時系列ドリフト。
- **ポーズ**: ControlNet制御のエッジ相関（own vs other）。
- **端点**: FL2VA first/lastの入力画像とのPSNR/MAE。
- **音声**: ラウドネス（mean/max dB）、無音率、クリッピング。
- **コンタクトシート**: 0/25/50/75/98%の5フレームを `$XEPI_ROOT/verify_anime/eval/contact_*.png` に生成。

### 主観評価（3段階: 明確 / 部分的 / 不可）
- 表現: 感情の読み取り、指示感情との一致、目・眉・口・頬の動き、遷移の自然さ、顔崩れ。
- 演技: 台詞の明瞭度（**聴取必須**）、リップシンク、声質・感情の一致、身振り・視線・間、誇張の面白さ。
- 動き: 滑らかさ、体重移動、二次運動、アクションの説得力、手/目/関節/翼の破綻、カメラ追従、ポーズ追従。
- キャラクター: 年齢・性別・種族・服装の維持、キャラらしさ。
- スタイル: 4アンカーとの一致度、シーン内での一貫性。

### 合格目安
- 技術は全件合格。Phase 1は各キャラ×スタイルで重大破綻がなく属性・スタイルが判別可能（苦手組み合わせは記録）。
- E1: 8感情のうち6感情以上で「明確」または「部分的」が確認できる。E3/E4で遷移・微表情が読み取れる。
- P1〜P5: 台詞が聴取可能、顔アップ〜バストでリップシンクが大きく破綻しない。P5で声質が参照に近いと感じられる。
- M1〜M7: 意図した移動・アクション・カメラ・ポーズが確認でき、主要ケースで重大破綻がない。M8でLoRAの効果（または無効果）を定量・目視で記録。
- 失敗・弱い組み合わせはワークフロー化せず、理由と再現条件を記録する。

## 記録・ワークフロー化・コミット

- 計画: `ANIME_ACTING_PLAN_ja.md`（本ファイル）
- 結果: `ANIME_ACTING_RESULTS_ja.md`（フェーズ別表・成否・時間・評価・推奨設定・限界・対応WF）
- プロンプト/マニフェスト: `prompts/anime/`（styles / characters.json / manifest.json）
- 出力/評価: `$XEPI_ROOT/ComfyUI/output/pih3/anime_*.mp4`、`$XEPI_ROOT/verify_anime/`
- 条件付け: テキスト `$XEPI_ROOT/cond/`、R2V `cond_r2v/anime_*`、frame `cond_frame/anime_*`（消さない）
- スクリプト: `scripts/verify_anime.py`、`eval_anime.py`、`scripts/make_anime_workflows.py`（既存runnerを再利用）
- ワークフロー: 新設 `workflows/05_anime_acting/{character_style,expression,acting,movement,integration}/`
  - pi-H3系: `piH3_1_5_DWD_B65_anime_<phase>_<key>.json`
  - Ref2VA/R2V系: `h3_anime_<phase>_<key>.json`
  - 実環境 `$XEPI_ROOT/ComfyUI/user/default/workflows/05_anime_acting/...` へ同階層ミラー、`workflows/README.md` の分類表・本数を更新
- 各Phase完了で結果追記・WF生成・コミット/push。全成功ケースをWF化する（失敗は結果ドキュメントのみ）。
- 必要に応じて `../02_expressiveness/LORA_MATRIX_ja.md` のアニメ・モーションLoRA行に本検証の知見を追記。

## スケジュール目安

| 作業 | 目安 |
|---|---|
| Phase 0 準備・テンプレート・condバッチ保存・スクリプト整備 | 1〜1.5h |
| Phase 1 キャラクター×スタイル 40本＋評価 | 1〜1.5h |
| Phase 2 表現 58本＋評価 | 1.5〜2h |
| Phase 3 演技 28本＋聴取評価 | 1〜1.5h |
| Phase 4 動き 38本＋評価 | 1.5〜2h |
| Phase 5 統合4本＋評価 | 20〜30分 |
| WF化・README・ドキュメント・コミット | 1〜1.5h |
| **合計** | **約7〜10時間（2〜3セッションに分割推奨）** |

- 縮小版（時間制約時）: Phase 1を10キャラ×2スタイル（20本）に減らし、Phase 2〜4は代表スタイル中心で約80本に圧縮可能。まずフル計画を基準とし、進捗に応じて縮小を判断する。

## リスクと対策

| リスク | 対策 |
|---|---|
| スタイルがプロンプト追加で崩れる（水彩・スケッチ） | スタイル前置きをテンプレート固定し、Phase 1で全キャラのスタイル成立を先に確認。崩れるキャラは記録してPhase 2以降の解釈を分ける |
| R2Vスタイル参照の被写体（アニメ少女）がリークする | retention_analysisで「スタイルのみ」を明示し、リーク時は参照画像のトリミングやプロンプト修正を検討。A/Bで確認 |
| 2stepで台詞・リップシンクが劣化 | 演技系は4stepを基本。2step比較を代表ケースで実施して既定値を決める |
| アニメ特有の破綻（手・目・口・線のちらつき） | コンタクトシート＋目視評価を必須にし、破綻カテゴリを定量記録。重大破綻はWF化しない |
| 動物・人外で表情・台詞評価が成立しない | 非言語演技（耳・尾・翼・発光・鳴き声）として別評価軸を設け、人間キャラと混ぜて合格判定しない |
| SDPoseがXPUでクラッシュ | 使用しない。既存 `cn_pose_864.mp4` とControlNetキャッシュでPose検証。SDPoseは対象外と明記 |
| R2V/Frame cond保存でVRAM/時間がかかる | 同一TE/VAEセッションでcondをバッチ保存→クリーン再起動→生成。`cond_*`は削除しない |
| 本数過多・時間超過 | Phase単位でコミットし中断可能に。縮小版ルールを適用。まずPhase 1でキャラ×スタイルの成立を確認してから先へ進む |
| ワークフロー数増加でworkflows/が煩雑化 | `05_anime_acting/` 配下をPhase/カテゴリで分割し、`workflows/README.md` のポリシー・本数を更新。命名規約を守る |

## 成果物・実行コマンド（予定）

- 計画/結果: `ANIME_ACTING_PLAN_ja.md` / `ANIME_ACTING_RESULTS_ja.md`
- マニフェスト: `prompts/anime/manifest.json`、style prompt `prompts/anime/styles/*.txt`、キャラ定義 `prompts/anime/characters.json`
- 実行例:
  - `python3 scripts/verify_anime.py encode --phase p0`（テキスト/R2V/frame condバッチ保存）
  - サーバークリーン再起動
  - `python3 scripts/verify_anime.py run --phase p1 --skip-existing`
  - `python3 scripts/verify_anime.py run --phase p2 --group E1 --skip-existing`
  - `python3 eval_anime.py --phase p2`
  - `python3 scripts/make_anime_workflows.py --phase p2`
- 既存の `scripts/encode_r2v_cond.py` / `scripts/run_h3_standard.py` / `scripts/run_h3_controlnet.py` / `scripts/run_pih3_framed_cached.py` を再利用する。

## 完了条件（Definition of Done）

- Phase 1〜5の全168本（または縮小版）が実行され、技術結果・客観指標・主観評価が `ANIME_ACTING_RESULTS_ja.md` に記録されている。
- 成功ケースのワークフローJSONが `workflows/05_anime_acting/` と実環境ミラーに配置され、`workflows/README.md` の分類・本数が更新されている。
- 4スタイル別の得意/苦手、10キャラ別の得意/苦手、表現・演技・動きの推奨プロンプト・設定・限界が明文化されている。
- 主要な発見（例: どのスタイルが演技・動きに強いか、4step/2stepの既定、動物・人外の限界、R2V styleの有効性）を RUNBOOK/グローバル記憶へ追記し、コミット/push済み。





