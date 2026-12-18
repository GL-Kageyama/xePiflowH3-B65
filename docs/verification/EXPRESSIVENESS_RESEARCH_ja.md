# MiniMax H3「表現の幅」調査（2026-12-18）

目的: 尺（長さ）の次に、MiniMax H3 で **現状どんな表現・制御・スタイルができるのか** を公式情報・ComfyUI・Hugging Face エコシステム・手元 B65 環境の4面から整理する。

## 0. 結論サマリ

- H3 の表現手段は **「プロンプト（構造化・マルチモーダル）」「リファレンス入力（画像・動画・音声）」「時系列アンカー」「ControlNet / マスク」「LoRA / Embedding」「音声同時生成」「高解像度化」** に分かれる。
- 公式オープンウェイトは **H3-Base（FL2VA と Ref2VA の2系統、768p・4〜15秒・24fps・32kHzステレオ音声）**。複雑な意図解釈の H3-Context-IR と 2K 再生成の H3-Regenerate-2K は **ホストAPIのみで未OSS**。
- ComfyUI 0.47.0（手元）にはネイティブノードが一通り入っている：T2V/I2V（先頭・末尾フレーム）、Reference to Video（画像・動画・音声参照）、Add Guide（任意フレーム固定）、Context Windows（長尺分割）、Fun ControlNet（制御動画・マスクインペイント）、Latent Upscaler、Sigma Shift 等。**不足しているのは重み・LoRA・Embedding・モデルパッチ類**。
- HF の H3 エコシステムは非常に活発。モデルツリー表示で **Adapters 255 / Finetunes 310 / Quantizations 117**（MiniMaxAI ページ時点）規模。検索では関連モデルIDが 466 件以上ヒットした。
- 表現系の代表例：**Turbo/高速化**（LightX2V Turbo 4/8step、pi-H3 2/4step、Pika Flex 6step、FastH3 8step、Acc-LoRA 8step、DMAD 4step、HyperFlow 8step）、**キャラクター/リアリズム**（Realism People、Character Swap、Facial Realism）、**カメラ/モーション**（Camera Motion、360 Orbit、Motion Adapter、Motion Continuity Repair）、**スタイル**（Style Transfer、Anime Motion、3D Animation、Claymation、Monet、1980s/1920s Horror 等）、**ユーティリティ**（H3-Anti-Burn LoRA、Latent Upscaler、Prompt Rewriter LoRA）。
- **学習（LoRA）** も現実の選択肢：`ostris/ai-toolkit` に MiniMax-H3 / H3-Ref2V / H3-Image 拡張が入り、LoRA/LoKr 学習が可能。ただしコミュニティの作例・レシピは NVIDIA/CUDA 前提が中心（96GB級GPUの例もあり）。B65（XPU・RAM 30GB）でのローカル学習は未検証で、現実的には推論適用から。
- 手元 B65 で **追加ダウンロードなしで今すぐ検証可能**なのは、T2V/FL2VA のプロンプト表現（マルチショット、カメラワーク、台詞・音声、画面文字、スタイル）、先頭/末尾フレーム、I2V 継続、pi-H3 2step/4step の比較まで。R2V・ControlNet・LoRA・Embedding・2Kアップスケールは**重みの追加が必要**（合計おおよそ 1〜28GB、HDD空き 1.65TB なので容量は十分）。

## 1. 公式スペックとモデル構成

出典: `MiniMaxAI/MiniMax-H3` model card（2026-12-18取得）、MiniMax 公式ブログ、ComfyUI 公式ドキュメント（日本語版 MDX）。

### 1.1 入出力仕様
| 項目 | 仕様 |
|---|---|
| 出力尺 | 4〜15秒（学習レンジ相当。ローカルは 124〜362 frames @24fps、17k+5 グリッド） |
| フレームレート | 24 fps |
| 解像度 | 既定は短辺 768px（16:9 ネイティブ 1344×768、約1MP）。2K は H3-Regenerate-2K（ホストAPI）で生成。ローカルはアップスケール併用 |
| アスペクト比 | 21:9, 16:9, 4:3, 1:1, 3:4, 9:16 など（幅・高さは32の倍数） |
| 音声 | 32 kHz ステレオ、映像と1パス同時生成。セリフ・SFX・音楽を1つのMP4に |
| 台詞言語 | 11言語を安定サポート：アラビア語・中国語・英語・フランス語・ドイツ語・イタリア語・日本語・韓国語・ポルトガル語・ロシア語・スペイン語（その他は程度差あり） |
| プロンプト言語 | プロンプト本文は英語推奨。台詞/歌詞は `<d>` 内、画面文字は原文のまま |

