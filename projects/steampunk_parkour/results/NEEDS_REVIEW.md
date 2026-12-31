# 人間の確認待ち（NEEDS_REVIEW）

2027-01-01 の自律実行で、AI 側では判定しきれなかった項目。**上から順に確認**をお願いします。

## 1. 台詞 4 本の聴取（最重要）

| 素材 | 台本 | whisper-small の文字起こし | 類似度 | 音声ファイル |
|---|---|---|---|---|
| `sp02_dr_angry` | 泥棒め！わしの子を返せーっ！ | 2号目! わしのココをかえせ! | 0.42 | `$XEPI_ROOT/ComfyUI/output/pih3/sp02_dr_angry_00001_.mp4` |
| `sp03_lyra_rise` | 発見。盗人サン、追跡します。 | 発見 相忍さん 追跡します | 0.64 | 同 `sp03_lyra_rise_00001_.mp4` |
| `sp04_zeff_run` | 悪いな、博士。借りるだけさ！ | 悪いな、ほかせ、カリルだけさ! | 0.41 | 同 `sp04_zeff_run_00001_.mp4` |
| `sp15_slip` | ……見なかったことにしてくれ。 | 見なかったことにしてくれ | **1.00** | 同 `sp15_slip_00001_.mp4` |

- 判定：**聞き取れる＋口が合う**なら現状で確定。**NG** なら台詞なし版に差し替え（`scripts/make_sp_prompts.py` の prompt から台詞を除いて再 encode → 10 秒/本で作り直し可能）。
- 目安：`ffmpeg -ss 1 -t 4 -i <mp4> -vn /tmp/x.wav` で切り出して再生。

## 2. 絵の目視（AI は VLM 採点のみ）

- `qa/SP_contact_sheet.png`（20 カット × 4 フレーム）と `qa/strips/*.png` を目視。
- 特に見てほしいカット（VLM の appeal が 4 で相対的に低め / 挑戦枠）：
  - `sp14_pose`（A=3/5・決めポーズ・orb の形）
  - `sp08_balance`（"Minor style drift" と VLM メモ）
  - `sp11_wallkick_leap`（輝度 std 32.8＝やや暗い）
  - `sp12_drop`（同 36.6）
  - `sp13_roll`（前転・手足の崩れは VLM では検出されず）
- 代替カットは cond 済みで未生成：`sp24_orb_only` / `sp25_land_crouch` / `sp26_pose_noheart`（1 本 2 分で作れる）。

## 3. 音・タイトル

- BGM なし。環境音のみ（H3 同時生成）。音量バランス未調整。
- タイトルは `drawtext` の「STEAM HEART」（0.5〜3.8 秒）。ロゴ化・エンドカードは未制作。

## 4. 任意の改善候補

- 継続カット（#5→#6 / #10→#11 / #12→#13）を **I2V 継続**に変更（09/10 検証で PSNR 28–31dB）
- 任意カット追加：`sp31`（climb：パルクール 6 技コンプリート）、`sp18`（ステームハート導入 4 秒）、`sp21`（ゼフ⑤猫にエサ＝伏線 5 秒）、`sp20`（カンテラ⑤去っていく）
- タイトル尺・BGM 込みの再編集（EDL は `results/edit/cuts.md`）
