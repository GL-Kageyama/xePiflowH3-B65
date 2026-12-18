# MiniMax H3 LoRA 検証マトリクス（2026-12-18）

- 計画: `EXPRESSIVENESS_PLAN_ja.md` / 結果: `EXPRESSIVENESS_RESULTS_ja.md`
- 生データ: `$XEPI_ROOT/verify_express/results.jsonl`（Stage 1）
- 注意: Stage 1のLoRA切替は1本あたりモデル再ロード込みで63〜165秒。数字は実測wall。

## Stage 1 実測結果（t2v/i2v/frame/standard）

| ケースID | 提供元 | ファイル | 対応 | トリガー | 推奨強度 | 用途 | 結果 | wall | denoise | diff avg | audio mean/max | ワークフロー |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s1_l_realism_people_10 | fal | h3-realism-people-t2v-i2v-r2v.safetensors | T2V/I2V/R2V | r34l1sm | 強度1.0（0.6〜1.0） | 人物の肌・表情・ドキュメンタリー的カメラ | OK | 165.2s | 38.97s | 1.44 | -21.3/-5.5 | `piH3_1_5_DWD_B65_express_s1_l_realism_people_10_realism_people_1.0.json` |
| s1_l_realism_people_06 | fal | h3-realism-people-t2v-i2v-r2v.safetensors | T2V/I2V/R2V | r34l1sm | 強度0.6 | 同LoRAの弱め設定 | OK | 90.3s | 39.52s | 1.21 | -21.2/-6.2 | `piH3_1_5_DWD_B65_express_s1_l_realism_people_06_realism_people_0.6.json` |
| s1_l_facial_08 | prithivMLmods | minimax-h3-facial-realism-closeup-cp2000.safetensors | T2V | Facial Realism | 0.8 | 顔アップ・肌質（rank16/2000step） | OK | 80.2s | 38.6s | 1.53 | -24.6/-9.4 | `piH3_1_5_DWD_B65_express_s1_l_facial_08_facial_realism_0.8.json` |
| s1_l_digicam_10 | RunningHubAI | Minimax-H3-Digicam-Realism_Improve_Lora.safetensors | T2V | なし | 1.0 | デジカメ風質感・ノイズ | OK | 76.2s | 40.47s | 2.96 | -22.6/-6.1 | `piH3_1_5_DWD_B65_express_s1_l_digicam_10_digicam_1.0.json` |
| s1_l_camera_motion_08 | Jojocodex | camera_motion_h3_lora_v1_3000_pruned.safetensors | FL2VA | camera motion（先頭必須） | 0.8（0.8〜1.0） | push/pull/orbit/handheld等の運鏡 | OK | 62.3s | 38.57s | 13.62 | -16.1/-0.1 | `piH3_1_5_DWD_B65_express_s1_l_camera_motion_08_camera_motion_0.8.json` |
| s1_l_handheld_10 | neph1 | handheld_h3_100.safetensors | T2V/I2V | なし | 1.0 | 手持ちシェイク | OK | 146.4s | 38.83s | 8.5 | -30.0/-12.2 | `piH3_1_5_DWD_B65_express_s1_l_handheld_10_handheld_1.0.json` |
| s1_l_spatial_05 | Jojocodex | wushu_spatial_physics_clean_3000_pruned.safetensors | T2V | なし | 0.5（0.3〜0.5推奨） | 物体の衝突・落下・積み重ね | OK | 78.4s | 40.24s | 4.81 | -26.4/-7.4 | `piH3_1_5_DWD_B65_express_s1_l_spatial_05_spatial_physics_0.5.json` |
| s1_l_wushu_05 | Jojocodex | wushu_action_h3_lora_v5_3000_fl2va_no-adaln.safetensors | FL2VA | wushu_action（先頭必須） | 0.5 | 武術の拳・蹴り・体重移動（no-adalnでpruned互換） | OK | 84.5s | 42.0s | 5.21 | -14.0/-1.5 | `piH3_1_5_DWD_B65_express_s1_l_wushu_05_wushu_action_0.5.json` |
| s1_l_fight_flow_10 | JOKER141 | H3_Fight_Flow_V2.safetensors | T2V | Unarmed combat interaction | 1.0 | 格闘インタラクション（実験的） | OK | 76.1s | 38.7s | 10.36 | -23.1/-9.0 | `piH3_1_5_DWD_B65_express_s1_l_fight_flow_10_fight_flow_1.0.json` |
| s1_l_temporal_10 | MATLOWAI | minimax_h3_temporal_expansion_step375_r16.safetensors | FL2VA | なし | 1.0 | 時間方向の動き補正（de-rope/windowedパス前提） | OK | 63.1s | 38.67s | 8.76 | -23.7/-7.7 | `piH3_1_5_DWD_B65_express_s1_l_temporal_10_temporal_expansion_1.0.json` |
| s1_l_style_transfer_10 | Ashmotv | Style_transfer_DS_step1080.safetensors | Ref2VA | Styl3_transf3r | 1.0（単体） | Ref2VA用スタイル転送。Stage1はT2Vでのロード確認のみ | OK | 101.2s | 38.9s | 7.96 | -23.1/-4.9 | `piH3_1_5_DWD_B65_express_s1_l_style_transfer_10_style_transfer_1.0.json` |
| s1_l_anime2d_08 | akhaliq | anime_anime2d_h3_v1_000001750.safetensors | FL2VA | 2danime | 0.8 | 2Dアニメ・セル画 | OK | 87.2s | 38.75s | 7.95 | -28.8/-9.2 | `piH3_1_5_DWD_B65_express_s1_l_anime2d_08_anime2d_0.8.json` |
| s1_l_claymation_08 | akhaliq | full_claymation_h3_v1_000001750.safetensors | FL2VA | claymation | 0.8 | クレイメーション/ストップモーション | OK | 63.1s | 38.49s | 3.54 | -23.3/-3.5 | `piH3_1_5_DWD_B65_express_s1_l_claymation_08_claymation_0.8.json` |
| s1_l_monet_10 | neonforestmist | minimax-h3-monet-style-lora.safetensors | T2V | monetstyle | 1.0 | モネ風印象派 | OK | 122.9s | 40.29s | 8.03 | -20.0/-3.6 | `piH3_1_5_DWD_B65_express_s1_l_monet_10_monet_1.0.json` |
| s1_l_sketch_10 | Inner-Reflections | minimax_h3_looping_sketch_anime_v1.safetensors | T2V | なし（スタイル文を併記） | 0.75〜1.25（1.0） | 手描きスケッチ風アニメ | OK | 99.3s | 40.05s | 11.39 | -31.7/-10.3 | `piH3_1_5_DWD_B65_express_s1_l_sketch_10_looping_sketch_1.0.json` |
| s1_l_horror80s_10 | neph1 | 1980s_horror_2_h3_185.safetensors | T2V | なし（1980s horror記述） | 1.0 | 1980年代ホラー/VHS風 | OK | 128.7s | 41.61s | 3.89 | -18.6/-2.1 | `piH3_1_5_DWD_B65_express_s1_l_horror80s_10_horror80s_1.0.json` |
| s1_l_horror20s_10 | neph1 | 1920s_horror_h3_140.safetensors | T2V | なし（1920s silent horror記述） | 1.0 | 1920年代サイレントホラー/白黒 | OK（初回DEVICE_LOST→再起動後再試行で成功） | 187.9s | 48.09s | 7.93 | -20.4/-1.0 | `piH3_1_5_DWD_B65_express_s1_l_horror20s_10_horror20s_1.0.json` |
| s1_l_360_orbit_base | pablodawson | （LoRAなしベース） | FL2VA | プロンプト固定 | - | 同一画像をfirst/lastに与えた比較用 | OK | 121.5s | 45.91s | 3.26 | -14.0/-0.4 | `piH3_1_5_DWD_B65_express_s1_l_360_orbit_base_orbit_base.json` |
| s1_l_360_orbit_lora | pablodawson | minimax_h3_flf2v_lora_v1.safetensors | FL2VA | カードのプロンプトを逐語使用 | 1.0 | 360°オービット（同一画像first/last、73f） | OK | 127.1s | 38.32s | 19.3 | -15.4/-0.0 | `piH3_1_5_DWD_B65_express_s1_l_360_orbit_lora_orbit_lora_1.0.json` |
| s1_l_anime_i2v | prithivMLmods | MiniMax-H3-I2V-Anime-Motion-LoRA-1400.safetensors | I2V | なし | 1.0（カードは4-6step） | アニメ的ループモーション（実測はpi-H3 2step） | OK | 62.2s | 41.03s | 1.05 | -27.8/-7.8 | `piH3_1_5_DWD_B65_express_s1_l_anime_i2v_anime_motion_i2v.json` |
| s1_l_cont_b_base | 既存cond | （LoRAなしベース） | I2V継続 | - | - | cond_i2v balloon15_cont_bの比較用 | OK | 46.1s | 33.41s | 18.71 | -19.4/-3.9 | `piH3_1_5_DWD_B65_express_s1_l_cont_b_base_cont_b_base.json` |
| s1_l_motion_repair_09 | JOKER141 | Motion_Repair_V2.safetensors | I2V継続 | bunny_crisp_motion（任意） | 0.9 | モーション連続性修復 | OK | 51.1s | 33.38s | 19.06 | -18.5/-4.3 | `piH3_1_5_DWD_B65_express_s1_l_motion_repair_09_motion_repair_0.9.json` |
| s1_l_antiburn_05 | Imagineer13 | h3_antiburn_universal_v1.safetensors | I2V継続 | なし | 0.5 | 継続クリップの顔焼け低減 | OK | 49.3s | 33.27s | 18.58 | -18.3/-3.6 | `piH3_1_5_DWD_B65_express_s1_l_antiburn_05_antiburn_0.5.json` |
| s1_l_antiburn_06 | Imagineer13 | h3_antiburn_universal_v1.safetensors | I2V継続 | なし | 0.6 | 同LoRAの強め設定 | OK | 49.1s | 34.66s | 18.94 | -18.4/-3.9 | `piH3_1_5_DWD_B65_express_s1_l_antiburn_06_antiburn_0.6.json` |
| s1_std_lightx_4 | lightx2v | minimax_h3_fl2v_turbo_4step_v1.3_768p_comfyui_bf16.safetensors | FL2VA | なし | 1.0 | 標準4step高速化 | OK | 160.8s | 70.5s | 9.18 | -35.8/-19.2 | `h3_express_s1_std_lightx_4_lightx2v_4step.json` |
| s1_std_lightx_8 | lightx2v | minimax_h3_fl2v_turbo_8step_v1.2_768p_comfyui_bf16.safetensors | FL2VA | なし | 1.0 | 標準8step高速化（音声が改善） | OK | 242.8s | 140.83s | 6.27 | -19.2/-1.3 | `h3_express_s1_std_lightx_8_lightx2v_8step.json` |
| s1_std_larry_6 | larryvrh | minimax_h3_turbo_v4_step600_ema.safetensors | FL2VA | なし | 1.0 | Turbo v4 6step（6-8step推奨） | OK | 167.3s | 105.43s | 12.82 | -15.3/-1.2 | `h3_express_s1_std_larry_6_larry_6step.json` |
| s1_std_rzgar_4 | rzgar | minimax-h3_fl2v_4Step_motion_enhancer.safetensors | FL2VA | なし | 1.0 | 4stepモーション強化 | OK | 136.6s | 70.25s | 15.73 | -17.7/-1.2 | `h3_express_s1_std_rzgar_4_rzgar_motion_4step.json` |

