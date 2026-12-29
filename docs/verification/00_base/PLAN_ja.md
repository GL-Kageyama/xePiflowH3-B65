# MiniMax H3（xePiflowH3 / pi-H3 2-step）導入計画 — Intel Arc Pro B65 (XPU)

最終更新: 2026-12-18

> 本文書は B65 フォークでの導入計画・実測・運用手順です。上流 B60 の最適化記録は [`../../upstream_b60/UPSTREAM_B60.md`](../../upstream_b60/UPSTREAM_B60.md) を参照してください。

## 目的
- Intel Arc Pro B65 (Battlemage, VRAM 32GB, RAM 30GB, Ubuntu, PyTorch XPU) 上で、
  MiniMax H3 の 2-step 蒸留版 **pi-H3 1.5 (DWD)** を ComfyUI + `xePiflowH3` で動かす。
- 既存の `~/ComfyUI`（0.48.0）は変更しない。HDD 上に独立環境を作る。

## 環境（確認済み）
| 項目 | 値 |
|---|---|
| GPU | Intel Arc Pro B65 1枚（`level_zero:0`、VRAM 32,656MB） |
| RAM | 30GB（作者環境は60GB） |
| 既存 ComfyUI | `~/ComfyUI` 0.48.0 / torch 2.15.0+xpu / triton 3.9.0 |
| 使用ツール | git 2.53（`~/.local/gitroot`、要 `GIT_EXEC_PATH`）, `hf`（`~/ComfyUI/.venv/bin/hf`）, uv 0.13.16（新規導入） |
| curl | **無し** → `scripts/restart_local.sh` / `safe_stop_local.sh` で代替 |
| HDD | `/dev/sdb` 1.8TB ext4 UUID `f05ae347-9db3-4565-a855-b77216515df2` → `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2`（再起動後は要 `udisksctl mount -b /dev/sdb`） |

## 配置
- リポジトリ: `~/xePiflowH3-B65`（起動ラッパー等のローカル改造含む）
- 実行環境・モデル: `<HDD>/xepiflow`（`XEPI_ROOT`）
  - `<HDD>/xepiflow/ComfyUI`（ピン `237920dcc`）＋ `custom_nodes/ComfyUI-piFlow`（`f259c78`）
  - `<HDD>/xepiflow/.venv`（Python 3.12 / torch XPU / triton）
  - モデル: DiT int8 20.97GB / Qwen3-VL-32B int8 27.14GB / video VAE int8 2.81GB / audio VAE 0.61GB / pi-H3 2-step adapter 2.19GB / **4-step adapter 2.19GB**（GUIのpi-H3サブグラフが2step/4step両方の存在を確認するため必須。`Load LakonLab Adapter`エラー時は不足を確認）
  - HF/uv キャッシュ: `<HDD>/hf_cache`, `<HDD>/uv_cache`

## この機体向けの上書き設定
| 変数 | 値 | 理由 |
|---|---|---|
| `XEPI_ROOT` | `<HDD>/xepiflow` | モデルはHDD方針 |
| `ONEAPI_DEVICE_SELECTOR` | `level_zero:0` | 単一GPU（スクリプト既定は `:1`） |
| `XF_MEM_MAX` | `26G`（最終確定） | RAM 30GBのため（既定52Gは超過。初期24G→26Gへ変更） |
| `XF_SWAP_MAX` | `8G`（最終確定） | DiTロード時のCPUメモリ急増・OOM回避のため `/swap.img` を許可（初期0→8Gへ変更） |
| `XPU_INT8` | `1` | XPUでint8_convrotを有効化（`custom_nodes/xpu_int8.py`） |
| `XPU_INT8_FUSED` | `0`（最終確定） | Cコンパイラ未導入のため Triton 融合int8 GEMM は無効（コンパイラ導入後に `1` を検討） |
| `RMSROPE` | `0`（最終確定） | 同上（Triton融合カーネルにCコンパイラが必要） |
| `COMFY_ARGS` | `--fast-disk` | HDDモデルのロードとRAM使用量対策 |
| `COND_CACHE` | `1`（Phase 4以降） | TEをロードせず条件付けを再利用（RAM/時間節約） |
| `INT8_CHUNK_MB` | `256`（既定） | 作業領域制御 |

## 長尺動画の検証計画（2026-12-17）
- 詳細: `~/xePiflowH3-B65/docs/verification/01_long_duration/LONG_DURATION_PLAN_ja.md`
- 目的: 5秒（124f）→最大15秒（362f, 24fps 17k+5グリッド）への延長検証、品質・音声同期・モチーフ横断、15秒超はI2V continuationで検証
- 第一段階: Phase 1 フレーム数スイープ（124→209→277→362f、864×480・seed42・既存気球cond再利用・TE不要）

