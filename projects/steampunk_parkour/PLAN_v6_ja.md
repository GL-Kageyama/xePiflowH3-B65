# v6 計画書 — 音（効果音・音楽・セリフ）をこの PC で作り、映像に完全新規で付け直せるようにする

作成: 2027-01-02 ／ **状態: P0–P7 実施＋v6.1/v6.2（迫力強化）完了** — SFX 12・AMB 3・BGM 4 を**手続き合成**で生成（AI 経路は HF gated / PyPI 未提供 / ネット不安定で断念、理由を `manifest.json` に記録）、**A1 信号・A2 CLAP・A3 美学**で 19/19 採点、**カット別 114 ステム＋manifest＋mux_one.sh** を作成、`sp06_vault` で「無音化→新規音」検証（LUFS −22.1 / TP −1.5）。**VO は Kokoro 導入まで行いモデル取得で停止 → 字幕＋JSON にフォールバック**。詳細は [`results/RESULTS_v6_ja.md`](results/RESULTS_v6_ja.md)
前提: v5（AI 動画特有の極端な演出）は**36/42 本まで生成して打ち切り**（`output/pih3/v5_*.mp4`）。
v6 は**音**の検証と整備。**動画の並べ替えは別 PC で人間が行う**ため、音は「カット単位で持ち運べる」形で用意する。

---

## 0. なぜ v6 か

- v1〜v5 の映像は **MiniMax H3 が同時生成した音**（環境音＋台詞）が焼き込まれている。
  → 台詞の声は H3 の生成物で、**選び直しも差し替えもできない**。音量・BGM も自由にならない。
- v6 では **映像（無音）と音を分離**し、音を**この PC で完全新規に作る**。
  別 PC でカットを並べ替えても、**カットごとの音声パッケージ**を一緒に運べば音が付いてくる形にする。

## 1. ゴール（測れる形）

| # | 目標 | 値 |
|---|---|---|
| **G1** | **4 ステムをローカル AI で**この PC で生成できる | SFX/AMB=**Stable Audio Open Small**、BGM=**ACE-Step 3.5B**、VO=**VOICEVOX / Kokoro-82M**。動かない場合は**手続き合成へ自動フォールバック**し、どちらを使ったかを記録 |
| **G2** | 映像の音を完全に新規化できる | 既存カット（v4/v5）を**無音化**し、新規音だけを当てた mp4 を作れる |
| **G3** | 別 PC での並べ替えに耐える | **カット単位の音声（尺一致）＋ manifest**。並べ替えた順に貼るだけで成立 |
| **G4** | 品質が機械で確認できる | ラウドネス **−16〜−14 LUFS**、ピーク **≤ −1 dBTP**、クリップ 0、無音区間の設計一致、ASR で台詞一致 |
| **G5** | 再現できる | **1 コマンド**で全音声を再生成（seed 固定・48kHz/24bit WAV） |
| **G6** | 取り扱いが明確 | 命名規則・`manifest.json`（尺・ステム・メモ）・`tools/mux_*.sh` |
| **G7** | 記録 | `results/RESULTS_v6_ja.md`（測った数値・聴取不能な点の明記） |

---

## 2. この PC の音まわり現状（2027-01-02 実測）

| 項目 | 状態 |
|---|---|
| ffmpeg / ffprobe | **あり**（8.0.1）— ミックス・ラウドネス測定・mux に使用 |
| numpy / scipy / torchaudio / transformers / diffusers | **あり** |
| Python | ComfyUI venv = **3.14.4**（cp314 の wheel が無いパッケージ多）／`$XEPI_ROOT/.venv` = **3.12.16** ← **音声系はこちらを使う** |
| espeak-ng / sox | **なし**（Kokoro・Piper の G2P に必要 → `apt install` 要） |
| ネットワーク | **時間帯で不通**（TCP は通るが HTTPS が返らないことがある）→ 落としたモデルは**HDD に常設** |
| GPU | Intel Arc B65 32GB VRAM（XPU）／**C コンパイラ無し**（flash-attn・triton 融合は不可） |

## 2-1. 最新手法の調査（2027-01 時点）— ローカル AI で SFX / BGM / AMB / VO

