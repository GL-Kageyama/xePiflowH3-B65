# MiniMax H3 長尺動画 検証計画（2026-12-17）

## 目的
- 現行 5秒（124 frames）の H3 生成を、**1クリップ最大15秒（362 frames @24fps）**まで延長し、実用性（成功可否・所要時間・VRAM/RAM・品質・音声同期）を実測する。
- 15秒を超える長尺の現実的な手段（I2V continuation によるクリップ連結）も小規模に検証する。

## 既知の制約（調査済み）
- 公式仕様: 最大15秒/クリップ（MiniMax公式・HFモデルカード・API・GIGAZINE記事で確認）。
- ローカル ComfyUI 実装: 尺は **24fps・17k+5 フレームグリッド**にスナップ。`comfy_extras/nodes_minimax_h3.py` の tooltip に **trained range is ~124-362, longer is untested**。
- 現在の検証済み環境: Arc Pro B65（VRAM 32GB）/ RAM 30GB + swap 8GB / `--fast-disk` / `XF_MEM_MAX=26G` / `XF_SWAP_MAX=8G` / `XPU_INT8=1` / `XPU_INT8_FUSED=0` / `RMSROPE=0`。
- 5秒（124f）のウォーム生成: 約44秒（デノイズ約38〜40秒、20s/it前後）。
- 条件付けキャッシュは**プロンプトのみ依存**（`$XEPI_ROOT/cond/<sha1>.pt`）。既存の気球プロンプト cond `07d50f6b5672878df15d001162bdcc6d48558e2a.pt` や検証16本の cond を**長さ変更でもそのまま再利用可能**。
- 評価ツール: `ffmpeg` / `ffprobe` あり、`xepiflow/.venv` に PIL・av・numpy あり。
- ComfyUI公式ドキュメントの注意: 「H3 は短クリップで学習; ネイティブノードは広い範囲を受け付け、過長もブロックしません」「学習範囲超えは **I2V 続き**で各クリップの最終フレームから。誤差は累積（顔テクスチャが先に劣化）。turbo/蒸留は早く焼ける。長い連鎖では初回以降 `H3-Anti-Burn-LoRA` を strength_model 約0.5」。

## フレーム数グリッド（17k+5 @24fps）
| k | frames | 秒 |
|---|---|---|
| 7 | 124 | 5.17 |
| 9 | 158 | 6.58 |
| 10 | 175 | 7.29 |
| 12 | 209 | 8.71 |
| 14 | 243 | 10.13 |
| 16 | 277 | 11.54 |
| 18 | 311 | 12.96 |
| 20 | 345 | 14.38 |
| 21 | **362** | **15.08** |
| 22 | 379 | 15.79（訓練範囲外・探索のみ） |

## ワークフロー化の原則（各検証直後・必須）
- 各検証が合格したら、**その場で検証済み設定をComfyUIワークフローJSONに落とし込み**、B65リポジトリ（`~/xePiflowH3-B65/workflows/`）と実環境（`$XEPI_ROOT/ComfyUI/user/default/workflows/`）の両方へ配置する。GUIのWorkflowsサイドバー（F5）から再現できる状態を維持する。
- ベースは既存の `piH3_1_5_DWD_B65_cached.json`（H3CondLoad版）と `full` 版。**Prompt欄はcondキャッシュのsha1と一致**させる（長さ違いは同一プロンプト・既存condを流用）。既存の既定ワークフローは5秒基準として残し、上書きしない。
- 命名規則:
  - 長さバリアント: `piH3_1_5_DWD_B65_cached_<frames>f_<秒>s.json`（例 `..._209f_8.7s.json`, `..._277f_11.5s.json`, `..._362f_15.1s.json`）
  - 15秒用再設計プロンプト: `piH3_1_5_DWD_B65_cached_362f_15.1s_<promptkey>.json`
  - 15秒超: `piH3_1_5_DWD_B65_i2v_continuation_15s.json` ＋ 連結スクリプト `scripts/concat_long_clips.sh`
- 各ワークフローの `MarkdownNote`（B65 Notes）に **検証日 / status / wall / デノイズ秒・s/it / VRAM・RAM / 出力ファイル名 / 既知の注意** を書き込む。
- 生成スクリプト: `scripts/make_long_workflows.py`（`scripts/make_b65_workflows.py` のノード構成を再利用）に検証結果テーブル（frames・prompt file・seed・notes）を渡してJSONを生成。生成後は構造チェック（ノードtype・リンク整合・widget数・cond sha1一致）を通す。
- 実環境へ即時コピーし、B65へ `git add workflows/ scripts/make_long_workflows.py docs/verification/01_long_duration/LONG_DURATION_RESULTS_ja.md` → コミット→push。結果表（`LONG_DURATION_RESULTS_ja.md`）の各行に「対応ワークフローファイル名」を必ず記載する。

