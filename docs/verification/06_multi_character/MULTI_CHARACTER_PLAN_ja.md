# MiniMax H3 複数人シーン検証計画（st_sketch / ラフ手描きアニメ）

関連: `../05_anime_acting/ANIME_ACTING_PLAN_ja.md` / `../05_anime_acting/ANIME_ACTING_RESULTS_ja.md` / `workflows/README.md`

## 目的

- **ラフな手描きアニメ（st_sketch）** スタイルで、複数人シーンの表現・関係性・演技・動き・カメラを体系的に検証する。
- **2人を基本**、**3人を拡張**、**最大5人** までテストし、実用上の人数限界・破綻条件を明らかにする。
- 既存の10キャラ（老若男女・動物・人外）をすべて登場させ、ペア・グループを層別に選定する。
- 会話・関係性は**動き・位置関係・距離・視線・接触**で表現できるかを重視。セリフは基本として含めるが、後で差し替え可能なため厳密な台詞検証は優先度低め。
- 実現方法は**プロンプトのみに限定せず**、マルチリファレンスR2V・AddGuide・Fun ControlNet・FL2VA first/last・カメラ指示/LoRA等を組み合わせる。
- 成功ケースは検証直後にワークフロー化し、`MULTI_CHARACTER_RESULTS_ja.md` に記録する。

## スタイル基準（st_sketch固定）

| 項目 | 内容 |
|---|---|
| スタイル | ラフな手描きアニメ（白フチ・ラフ線・簡略化） |
| プロンプト | `prompts/anime/styles/st_sketch.txt` |
| LoRA | `minimax_h3_looping_sketch_anime_v1.safetensors` strength 1.0 |
| 基準出力 | `expr_s1_l_sketch_10_looping_sketch_1.0_00001_.mp4` |
| スタイル参照 | `$XEPI_ROOT/ComfyUI/input/anime/styles/style_ref_sketch.png` |
| キャラ参照 | `$XEPI_ROOT/ComfyUI/input/anime/characters/<id>_neutral.png`（10枚、三面図） |

- 基本解像度・尺: **864×480 / 124f（5.167s） / 24fps / seed 42**。
- Prompt-only基準（M0）は pi-H3 FL2VA＋sketch LoRA。R2V系は Ref2VA＋Turbo4step。
- セリフは短い1〜2文または非言語音（鳴き声・SFX）を基本とし、聴取の厳密評価は行わない。

## キャラクターとペア・グループ選定

### 10キャラ
`c01_girl`（少女）, `c02_boy`（少年）, `c03_woman`（青年女性）, `c04_man`（青年男性）, `c05_oldwoman`（老女）, `c06_oldman`（老男）, `c07_cat`（猫）, `c08_dog`（柴犬）, `c09_robot`（ロボット）, `c10_dragon`（ドラゴン）

### 2人ペア（12組・全キャラをカバー）
| ID | ペア | 関係性の想定 |
|---|---|---|
| P01 | c01_girl + c02_boy | 子どもたち（友人/きょうだい） |
| P02 | c03_woman + c04_man | 青年男女（会話/協力/対立） |
| P03 | c05_oldwoman + c06_oldman | 老夫妻（支え合い/団欒） |
| P04 | c01_girl + c05_oldwoman | 祖母と孫（優しさ/手を引く） |
| P05 | c02_boy + c06_oldman | 祖父と孫（教え/杖） |
| P06 | c03_woman + c07_cat | 人間と猫（見つめ合い/抱く） |
| P07 | c04_man + c08_dog | 人間と柴犬（散歩/遊び） |
| P08 | c02_boy + c09_robot | 少年とロボット（友情/訓練） |
| P09 | c01_girl + c10_dragon | 少女とドラゴン（恐れ→信頼） |
| P10 | c07_cat + c08_dog | 猫と犬（対立→じゃれ合い） |
| P11 | c09_robot + c10_dragon | 人外同士（共闘/協力） |
| P12 | c06_oldman + c08_dog | 老人と犬（散歩/寄り添い） |