### 1.2 モデルバリエーション（入力モード）
| バリエーション | 入力 | 備考 |
|---|---|---|
| **H3-Base-FL2VA** | テキスト＋画像0/1/2枚 | 0枚=T2VA、1枚=I2VA または L2VA、2枚=FL2VA（先頭・末尾フレーム間の生成）。`t2va`/`fl2va` |
| **H3-Base-Ref2VA** | テキスト＋参照画像・動画・音声 | 画像≤9枚、動画≤3本（各2〜15秒・合計≤15秒）、音声≤3本（各2〜15秒・合計≤15秒）、全ファイル合計≤12。`ref2va` |
| H3-Context-IR | 自由形式のマルチモーダル入力の解釈・構造化 | **未OSS**。ホストAPIで利用可。複雑な指示の理解・補完を担当 |
| H3-Regenerate-2K | 768p結果＋元コンテキストから2K再生成 | **未OSS**。ホストAPIで利用可。ローカル2Kは別途アップスケール |

### 1.3 アーキテクチャ要点
- H3-Encoder = Qwen3-VL-32B の50層目隠れ状態（専用特殊トークン `<d>` 等）。
- H3-VisualVAE = f16t4d24（空間16×・時間4×・24ch、1×2×2パッチで実効32×ダウンサンプル）。H3-AudioVAE = 32kHz各チャンネル独立、40Hz潜在。
- H3-Omni-Transformer = 33B dense single-stream + AdaLN約13B（推論時はAdaLN前計算で省略可）、MM-RoPE。CFG蒸留済み（guidance_scale=1.0、ネガティブプロンプト分岐なし）。
- ネイティブ疎アテンションは訓練済みだが初期OSSには未同梱（別途公開予定）。ComfyUI側のsparse系は別実装。

### 1.4 公式が想定する用途（公式 skills）
`MiniMax-AI/MiniMax-H3/skills` にはプロンプト改善用の9スキルが公開：`h3-prompt-writing`、`3d-animation-short-generator`、`handdrawn-live-video-generator`、`papercraft-stop-motion-explainer`、`paper-collage-explainer-generator`、`brand-promo-video-generator`、`minimalist-product-ad-generator`、`co-op-game-intro-generator`、`music-video-subtitle-generator`。
→ 3Dアニメ、手描き風、ペーパークラフト/コラージュ解説、ブランドプロモ、製品広告、ゲームOP、MV字幕などが想定ジャンル。

## 2. 表現の幅を広げる手段（全体像）

### 2.1 条件付け・制御（ComfyUI ネイティブ）
| 機能 | できること | 必要モデル/バージョン |
|---|---|---|
| T2V / I2V / FL2VA / L2VA | テキスト、先頭1枚、末尾1枚、先頭+末尾の2枚から映像＋音声を生成 | fl2va（導入済み） |
| R2V（Reference to Video） | 参照画像（≤9）でキャラ・スタイル・製品・場所を固定、参照動画（≤3）でモーション/カメラ/編集元を固定、参照音声（≤3）で声質・BGM・タイミングを固定。`<Picture N>/<Video N>/<Audio N>` で指定 | ref2va（未導入） |
| MiniMaxH3AddGuide | 任意のフレーム位置（`frame_idx`、負値は末尾から）に画像/音声を固定。マルチショットの各カット頭やポーズ固定、クリップ続きのアンカーに使える | ref2va（未導入）＋ネイティブノード（あり） |
| MiniMaxH3ContextWindows | クリップを重なりウィンドウ（既定 context_length 124 / overlap 39）に分割サンプリングし、学習範囲362f超の長尺を1ワークフローで生成可能。固定カメラ・長回し向き。音声もウィンドウ境界で同期 | ネイティブノード（あり）。長尺は未検証 |
| MiniMaxH3FunControlNetApply | 制御動画による V2V/モーション制御、マスク＋source_video による動画インペイント。Canny/Depth/HED/MLSD/Pose（v2は Scribble/Layout/Gray と post_norm インペイントも） | model_patch（未導入）＋SDPose等（任意） |
| latent noise mask | サンプラーの `denoise_mask` で動画・音声 latent の一部を保持/再生成（インペイント、削除、拡張） | ネイティブ機能 |
| 音声を先に作る2パス | 32×32の超軽量映像パスで音声だけ先に確定→R2Vの音声参照として渡し、映像を後から生成。短ステップ時の音声劣化を回避 | ref2va（未導入） |
| パート別プロンプト | 長尺を複数ウィンドウに分け、`ConditioningCombine`＋`split_conds_to_windows` で区間ごとに別プロンプト | ネイティブ機能 |
| Latent Upscaler | 24ch動画latentを直接アップスケール（VAE往復のゴースト回避）し、低denoiseで仕上げ。音声latentはそのまま | `MiniMaxH3LatentUpscaleWithModel`（あり）＋重み（未導入） |
| 手動I2V継続＋連結 | 最終フレームを次クリップの先頭に渡して5秒ずつ延長。B65では25.4秒を検証済み | fl2va＋独自キャッシュ（導入済み） |

