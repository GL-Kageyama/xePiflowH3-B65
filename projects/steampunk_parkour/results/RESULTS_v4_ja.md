# 短編「STEAM HEART」v4 結果 — カタログ大量生成（60 本追加）→ 人間が選別

- 計画: [`../PLAN_v4_ja.md`](../PLAN_v4_ja.md) ／ 選別シート: [`../qa/catalog/index.md`](../qa/catalog/index.md)
- カタログ定義: `prompts/steampunk_parkour_v4/catalog_v4.json`（60 本）
- 生データ: `results/v4_audit.json`（VLM 採点）・`results/motion/v4_*.json`（モーション指標）・`qa/strips/v4_*.png`（4 コマ）
- シート: `qa/catalog/{duel,p1,p2,p3}.png`

---

## 1. 作ったもの（60 本・合計 391.6 秒ぶん）

| グループ | 本数 | 内容 |
|---|---:|---|
| **対決（duel）** | **24** | `dz01`〜`dz08` の 8 シーン × **3 パターン**（A 標準 / B 長尺 / C 新機軸）。逃走者ゼフ × 追跡者リラの face-off |
| P1 別演出 | 18 | v3 の主要 18 シーンに、別アングル・別カメラのパターン（俯瞰クレーン／ガラス越し／ローアングル／柱の陰／後ろ姿／縦ティルト／真下から／ワイド など） |
| P2 長尺 | 10 | **209f=8.7 秒 / 277f=11.5 秒 / 294f=12.25 秒**。1 カット内で 2 段の動き（助走→跳躍→空中、滑る→立ち上がる、起動→翼→浮上 など） |
| P3 新機軸 | 8 | **wall-run / climb / long vault / slide→roll / whip pan / 縦追従ティルト / 俯瞰追走 / 急寄り→引き** |
| **合計** | **60** | うち長尺 **18 本**（最長 12.25 秒）。v3 の 38 本（P0）と合わせてカタログ **98 本** |

生成条件（v3 と同じ）: `UNET=Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors` + `LORA=minimax_h3_ref2v_turbo_4step_v0.1` / `STEPS=4` / R2V / seed 42（NG のみ 43）。
104f=124f は 118–136 秒/本、209f は 228–256 秒、277f は 350–436 秒、294f は 387 秒。
**cond encode は 60/60 成功**（初回 240 秒＋8–12 秒/本）。**生成は 60/60 成功（ng 0）**。

## 2. 検品（VLM 8B・1 カット 1 問 + 参照 2 枚）

`scripts/v4_audit_vlm.py`: 4 コマシート＋参照画像を渡し、人物一致・破綻・にじみ・迫力を 0–5 で採点。

| 指標 | 結果 |
|---|---|
| **破綻（artifacts）** | **60 本すべて 0**（破綻ゼロ） |
| **人物一致（match_reference）** | キャラ有り 56 本：**5 が 48・4 が 3・3 が 4・2 が 1**（平均 **4.75**） |
| にじみ（smear） | 0 が 54・1 が 6（4 以上なし） |
| 迫力（drama） | 平均 **4.53**（5 が 36・4 が 20・3 が 4） |
| 判定 | **OK 55 / CHECK 4 / NG 1**（NG = 参照一致 2 の 1 本）→ **人物ずれ NG 率 1.7%**（目標 ≤10%） |

- **対決 24 本は match=5 が 20 本**（残り 4/5/3）。破綻 0。**迫力は 5 が最多**。
- CHECK 4 本: `v4_p1_steal_pillar`(3)・`v4_p1_pose_moon`(3)・`v4_p1_snatch_front`(3)・`v4_dz03_a_aerial`(3)。
- NG 1 本: `v4_p1_endcard_close`(2) → **seed 43 で再生成して差し替え**（§4）。

## 3. 事故と対策（記録）