### SFX・AMB（テキスト→音／動画→音）
| モデル | 規模 | 強み | ライセンス | この PC 適性 |
|---|---|---|---|---|
| **Stable Audio Open Small**（2025-05, arXiv 2505.08175） | 0.5B | **SFX/現場音が得意**、数秒で生成、ONNX/LiteRT 版もあり | Stability AI Community（HF **gated**） | ◎ 本命（SFX/AMB） |
| Stable Audio Open 1.0（2024） | 1B | 最大 47 秒・44.1kHz、field recording に強い／**音楽は弱い** | 同上（gated） | ○ 長めの AMB |
| **TangoFlux**（2024-12） | 515M | **30 秒まで・44.1kHz・高速**（flow matching + CRPO） | **非商用研究のみ** | ○ 研究用途の本命 |
| **HunyuanVideo-Foley**（Tencent 2025） | XXL 20GB / XL 16GB VRAM（offload で 12/8GB） | **動画を見て効果音を作る**（映像に同期） | Tencent Hunyuan ライセンス（要確認） | △ VRAM 次第（余力枠） |
| MMAudio（CVPR 2025） | – | 動画→音 | weights **CC-BY-NC 4.0** | △ 非商用のみ |
| ThinkSound（NeurIPS 2025, Alibaba） | – | 動画→音（CoT 推論） | Apache 2.0（**商用不可**の注記・VAE は Stability） | △ 研究用途 |

### BGM（音楽）
| モデル | 規模 | 強み | ライセンス | 適性 |
|---|---|---|---|---|
| **ACE-Step 1 3.5B**（2025-05, ACE Studio×StepFun） | 3.5B | **4 分の曲を A100 で 20 秒**（RTF 27x／4090 34x）、スタイルタグ・長さ指定・diffusers 対応 | **Apache 2.0** | ◎ 本命（BGM） |
| ACE-Step v1.5 / ACE Music v1 Flash（2026） | – | 新版・高速 | 要確認 | ○ 余力で比較 |
| MusicGen（AudioCraft, 300M–3.3B） | – | 定番・30 秒・transformers で動く | CC-BY-NC（weights） | ○ 代替 |
| Stable Audio Open 1.0 | 1B | ループ素材向き | Community | ○ 素材用 |

### VO（日本語セリフ）
| エンジン | 規模/速度 | 強み | ライセンス | 適性 |
|---|---|---|---|---|
| **VOICEVOX ENGINE**（ONNX・CPU） | キャラ毎に数十 MB／**CPU で高速** | 日本語に強い・オフライン・HTTP API | LGPL-3.0（デュアル）／**利用規約でクレジット表記** | ◎ 本命（確実） |
| **Kokoro-82M**（2025-01 v1.0） | 82M・24kHz・8 言語（**日本語含む**） | 軽量・高速・Apache | **Apache 2.0** | ◎ 本命（軽量）※`misaki` + espeak-ng 要 |
| Style-Bert-VITS2 / AivisSpeech | 数百 MB | **日本語の自然さ・感情スタイル制御** | **AGPL-3.0** | ○ 品質重視（ライセンス注意） |
| CosyVoice 2/3（Alibaba） | 0.5B | 多言語（日本語可）・**ゼロショット声クローン** | Apache 2.0 | ○ 声を作り込むなら |
| GPT-SoVITS v2Pro/v5 | – | 5 秒の参照で**声クローン**・日本語可 | MIT 系 | ○ 参照音声があるなら |
| VibeVoice（Microsoft, 2026） | 1.5B/7B・Realtime 0.5B | **最大 4 話者の長尺対話**を一発、MIT | MIT | ○ 掛け合い用（日本語は要検証） |

### 結論（v6 の主経路と保険）
| ステム | 第 1 候補 | 第 2 | **保険（必ず動く）** |
|---|---|---|---|
| SFX | **Stable Audio Open Small** | TangoFlux（研究用途） | numpy/scipy 手続き合成 |
| AMB | Stable Audio Open Small / 1.0 | TangoFlux | 手続き合成（低域うねり＋遠景） |
| BGM | **ACE-Step 3.5B**（Apache 2.0） | MusicGen small | 手続き作曲（コード進行＋シンセ） |
| VO | **VOICEVOX**（日本語・CPU） | Kokoro-82M（Apache） | 字幕 SRT＋タイミング JSON |