### 2.2 プロンプトで表現できること（公式プロンプトガイド）
基本構造（T2VA）:
```text
integrated_multimodal_description: [Shot 1] ...
overall_soundscape: ...
non_diegetic_music: ...
```
- **I2VA / FL2VA / L2VA** は先頭に固定の画像位置合わせ行（例：`For the target video, at 0.00 seconds ... <Picture 1> ...`）を置く。FL2VA/L2VA は末尾・先頭の対応shotを明示。
- **時系列ショット**：`[Shot 1]` は0秒始まりで時刻なし、`[Shot 2] At 00:03.500, the camera cuts to ...`。カットは新しい情報（被写体・空間・状態・視点・時間）を導入。ディゾルブ/フェード/ワイプも指定可。
- **カメラワーク**：動きの種類＋振幅（small/large）＋速度（slow/fast）を英文動作として記述。種類は Zoom In/Out、Push In/Pull Out、Pan Left/Right、Truck Left/Right、Tilt Up/Down、Pedestal Up/Down、Arc Shot、Tracking Shot、Static Shot、Shake Slightly/Strongly、POV、Roll Clockwise/Counterclockwise。
- **スタイル語彙**：`Cinematic`、`live-action`、`2D-animated`、`3D CG`、`claymation`、`watercolor`、`vintage film` 等。照明・質感・レンズ表現も自然文で。
- **話者・台詞・歌**：話者ID `(S1)`, `(S2)`（同時発話 `(S1,S2)`、画面外/歌唱も可）。台詞は `<d>[English] ...</d>`、言語タグ＋原文。初登場時に声の種類・年齢・性別・音高・音色・話速・アクセント等を記述。`<cutoff>`、`[unclear]`、`<scenetrans>`、ボイスオーバー表現あり。
- **音声フィールド**：`overall_soundscape`=環境音/SFX/非言語音（1〜4文、無音時のみN/A）、`non_diegetic_music`=観客だけが聞くスコア（1〜3文）。台詞・ダイジェティック音楽はショット内に書く。
- **画面文字**：英語の二重引用符で原文逐語（例：`A red neon sign reading "营业中"`）。台詞には引用符を使わず `<d>`。
- **R2Vフルリファレンス構造**：`subject_definitions`（`<Subject N>`, `<Picture N>`, `<Video N>`, `<Audio N>`）、`summary`、`retention_analysis`（`fully_preserved` / `partially_preserved`、音声は `fully_copy` / `partially_copy` / `reference` / `weak_reference`）、`detailed_description`。参照シート画像は1枚に複数パネルを入れ、パネルごとに説明・参照可。
- **ネガティブプロンプトは不可**：CFG=1でネガティブ分岐なし。禁止語列挙は逆効果。表示したい内容を書く。

### 2.3 プロンプト埋め込み（Embeddings）
`Comfy-Org/MiniMax-H3/embeddings/` にコミュニティ製スタイル埋め込みが10個（非公式、silveroxides作）。`CLIPTextEncode` 内で `embedding:<ファイル名>` として呼び出す（例 `embedding:minimaxh3_bullet_time`）。ファイルは極小。