### 3人グループ（6組・拡張）
| ID | グループ | 想定シーン |
|---|---|---|
| G01 | c01_girl + c02_boy + c07_cat | 子どもたちと猫（賑やかな会話） |
| G02 | c03_woman + c04_man + c09_robot | 大人2人＋ロボット（相談/協力） |
| G03 | c05_oldwoman + c06_oldman + c08_dog | 老夫婦＋犬（団欒） |
| G04 | c01_girl + c09_robot + c10_dragon | 少女＋ロボ＋ドラゴン（冒険/共闘） |
| G05 | c02_boy + c07_cat + c08_dog | 少年＋猫＋犬（じゃれ合い） |
| G06 | c03_woman + c05_oldwoman + c10_dragon | 年長者と青年女性＋ドラゴン（見守り/威圧） |

### 5人グループ（最大・2組）
| ID | グループ | 想定シーン |
|---|---|---|
| T01 | c01_girl + c02_boy + c03_woman + c04_man + c05_oldwoman | 5人（人間グループ、集合/会話/一列） |
| T02 | c06_oldman + c07_cat + c08_dog + c09_robot + c10_dragon | 混合グループ（老人＋動物＋人外、集合/行進） |

## 実現方式（メソッド）

| ID | 方式 | 内容 | 主な用途 |
|---|---|---|---|
| M0 | Prompt-only | pi-H3 FL2VA＋sketch LoRA＋プロンプトで複数キャラを記述 | ベースライン全般。2step中心、重要ケースは4step |
| M1 | Multi-ref R2V | Ref2VA＋R2V cond。スタイル参照＋複数キャラシートを `<Picture>` で渡す（sketch LoRA併用はPhase 0で互換確認） | キャラ同一性・人数維持が必要な2〜5人 |
| M2 | AddGuide | R2V condに `MiniMaxH3AddGuide` のガイド画像を追加し、フレーム指定でキャラ配置/登場を制御 | 登場タイミング・配置固定 |
| M3 | Fun ControlNet Union 2.0 | Pose / Depth / Canny / Inpaintの制御動画を適用。2人制御用に合成制御動画を用意 | ポーズ・シルエット・空間配置 |
| M4 | FL2VA first/last | `H3FrameCondSave` で2人構図の開始/終了画像を指定し補間 | 関係性の変化・開始終了配置 |
| M5 | Camera指示/LoRA | プロンプトでPan/Push-in/Arc/OTS等。必要ならCamera Motion LoRA等を併用 | カメラ移動 |

- **Phase 0で採用方式を確定**:
  - M1a: R2V＋`style_ref_sketch.png`＋キャラ参照（sketch LoRAなし）
  - M1b: R2V＋sketch LoRA 1.0＋キャラ参照（Turbo4step併用）
  - M1c: R2V＋style参照＋sketch LoRA＋キャラ参照（可能なら）
  - 上記を2人で比較し、スタイル・同一性・速度が良いものをM1として採用。3人/5人で参照枚数上限とVRAMを確認。
- **マルチリファレンス書式**: `<Picture 1>` をスタイル参照、`<Picture 2..N>` を各キャラ参照、`<Subject 1..K>` を各キャラとして `subject_definitions` / `retention_analysis` を明示。新テンプレート `prompts/multi_character/styles/st_sketch_multi_r2v.txt` を用意。
- M3用の制御動画は、既存 `cn_pose_864.mp4` / `cn_canny_864.mp4` / `cn_depth_864.mp4` に加え、2人配置用の簡易合成制御動画（左右分割・オフセット等）を用意する。SDPoseは使用しない。
- M4用の2人first/last画像は、キャラシートの合成または通常ComfyUI（Animagine XL 4.0）で事前生成する。

## フェーズとケース数（合計 78本）

> **進捗（2026-12-18）**: **全Phase 0〜5 完了（78/78成功、複数人WF 78本生成・実環境ミラー済み）**。Phase0 Canny/Depthは検品でv2再実行、Phase5 Inpaintは参照画像1枚へ軽量化して成功。現行有効MP4のみ保持（NG MP4削除ポリシー適用）。M1b（sketch LoRA＋キャラ参照）を主軸として検証完了。