※ **商用・再配布を考える場合**: ACE-Step（Apache 2.0）・Kokoro（Apache 2.0）・VOICEVOX（規約＋クレジット）は扱いやすい。
Stable Audio Open 系（Community License）・TangoFlux（非商用）・MMAudio（CC-BY-NC）・ThinkSound（研究用）は**非商用前提**で使う。
→ **成果物には必ず「どのモデルで作ったか」を `manifest.json` に記録**する（`audio/v6/manifest.json` の `engine` 欄）。

---

## 3. 音の設計（4 ステム）— AI 生成を主経路、手続き合成を保険

| ステム | **主経路（ローカル AI）** | 保険（AI が動かないとき） | 内容 |
|---|---|---|---|
| **SFX** | **Stable Audio Open Small**（プロンプト→音）／ 代替 **TangoFlux** | numpy+scipy 手続き合成 | 蒸気（hiss/jet）、風、足音、ブーツ、金属、ベル、orb のハム、whoosh（板野系）、衝撃、紙片、粉塵 |
| **AMB** | Stable Audio Open Small / 1.0（長めの loop） | 手続き合成（低域うねり＋遠景） | 街の低い蒸気ハム、遠い鐘、夜の空気（全カット共通ベッド） |
| **BGM** | **ACE-Step 3.5B**（Apache 2.0・タグ＋長さ指定） | 手続き作曲（コード＋シンセ＋IR） | 4 ムード: `calm`（静の谷）/ `chase`（追跡・刻み）/ `climax`（対決）/ `end`（余韻）。92・132・156 BPM |
| **VO** | **VOICEVOX**（日本語・CPU）→ **Kokoro-82M**（Apache） | 字幕 SRT＋タイミング JSON | 台詞 6 本・話者 3（カンテラは鳴き声＝SFX） |

> 追加の余力枠: **HunyuanVideo-Foley**（動画を見て効果音を作る／XXL 20GB・XL 16GB VRAM）が動けば、
> **映像に同期した効果音**を自動で付けられる（v6 の理想形）。まず Stable Audio Open Small で通してから挑戦。

### 3-1 「完全に新規」の担保
1. **映像から音を剥がす**: `ffmpeg -i clip.mp4 -an -c:v copy clip_silent.mp4`（H3 の音を一切使わない）
2. 新規音はすべて `audio/v6/gen/*` の**合成スクリプトから生成**（外部音源・既存 BGM 不使用）
3. 検品で **H3 音声の残存が無いこと**を確認（無音化した mp4 の音量が −90 dB 以下）

### 3-2 別 PC で並べ替える前提の納品形
```
projects/steampunk_parkour/audio/v6/
  README.md                     … 使い方（貼るだけ）
  manifest.json                 … カット → {seconds, stems{sfx,bgm,amb,vo}, 推奨ゲイン, **engine（どのモデルで作ったか）, license**}
  per_cut/<clip>_sfx.wav        … カット尺と完全一致（48kHz/24bit/stereo）
  per_cut/<clip>_bgm.wav
  per_cut/<clip>_amb.wav
  per_cut/<clip>_vo.wav         … TTS 可のとき
  film/                         … 本編 EDL 順のステム（v3 の 38 カット順）
  video_silent/<clip>.mp4       … H3 音声を除去したカット
  video_silent/film_v3_silent.mp4
  timeline.json                 … [{clip, start, dur}]（v3 順のリファレンス）
  tools/mux_one.sh <video> <clip> <out>   … カット 1 本に音を貼る
  tools/mux_film.sh <edl> <out>           … EDL 順に並べて音を貼る
```

---

## 3-3. **音の AI 検品（A1〜A5）と 生成→検品ループ**

v1〜v5 の映像側（L1–L8）と同じ考え方で、**音も機械と AI で採点してから採用**する。

