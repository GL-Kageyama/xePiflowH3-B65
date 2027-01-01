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