## Stage 2 LoRA（個別検証完了・全5本成功）

- Stage2モデル・LoRAはすべてDL済み。R2V条件付けキャッシュ（`cond_r2v/`）＋Ref2VA baseで、R2Vコア6、ControlNet 4、R2V LoRA/20step 6の **合計16/16成功**、検証済みWF 16本（`h3_express_s2_*.json`）。Style Transfer DSはRef2VA+R2Vのstyle_loraケースで動作確認済み（統計変化あり、目視評価は要）。

| ケースID | LoRA | 提供元 | ファイル | 対応/トリガー | 設定 | 結果 | wall | denoise | diff | audio mean/max | ワークフロー |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s2_r2v_charswap | Character Swap V1.5 | akatz-ai | `h3_character_swap_v1.5.safetensors` | Ref2VA / `<Video 1>`＋`<Picture 1>` | 1.0＋Turbo4step | OK | 409.0s | 157.76s | 22.00 | -24.9/-4.9 | `h3_express_s2_r2v_charswap_charswap_1.0.json` |
| s2_r2v_crossview | CrossView Warp v1 | Cseti | `MiniMax-H3_Ref2VA-LoRA-CrossView-Warp_v1_3500.safetensors` | Ref2VA / `crossview` | 0.8＋Turbo4step | OK（マゼンタマスク未使用のため本来性能は再検証余地） | 136.5s | 76.59s | 7.60 | -23.9/-10.3 | `h3_express_s2_r2v_crossview_crossview_0.8.json` |
| s2_r2v_anime2real | Anime 2 Realism | LiseTY | `Anime2Realsim__H3.safetensors` | Ref2VA / アニメ参照→実写 | 1.0＋Turbo4step | OK | 149.7s | 77.01s | 16.18 | -47.0/-28.0 | `h3_express_s2_r2v_anime2real_anime2real_1.0.json` |
| s2_r2v_wushu | Wushu R2V v7 | Jojocodex | `wushu_h3_r2v_v7_2000.safetensors` | Ref2VA / `wushu_action` | 0.8＋Turbo4step | OK（pruned ref2vaでも動作） | 131.3s | 75.90s | 8.51 | -14.1/-0.1 | `h3_express_s2_r2v_wushu_wushu_r2v_0.8.json` |
| s2_r2v_motion8 | Ref2VA 8Step Motion Enhancer | rzgar | `minimax-h3_ref2va_8Step_motion_enhancer.safetensors` | Ref2VA / 8step単体 | 1.0・8step | OK | 213.9s | 152.09s | 6.41 | -35.1/-13.9 | `h3_express_s2_r2v_motion8_motion_enhancer_8step.json` |