## Phase 0: 準備（目安10分）
1. サーバー（port 8189）起動・DiTウォーム状態、HDDマウント、キュー0を確認。
2. 実行/評価スクリプト `scripts/verify_long.py` を作成（後述）。結果は `$XEPI_ROOT/verify_long/` と `output/pih3/long_*.mp4` に保存。
3. 計測項目を固定: wall / サーバー側 Prompt executed / デノイズ秒・s/it / VRAM loaded・offloaded・lowvram patches / cgroup peak memory / swap / 出力サイズ / ffprobeの動画・音声尺とフレーム数。
4. `scripts/make_long_workflows.py` の雛形を準備（検証後すぐにワークフロー生成・構造チェックできるようにする）。

## Phase 1: フレーム数スイープ（同一プロンプト・seed、864×480、2step）
- 条件: 既定の気球プロンプト（cond `07d50f6b…`）、seed 42、解像度 864×480。**TEは不要（COND_CACHE=1）**。
- 実行順（昇順で失敗点を特定）:
  1. **124f（5.17s）** ベースライン（既存実測の再確認）
  2. **209f（8.71s）**
  3. **277f（11.54s）**
  4. **362f（15.08s）**
  - 余力があれば 175f / 243f / 311f を追加してスケーリング曲線を補完
- 各ケースの記録: 上記計測項目＋`journalctl -k` の xe エラー有無。
- 合格条件: `status=success`、mp4に映像＋音声、動画フレーム数=指定値（ffprobe）、音声尺が動画尺と一致（±0.05秒目安）、OOM/GPUリセットなし。
- 中断/フォールバック規定:
  - OOM・xeエラー・異常に遅い場合はそれ以上の長さを中断し、サーバーをクリーン再起動。
  - 362fが失敗した場合の段階的フォールバック: ①345f（14.38s）→328f（13.67s）で上限探索、②864×480→768×432→640×384 に下げて362f再挑戦、③必要なら `--fast-disk` 維持のまま `XF_MEM_MAX` を再調整（26G→24G/28G）。
- 予想: 計算量・注意機構の系列長増でデノイズ時間は線形以上に増える可能性。5秒で38.5秒 → 15秒では2〜4分程度を想定（要実測）。
- **成果物ワークフロー**: 合格した各長さ（少なくとも 209f/277f/362f）の cached ワークフローを生成・配置（例 `piH3_1_5_DWD_B65_cached_209f_8.7s.json`）。不合格の長さは作らず結果表に理由を記録。124fは既存 `piH3_1_5_DWD_B65_cached.json` を基準として明記。

## Phase 2: 品質・音声同期・モチーフ横断（Phase 1成功後）
1. **ベースライン比較**（気球プロンプト、seed42）: 124f vs 362f を同一条件で比較。
   - 技術評価: `ffprobe` で `nb_frames` / `duration` / `r_frame_rate` / 音声ch・sr・duration。
   - 視覚評価: 0/25/50/75/100% のフレームをコンタクトシート化（PIL）。フレーム間差分の時系列（numpy）で「焼け・フリーズ・破綻」を検出。
   - 主観チェック項目: プロンプト追従（気球→粒子→クジラ型気球→オーロラ→浮遊都市→バルタイム→星屑）、質感・顔/文字の劣化、モーフィングの破綻、終盤の崩壊、音声の連続性・効果音タイミング。
   - **15秒用プロンプトの再設計（任意）**: 現行プロンプトは5秒前提で展開が詰まっているため、15秒用にビートを再配分した `prompts/long/balloon_15s.txt` を作成（例: 0–4s 気球、4–9s 粒子化→クジラ、9–12s オーロラ/都市、12–15s バルタイム→星屑）。cond保存（TEロード約200秒）後に比較。
2. **モチーフ横断（既存cond再利用）**: 362fで代表4本を生成し、長尺化で破綻しやすいモチーフを確認。
   - 候補: `01_balloon_live` / `05_deepsea_live` / `09_neoncity_live` / `13_sakura_live`（各condは既存、seedは各1001/1005/1009/1013、必要なら42固定に変更可）
   - 合格目安: 4/4 success、映像・音声尺一致、目立つ破綻なし。
   - **成果物ワークフロー**: 15秒再設計プロンプトのcondを作成した場合は `piH3_1_5_DWD_B65_cached_362f_15.1s_balloon_long.json` を作成（Prompt一致・Noteに検証値を記載）。モチーフ横断の結果は `LONG_DURATION_RESULTS_ja.md` に表で残し、代表4モチーフ用の15秒ワークフローはPrompt差し替え手順をNoteに記載（既存condのsha1一覧も添える）。
3. （任意）**4stepアダプタ**との比較を362fで1本だけ実施（蒸留2stepで品質が落ちる場合の代替）。

