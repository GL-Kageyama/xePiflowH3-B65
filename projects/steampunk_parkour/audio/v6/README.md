# audio/v6 — 完全新規の音（カット別パッケージ）

**別 PC で映像を並べ替えても、カットごとに音を貼れる**ようにしたパッケージです。

## 中身

| パス | 内容 |
|---|---|
| `gen_loop/*.wav` | 素材 19 本（SFX 12・AMB 3・BGM 4）。**48kHz / 24bit / stereo** |
| `per_cut/<clip>_{sfx,bgm,amb}.wav` | **カット尺に一致**したステム（v3 の 38 カット × 3 ＝ 114 本） |
| `manifest.json` | カット → {dur, stems, 推奨ゲイン, engine, license, score(A1/CLAP/美学)} |
| `tools/mux_one.sh` | 1 本に貼る（**H3 の音は `-an` で剥がす**） |
| `../results/v6_metrics_synth.json` | A1（ラウドネス・TP・クリップ・DC・重心・無音） |
| `../results/v6_clap_synth.json` | A2（CLAP text–audio cosine） |
| `../results/v6_aesthetics_synth.json` | A3（audiobox-aesthetics 4 軸 CE/CU/PC/PQ） |

## 使い方（1 カット）

```bash
bash audio/v6/tools/mux_one.sh video.mp4 sp06_vault out.mp4
# video.mp4 の音は完全に剥がし、per_cut/sp06_vault_*.wav を
# SFX 0 dB / BGM −8 dB / AMB −12 dB で混ぜて loudnorm(-16 LUFS, TP -1.5) で貼る
```

## 推奨ゲイン（manifest.json の `gain_db`）

| ステム | ゲイン |
|---|---:|
| sfx | 0 dB |
| bgm | −8 dB |
| amb | −12 dB |
| vo | 0 dB（**今回は未生成**。`manifest.json` の `engines.vo` 参照） |

## 作り直し（この PC で）

```bash
cd ~/xePiflowH3-B65/projects/steampunk_parkour
/home/kage/ComfyUI/.venv/bin/python scripts/a6_synth.py --out audio/v6/gen_loop   # 素材
/home/kage/ComfyUI/.venv/bin/python scripts/a6_metrics.py --glob 'audio/v6/gen_loop/*.wav' \
  --out results/v6_metrics_synth.json                                              # A1
/home/kage/ComfyUI/.venv/bin/python scripts/a6_build.py --edl results/edit_v3/edl_v3.json \
  --gen audio/v6/gen_loop --out audio/v6                                           # カット別＋manifest
```

## 注意

- **VO（セリフ）は未生成**（Kokoro の日本語 G2P は入ったが、モデル取得が止まったため）。
  セリフが必要な場合は、この PC で `scripts/a6_vo.py` を実行するか、
  **別 PC の TTS** で `../results/vo_lines.json` の文面を作って `per_cut/<clip>_vo.wav` に置く。
- 生成エンジンは今回 **手続き合成**（numpy+scipy）。AI 生成（Stable Audio Open / ACE-Step）は
  `manifest.json` の `engines.*.ai_attempted` に理由を記録（HF gated・PyPI 未提供・時間）。
- 素材は `*.wav` を **git 追跡外**にしている（容量）。上記コマンドで再生成可能。