| Phase | 内容 | 本数 | 目安 | ワークフロー化（必須） |
|---|---|---:|---|---|
| 0 | 方式互換性・基盤テスト（M0〜M4、2人/3人/5人、参照枚数） | 12 | 1〜1.5h | 成功した方式テストを `06_multi_character/methods/` に即時生成 |
| 1 | 2人会話・関係性（12ペア＋M1 8＋カメラ4） | 24 | 1〜1.5h | 成功各ケースを `06_multi_character/conversation/` に即時生成 |
| 2 | 2人アクション・相互作用（M0 8＋M1 4＋カメラ2） | 14 | 45〜70分 | 成功各ケースを `06_multi_character/action/` に即時生成 |
| 3 | 3人拡張（6グループ×M0/M1） | 12 | 40〜60分 | 成功各ケースを `06_multi_character/three_person/` に即時生成 |
| 4 | 5人最大（2グループ×M0/M1＋カメラ/隊形2） | 6 | 30〜50分 | 成功各ケースを `06_multi_character/five_person/` に即時生成 |
| 5 | 拡張ノード・カメラ（AddGuide2/ControlNet4/FL2VA2/Camera LoRA2） | 10 | 40〜60分 | 成功各ケースを `06_multi_character/control_camera/` に即時生成 |
| — | 合計 | **78** | 生成・評価 5〜7h＋WF化 1.5〜2h | 全成功ケースをWF化（失敗は結果のみ） |

- **ワークフロー化は検証直後・必須**: 各ケースの評価・合格判定後、その場で `scripts/make_multichar_workflows.py --phase pX` により対応フォルダへ JSON を生成し、実環境 `$XEPI_ROOT/ComfyUI/user/default/workflows/06_multi_character/...` へ同階層ミラー。`MarkdownNote` に実測値、`workflows/README.md` の分類・本数を更新する。Phase完了時にまとめて作らない。不合格はWF化しない。

## Phase 0: 方式互換性・基盤テスト（12本）

目的: sketchスタイルを保ったまま複数人を安定生成できる方式を確定する。基準ペアは P01（少女＋少年、会話/ハイタッチ）。

| ID | 方式 | 内容 | 設定 |
|---|---|---|---|
| mc_p0_m0_2p | M0 | P01 prompt-only 2人（会話＋身振り） | pi-H3 2step |
| mc_p0_m0_2p_4step | M0 | 同プロンプトを4stepで比較 | pi-H3 4step |
| mc_p0_m1a_2p | M1a | R2V＋`style_ref_sketch.png`＋キャラシート2枚（LoRAなし） | Ref2VA＋Turbo4step |
| mc_p0_m1b_2p | M1b | R2V＋sketch LoRA 1.0＋キャラシート2枚 | Ref2VA＋sketch LoRA＋Turbo4step |
| mc_p0_m1c_2p | M1c | R2V＋style参照＋sketch LoRA＋キャラシート2枚 | 同上（style参照併用） |
| mc_p0_m1b_3p | M1b | G01（少女＋少年＋猫）で3人 | 要領確認 |
| mc_p0_m1b_5p | M1b | T01（5人）で参照5枚＋style | 参照上限・VRAM確認 |
| mc_p0_m2_addguide_2p | M2 | P01＋AddGuide（frame_idx 0/60で配置） | ガイド画像2枚 |
| mc_p0_m3_pose_2p | M3 | ControlNet Pose（既存/合成2人ポーズ動画） | Union2.0 |
| mc_p0_m3_canny_2p | M3 | ControlNet Canny（2人構図の制御動画） | Union2.0 |
| mc_p0_m3_depth_2p | M3 | ControlNet Depth（2人構図の制御動画） | Union2.0 |
| mc_p0_m4_fl2va_2p | M4 | FL2VA first/last（2人の開始→終了配置） | frame cond |

