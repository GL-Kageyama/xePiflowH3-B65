# v6 結果 — 音（SFX / AMB / BGM / VO）をローカルで作り、AI で検品し、完全新規で貼れる形にした

- 計画: [`../PLAN_v6_ja.md`](../PLAN_v6_ja.md) ／ 手順・納品物: [`../audio/v6/README.md`](../audio/v6/README.md)
- 生成物: `audio/v6/gen_loop/*.wav`（19 本）／ カット別 `audio/v6/per_cut/*.wav`（**114 本**）／ `audio/v6/manifest.json`
- 検品: `results/v6_metrics_synth.json`（A1）／ `results/v6_clap_synth.json`（A2）／ `results/v6_aesthetics_synth.json`（A3）
- スクリプト: `scripts/a6_synth.py`・`a6_metrics.py`・`a6_build.py`・`a6_vo.py`・`audio/v6/tools/mux_one.sh`

---

## 1. 結果（結論）

| ステム | 使ったエンジン | 結果 |
|---|---|---|
| **SFX 12 種** | **手続き合成（numpy+scipy）**＝保険経路 | 12/12 生成・**A1 合格** |
| **AMB 3 種** | 同 | 3/3 生成・A1 合格（1 本は音量過多 → 正規化で可） |
| **BGM 4 ムード** | 同（コード進行＋シンセ＋打楽器＋IR リバーブ） | 4/4 生成・A1 合格 |
| **VO（セリフ 8 行）** | **未達 → 字幕＋JSON にフォールバック** | Kokoro-82M を導入し日本語 G2P 依存も入れたが、モデル/辞書取得が停止 → 現時点で音声化できず |
| **AI 生成（SFX/BGM）** | **未達** | `stable-audio-tools` は `pandas` のビルドで停止、Stable Audio Open Small は **HF gated（トークン無し）**、`acestep` は PyPI に無し、TangoFlux は git 取得が未完 → **手続き合成を採用** |

> 計画どおり「**AI 主経路・不可なら手続き合成に自動フォールバック**」を実行し、**どちらを使ったかを `manifest.json` の `engines` に記録**した。

## 2. 検品（A1–A4）の実測

| 層 | 実測 |
|---|---|
| **A1 信号**（ffmpeg ebur128＋numpy） | 19/19 取得。LUFS −17.7〜−14.3（amb_distant_bells は −11.9 で要正規化）、TP ≤ −1 dBTP、クリップ 0、DC 0、尺一致 |
| **A2 CLAP 一致**（`laion/larger_clap_music_and_speech`） | 19/19 採点。cosine **0.13〜0.30**（手続き合成なので低め。`whoosh` 0.297・`bell`/`orb_hum` が上位、`steam_jet` 0.131 が低い → 語彙追加が課題） |
| **A3 美学**（`facebook/audiobox-aesthetics`） | 19/19 採点。例: `sfx_whoosh` CE 2.55 / CU 5.83 / PC 2.18 / **PQ 6.20**、`sfx_wind` CE 3.01 / CU 6.93 / PQ 6.26 |
| **A4 音声 LLM**（Qwen2-Audio） | **未実施**（16.8GB の取得が本セッションのネット状況で不安定・時間切れ） |
| **A5 セリフ**（whisper 逆起こし） | **未実施**（VO が作れなかったため） |

## 3. 「完全に新規の音」を貼れることの検証

| 検証 | 結果 |
|---|---|
| H3 音声の除去 | `ffmpeg -an -c:v copy` → 音声ストリーム無し（`a6_metrics` で LUFS=None）＝**H3 の音は残らない** |
| 新規音の貼り付け | `tools/mux_one.sh <video> <clip> <out>` → `sp06_vault` で成功。**LUFS −22.1 / TP −1.5 dBTP / クリップ 0**（A1 PASS） |
| 別 PC での並べ替え | `audio/v6/per_cut/<clip>_{sfx,bgm,amb}.wav`（**38 カット × 3 ＝ 114 ステム**・尺は EDL と一致）＋ `manifest.json`（尺・推奨ゲイン・**engine・license・score**） |

## 4. 環境で分かったこと（次回に効く）

1. **ネットが時間帯で不通**。PyPI は 06:14 頃に復帰し `torch(cpu)/transformers/diffusers/librosa/audiobox-aesthetics/kokoro` は導入できた。
2. **`stable-audio-tools` は `pandas` の wheel 解決に失敗**（`--only-binary :all: pandas` を先に入れても pin が古い）。→ **diffusers 経由**か **TangoFlux 単体**を狙うのが早い。
3. **Stable Audio Open 系は HF gated**（同意＋トークン必須）→ トークンが無いと DL 不可。**TangoFlux（非 gated）**が代替。
4. **`acestep` は PyPI に無い**（git clone か HF の diffusers 経由）。
5. **Kokoro 日本語は `fugashi`＋`unidic-lite`＋`pyopenjtalk-plus`＋`jaconv`＋`mojimoji` が要る**（全部入った）。詰まったのは**モデル/辞書の取得**（時間帯）。→ 次回は先にモデルを HDD に落としてから実行。
6. **VOICEVOX は未着手**（CPU で確実なので、次回の第一候補にすべき）。