| 埋め込み | 効果 |
|---|---|
| `minimaxh3_art_is_explosion` | 爆発的アート構図 |
| `minimaxh3_blooming_flowers` | 花が咲く |
| `minimaxh3_bullet_time` | バレットタイム |
| `minimaxh3_dark_magic` | ダークマジック |
| `minimaxh3_fire_breath` | 火を吐く |
| `minimaxh3_four_seasons` | 四季の移り変わり |
| `minimaxh3_kiss_camera` | キスシーンのカメラ |
| `minimaxh3_spiral_ascent` | 螺旋上昇 |
| `minimaxh3_storm_magic` | ストームマジック |
| `minimaxh3_truman_show` | トルーマン・ショー風 |

### 2.4 LoRA / 派生モデル（推論用）
HFの関連モデルは非常に多い。2026-12-18時点の検索で関連ID 466件超、`MiniMaxAI/MiniMax-H3` のモデルツリーでは Adapters 255 / Finetunes 310 / Quantizations 117、`Comfy-Org/MiniMax-H3` 側は Adapters 62 / Finetunes 35 / Quantizations 16。代表例：

| 名前 | サイズ | 内容・使い方 |
|---|---|---|
| **LightX2V Turbo** v1.0〜v1.3 | 1.96GB（Comfy BF16、4step/8step、FL2VA/Ref2VA） | 公式系高速化LoRA。20step→4/8step。v1.2は8stepで順守・明瞭さ改善、4step v1.3もあり。4stepは参照が弱いので厳密なR2Vは20〜25step推奨 |
| **larryvrh Turbo LoRA** v4 step600 EMA | 0.78GB | 4〜8step。6〜8stepで最良、4step+激しい動きはスミア/ゴースト。静止・小動き改善。ComfyUI低VRAMノードあり。124〜362f検証 |
| **Pika-H3-Flex** | 1.96GB（FL2VA/Ref2VA各Comfy BF16） | 6step専用スケジュール（独自6step必須、汎用Euler不可）。画像/動画参照、モーショントランスファー、カメララリー、製品フィルム等のショーケース |
| **pi-H3 1.5 DWD** | 2.19GB（2step/4step各、導入済み） | FL2VA専用。VAEデコーダ不要のDWD。2/4step。1.5でI2V一貫性・フリッカー改善、ただしプロンプト感度↑で公式H3形式推奨 |
| **FastH3**（FastVideo） | 22.13GB int8（T2V/I2V）、22.21GB int8（OmniRef R2V） | DMD2蒸留8step。VSA（to_gate_compress）必須。速度と引き換えに動き・音声忠実度は低下。XPUではVSAカーネルが無く実用性低 |
| **Acc-LoRA (PDD)**（alibaba-pai） | LoRA | FL2VA/Ref2VA各8step、rank64。動画生成高速化。Diffusers/VideoX-Fun向け |
| **DMAD 4-step LoRA** | LoRA | shift 12 / audio_shift 2 / `lcm` + `simple` の4step。ComfyUI用ファイルあり |
| **HyperFlow**（Video Rebirth） | LoRA | 8step LoRA、Diffusers Modular Pipeline向け |
| **H3-Anti-Burn LoRA** | 0.31GB | **継続クリップ専用**。10クリップ約37秒の連鎖で顔の焼けを +61%→+4%（未学習turbo）等。`LoraLoaderModelOnly`、strength 0.5〜0.6から。長尺継続のB65検証に直結 |
| **Realism People LoRA**（fal） | 0.13GB | トリガー `r34l1sm`、強度1.0（軽め0.6〜0.8）。T2V/I2V/R2V共通。人物の肌・表情・ドキュメンタリー的カメラ。rank32/1500step |
| **Character Swap LoRA**（akatz-ai V1.5） | LoRA | `<Video 1>` の人物を `<Picture 1>` のキャラに差し替え。Ref2VA、strength 1.0、実験的（同一性・タイミング・遮蔽でドリフト）。H3 Relay 2.0ワークフロー併用 |
| **カメラ/モーション** | 0.1〜1GB級 | Camera Motion LoRA（Jojocodex）、360 Orbit LoRA（pablodawson, 583 likes）、Motion Adapter、Motion Continuity Repair、8step Motion Enhancer、Anime Motion LoRA 等 |
| **スタイル/質感** | 0.1〜1GB級 | Style Transfer LoRA（Ashmotv, 448 likes）、Spatial Physics LoRA、CrossView Warp（Ref2VA）、Anime 2D/3D Animation/Claymation/Monet、1980s・1920s Horror、Facial Realism CloseUp、Character Sheet 等 |