- 判定: スタイル一致（ラフ線・白フチ）、2人以上の人数維持、キャラ同一性・属性、破綻（融合/重複/欠落）、wall/denoise、VRAM。M1はa/b/cから最良を採用し、3人・5人で参照枚数を段階確認。
- M1でsketch LoRAがRef2VAと非互換の場合は、M1a（スタイル参照のみ）またはM0＋AddGuide/FL2VAを拡張の主軸に切替え、結果に明記。
- **WF化**: 成功した方式テストを `workflows/06_multi_character/methods/` へ即時生成。

## Phase 1: 2人会話・関係性（24本）

### 1A: 12ペア × M0 prompt-only（12本）
固定カメラ（基本は正面〜斜めの2ショット）。関係性を動き・距離・視線・手の動きで表現する。

| ペア | シーン内容（要旨） |
|---|---|
| P01 girl+boy | 向かい合って話し、少年が身振り、少女が笑って応じる |
| P02 woman+man | 落ち着いた会話。女性が話し、男性がうなずき身を少し寄せる |
| P03 oldwoman+oldman | 並んで立ち、老男が手を差し伸べ/杖を支え、老女が寄り添う |
| P04 girl+oldwoman | 老女が少女の手を引き/見下ろして微笑み、少女が見上げる |
| P05 boy+oldman | 老男が杖で方向を示し、少年が身を乗り出して聞く |
| P06 woman+cat | 女性がしゃがんで手招き、猫が近づいて手にすり寄る |
| P07 man+dog | 男性がしゃがんで手を差し出し、柴犬が尻尾を振って前足をかける |
| P08 boy+robot | 少年が手を振り、ロボットが首を傾げて手を挙げ応える |
| P09 girl+dragon | 少女が慎重に手を伸ばし、ドラゴンが頭を下げて近づく |
| P10 cat+dog | 猫が背を丸め、犬が遊びの姿勢で頭を下げる（対立→遊び） |
| P11 robot+dragon | ロボットが装置/手を差し出し、ドラゴンが鼻先を近づけ翼を広げる |
| P12 oldman+dog | 老男がベンチに座り、犬が膝に頭を乗せて寄り添う |

### 1B: 代表8ペア × M1 multi-ref R2V（8本）
- P01, P02, P03, P04, P06, P07, P08, P11（全10キャラをカバーする8ペア）。
- 1Aと同じシーン内容・プロンプトをM1で再生成し、同一性・人数・スタイルを比較。

### 1C: カメラ移動（4本・M1優先、不可ならM0）
- `cam_pushin_twoshot`: 2ショットから手前の1人へゆっくりプッシュイン（P01/P02）
- `cam_pan_a_to_b`: 話者AからBへパンで視線誘導（P03）
- `cam_arc_pair`: 2人の周囲をゆっくりアーク（P02）
- `cam_ots`: 肩越しの2ショット（P06またはP07）

- セリフ: 短い1文または非言語（鳴き声・SFX）。厳密なリップシンク評価はしない。
- **WF化**: 成功各ケースを `workflows/06_multi_character/conversation/` へ即時生成。

## Phase 2: 2人アクション・相互作用（14本）

### 2A: 8アクション × M0 prompt-only（8本）
| ID | ペア | アクション内容 |
|---|---|---|
| A1 | P01 girl+boy | ハイタッチ（片方が手を上げ、もう片方が合わせる） |
| A2 | P02 woman+man | 並んで歩き、互いに振り向いて話しながら進む |
| A3 | P03 oldwoman+oldman | 支え合いながらゆっくり歩く/簡易ダンス |
| A4 | P04 girl+oldwoman | 荷物を持ち合う/手をつなぐ |
| A5 | P07 man+dog | ボールを投げ、犬が走って取りに行く |
| A6 | P08 boy+robot | 空手の型/パンチとブロックの練習 |
| A7 | P09 girl+dragon | ドラゴンが頭と翼を下げて少女を守り、少女が手を伸ばす |
| A8 | P10 cat+dog | 猫が逃げ、犬が追いかけてじゃれ合う |

### 2B: 代表4アクション × M1 multi-ref R2V（4本）
- A1（人間同士）、A5（人間＋動物）、A6（人間＋人外）、A8（動物同士）をM1で再生成し比較。