## 検証マトリクス結果（2026-12-17）
- 4モチーフ（気球と鏡面湖 / 深海のクラゲとクジラ / 雨のネオン未来都市 / 夜桜と狐の神社）×4スタイル（実写シネマ / 日本アニメ / イラスト・絵本 / 3Dアニメ・トイ）= **16本をCLIで順次生成し 16/16 success**
- 詳細計画・結果: `~/xePiflowH3-B65/docs/verification/00_base/VERIFY_MATRIX_ja.md`
- 実測: Phase A条件付け（TEロード込み初回217.2秒、2回目149.8秒、3回目以降4〜6秒）、Phase B生成（01 DiTロード込み250.0秒、02〜16平均44.4秒/本・最小44.1・最大46.1秒、864×480/5s/2step）
- 出力: `<XEPI_ROOT>/ComfyUI/output/pih3/01_balloon_live_00001_.mp4` 〜 `16_sakura_3dcg_00001_.mp4`（全件映像＋音声、合計55.8MB）
- 実行スクリプト: `scripts/make_verify_prompts.py`（プロンプト生成）、`scripts/verify_batch.py`（encode/generate/status）
- 注意: encode前にDiTがVRAMに残っているとTEが部分搭載になり遅い（encode前にサーバー再起動）

## リポジトリ運用ルール（2026-12-17 追記）
- 上流 `shi3z/xePiflowH3` は他者のリポジトリなので **直接編集・コミットしない**（読み取り専用として扱う）。
- ローカル改造・計画・ラッパーは、フォーク `GL-Kageyama/xePiflowH3-B65` の作業コピー **`/home/kage/xePiflowH3-B65`** に置き、コミットも B65 側のみで行う。
- 旧 `/home/kage/xePiflowH3` は成果物移設後に削除済み。以後は `~/xePiflowH3-B65` を使用する。
- 実行環境 `XEPI_ROOT=<HDD>/xepiflow` はフォークの場所に依存しない（変更なし）。

## 実行フェーズ
### Phase 0: 前提整備（完了）
- [x] HDDマウント（`udisksctl mount -b /dev/sdb`）
- [x] `uv` 導入（`~/.local/bin/uv`）
- [x] `xePiflowH3-B65` クローン（`~/xePiflowH3-B65`）
- [x] `scripts/restart_local.sh` / `bench/safe_stop_local.sh` / `scripts/encode_cond.py` 作成（curl不使用・`level_zero:0`・MemoryMax はのちに26Gへ変更）

### Phase 1: 環境構築（完了 2026-12-17）
- [x] `bash ~/xePiflowH3-B65/scripts/setup.sh`（`XEPI_ROOT=<HDD>/xepiflow`, `HF_HOME=<HDD>/hf_cache`, `UV_CACHE_DIR=<HDD>/uv_cache`, PATHに gitroot と `~/ComfyUI/.venv/bin`）
  - 再起動で中断→再開。`hf`(xet)が遅延/停止したため中断し、`wget -c`（`bench/resume_dl.sh`）で3ファイルを継続DL
  - 全ウェイトSHA256をHFメタデータと照合し一致（`scripts/finalize_install.py`）。カスタムノード29個コピー
- 注意: 再起動で未完DLが消える事象あり → DL中は定期 `sync` を回す
- 注意: `scripts/setup.sh` は torch 未ピンのため **torch 2.16.0+xpu** が入り、`ComfyUI-piFlow` が `torch.jit.script` 不在で失敗。**torch 2.15.0+xpu にダウングレード**して解決（`uv pip install --index-url https://download.pytorch.org/whl/xpu 'torch==2.15.0+xpu'`）

### Phase 2: 起動ラッパー調整（スクリプト作成済み）
- `~/xePiflowH3-B65/scripts/restart_local.sh` で起動（port 8189、`comfy.log` は `<HDD>/xepiflow/comfy.log`）
- フォールバック: ① `XFAT_OFF=1`（FATカーネル非互換時）② `scripts/restart_local.sh` を使わず `main.py` 直接起動（stock経路）
- 起動後 `journalctl -k` で xe エラー確認

### Phase 3: 初回動作検証（完了）
1. `COMFY=http://127.0.0.1:8189 python ~/xePiflowH3-B65/scripts/run_pih3.py demo 864 480 124 1`
2. 結果: **success**, wall 603.9s（cold: TE/DiTロード＋swap含む）, デノイズ 2step=48.13s。出力 `output/pih3/demo_00001_.mp4`（1.7MB、映像 avc1＋音声 mp4a を確認）
3. 調整: `--fast-disk` を追加。DiTロード時にCPUメモリが26GBへ急増しOOMするため、`XF_SWAP_MAX=8G` で `/swap.img` を許可。`XF_MEM_MAX` は最終的に 26G で安定
4. 注意: 初回サーバー起動時に `ComfyUI-piFlow` が torch 2.16 で失敗 → torch 2.15.0+xpu へ戻して解決