### 検品 5 層
| 層 | ツール | 何を見るか | 判定（初期値・P1 で校正） |
|---|---|---|---|
| **A1 信号** | ffmpeg `ebur128`/`loudnorm`, numpy | 統合ラウドネス、トゥルーピーク、クリップ数、DC、帯域バランス（重心）、無音、尺、**ループ継ぎ目**（RMS 差・位相連続） | 素材段: −24〜−14 LUFS／TP ≤ −1 dBTP／クリップ 0／尺 ±50ms／DC<0.01／継ぎ目 RMS 差 ≤3 dB |
| **A2 一致（CLAP）** | **`laion/larger_clap_music_and_speech`**（Apache-2.0, transformers `ClapModel`） | プロンプトと生成音の **text–audio 類似（cosine）**、および**他プロンプトとの識別性**（別の音と誤認しないか） | cosine ≥ **0.25**（相対上位 1/3 を優先） |
| **A3 美学・品質** | **`facebook/audiobox-aesthetics`**（Meta 2025, CC-BY-4.0） | 4 軸: **CE**（楽しさ）/ **CU**（有用さ）/ **PC**（複雑さ）/ **PQ**（制作品質） | 同一カテゴリ内の**相対順位**で採用（絶対値は分布依存） |
| **A4 意味（音声 LLM）** | **`Qwen/Qwen2-Audio-7B-Instruct`**（Apache-2.0, bf16 8.4B/16.8GB）／代替 **Audio Flamingo 3**（2025-07, fully open） | 「この音は何か」「いくつ音が鳴っているか」を QA で確認（例: *steam hiss か猫の鳴き声か*） | 期待カテゴリを正答 |
| **A5 セリフ** | `openai/whisper-small`（既存 `asr_sp.py`）＋必要なら UTMOS/DNSMOS | 逆起こし文字列の一致率、発話の明瞭さ | 類似度 ≥0.6（v6 の実績 0.80〜0.87 と同水準） |

### ループ（generate → inspect → select）
```
候補生成（K=3：seed 42/43/44 × プロンプト 2 変種）
      ↓
A1 信号で機械的に落とす（クリップ・尺違い・ラウドネス外れ）
      ↓
A2 CLAP ＋ A3 美学でスコア → 並べ替え
      ↓
A4 音声 LLM で意味の確認（期待カテゴリか）
      ↓ 合格（A1 pass かつ CLAP≥閾値 かつ A4 OK）→ 最高スコアを採用
      └ 不合格 → ラウンド 2（プロンプト語彙を変える）→ ラウンド 3（別モデル or 手続き合成）
```
- **上限**: 1 ステム最大 3 ラウンド・全体で 90 分。打ち切り時は最良候補を採用し `NEED_REVIEW` に記録。
- **記録**: `results/v6_audit.jsonl`（候補ごとの A1–A5 スコアと採否）、`qa/audio_v6/<name>.png`（波形＋スペクトログラム）、`manifest.json` に **採用候補のスコアと engine** を残す。
- **ペア比較はしない**（v1〜v5 の教訓: LLM の位置バイアス）→ **単独採点の絶対値＋相対順位**で選ぶ。
- **コスト**: A1 は即時、A2/A3 は 1 本 1〜3 秒（CPU 可）、A4 は 8B 級で 1 問 5〜15 秒 → **H3 を停止してから**（VRAM 競合回避）。

---

## 3-4. **追記（v6.1）— 「迫力」の観測（A6）と強化方針**

> 追加指示（2027-01-02）: 「全体的に迫力がない。音楽・効果音・セリフ、もっと劇的な演出効果を持たせたい。まずそれを観測する必要がある。計画に追記して実行して」

### A6 迫力の 7 指標（客観・すべて機械で測る）
| 記号 | 指標 | 意味 | 迫力との関係 |
|---|---|---|---|
| **I1** | **クレストファクター**（peak − RMS, dB） | 波形の山と平均の差 | 大きい＝コントラストが強い |
| **I2** | **LRA**（ebur128 の Loudness Range） | 曲中の音量レンジ | 大きい＝起伏がある |
| **I3** | **低域比率**（<120Hz のエネルギー比率） | サブベースの量 | 多い＝体に響く |
| **I4** | **トランジェント密度**（onsets/秒） | アタックの回数 | 多い＝鋭く刻む |
| **I5** | **エンベロープ変動**（20ms RMS の標準偏差, dB） | 音量の動きの大きさ | 大きい＝飽きない |
| **I6** | **ステレオ幅**（side/mid 比） | 広がり | 広い＝映画的 |
| **I7** | **ピーク密度**（−3dBFS 超の割合） | 叩きつける強さ | 適正域で多い方が力強い |

**総合「迫力スコア（Impact Score, 0–100）** = 各指標を基準値で正規化し加重和
（I1 20%・I2 15%・I3 20%・I4 15%・I5 15%・I6 10%・I7 5%）