### 2C: アクション＋カメラ（2本）
- 追いかけっこを横移動で追従パン（P01またはP07、M1/M0）
- 練習シーン（P08 boy+robot）をゆっくりアーク/回り込み（M1/M0）

- 評価: 接触・手の重なり・体重移動・視線・相互作用の説得力、手/足/尾/翼の破綻、カメラ追従。
- **WF化**: 成功各ケースを `workflows/06_multi_character/action/` へ即時生成。

## Phase 3: 3人拡張（12本）

6グループ（G01〜G06）× M0 prompt-only（6本）＋ M1 multi-ref R2V（6本）。M1の3人参照はPhase 0の結果に従い、失敗時はM0/AddGuideへフォールバックして記録する。

| グループ | シーン内容 |
|---|---|
| G01 girl+boy+cat | 子どもたちが猫を囲んで話し、猫が間を歩き回る |
| G02 woman+man+robot | 大人2人が会話し、ロボットが横で情報/装置を差し出す |
| G03 oldwoman+oldman+dog | 老夫婦が並んで座り、犬が足元で尻尾を振る |
| G04 girl+robot+dragon | 少女が指差し、ロボットが先行し、ドラゴンが翼を広げて続く |
| G05 boy+cat+dog | 少年がしゃがみ、猫と犬が左右から近づく |
| G06 woman+oldwoman+dragon | 青年女性と老女が会話し、背後でドラゴンが見下ろす/見守る |

- 評価: 3人の識別（服色・シルエット・種族）、主役/脇役の配置、遮蔽・重なり・融合、視線/会話の成立、スタイル維持、生成時間・VRAM。
- **WF化**: 成功各ケースを `workflows/06_multi_character/three_person/` へ即時生成。

## Phase 4: 5人最大（6本）

| ID | グループ | 内容 | 方式 |
|---|---|---|---|
| mc_p4_t01_m0 | T01（人間5人） | 5人が並ぶ/会話する集合ショット | M0 |
| mc_p4_t01_m1 | T01（人間5人） | 同内容をM1（参照5枚）で再生成 | M1 |
| mc_p4_t02_m0 | T02（老男＋猫＋犬＋ロボ＋ドラゴン） | 混合5人の集合/行進 | M0 |
| mc_p4_t02_m1 | T02（混合5人） | 同内容をM1（参照5枚）で再生成 | M1 |
| mc_p4_t01_formation | T01 | 一列/半円の隊形＋ゆっくりパン | M1優先 |
| mc_p4_t02_formation | T02 | 隊形＋カメラ引き/パン | M1優先 |

- 評価: 5人全員の存在・カウント維持、識別可能性、重大破綻（融合/欠落/重複）、画面内配置、処理時間・VRAM。M1が重い/破綻する場合は参照数を減らす・M0へフォールバックし、実用人数的限界を明記。
- **WF化**: 成功各ケースを `workflows/06_multi_character/five_person/` へ即時生成。

## Phase 5: 拡張ノード・カメラ（10本）

| ID | 内容 | 本数 |
|---|---|---:|
| mc_p5_guide_a_b | AddGuide: 2人を異なるフレーム（0/60）に配置、登場/位置制御 | 2 |
| mc_p5_cn_pose | ControlNet Pose（2人ポーズ制御動画） | 1 |
| mc_p5_cn_canny | ControlNet Canny（2人構図） | 1 |
| mc_p5_cn_depth | ControlNet Depth（2人構図） | 1 |
| mc_p5_cn_inpaint | ControlNet Inpaint（2人シーンの片方/背景を局所編集） | 1 |
| mc_p5_fl2va | FL2VA first/last: 2人が離れて立つ→寄り添う/向き合う変化 | 2 |
| mc_p5_cam_lora | カメラ移動＋Camera Motion LoRA等の比較（アーク/パン） | 2 |

- M2 AddGuideは2人以上の配置制御、M3 ControlNetはポーズ/構図/局所編集、M4 FL2VAは関係性変化の補間、M5はカメラ移動の制御を確認。
- 制御動画は既存 `cn_pose_864.mp4` / `cn_canny_864.mp4` / `cn_depth_864.mp4` をベースに、2人用の簡易合成制御動画を用意する。SDPoseは使用しない。
- **WF化**: 成功各ケースを `workflows/06_multi_character/control_camera/` へ即時生成。