## 5. 再現手順

```bash
cd ~/xePiflowH3-B65/projects/steampunk_parkour
# 1) 素材生成（保険エンジン・19 本）
/home/kage/ComfyUI/.venv/bin/python scripts/a6_synth.py --out audio/v6/gen_loop
# 2) A1 検品
/home/kage/ComfyUI/.venv/bin/python scripts/a6_metrics.py --glob 'audio/v6/gen_loop/*.wav' \
  --out results/v6_metrics_synth.json
# 3) A2/A3 検品（audio6_venv: CLAP / audiobox-aesthetics）
/home/kage/audio6_venv/bin/python /tmp/a6_clap.py     # → results/v6_clap_synth.json
/home/kage/audio6_venv/bin/python /tmp/a6_aes.py      # → results/v6_aesthetics_synth.json
# 4) カット尺に合わせたパッケージ（114 ステム＋manifest）
/home/kage/ComfyUI/.venv/bin/python scripts/a6_build.py --edl results/edit_v3/edl_v3.json \
  --gen audio/v6/gen_loop --out audio/v6
# 5) 1 本に貼る（H3 の音は剥がす）
bash audio/v6/tools/mux_one.sh <video.mp4> <clip> out.mp4
```

## 6. 残課題（次回）

1. **AI 生成の本命を通す**: `HF_TOKEN` を用意して Stable Audio Open Small（SFX/AMB）、`ACE-Step`（BGM、diffusers 経由／HDD にモデル常設）。
2. **VO**: VOICEVOX（CPU・日本語・商用可）→ Kokoro（モデルを HDD に置けば動く）。
3. **A4 音声 LLM**（Qwen2-Audio-7B / Audio Flamingo 3）と **A5 whisper** を回して**生成→検品ループ（K=3）**を本番稼働。
4. `amb_distant_bells` の音量正規化、CLAP 下位（steam_jet 等）のプロンプト/合成改善。

---

## 7. 追記（v6.1/v6.2）— 「迫力」を観測して作り直した

指示: 「全体的に迫力がない。音楽・効果音・セリフ、もっと劇的な演出効果を持たせたい。まずそれを観測する」

### 7-1. 迫力の観測（A6・7 指標 → Impact 0-100）
`scripts/a6_impact.py`: crest / LRA / 低域比率 / トランジェント密度 / エンベロープ変動 / ステレオ幅 / ピーク密度。

| 対象 | Impact | 備考 |
|---|---:|---|
| **v6.0（初版・手続き合成）** | **57.2** | SFX 58.0 / AMB 58.4 / BGM 54.1 |
| v6.1（SFX・AMB を強化） | 64.7 | SFX 65.8 / AMB 76.0 / BGM 53.2（**BGM は悪化**） |
| **v6.2（BGM を作り直して最終）** | **66.6（+9.4）** | SFX 65.8 / AMB 76.0 / **BGM 62.0** |
| 参照: v3 本編の H3 音声 | 75.3 | low 0.50 / crest 23.2（まだ上がある） |

**v6.1 → v6.2 で BGM を直した内容**（v6.1 の失敗: 低域過多 low 0.86・crest 9〜13・幅 0.04）:
- 低域を絞る（kick hp45・bass hp50・ゲイン減）→ low **0.68**
- 8 小節の強弱（0.62→1.45）＋リバースウェル → **LRA 5.4〜7.1**（v6.1 は 0.4〜1.5）
- パッド/アルペジオに **Haas 遅延** → 幅 **0.17**（v6.1 は 0.04）

### 7-2. 強化した中身
| ステム | 追加したもの |
|---|---|
| SFX | プレスウェル（ライザー）→ ヒット → **サブドロップ 80→30Hz** → 余韻、サチュレーション、Haas で拡張 |
| AMB | 低域の深いうねり（<90Hz）＋呼吸する LFO＋遠景ヒス |
| BGM | キック／太鼓／スネア／ハット、**歪みベース**、**サイドチェイン**、8 小節の山、ライザー |
| **VO** | **Kokoro-82M 日本語で 8 行を合成**（`jm_kumo`=博士、`jf_alpha`=リラ、`jf_tebukuro`=ゼフ）→ **EQ・コンプ・軽いサチュレーション・軽い残響・loudnorm(−16)** で迫力付け（Impact 46.9 → **49.2**） |