### 参照プロファイル（目標値の根拠）
- **v3 本編の H3 音声**（`results/steamheart_v3.mp4` の音声）を「迫力の既存基準」として測る
- 加えて v6.0 の 19 本（手続き合成）を測り、**差分を埋める**方向で合成を強化する

### 強化方針（v6.1 = 音を作り直す）
| ステム | v6.0 の弱点 | v6.1 で入れるもの |
|---|---|---|
| **SFX** | 単層・短い・低域なし | **プレスウェル（逆回転ライザー）→ ヒット → サブドロップ（60→30Hz）→ 余韻**の 3 層化、サチュレーション、Haas で広げる |
| **BGM** | 打楽器が薄い・起伏が小さい | **キック／太鼓（低域パルス）＋スネア（ノイズ）＋ライザー＋サイドチェイン風のうねり**、ベースを歪ませる、8 小節ごとに「山」を作る |
| **AMB** | 平坦 | 低域のうねりを強め、ゆっくりした「呼吸」（LFO 深 0.5）と遠景の減衰を付ける |
| **VO** | 未生成 | **Kokoro 日本語を再挑戦**（モデル取得を先に済ませる）。ダメなら `pyopenjtalk` で代替。感情的強弱は **文ごとに速度・音量・EQ を変える**後処理で付ける |

### 受け入れ条件（追加）
- **迫力スコアが v6.0 より全ステム平均で +20 以上**（同じ A6 指標で測定）
- 参照（v3 本編の H3 音声）に対して **低域比率・トランスジェント密度が近づく**
- A3 美学（PQ/CE）と A2 CLAP が v6.0 から悪化しない（**迫力の代償に品質を落とさない**）
- 聴ける成果物として **`audio/v6/examples/audition_reel_v61.mp3`** と **`dialogue_v61.mp3`** を出す

---

## 3-5. **追記（v6.3 候補）— TTS の最新事情と乗り換え検討**

> 指示（2027-01-02）: 「参考動画（shi3z show「初めて行った海外はMicrosoft本社」）の説明音声は AI のはず。かなり自然。他に最新の方法があるのでは？」
> ※ 私は**音を聴けない**（テキストのみ）ため、自然さの判定は人間の耳に委ねる。動画の説明文も取得できなかった（YouTube 本文・検索がボット遮断）。

| 候補 | 年 | 規模/特徴 | ライセンス | 日本語 | 実行 |
|---|---|---|---|---|---|
| **Higgs Audio v3**（Boson AI） | 2026 | 4B・**100+ 言語**・ゼロショット声クローン・**感情/スタイル/抑揚をプロンプトで指定** | 研究・非商用（商用は別契約）／**公式 API は無料枠あり** | ○ | **API はキーのみ**（`api.boson.ai`）／自前は SGLang-Omni |
| Qwen3-TTS（Alibaba） | 2025 | API 中心（HF は gated・401） | 要確認 | ○ | API |
| **CosyVoice 3** | 2025 | 0.5B・ゼロショット・指示文でスタイル制御 | **Apache 2.0** | ○ | ローカル可（PC に既に torch/diffusers あり） |
| IndexTTS-2 / Fish Audio / GPT-SoVITS v5 | 2025-26 | ゼロショット・感情制御 | それぞれ | ○ | ローカル可 |
| **Style-Bert-VITS2 / AivisSpeech** | 2024-26 | **日本語特化**・感情スタイル（喜/怒/哀/照） | **AGPL-3.0** | ◎ | ローカル（要モデル DL） |
| VOICEVOX | 継続 | CPU で高速・キャラ声 | LGPL＋規約（クレジット） | ◎ | ローカル（要エンジン） |
| Gemini TTS / ElevenLabs v3 / OpenAI gpt-4o-tts | 2025-26 | クラウド・多話者・演出力高い | 商用 | ◎ | API キー |
| **Kokoro-82M（今回使用）** | 2025-01 | 82M・軽量・**演技は弱い**（ナレーション向き） | Apache 2.0 | ○ | ローカル（導入済） |

### v6.3 でやること（提案）
1. **キー不要のローカル 2 案を先に試す**: `CosyVoice 3`（Apache・0.5B）と `AivisSpeech`（日本語特化）。
   同じ 8 行を合成して**聴き比べリール**（`dialogue_compare_v63.mp3`）を作る。