### Phase 4: 条件付けキャッシュ（RAM 30GB対策）（完了）
1. 一度だけ TE をロードして保存:
   `H3_PROMPT="$(cat ~/xePiflowH3-B65/prompts/default_prompt.txt)" python ~/xePiflowH3-B65/scripts/encode_cond.py`
   → `<XEPI_ROOT>/cond/<sha1>.pt`（`c715f791212e61809dd1bea82f8890e2b8602201.pt`, 1.89MB, wall 213.9s）
2. 以降: `COND_CACHE=1 H3_PROMPT="$(cat ~/xePiflowH3-B65/prompts/default_prompt.txt)" python ~/xePiflowH3-B65/scripts/run_pih3.py ...`
   - 注意: encode_cond 直後はTEがVRAMに残り、DiTが部分搭載（13.8GB+7.1GB offload）になる。**サーバー再起動後にCOND_CACHE実行**するとDiTフル搭載（約20GB）になり高速
   - 実測（初回生成後、サーバー再起動＋Condキャッシュ）:
     | 実行 | 解像度 | ステータス | wall | デノイズ |
     |---|---|---|---|---|
     | cached2 (seed4, cold DiT load) | 864×480 5s | success | 165.5s | 44.9s |
     | **cached3 (seed5, warm)** | 864×480 5s | **success** | **42.1s** | **38.5s (19.2s/it)** |
     | cached_hd (seed6, warm DiT) | 1344×768 5s | success | 149.2s | 143.9s (71.9s/it) |
     | **GUI: piH3_encode_cond_B65** (TE load + cond save) | — | success | **218.1s** | — |
     | **GUI: cached workflow** (TE残存でDiT部分offload) | 864×480 5s | success | **253.2s** | 94.7s (47.4s/it) |
     - GUI実測補足（2026-12-17）: encode_cond = 08:05:37→08:09:15 (218.14s)、直後のcached = 08:17:56→08:22:09 (253.23s、Prompt executed in 253.23s)。出力 `<XEPI_ROOT>/ComfyUI/output/pih3/gui_cached_00001_.mp4`。TEがVRAMに残るとDiTが13.8GB+7.1GB offload（lowvram patches 91）になるため、encode後はサーバー再起動推奨（再起動後ウォーム42.1s）。
     | **GUI: cached (新プロンプト気球, 再起動後初回)** | 864×480 5s | success | **240.8s** | 46.9s |
     | CLI: balloon_test (ウォーム) | 864×480 5s | success | server 43.2s（client wall 287.2s=GUI待ち含む） | 40.3s (20.2s/it) |
     - 新プロンプト（2026-12-17）: `prompts/default_prompt.txt` を気球＋AI VFXに更新（旧: `prompts/server_room_prompt.txt`）。cond=`07d50f6b5672878df15d001162bdcc6d48558e2a.pt`（8.48MB、保存208.2s）。出力 `gui_cached_00002_.mp4`（2.4MB）、`balloon_test_00001_.mp4`（2.7MB）。
3. 注意: コンパイラ無しでは `RMSROPE=0` / `XPU_INT8_FUSED=0` が必要（TritonカーネルがCコンパイラを要求するため）。高速化を有効化したい場合は gcc等（または zig cc ラッパー）を入れて `RMSROPE=1 XPU_INT8_FUSED=1`

### Phase 5: 品質・解像度の拡張（任意）
- `scripts/run_pih3.py demo 1344 768 124 1`（32GB VRAMの余裕を検証）
- 必要なら 4-step adapter（`pi_h3_1_5_4step_dwd_adapter_int8_convrot.safetensors` 2.19GB）を追加し `STEPS=4`
- 比較: `scripts/qual.py REF.mp4 TEST.mp4`

### Phase 6: 運用・停止・ロールバック
- 停止: `~/xePiflowH3-B65/bench/safe_stop_local.sh`
- 通常ComfyUI(8188)とは同時起動しない
- ロールバック: `<HDD>/xepiflow` と `~/xePiflowH3-B65` を削除（既存環境は無変更）
- ライセンス: MiniMax H3 Community License（ローカル商用はComfy経由の商用ライセンス要）、`xePiflowH3` コードはライセンス未設定 → 個人・研究利用、再配布しない

## リスクと対策
| リスク | 対策 |
|---|---|
| RAM 30GB不足（作者60GB） | `XF_MEM_MAX=26G`（当初24G）、`XF_SWAP_MAX=8G`、`COND_CACHE=1`、通常ComfyUI停止、OOM時は条件付け生成を分離 |
| `xfa/libfat.so` がB65/ドライバで非互換 | `XFAT_OFF=1` → stock直接起動 |
| `curl` 不在 | `scripts/restart_local.sh` / `safe_stop_local.sh` でwget/python代替 |
| 単一GPUで既定 `level_zero:1` | `level_zero:0` を明示 |
| HDD(SMR)のコールドロード遅延 | 初回のみ許容。必要ならSSDへ部分移設（SSD空き167GB） |
| 再起動で未完DLが消える | ダウンロード中は定期sync、再実行で再開 |
| 2-step蒸留の品質 | 4-step adapter / 8-step Turbo LoRAと比較 |