注意:
- **pruned と full の互換性**：フルビルドで蒸留したLoRAの adaln テンソルは pruned に無く、形状不一致でスキップされる。Turbo LoRA は adaln なしでどちらでも可。導入時は pruned 対応を確認。
- スタイルLoRAとR2V参照は競合しうる。ベースラインスケジュールで強度約0.5から調整。
- コミュニティには NSFW/無検閲系やキャラクター学習済みLoRAも多数あるが、ライセンス・利用規約・倫理面の確認が必要。

### 2.5 高速化・量子化・周辺派生
- **量子化**：`pruned_w6a8` 16GB（最小）、`pruned_int8_convrot` 21GB、`pruned_fp8_scaled` 21GB、`pruned_bf16` 40GB、`bf16` 66GB。GGUF/INT4/NVFP4/W4A8 等のコミュニティ量子化も多数（unsloth GGUF 3.7M DL、sfumato INT4 2.0M DL 等）。
- **高速化**：Sage Attention（CUDA）、Model Sparse Attention `sol-attn`（CUDA + comfy-kitchen）、FastH3 VSA、Spark-Attn（CUDA/GPUアーキ別）、pi-H3 2/4step（XPUで稼働確認済み）、pi-Flow系。
- **アップスケーラ**：`LBH-123-AI/Minimax_h3_latent_Upscaler`（2D v1 0.36GB bf16・6段階シャープネス / 3D v1 0.69GB bf16、1.0〜4.0倍）。ComfyUI 0.47.0 に `MiniMaxH3LatentUpscaleWithModel` がネイティブ実装済み。カスタムノード版では2D/tier対応。
- **コミュニティカスタムノード/ツール**：`ComfyUI-MiniMax-H3-Workflow`（首尾フレーム/仕事率パネル等）、`ComfyUI-MiniMaxH3-TimelineDirector`（R2V参照メディアのタイムライン編集）、`ComfyUI-MiniMaxH3Mod`（学習なしRefMod参照アダプタ）、`ComfyUI-Spectrum-MiniMax-H3`（学習不要の予測加速）、`Comfyui_Minimax_h3_latent_Upscaler`、`comfyui-AICG3D`（長尺ワークフロー）、H3 Relay 2.0（キャラ差し替えタイムライン）等。
- **隣接モデル**：`MiniMax-H3-Image`（テキスト→画像、参照画像編集、最大8参照、別重み）と `P-H3-Image`（2step）。動画H3とは別系統だが同じエコシステム。

### 2.6 LoRA学習エコシステム
- `ostris/ai-toolkit` に **`extensions_built_in/diffusion_models/minimax_h3`** が追加され、`MiniMaxAI/MiniMax-H3`（FL2VA / Ref2V）と `MiniMaxAI/MiniMax-H3-Image` / `P-H3-Image` を LoRA/LoKr 学習可能。VSA用Tritonカーネルも同梱。
- その他の学習・制作ツール：`Fizgig`、`OmniChar`、`ComfyUI-Omnichar`、`LoraLab TrainerStudio`、`LoboForge/LoboRA`、`AkaneTendo25/H3X`（JAX）等。低VRAM向けレシピ（12GB VRAM等）を謳うものもあるが、NVIDIA/CUDA前提が中心。
- 作例の学習規模：fal Realism Peopleは rank32/1500step/high-res bucket、H3-Anti-Burnは rank32/300step/RTX PRO 6000 96GB。33B denseモデルであり、B65（XPU・RAM30GB・Cコンパイラ無し）でのローカル学習は未検証・現実的には厳しい。**まずは推論適用（コミュニティLoRA/Embedding）を検証するのが妥当**。

## 3. 手元 B65 環境の現状（2026-12-18 調査時点）

- 実行環境：`XEPI_ROOT=/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow`、ComfyUI **0.47.0**、torch 2.15.0+xpu、triton 3.9.1、RAM 30GB、Cコンパイラなし（`RMSROPE=0`, `XPU_INT8_FUSED=0`）。
- 調査開始時は HDD 未マウント・H3サーバー（8189）停止だった。HDDをマウント済み（空き 約1.65TB / 総1.97TB）。サーバーは未起動のまま。
- インストール済み重み（計約53GB）:
  - `diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors`（20.97GB）
  - `text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors`（27.14GB）
  - `vae/minimax_h3_video_vae_int8_convrot.safetensors`（2.81GB）
  - `vae/minimax_h3_audio_vae_fp32.safetensors`（0.61GB）
  - `loras/pi_h3_1_5_2step_dwd_adapter_int8_convrot.safetensors` / `pi_h3_1_5_4step_dwd_adapter_int8_convrot.safetensors`（各2.19GB）
