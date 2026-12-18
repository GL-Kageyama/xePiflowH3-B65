# MiniMax H3 の最大出力尺「15秒」の調査（2026-12-17）

## 結論
- **「最大15秒」は事実（裏付けあり）**。公式発表・Hugging Faceモデルカード・MiniMax APIドキュメント・ComfyUI公式ドキュメント・日本語報道記事のすべてで一致。
- ただし「最大15秒」は**1クリップあたりの上限**であり、モデル/提供形態により範囲が異なる（API: 4–15秒または5–15秒、ローカルComfyUIは約5〜15秒が訓練範囲）。
- 15秒を超える生成は公式仕様では想定外（クリップ連結など別手段が必要）。

## 根拠（一次情報）
1. **MiniMax公式ブログ（2026-07-31発表）**
   - https://www.minimax.io/blog/minimax-h3
   - 原文: "generating video with native stereo sound, **up to 15 seconds at 2K resolution**."
   - "We offer 2K resolution by default."（2Kはホスト型サービス前提の記述）
2. **Hugging Face モデルカード（オープンウェイト）**
   - https://huggingface.co/MiniMaxAI/MiniMax-H3
   - 原文: "generate video with native stereo audio at resolutions up to 2K and **durations of up to 15 seconds**."
   - 入出力仕様表: **`Output duration | 4–15 seconds`**
3. **MiniMax APIドキュメント（Video Generation V2）**
   - https://platform.minimax.io/docs/api-reference/video-generation-v2-create
   - モデル別: `MiniMax-H3` = **4–15s**、`MiniMax-H3-Max` / `MiniMax-H3-Max-Turbo` = **5–15s**、`MiniMax-H3-MG` / `MiniMax-H3-NC` = **4–15s**
   - 出力解像度は最大2K（モデルにより480P/768P/1080P/2Kの対応が異なる）
4. **ComfyUI公式ドキュメント（日本語）**
   - https://docs.comfy.org/ja/tutorials/video/minimax
   - 原文: 「オープンウェイトは約 100 万ピクセル（短辺 768px）、24fps、**最長約 15 秒**が目安です。**2K はホスト型サービスの出力**で、ComfyUI では別途アップスケールが必要です。」

## ネット記事の実在確認（第三者記事）
- **GIGAZINE**（2026-08-03 10:56）
  - URL: https://gigazine.net/news/20260803-minimax-h3-video-generation-ai/
  - タイトル: 「動画生成AI「MiniMax H3」が登場、世界2位の実力でオープンモデルとして公開予定」
  - 本文原文: 「MiniMax H3は**最大15秒の音声付き動画**を生成可能」「動画の解像度は768pもしくは2Kで、**最大15秒**の動画を生成できます」
  - 公式ブログ・ComfyUIのツイート（"Up to 2K, 5-15s at 24 FPS"）を引用しており、情報源は公式発表
- 他にも日本語記事が複数存在（Bing News検索で確認）: note（例: 「【VRAM 12GB】動画生成AI「MiniMax H3」でキャラLoRAを作成する完全ガイド」）、techno-edge（「生成AIウィークリー」）、news.dellows.jp 等。
- → **「最大15秒」と書いたネット記事は実在する**（少なくともGIGAZINE記事を実URLで確認済み）。内容は公式発表の引用であり、誇張・誤報ではない。

## ローカル実装（xePiflowH3 / ComfyUI 0.47）での上限
- `comfy_extras/nodes_minimax_h3.py` の `EmptyMiniMaxH3LatentAV`:
  - 説明: "Duration snaps to the model's **17k+5 frame grid at 24 fps**."
  - `length` tooltip: "Frame count at 24 fps, snapped up to the model's 17k+5 grid (**124 = ~5s; trained range is ~124-362, longer is untested**)"
  - つまり **訓練範囲の上限は 362 frames**（17×21+5）＝ **15.08秒 @24fps**
  - 124 frames = 5.17秒（現在のワークフロー既定値）
- カスタムノード `H3CondLoad`（`h3_cond_cache.py`）の `length`: min 5 / max 3600（モデル側で17k+5グリッドにスナップ）
- **15秒を狙う場合の指定値: `length = 362` frames**（864×480・24fps）。`scripts/run_pih3.py` / `scripts/gen_h3.sh` の FRAMES 引数に 362 を渡せる。条件付けキャッシュはプロンプトのみ依存するため、**既存condキャッシュをそのまま利用可能**。
- 注意: 362 frames は未検証領域（"longer is untested"）。VRAM・時間増加・品質劣化の可能性があるため、次段階で実測が必要。

## 次の実験候補（尺の延長）
1. `scripts/gen_h3.sh long15 864 480 362 42` で 15秒生成を実測（VRAM/時間/成功可否/音声長）
2. 中間の 209 frames（17×12+5 ≒ 8.7秒）、276 frames（17×16+5 ≒ 11.5秒）でスケーリング確認
3. 重い場合: 解像度を下げる（768×432 など）/ 4step adapter 比較 / 264 frames からの段階テスト
4. 15秒超: ComfyUIは「クリップの連結」で対応可能（1クリップ上限は15秒）