2. 感情の演技が必要な行（博士の怒り・自慢）に **スタイル指定**（CosyVoice の指示文／AivisSpeech のスタイルベクトル）を使う。
3. 余力があれば **Higgs Audio v3 の無料 API 枠**（キーがあれば）で同じ 8 行を作り、4 者比較にする。

---

## 4. 検証手順（P0〜P7）

| 段 | 作業 | 合格条件 | 所要 |
|---|---|---|---|
| **P0** | **環境準備**: ネット（HF/PyPI）疎通テスト／**Python 3.12 venv** に導入（`stable-audio-tools`・`acestep`・`kokoro`・`voicevox_engine` ほか）／**検品系**（`larger_clap_music_and_speech`・`audiobox-aesthetics`・`Qwen2-Audio-7B-Instruct`）／`espeak-ng` 可否（要 sudo）／HF トークン（gated 同意）／ffmpeg `loudnorm`・`ebur128` 確認 | 何が入ったかを表で記録（可否つき） | 50 分 |
| **P1** | **SFX（AI）＋検品ループ**: Stable Audio Open Small で 12 プロンプト × **K=3 候補**を生成 → **A1–A4 で採点・採用**（`scripts/a6_audit.py` / `scripts/a6_loop.py`）。ダメなら TangoFlux → 保険は手続き合成 | 12/12 採用・A1 pass・CLAP ≥0.25・A4 正答 | 60 分 |
| **P2** | **AMB（AI）＋検品**: 街の蒸気ハム／遠い鐘／夜の空気を各 K=3 候補 → A1（**継ぎ目**を含む）＋A2–A4 で採用 | 3/3・ループ継ぎ目が波形連続 | 30 分 |
| **P3** | **BGM（AI）＋検品**: ACE-Step 3.5B で 4 ムード（`calm`/`chase`/`climax`/`end`、各 30〜60 秒・インスト）を K=3 → A1–A4（テンポ・LUFS・CLAP・意味） | 4/4・LUFS 目標内・テンポ一致 | 70 分 |
| **P4** | **VO（AI）＋検品**: VOICEVOX（第 1）→ Kokoro-82M（第 2）。台詞 6 本を合成 → **whisper 逆起こし**（A5）で一致率 | 6/6・ASR 類似度 ≥0.6（不可なら字幕＋JSON） | 45 分 |
| **P5** | **カット別パッケージ** `scripts/a6_build.py --edl`: 各カット尺に合わせて 4 ステムを切り出し・フェード・`manifest.json`（**engine 欄つき**） | 全カット尺一致（±1 フレーム） | 30 分 |
| **P6** | **mux とラウドネス** `tools/mux_one.sh` / `mux_film.sh`: 無音化 → 音を貼る → `ebur128` 測定 | −16〜−14 LUFS・≤ −1 dBTP・**H3 音の残存なし（≤ −90 dBFS）** | 30 分 |
| **P7** | **記録**: `RESULTS_v6_ja.md`（数値・使ったモデル／ライセンス・**検品スコア表**・可/不可）＋ `audio/v6/README.md` | — | 20 分 |
| 合計 | | | **約 5.5 時間** |

### 追加するスクリプト（v6 で新規作成）
| ファイル | 役割 |
|---|---|
| `scripts/a6_metrics.py` | **A1 信号**（ffmpeg ebur128/loudnorm＋numpy で TP/クリップ/DC/重心/継ぎ目）→ JSON |
| `scripts/a6_audit.py` | **A2–A4**（CLAP cosine・audiobox-aesthetics 4 軸・Qwen2-Audio の QA）→ JSON |
| `scripts/a6_loop.py` | **生成→検品→採用のループ**（K 候補・3 ラウンド・`results/v6_audit.jsonl`） |
| `scripts/a6_build.py` | カット尺に合わせたステム切り出し＋`manifest.json`（engine/license/score） |
| `scripts/a6_mux.sh` | 無音化 → mux → `ebur128` 検証 |

---

## 5. 音の設計値（数値で決める）