- 既存カスタムノード：`ComfyUI-piFlow`、`h3_cond_cache.py`（条件付けキャッシュ）、`h3_i2v_cond_cache.py`（I2V条件付けキャッシュ）、sparse/xfa系の実験ノード群。R2V用の保存キャッシュは未実装。
- ComfyUI 0.47.0 に存在する H3 ネイティブノード（ソース確認）:
  - `MiniMaxH3ImageToVideo`（先頭/末尾フレーム）、`MiniMaxH3ReferenceToVideo`、`MiniMaxH3AddGuide`、`EmptyMiniMaxH3LatentAV`、`MiniMaxH3SigmaShift`、`ModelMergeMiniMaxH3`
  - `MiniMaxH3ContextWindows`、`MiniMaxH3FunControlNetApply`、`MiniMaxH3LatentUpscaleWithModel`、`MiniMaxH3ImageConditioning`、`PH3ImageConditioning`
  - ※ `MiniMaxH3ReferenceToVideo` / AddGuide / FunControlNet は**ノードはあるが、対応重み（ref2va / model_patch）が未ダウンロード**。
- ワークフロー構造：`piH3_1_5_DWD_B65_full.json` には `LoraLoaderModelOnly` の差し込み口（`your_h3_lora.safetensors`）があり、標準LoRAを重ねられる構造。cached系は `UNETLoader`＋`H3CondLoad`＋`pi-Flow Scheduler`＋`DWD Decode`。**pi-H3 DWD と外部スタイルLoRAの併用は未検証**。

### 3.1 追加ダウンロードなしで今できること
- T2V / FL2VA（先頭・末尾フレーム）/ I2V継続（独自キャッシュ）/ 25.4秒連結の延長
- プロンプト表現：マルチショット、カメラワーク語彙、日本語を含む台詞、SFX・音楽、画面文字、スタイル指定、21:9〜9:16のアスペクト比
- pi-H3 2step / 4step DWD（FL2VAのみ）の速度・品質比較
- 5秒（124f）〜15秒（362f、768×448）の範囲。864×480は294f（12.25s）が実用上限候補
- 音声は同時生成されるが、**低ステップ時の音声品質・多言語発音・リップシンクは未評価**

### 3.2 追加が必要なもの（表現の幅を広げる）
| 目的 | 必要ファイル | サイズ |
|---|---|---|
| R2V（キャラ/スタイル/動画モーション/音声参照）、Add Guide、音声先出し2パス、Character Swap | `minimax_h3_ref2va_pruned_int8_convrot.safetensors` | 20.97GB |
| R2V的高速化（4step） | `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors`（またはv1.0 768p） | 1.96GB |
| スタイル埋め込み10種 | `minimaxh3_*.safetensors` ×10 | 極小 |
| Fun ControlNet Union（Pose/Depth/Canny等） | `minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors`（8条件）／v1 `..._union_pruned_int8_convrot`（2.30GB） | 4.53GB / 2.30GB |
| ControlNetのポーズ前処理 | SDPose `sdpose_wholebody_fp16` + `rt_detr_v4-x-hgnet_fp16`（SDPoseサブグラフ用） | 別途要確認 |
| 高解像度仕上げ | `minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors`（0.69GB）／2D版（0.36GB＋カスタムノード） | 0.36〜0.69GB |
| スタイル/キャラ/カメラLoRA | 例：fal Realism People 0.13GB、H3-Anti-Burn 0.31GB、larry Turbo 0.78GB、Camera Motion/360 Orbit/Style Transfer 等 | 各0.1〜1GB |
| LightX2V Turbo 4/8step / Pika Flex | Comfy BF16 LoRA | 各1.96GB |
| FastH3（8step蒸留チェックポイント） | `fastvideo_fasth3_8step_v2_pruned_int8_convrot` / `fasth3_omniref_8step_pruned_int8_convrot` | 各約22GB（XPUではVSA非対応のため優先度低） |