- 参考: `s2_r2v_style_base` / `s2_r2v_style_lora`（Style_transfer_DS_step1080 1.0）も成功（Stage2 R2Vコア参照）。
- 20step比較: `s2_r2v_identity_20step`（LoRAなし）wall449.5s/denoise380.75s vs Turbo4step wall341.9s/denoise79.7s（denoise約4.8倍）。`h3_express_s2_r2v_identity_20step_r2v_identity_20step.json`。

## 取得不可・保留

- **SOLRICKS/3D-Animation-Style-MiniMax-H3** (`3dsrx_minimax_h3_rank16-step00001250.safetensors`): Hugging Face が **401 Unauthorized（gated）** のためDL不可。今回は未検証（3DCGはプロンプトのみStage0で検証済み）。

- 任意の追加候補: Pika-H3-Flex（FL2VA/Ref2VA各1.96GB）、Acc-LoRA（8step）、DMAD 4step、Character Sheet系。


## 所見（Stage 1）

- 24本すべての外部LoRAが pi-H3 DWD 経路でロード・生成成功（1本は初回XPU DEVICE_LOST→再起動後成功）。`LoraLoaderModelOnly` を pi-H3 アダプタの**後に**挿すことで1本あたりの切替時間を165秒→63〜165秒に短縮。