## 評価指標・合格基準

### 技術
- 全件 `status=success`、映像＋音声あり、ffprobeでフレーム数・尺一致（音声尺差 ±0.05s以内）、AAC 2ch/32kHz、GPUエラーなし。
- wall / denoise秒 / s/it、参照枚数、VRAM/RAM、再起動有無、初回ロード有無を記録。

### 主観評価（3段階: 明確 / 部分的 / 不可）— 複数人特有
- **人数・存在**: 指定人数（2/3/5）が正しく存在するか、キャラの欠落・重複・融合がないか。
- **キャラ同一性**: 各キャラが参照シートの属性（年齢・性別・種族・服色・シルエット）を維持しているか。キャラ同士が混ざっていないか。
- **関係性・ブロッキング**: 左右/前後/距離/向き合い/視線/接触が意図通りか。主役と脇役の配置が読めるか。
- **相互作用・アクション**: ハイタッチ、手を引く、投げる/取る、パンチ/ブロック、じゃれ合い等が物理的に成立しているか。手・足・尾・翼の接触破綻がないか。
- **表現・演技**: 感情・身振り・間が伝わるか（台詞の厳密なリップシンクは評価しない）。
- **カメラ**: Pan/Push-in/Arc/OTS等の指示に従い、人物を見失わないか。
- **スタイル**: ラフ線・白フチ・簡略化のsketchスタイルが複数人でも維持されるか。
- **制御**: AddGuide/ControlNet/FL2VAで配置・ポーズ・構図・端点が意図通りか。

### 客観指標
- フレーム差分（avg/max/last10）、動きの大きさ、フリーズ検出。
- キャラクター数・位置の時系列変化（目視ラベル＋必要なら簡易領域解析）、画面内の重なり面積。
- スタイル統計（輝度・彩度・エッジ）のアンカー近さ。
- ControlNet: 制御動画エッジ相関、Pose追従。
- FL2VA: 端点画像とのPSNR/MAE。
- 音声ラウドネス・無音率（参考値）。
- コンタクトシート（0/25/50/75/98%）＋代表の時系列シート。

### 合格目安
- 技術は全件合格。
- **2人（Phase 1〜2）**: M0/M1とも2人を維持し、識別可能。主要ケースで融合・欠落がなく、会話/関係性/主要アクションが3段階で「部分的」以上。手の接触など一部破綻は許容し記録。
- **3人（Phase 3）**: 3人を維持できるケースが majority。主役/脇役の配置と関係性が読める。破綻パターンを記録。
- **5人（Phase 4）**: 全員存在・識別可能なケースが確認できる（難しければ人数上限・参照数・破綻条件を明記し、実用限界を結論）。
- **拡張（Phase 5）**: AddGuide/ControlNet/FL2VAの制御が意図に近い効果を持つか、無効/不安定ならその条件を記録。
- **方式比較**: M0（prompt-only）とM1（multi-ref）の得意/苦手、速度差、参照枚数限界を表で提示。
- 失敗・弱いケースはWF化せず、理由と再現条件を結果ドキュメントに記録。

## 検品・再実行ポリシー

- 各Phase完了時および方式ごとに、全ケースを時系列フレーム（0.4/2.0/4.6秒など）とコンタクトシートで検品する。
- 検品観点: 指定人数の存在、キャラクターの同一性・属性、融合/欠落/重複、手・足・尾・翼の破綻、制御（AddGuide/ControlNet/FL2VA）の追従、スタイル維持、明らかな破綻・ゴースト。
- **明らかにおかしいケースはやり直す**:
  - 原因を記録（プロンプト、参照画像、制御動画、strength、解像度、モデル切替など）。
  - 原因に応じてプロンプト・参照画像・制御動画・strength等を修正し、対象ケースのみ再実行する（`--cases <id>` で実行、`--skip-existing` は使わない）。
  - 再実行結果は `results.jsonl` に追記し、ワークフローは最新の成功結果から `scripts/make_multichar_workflows.py` で上書き再生成する。
  - 旧出力・失敗理由は結果ドキュメントに履歴として残す（黙って消さない）。
  - **NGになったMP4は削除する**: 失敗・破綻・制御無効・再実行で置き換えたNG出力ファイルは `output/pih3/` から削除し、混同を防ぐ。結果履歴（`results.jsonl` / 結果ドキュメント）には記録を残し、削除した旨を明記する。現行採用の最新成功MP4のみを残す。
  - 検品用シート: `verify_multi_character/eval/inspect_*.jpg`、`case_*.jpg`、`contact_*.png`。
  - 結果ドキュメントにケースごとの「検品結果 / 再実行有無 / 理由」を記録する。