| 項目 | 値 |
|---|---|
| サンプルレート / ビット深度 | 48000 Hz / 24 bit PCM |
| チャンネル | ステレオ（モノラル素材は pan で配置） |
| 統合ラウドネス | **−16 LUFS ±1**（対話主体の短編向け） |
| トゥルーピーク | **≤ −1.0 dBTP** |
| ステムの推奨ゲイン | SFX 0 dB／AMB −12 dB／BGM −8 dB／VO 0 dB（`manifest.json` に記載） |
| フェード | 各ステム頭 40 ms / 末尾 80 ms（クリック防止） |
| カット尺 | EDL の `dur`（v3 = 38 カット・123.1 秒）に一致 |

---

## 6. 受け入れ条件

1. **SFX 12 種・BGM 4 ムード・AMB 3 種**をこの PC で生成できる（**AI 主経路／不可なら手続き合成**、どちらを買ったかを `manifest.json` の `engine` に記録）
2. **VO**: TTS が入れば 6 本合成＋ASR 一致、入らなければ**字幕 SRT＋タイミング JSON**を納品し「不可」を明記
3. 既存カット（v4/v5 から主要 12 本）で **無音化 → 新規音を貼った mp4** が作れる
4. `audio/v6/` に**カット別ステム＋manifest＋mux スクリプト**が揃い、別 PC で並べ替えて貼れる
4b. **検品ループが回っている**: 候補 K=3 の A1–A5 スコアが `results/v6_audit.jsonl` に残り、採用理由が追える
5. ラウドネス・ピーク・クリップ・尺一致の**機械検証が全部通る**
6. **H3 の音が残っていない**（無音化 mp4 のピーク ≤ −90 dBFS）
7. `RESULTS_v6_ja.md` に数値と限界（聴取は人間）を明記

---

## 7. リスクと対策

| リスク | 対策 |
|---|---|
| **HF の gated モデル**（Stable Audio Open 系）は同意＋トークンが要る | HF トークン（`~/デスクトップ/Keys.md` 等）を `HF_TOKEN` に。取れなければ **TangoFlux（gated でない）** を SFX に使う |
| **Python 3.14 は cp314 wheel が無い** | 音声系は **3.12 venv**（`$XEPI_ROOT/.venv` か新規 venv）に分離して導入 |
| ネットが時間帯で不通 | 大きいモデルは**落としたら HDD に常設**（`<HDD>/models/audio/`）。再取得不要の運用に |
| **espeak-ng 未導入**（Kokoro・Piper の G2P） | `sudo apt install espeak-ng` 可否を P0 で確認。不可なら **VOICEVOX（G2P 自前）** に一本化 |
| XPU で diffusers が動かない | **CPU 実行にフォールバック**（0.5B なら 1 本 30〜60 秒で現実的）。XPU が通れば速い |
| モデル DL が重い（合計 10〜15GB） | 必要最小から着手: Small(≈1GB)→ACE-Step(≈7GB)→VOICEVOX(数百MB)。**HDD 空き確認** |
| 非商用ライセンスの混入 | `manifest.json` に `engine` と `license` を必ず書く。商用・再配布時は Apache 系（ACE-Step / Kokoro / VOICEVOX）で差し替え可 |
| ネット不通で TTS が入らない | VO は「字幕＋タイミング JSON」で納品。`a6_vo.py` は TTS が入り次第動く形で用意だけしておく |
| 手続き合成の音が「安っぽい」 | 多層化（ノイズ＋FM＋IR リバーブ＋サチュレーション）・ラウドネス正規化・ヒステリシス付き包絡。**数値で測ってから人間が聴く**前提を明記 |
| BGM のループ継ぎ目 | 末尾を頭にクロスフェードして継ぎ目を作る（波形連続を機械確認） |
| カット尺の不一致 | `manifest.json` にサンプル数を記録し、`ffprobe` で ±1 フレームを検証 |
| 過負荷（過去 2 回クラッシュ） | 音声合成は CPU のみ・GPU 不使用。1 本あたり数秒。メモリは 1 GB 未満 |

---

## 8. v5 の状態（打ち切り時点）

- **36/42 本生成済み**（`output/pih3/v5_*.mp4`）。`cs13`（対決）の途中で停止。
- 内訳: cs01–cs12 完了（36 本）／未生成 6 本（`cs13_a/b/c`・`cs14_a/b/c`）。
- 生成済みの cond は `cond_r2v/v5_*.pt`（42/42）。
- v5 の検品（VLM・シート）は未実行 → 必要なら 6 本を追加生成したうえで `scripts/v5_audit_vlm.py` → `build_v5_catalog.py` を回すだけで再開できる。