- スタイル系は画像統計でも分離: anime2d/ sketch は高輝度・高エッジ、horror80s は低輝度、horror20s は彩度0.036（白黒）、monet は中輝度・高エッジ、claymation は高彩度。

- 360 Orbit LoRA: 正方形768×768入力（center crop、first=last同画像）で再検証し、diff平均 **0.26→17.08**、first-last PSNR base41.55 / LoRA35.8、入力とのPSNR base33.15/33.87、LoRA29.57/28.55 を確認（`expr_s1_l_360_orbit_sq_{base,lora}_00001_.mp4`）。旧非正方形の比較でも diff 3.26→19.30。

- Anti-Burn / Motion Repair: 5秒単区間ではdiff・音声に大きな差は出ず（base 18.71 vs 18.58〜19.06）。30.5秒チェーンのD（25〜30.5秒位置）比較でも、base vs Anti-Burn 0.5/0.6 はlast10 lap 331.3/333.4/429.1、彩度0.404/0.408/0.411で明確な焼け低減は未確認（0.6は高周波・彩度やや増）。

- 標準経路（res_multistep/simple＋VAEデコード）: LightX2V 4step wall160.8s/denoise70.5s、8step 242.8s/140.8s、larry 6step 167.3s/105.4s、rzgar 4step 136.6s/70.3s。pi-H3 2step（42〜46秒）より遅いが、外部LoRA互換のフォールバックとして機能。8stepは音声mean -19.2dBと4step(-35.8dB)より強い。

- Style TransferはRef2VA専用のためStage1のT2Vテストはロード確認のみ（統計変化も小さい）。本検証はStage2で行う。