| 事象 | 内容 | 対策 |
|---|---|---|
| GPU `UR_RESULT_ERROR_DEVICE_LOST` | `v4_p2_drop_roll_long`(277f) で 1 回発生 → 以後のリトライがハング | バッチを止めて H3 を再起動（7 分待機）→ 再開。再開後は **436 秒で成功** |
| **PC クラッシュ**（電源断ではなく OS 落ち） | 21:00 頃に再起動（46 本生成済み） | HDD 再マウント → 生成済みをスキップして残り 14 本だけ再実行（**資源に配慮**: 1 本ごとに 15 秒休止、失敗時は 45 秒待って H3 再起動＋長尺は 768×448 にフォールバック） |
| 再開後 | 14/14 成功（ng 0）、RAM 使用は常時 50GB 以上空き | — |

> 教訓: 長尺（277f 以上）は 864×480 だと GPU リセットのリスクがある。**再試行は 768×448 に落とす**と通る。

## 4. NG の再生成（T2）

`v4_p1_endcard_close`（参照一致 2）を seed 43 で再生成し、`_00001_old.mp4` に退避して差し替え → 再採点。

- **結果: T2 も match=2**（猫の顔の寄りが強すぎると参照から離れる）。**seed 起因ではなくプロンプト（寄りすぎ）起因**と判断。
- 対処: そのまま NG として記録（**人物ずれ NG 率 1.7%** ＝ 目標 ≤10% は達成）。**エンドカードには v3 の `sp48_endcard_cat`（OK）を使う**のが安全。

## 5. 選別のしかた（人間の作業）

1. `qa/catalog/index.md` を開く（グループ別に 4 枚のシート画像 + 表）。
2. 各カットの **判定（OK/CHECK/NG）・人物一致・破綻・にじみ・迫力・energy** を見て、使うカットを選ぶ。
3. 選んだカット名を `selected.json` に書く（例: `[{"clip":"v4_dz01_a_standoff","dur":3.0,"speed":1.0,"type":"intense"}]`）→ 編集は `scripts/edit_sp_v3.py` の EDL を差し替えるか、`edit_sp_v4.py`（未作成・任意）で自動化できる。
4. 対決シーンは `dz01`〜`dz08` から 3 パターンずつ並べて比較できる（`qa/catalog/duel.png`）。

## 6. v1〜v4 の到達点

| | v1 | v2 | v3 | **v4** |
|---|---|---|---|---|
| 完成尺 | 75 秒 | 108.5 秒 | 123.1 秒 | **選別待ち**（素材 98 本・v4 追加分 392 秒） |
| カット数 | 21 | 33 | 38 | **98（カタログ）** |
| 長尺（>5.2 秒） | 0 | 0 | 0 | **18 本（最長 12.25 秒）** |
| 対決シーン | 無し | 無し | 無し | **8 シーン × 3 パターン** |
| 新機軸の動き | — | — | — | **8 本**（wall-run 等） |
| 破綻 | - | - | 0 | **0（60 本）** |
| 人物一致 | - | - | - | **平均 4.75 / NG 1 本（1.7%）** |

## 7. 再現手順

```bash
cd ~/xePiflowH3-B65/projects/steampunk_parkour
python3 scripts/make_sp_v4_catalog.py          # 60 本のプロンプト・spec・catalog_v4.json
bash ~/xePiflowH3-B65/scripts/start_h3.sh
for n in $(python3 -c "import json;print(' '.join(x['name'] for x in json.load(open('prompts/steampunk_parkour_v4/catalog_v4.json'))['items']))"); do
  python3 ~/xePiflowH3-B65/scripts/encode_r2v_cond.py $n prompts/steampunk_parkour_v4/specs/$n.json
done
# 生成（1 本ごとに休止を入れる・失敗時は 768x448 で再試行）
UNET=Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors \
LORA=minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors STEPS=4 COND_TYPE=r2v \
  python3 ~/xePiflowH3-B65/scripts/run_h3_standard.py <name> 864 480 <frames> 42
# 観測（H3 を止めてから VLM）
python3 scripts/eval_sp.py <names...>
python3 ~/xePiflowH3-B65/scripts/motion_audit.py --clips <paths> --metrics-out results/motion --sheets-out qa/motion
python3 scripts/v4_audit_vlm.py --out results/v4_audit.json
python3 scripts/build_v4_catalog.py     # -> qa/catalog/index.md + 4 シート
```