- 例（Phase 0）: M3 ControlNetのCanny/Depthは初期の左右合成制御動画で破綻・重複が疑われたため、2人参照画像（`fl2_2p_last.png`）からCanny（ffmpeg edgedetect）とDepth（Depth-Anything）の制御動画を再生成し、v2として再実行する。

## 記録・ワークフロー化・コミット

- 計画: `MULTI_CHARACTER_PLAN_ja.md`（本ファイル）
- 結果: `MULTI_CHARACTER_RESULTS_ja.md`（Phase別表・成否・時間・評価・推奨設定・限界・対応WF）
- プロンプト/マニフェスト: `prompts/multi_character/`（styles / manifest.json / prompts / specs）
- 出力/評価: `$XEPI_ROOT/ComfyUI/output/pih3/mc_*.mp4`、`$XEPI_ROOT/verify_multi_character/`
- 条件付け: テキスト `$XEPI_ROOT/cond/`、R2V `cond_r2v/mc_*`、frame `cond_frame/mc_*`（消さない）
- スクリプト: `scripts/make_multichar_prompts.py`、`scripts/verify_multichar.py`、`scripts/make_multichar_workflows.py`、必要なら `eval_multichar.py`（既存runnerを再利用）
- ワークフロー: 新設 `workflows/06_multi_character/{methods,conversation,action,three_person,five_person,control_camera}/`
  - pi-H3系: `piH3_1_5_DWD_B65_multichar_<id>.json`
  - Ref2VA/R2V/ControlNet系: `h3_multichar_<id>.json`
  - 実環境 `$XEPI_ROOT/ComfyUI/user/default/workflows/06_multi_character/...` へ同階層ミラー、`workflows/README.md` の分類・本数・ポリシーを更新
- 各Phase完了ごとに結果追記・WF生成・コミット/push。全成功ケースをWF化（失敗は結果ドキュメントのみ）。
- 知見は `../02_expressiveness/LORA_MATRIX_ja.md` / `../05_anime_acting/ANIME_ACTING_RESULTS_ja.md` と相互参照できるよう追記する。

## スケジュール目安

| 作業 | 目安 |
|---|---|
| Phase 0 準備・方式互換性テスト（12本）＋cond/制御動画/端点画像準備 | 1.5〜2.5h |
| Phase 1 2人会話・関係性（24本）＋評価 | 1〜1.5h |
| Phase 2 2人アクション（14本）＋評価 | 45〜70分 |
| Phase 3 3人拡張（12本）＋評価 | 40〜60分 |
| Phase 4 5人最大（6本）＋評価 | 30〜50分 |
| Phase 5 拡張ノード・カメラ（10本）＋評価 | 40〜60分 |
| WF化・README・結果ドキュメント・コミット | 1.5〜2h |
| **合計** | **約6〜9時間（2〜3セッションに分割推奨）** |

- 縮小版（時間制約時）: Phase 1のペアを12→8、M1 8→4、Phase 3を6→4グループに減らし、約55〜60本に圧縮可能。
- まずPhase 0でM1の互換性・参照枚数上限を確認してから、M1採用可否と3人/5人の進め方を判断する。

## リスクと対策