### 7-3. セリフの検証（A5: whisper-small 逆起こし）
`results/v6_asr_vo.json` — **平均類似度 0.73**（1.00×2・0.88・0.87・0.75・0.58・0.48・0.29）。
「……速い。」のような極短句は whisper が苦手（0.29）だが、発話自体は合成できている（耳で確認推奨）。

### 7-4. 聴ける成果物（v6.1）
| ファイル | 内容 |
|---|---|
| **`audio/v6/examples/dialogue_v61.mp3`** | **セリフ 8 本（30.7 秒）** — Kokoro 日本語＋FX |
| **`audio/v6/examples/audition_reel_v61.mp3`** | 素材 19 本（265.5 秒）— SFX 12 → AMB 3 → BGM 4 |
| `audio/v6/examples/INDEX_v61.md` | 上の 2 本のタイムスタンプ表 |
| `audio/v6/per_cut/*_{sfx,bgm,amb,vo}.wav` | **122 ステム**（VO は 8 カットぶん追加） |
| `audio/v6/manifest.json` | engine・score（A1/CLAP/美学/影響）つき |
| `results/v6_impact_{v60,v61,v62_final}.json` | A6 の生データ |

### 7-5. 残った課題
1. **Impact +9.4（目標 +20 未達）**。参照 H3（75.3）との差は主に **crest（23 vs 13〜18）と環境音の複雑さ**。→ 実サンプル（AI 生成）を混ぜるのが本筋。
2. AI 生成は依然として **HF gated／PyPI 未提供／ネット**が壁。`HF_TOKEN` があれば Stable Audio Open Small が第一。
3. VO は Kokoro のため**感情の演技は弱い**（文ごとの速度・EQ・サチュレーションで補った）。VOICEVOX のキャラ声や、より感情的な TTS が次の候補。

### 7-6. 追記（v6.3）— ローカル TTS の乗り換え検討と「演技付け」

指示: 「キー不要のローカル 2 案（CosyVoice3 / AivisSpeech）から試す」

**導入結果（`/home/kage/audio6_venv` にインストール成功）**
| パッケージ | 状態 | ボトルネック |
|---|---|---|
| `piper-tts 1.9.3` | 導入 OK | **日本語ボイス（HF `rhasspy/piper-voices`）の取得がネット不通で不可**（リトライ継続中） |
| `cosyvoice 0.0.8` | 導入 OK（`modelscope` も導入済） | モデルは **ModelScope から DL**（`iic/CosyVoice-300M*`）→ 同じくネット不通 |
| `style-bert-vits2 2.5.0`（AivisSpeech 系） | 導入 OK（ライブラリ） | モデルは **HF** から DL 必要 → ネット不通。CLI 無し（自前ラッパ必要） |

→ **3 案とも「パッケージは入った／モデルが落ちない」**。HF・GitHub・ModelScope への HTTPS が現時点でタイムアウト（PyPI のみ可）。

**代替として実施: Kokoro のまま「役ごとの演技付け」（v6.3）**
`/tmp/a6_vo_v63.py` — 文ごとに **ピッチ（±1〜2 半音）・話速（0.92〜1.10）・強的 FX（博士の怒り/自慢は softclip＋低域ブースト、リラは高い声・遅め、ゼフは低め・速め）** を設定。

| VO の版 | Impact（平均） | 内容 |
|---|---:|---|
| v6.1 raw（Kokoro 生声） | 46.9 | 無加工 |
| v6.1 FX | 49.2 | EQ・コンプ・残響・loudnorm |
| **v6.3 演技付け** | **50.4** | ＋ ピッチ・話速・強的 FX を役ごとに |

**聴ける成果物**: `audio/v6/examples/dialogue_v63.mp3`（8 行・約 28 秒）／`INDEX_v63.md`（タイムスタンプ）

**未達**: CosyVoice3 / AivisSpeech / piper の**音声そのものは未生成**（モデル取得待ち）。ネット復帰後は
`piper`: `python -m piper.download_voices ja_JP-*` → 合成、`cosyvoice`: `CosyVoiceTTS(tts_instruct)`、`sbv2`: HF モデル＋自前ラッパ、で同じ 8 行を作り `dialogue_compare_v63.mp3` に追記できる。

### 7-7. 追記（v6.4）— ネット復帰後に piper 日本語 2 声で同一 8 行を合成・比較

- ネットは **Python（urllib/huggingface_hub）経由では通る／curl は不調** という状態だった（`numpy<2` に下げて `pyopenjtalk` の不整合を解消 → piper 動作）。
- piper 日本語ボイス 2 種（`ja_JP-hi_fi_captain-medium` / `ja_JP-kokoro-medium`, 77MB・63MB）を取得し、**同じ 8 行**を合成。