## 4. 制限・注意点

- **オープンウェイトの範囲**：H3-Base（768p・4〜15秒）まで。H3-Context-IR と H3-Regenerate-2K は未OSS（ホストAPI）。ローカル2Kはアップスケーラ＋再サンプルで近似。
- **ネガティブプロンプトなし**：CFG=1。禁止事項ではなく「見せたいもの」を書く。
- **音声とステップ数**：ベースモデルは音声が映像より収束しにくく、12step以上推奨、8stepでは弱い、2step最悪。pi-H3の2stepは高速だが、音声・多言語・リップシンクの品質は要検証。音声先出し2パスはR2Vが必要。
- **参照とTurbo**：4step turboは参照がほぼ乗らない（ポーズ/顔ドリフト）。厳密なR2Vは20〜25step、または参照向け蒸留（FastH3 OmniRef / Pika Flex / Ref2V Turbo）を検討。スタイルLoRAと参照は競合し、強度0.5目安から。
- **pruned/full のLoRA互換**：フルビルド蒸留LoRAの adaln は pruned でスキップされる。pruned対応LoRAを選ぶ。
- **XPU固有**：Sage Attention / comfy-kitchen sol-attn / Spark-Attn / FastH3 VSA はCUDA向けカーネルで、B65 XPUではそのまま使えない（denseフォールバックまたは未対応）。Cコンパイラ無しでTriton融合カーネルも無効。pi-H3 2step + dense が現状の実用最速。
- **メモリ・安定性**：RAM 30GBのため `--fast-disk`＋swap 8GB＋`XF_MEM_MAX=26G` 必須。高フレーム連続実行はGPUリセット/カーネルクラッシュの実績あり（864×480の311f以上、I2V 362f）。311f以上や高フレームI2Vは避け、クリーン再起動を挟む。
- **Context Windows**：ComfyUI 0.47.0にノードはあるが、362f超の実運用は未検証。固定カメラ・長回し向きで、カメラ移動や画面文字は継ぎ目でドリフトしうる。音声は同期する。
- **ライセンス**：H3と派生LoRAは MiniMax H3 Community License。米国/EU/英国/韓国での自社ハードウェア商用利用や年間売上2,000万ドル超はComfy経由の有料ライセンスが必要（Professionalは月額$5,000〜、ファインチューニング/LoRA含む）。それ以外の地域・条件ではコミュニティライセンス（"Powered by MiniMax H3"クレジット）。ローカル生成出力の商用利用は要確認。
- **学習**：ai-toolkit等でLoRA学習は可能だが、NVIDIA/CUDA前提の事例が中心。B65 XPUでの33B学習は現実的でないため、当面は推論適用と外部GPUでの学習を想定。

## 5. 次の検証計画（提案）

### Stage 0：プロンプト表現マトリクス（追加ダウンロードなし・今すぐ）
既存のFL2VA＋pi-H3（2/4step）で、表現の基礎体力を検証する。
1. **マルチショット/カット**：5秒で `[Shot 1]`→`[Shot 2] At 00:02.500` の2カット、8.7〜12.3秒で3カット。カット導入の成否をコンタクトシートで評価。
2. **カメラワーク**：Push In / Pull Out / Pan Right / Arc Shot / POV / Roll Clockwise / Shake Strongly を個別・組み合わせで検証。
3. **音声・台詞**：日本語台詞（単独話者・2話者）、英語台詞、歌声、SFX＋スコア、無音（N/A）。2step vs 4stepで音声品質・リップシンクを比較。
4. **画面文字**：日本語・英語・中国語の看板/UI/ロゴ。引用符ルールの検証。
5. **スタイル/用途**：live-action、2D-animated、3D CG、claymation、watercolor、vintage film、製品広告風、MV風。
6. **FL2VA/L2VA**：先頭＋末尾画像の2枚指定でモーション補間、末尾のみ指定。アスペクト比 21:9 / 16:9 / 9:16 / 1:1 / 4:3。
7. **プロンプト形式の比較**：公式H3形式 vs 短い自然文（pi-H3 1.5は公式形式推奨）。
→ 各成功例に検証済みワークフローJSONを添付し、`EXPRESSIVENESS_RESULTS_ja.md` に記録。