| リスク | 対策 |
|---|---|
| sketch LoRAがRef2VA（M1）と非互換・スタイル崩れ | Phase 0でM1a（style参照のみ）/M1b（LoRA）/M1c（併用）を比較。不可ならM1aまたはM0＋AddGuide/FL2VAへ切替え、方式を結果に明記 |
| 複数キャラの同一性混濁・融合・重複・欠落 | 参照シートの属性を明確化し、プロンプトで色・シルエット・位置を明示。人数を2→3→5と段階的に増やす。M1の参照枚数上限を記録 |
| 5人でVRAM/時間超過・破綻 | Phase 0で5人参照を先にテスト。重い場合は参照数を減らす/解像度を下げる/M0へフォールバックし、実用限界を記録 |
| 手・接触・アクションの破綻（ハイタッチ、投げる、パンチ等） | 接触は近距離・単純動作から開始。手や尾・翼の破綻を3段階評価し、無理な複雑アクションは範囲外と明記 |
| sketchスタイルの簡略化で3人以上が区別しにくい | 服色・体格・種族差のあるペア/グループを選定。スタイル優先度と識別性のトレードオフを記録 |
| R2Vのスタイル参照から余計な人物が漏れる | `style_ref_sketch.png` の被写体/背景を確認し、必要なら参照クロップやプロンプトのretention_analysisを調整。人数カウントを必ず確認 |
| Pi-H3→Ref2VA切替でXPU DEVICE_LOST | 切替前にサーバーをクリーン再起動。condはTE/VAEセッションでバッチ保存→再起動→生成。`cond_*` は削除しない |
| 台詞・リップシンクの検証過多 | 台詞は短い1文/非言語を基本とし、厳密なリップシンク・聴取評価は行わない。後で差し替え可能な前提を維持 |
| カメラ移動で人物を見失う/配置が崩れる | 固定カメラで関係性を先に確立し、カメラは独立ケースで検証。M5は必要ならLoRA併用 |
| ワークフロー数増加で `workflows/` が煩雑化 | `06_multi_character/` 配下をPhase/用途で分割し、`workflows/README.md` のポリシー・本数を更新 |
| 本数過多・時間超過 | Phase単位でコミットし中断可能に。縮小版ルールを適用し、Phase 0の結果で方式を絞ってから進める |

## 成果物・実行コマンド（予定）

- 計画/結果: `MULTI_CHARACTER_PLAN_ja.md` / `MULTI_CHARACTER_RESULTS_ja.md`
- マニフェスト: `prompts/multi_character/manifest.json`、`prompts/multi_character/characters_refs.json`（10キャラ＋ペア/グループ定義）、`prompts/multi_character/styles/st_sketch_multi_r2v.txt`
- 実行例:
  - `python3 scripts/make_multichar_prompts.py --phase all`
  - `python3 scripts/verify_multichar.py encode --phase p0`
  - サーバークリーン再起動
  - `python3 scripts/verify_multichar.py run --phase p0 --skip-existing`
  - `python3 scripts/make_multichar_workflows.py --phase p0`
- 既存の `scripts/encode_r2v_cond.py` / `scripts/run_h3_standard.py` / `scripts/run_h3_controlnet.py` / `scripts/run_pih3.py` / `scripts/run_pih3_framed_cached.py` を再利用。
- 既存素材: `input/anime/characters/*_neutral.png`、`input/anime/styles/style_ref_sketch.png`、`input/express/cn_pose_864.mp4` / `cn_canny_864.mp4` / `cn_depth_864.mp4` / `cn_inpaint_*`。

## 完了条件（Definition of Done）

- Phase 0〜5の全78本（または縮小版）が実行され、技術結果・主観評価・方式比較が `MULTI_CHARACTER_RESULTS_ja.md` に記録されている。
- 2人・3人・5人の人数別、10キャラ、関係性/アクション/カメラ、M0/M1/M2/M3/M4/M5の得意・苦手・限界が明文化されている。
- 成功ケースのワークフローJSONが `workflows/06_multi_character/` と実環境ミラーに配置され、`workflows/README.md` の分類・本数が更新されている。
- 主要な知見（sketchの複数人適性、M1の有効性・参照枚数上限、5人の実用限界、カメラ/制御ノードの効果）を RUNBOOK/グローバル記憶へ追記し、コミット/push済み。