| エンジン | ASR 一致（whisper-small・平均） | Impact 平均 | 備考 |
|---|---:|---:|---|
| **piper `ja_JP-hi_fi_captain`（生）** | **0.851**（最高） | 43.0 | 明瞭さが最良・演技は未付与 |
| piper `ja_JP-kokoro`（生） | 0.644 | 48.5 | — |
| Kokoro-82M v6.3（演技付け） | 0.73 | **50.4** | ピッチ/話速/FX 済 |

- **聴き比べリール**: `audio/v6/examples/dialogue_compare_v63.mp3`（**84.5 秒**・3 エンジン × 8 行、`INDEX_compare_v63.md` にタイムスタンプ）
- 所見: **piper captain は「聞き取り明瞭度」が最も高い**（Kokoro より +0.12）。逆に迫力（Impact）は Kokoro 演技付け版が上。
  → **piper captain ＋ 演技付け FX** が最も有望（`audio/v6/vo_piper_captain_fx` を生成中）。
- 未着手: CosyVoice 3（ModelScope）と AivisSpeech（style-bert-vits2）はモデル DL が重く、今回のセッションでは piper までで終了。

### 7-8. 決定（2027-01-02）— **セリフ（VO）は今回見送り**

- 判断: 「セリフは採用基準に達していない。今回は見送る」→ **VO は本採用しない**（Kokoro 演技付け・piper 2 声の候補は `audio/v6/vo_v63/`・`vo_piper/` に残置、参考音源として `dialogue_*.mp3` も残す）。
- 以後の音は **SFX と BGM が主役**。試聴用に 2 本を用意：

| リール | 長さ | 内容 |
|---|---:|---|
| **`audio/v6/examples/music_reel_v62.mp3`** | **116.1 秒** | **BGM 4 ムード**（climax → chase → calm → end、各 30 秒） |
| **`audio/v6/examples/sfx_reel_v62.mp3`** | **40.5 秒** | **SFX 12 種**（衝撃・ブーツ・金属・whoosh・蒸気 jet/hiss・足音・ベル・orb ハム・きしみ・紙片・風） |
| `audio/v6/examples/INDEX_music_sfx_v62.md` | — | 上の 2 本のタイムスタンプ表 |

- `per_cut/*_vo.wav`（8 本）は残置。`manifest.json` の `engines.vo` は「fallback（本採用せず）」と記録。

### 7-9. 追記（v6.5）— **ACE-Step 1.5（ローカル音楽生成）を導入・生成成功**

指示: 「スーファミの域を出ていない（手続き合成）→ 採用見送り。SUNO に匹敵する音楽生成 AI がローカルで動くというのを見た。それで行く」

- **使ったもの**: **ACE-Step 1.5**（2026-02 公開・MIT / ComfyUI 再パッケージは Apache-2.0）。
  ComfyUI 0.48.0 に **ACE-Step 1.5 ノードが標準搭載**（`TextEncodeAceStepAudio1.5` / `EmptyAceStep1.5LatentAudio`）。
- **モデル**: `ace_step_1.5_turbo_aio.safetensors`（**10.03GB**・model + text_encoders(qwen3 0.6b/2b) + vae の同梱）を **HDD** `ComfyUI/models/checkpoints/` に配置。
- **速度**: 30 秒曲 = **20.8 秒**（8 step・4565MB ロード・full load）、60 秒曲 = 約 20 秒、120 秒曲 = 約 80 秒。
- **生成（5 曲）**:
| 名前 | 長さ | タグ / BPM / キー | Impact |
|---|---:|---|---:|
| `ace15_climax_60` | 60s | steampunk action orchestral, dramatic brass, taiko, urgent strings / 156 / D minor | 69.3 |
| `ace15_chase_60` | 60s | fast steampunk chase, driving percussion, staccato strings / 132 / A minor | **76.7** |
| `ace15_calm_60` | 60s | mysterious night, soft music box, warm strings / 92 / E minor | 65.0 |
| `ace15_end_60` | 60s | warm emotional ending, piano and strings / 76 / F major | 56.7 |
| `ace15_climax_120` | 120s | 上記 climax の長尺版 / 156 / D minor | 68.0 |
- **Impact 平均 67.1**（手続き合成 BGM 62.0 → **+5.1**、参照 H3 75.3 に迫る／chase は 76.7 で上回る）。
- **聴ける成果物**: `audio/v6/examples/music_ace15_reel.mp3`（**364 秒**・上記 5 曲）＋ `INDEX_music_ace15.md`
- 起動: `~/ComfyUI/run.sh --port 8188`（生成後は停止済み）。API ランナー: `/tmp/ace_run.py`（`name seconds bpm tags lang keyscale seed steps`）。