### Stage 1：軽量な表現追加（合計 約1〜2GB）
- Embeddings 10種（極小）＋ Latent Upscaler 3D（0.69GB）＋ Realism People（0.13GB）／H3-Anti-Burn（0.31GB）／Camera Motion・360 Orbit・Style Transfer LoRA。
- 既存25.4秒連結のD追加（5秒、Anti-Burn 0.5〜0.6）で30秒化と顔焼け低減を検証。
- LoRAとpi-H3 DWDの併用可否、pruned互換、強度・ステップのスイープ。

### Stage 2：R2V・ControlNet・本格表現（合計 約27〜30GB）
- `ref2va_pruned_int8` 20.97GB＋`ref2v_turbo_4step` 1.96GB。
- R2V：参照画像（キャラクターシート・スタイル・製品・場所）、参照動画（モーション/カメラ/編集元）、参照音声（声質・BGM）を個別に検証。音声先出し2パスも評価。
- `MiniMaxH3AddGuide`：タイムライン上のキーフレーム固定、マルチショット、クリップ継続アンカー。
- Fun ControlNet Union 2.0（4.53GB）＋SDPose：Pose/Depth/Canny/HED/MLSD/Scribble/Layout/Gray、マスクインペイント。動画編集・モーショントランスファー。
- Latent Upscalerで768p→高解像度仕上げ（2K相当）。
- 余力があればCharacter Swap LoRA、Pika Flex、Ref2V Turboと比較。

### Stage 3（任意）：LoRA学習の可否調査
- ai-toolkit の H3拡張をB65 XPUで動かせるか調査（おそらくCUDA必須で不可）。代替として外部CUDA/クラウド学習のコスト・手順を整理。

**推奨**：まず Stage 0（ダウンロードなし）から開始し、結果を見て Stage 1 → Stage 2 の順に進める。

## 6. 主な出典
- MiniMaxAI/MiniMax-H3 model card: https://huggingface.co/MiniMaxAI/MiniMax-H3
- Comfy-Org/MiniMax-H3（重み・LoRA・Embedding・model_patches）: https://huggingface.co/Comfy-Org/MiniMax-H3
- ComfyUI 公式ドキュメント（MiniMax H3）: https://docs.comfy.org/ja/tutorials/video/minimax/minimax-h3
  - ネイティブ: `/minimax-h3-native`、マルチフレーム: `/minimax-h3-multiframe`、Fun ControlNet: `/minimax-h3-fun-controlnet`、プロンプトガイド: `/minimax-h3-prompt-guide`、FastH3: `/minimax-h3-fastvideo`
- 公式プロンプトガイド（base/ref）: `MiniMaxAI/MiniMax-H3/docs/VIDEO_PROMPT_WRITING_GUIDE_base_en.md`, `..._ref_en.md`
- 公式 skills: https://github.com/MiniMax-AI/MiniMax-H3/tree/main/skills
- LightX2V Turbo: https://huggingface.co/lightx2v/Minimax-h3-Turbo
- larryvrh Turbo LoRA: https://huggingface.co/larryvrh/MiniMax-H3-Turbo-Lora
- Pika-H3-Flex: https://huggingface.co/Pika-Labs/Pika-H3-Flex
- H3-Anti-Burn LoRA: https://huggingface.co/Imagineer13/H3-Anti-Burn-LoRA
- fal Realism People LoRA: https://huggingface.co/fal/MiniMax-H3-Realism-People-LoRA
- Character Swap LoRA: https://huggingface.co/akatz-ai/MiniMax-H3-Character-Swap-LoRA
- Fun ControlNet Union v1/v2: https://huggingface.co/alibaba-pai/MiniMax-H3-Fun-Controlnet-Union , ...Union-2.0
- Acc-LoRAs: https://huggingface.co/alibaba-pai/MiniMax-H3-Acc-LoRAs
- FastH3 Comfy: https://huggingface.co/FastVideo/FastVideo-FastH3-Comfy , https://huggingface.co/FastVideo/FastH3-OmniRef-Comfy
- Latent Upscaler: https://huggingface.co/LBH-123-AI/Minimax_h3_latent_Upscaler
- Kijai experimental: https://huggingface.co/Kijai/MiniMax-H3-experimental
- ai-toolkit: https://github.com/ostris/ai-toolkit
- pi-H3 / ComfyUI-piFlow: https://github.com/Lakonik/ComfyUI-piFlow （docs/piH3.md）