## ComfyUI GUI での使い方（2026-12-17 追加）
- 起動＋ブラウザ自動オープン: `~/xePiflowH3-B65/scripts/open_h3_comfyui.sh`
  - HDD未マウントなら自動マウント、サーバー未起動なら `scripts/start_h3.sh` で起動し、`http://127.0.0.1:8189/` を開く
- デスクトップショートカット: `~/デスクトップ/ComfyUI-H3.desktop`（実行: `scripts/open_h3_comfyui.sh`）
- 直接URL: `http://127.0.0.1:8189/`（起動中サーバーのComfyUI GUI。F5でワークフロー一覧更新）
- GUIワークフロー（`~/xePiflowH3-B65/workflows/` に保存し、`<XEPI_ROOT>/ComfyUI/user/default/workflows/` に配置済み）:
  1. `piH3_1_5_DWD_B65_cached.json` — **高速キャッシュ版（推奨）**。H3CondLoadで条件付けを読むためTEをロードしない。既定 864×480/124f/2step、ウォーム約42秒。Promptはキャッシュ済み文面と完全一致させること
  2. `piH3_1_5_DWD_B65_full.json` — 任意プロンプト用フル版。CLIPLoader=`qwen3vl_32b_minimax_h3_int8_convrot.safetensors`、CUDA専用SparseAttentionは除去、ResolutionSelector megapixels=0.42（≒864×480）。初回TE+DiTロードで約10分・RAM 30GB環境では毎回遅い
  3. `piH3_encode_cond_B65.json` — 新プロンプトの条件付け保存（CLIPLoader + H3CondSave、TEを1回ロード約3.5分）
- 新しいプロンプトのGUI手順:
  1) `piH3_encode_cond_B65.json` を開き、プロンプトを入れて Queue（保存完了まで待つ）
  2) `piH3_1_5_DWD_B65_cached.json` を開き、**同じ文面**を Prompt に入れて Queue
- 生成物: `<XEPI_ROOT>/ComfyUI/output/pih3/gui_cached_*.mp4` / `gui_full_*.mp4`（音声付き）
- ワークフロー再生成: `cd ~/xePiflowH3-B65 && python3 scripts/make_b65_workflows.py`
- 注意: GUIワークフローは公式 `ComfyUI-piFlow/workflows/pi-H3-1_5-DWD.json` をベースに生成。通常ComfyUI(8188)とは同時起動しない。

## 運用コマンド（確定版・2026-12-17 検証済み）
- HDDマウント: `udisksctl mount -b /dev/sdb`
- サーバー起動（port 8189）: `~/xePiflowH3-B65/scripts/start_h3.sh`（内部で `scripts/restart_local.sh` を呼ぶ。環境変数は検証済み設定）
- 生成（条件付けキャッシュ済みプロンプト）: `~/xePiflowH3-B65/scripts/gen_h3.sh NAME W H FRAMES SEED`
  - 例: `~/xePiflowH3-B65/scripts/gen_h3.sh test 864 480 124 42`
  - 例: `~/xePiflowH3-B65/scripts/gen_h3.sh test_hd 1344 768 124 42`
- 新しいプロンプトを条件付けキャッシュする（サーバー起動中に1回、TEをロード）:
  `H3_PROMPT="$(cat myprompt.txt)" XEPI_ROOT=<HDD>/xepiflow python3 ~/xePiflowH3-B65/scripts/encode_cond.py`
  - 以降はそのプロンプトをファイル指定して `scripts/gen_h3.sh NAME W H FRAMES SEED myprompt.txt`
- 停止: `XEPI_ROOT=<HDD>/xepiflow bash ~/xePiflowH3-B65/bench/safe_stop_local.sh` または `pkill -f 'main.py --listen 127.0.0.1 --port 8189'`
- 出力: `<XEPI_ROOT>/ComfyUI/output/pih3/NAME_00001_.mp4`（音声付き）
- 注意: 既存ComfyUI（8188）とは同時起動しない。HDD未マウントだと起動不可。
- 起動状態（2026-12-17 07:33 時点）: サーバー起動中・DiTフル搭載済み。不要なら上記で停止。
- 高速化の余地: Cコンパイラ（gcc等）を入れれば `RMSROPE=1 XPU_INT8_FUSED=1` でTriton融合カーネルが使え、さらに速くなる見込み（zig ccはインストール途中で断念、`~/.local`には未展開）