## Phase 3: 15秒超の検証（I2V continuation、探索的）
- 0) **訓練範囲外グリッドの確認**: 379f（15.79s）を1本だけ試し、破綻/劣化の程度を記録（実用候補にはしない）。
- 1) **2クリップ連結（15s + 15s = 30s）**:
  - ComfyUIドキュメントの `video_minimax_h3_i2v_continuation` 相当の手順を確認し、1本目の最終フレームから2本目を生成（クリップBのプロンプトは次区間の記述、空プロンプト運用も検討）。
  - 連結（ffmpeg concat、必要なら数フレームのクロスフェード）し、継ぎ目・被写体一貫性・累積誤差・音声連続性を評価。
  - 必要に応じ `H3-Anti-Burn-LoRA`（strength_model≈0.5）の入手/適用も検討（まずは無しで試験）。
- 2) **3クリップ連結（45s、ストレッチゴール）**: 2本目以降にAnti-Burnを検討。焼け（顔テクスチャ劣化・彩度飽和）の発生タイミングを記録。
- 3) **評価**: 継ぎ目のフレーム差分、シーン一貫性、音声ギャップ/クリック、処理時間と失敗率。実用判断（15秒で止めるか、連結を既定にするか）を明記。
- **成果物ワークフロー**: 検証成功した continuation 設定を `piH3_1_5_DWD_B65_i2v_continuation_15s.json` に落とし込み（Anti-Burn LoRAを使った場合はロードノード/strength込み）、連結用 `scripts/concat_long_clips.sh`（ffmpeg concat・必要ならクロスフェード）と手順Noteを同梱。3クリップ構成は結果と注意をNote/結果表に記載。

## リスクと対策
| リスク | 対策 |
|---|---|
| VRAM不足（長尺で活性化増） | 解像度を段階的に下げる（768×432→640×384）、lowvram patches/offloadedログを監視、正常状態から1本ずつ実行 |
| ホストRAM 30GB不足/OOM | COND_CACHEでTE回避、`XF_MEM_MAX=26G`/`XF_SWAP_MAX=8G`維持、OOM時は `journalctl -k` 確認→サーバー再起動 |
| GPUエラー（xe reset） | 発生時は中断し、時間を置いて再起動。エラー内容を記録 |
| 15秒でプロンプトの展開が速すぎる/破綻 | 15秒用にビート配分を再設計したプロンプトを作成・cond保存 |
| 累積誤差（15秒超） | クリップを短く、焼け前にカット、Anti-Burn LoRAの検討、連結を前提に評価 |
| 再起動での作業消失 | 出力・ログ・condはHDD側（`$XEPI_ROOT`）に保存、計画/スクリプト/結果はB65にコミット |

## 成果物・実行コマンド（予定）
- スクリプト:
  - `~/xePiflowH3-B65/scripts/verify_long.py`（sweep / motifs / eval）
  - `~/xePiflowH3-B65/scripts/make_long_workflows.py`（検証結果→ワークフローJSON生成＋構造検証＋実環境コピー）
  - `~/xePiflowH3-B65/scripts/concat_long_clips.sh`（Phase 3用：ffmpeg連結）
- 実行例:
  - `python3 scripts/verify_long.py sweep --prompt-file prompts/default_prompt.txt --lengths 124,209,277,362 --seed 42`
  - `python3 scripts/verify_long.py motifs --length 362 --cases 1,5,9,13`
  - `python3 scripts/verify_long.py eval --video ...`（ffprobe/コンタクトシート/差分統計）
  - `python3 scripts/make_long_workflows.py`（結果テーブルから `workflows/piH3_1_5_DWD_B65_cached_<frames>f_<sec>s.json` を生成し、構造チェック後に実環境へコピー）
- 結果・記録:
  - `~/xePiflowH3-B65/docs/verification/01_long_duration/LONG_DURATION_RESULTS_ja.md`（成否・計測値・**対応ワークフローファイル**・cond sha1）
  - `$XEPI_ROOT/verify_long/{results.jsonl,*.log,contact_*.png}`
  - 出力動画: `$XEPI_ROOT/ComfyUI/output/pih3/long_*.mp4`
  - 検証済みワークフロー: `~/xePiflowH3-B65/workflows/` と `$XEPI_ROOT/ComfyUI/user/default/workflows/`
- 手動単発実行: `~/xePiflowH3-B65/scripts/gen_h3.sh long15 864 480 362 42`

## 実行順序とチェックポイント（各フェーズでワークフロー化→コミット）
1. Phase 1 の 124/209 を実行。成功ごとに検証済みワークフローを生成・実環境へ配置（例 `..._209f_8.7s.json`）→ 構造チェック → B65へコミット/push。問題なければ 277→362 へ進み、同様にワークフロー化。
2. 362 の結果を確認後、Phase 2（品質・横断・15秒プロンプト）へ。結果と再設計プロンプトを対応ワークフローNoteと `LONG_DURATION_RESULTS_ja.md` に反映し、ワークフロー追加→コミット/push。
3. Phase 1-2 の結果を見て、Phase 3（15秒超）を実施するか判断。成功時は continuation ワークフロー＋`scripts/concat_long_clips.sh` を追加し、コミット/push。
4. 各フェーズ完了ごとに RUNBOOK と Clineグローバル記憶も更新する。
