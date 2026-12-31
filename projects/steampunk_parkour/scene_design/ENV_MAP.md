# scene_design — 環境参照と命名対応（ENV_MAP）

世界観の正本は `../draft/スチームパンクパルクール/世界観イメージ/README.md`（v2「スチームヴェイル」）。
`assets/` に置いた環境画像の対応と、使うカットの一覧。

| assets のファイル | 元画像 | サイズ | 主な使用カット |
|---|---|---|---|
| `env_city_panorama.png` | W1 月明かりに浮かぶ蒸気都市 | 1672×941 | 遠景（未使用・拡張用） |
| `env_course_panorama.png` | W2 月夜の蒸気都市ルーフトップ眺景 | 1916×821 | #4, #5, #9, #13, #15, #16, #19(#5b), #30(#9b), #9, #12 補助 |
| `env_night_sky.png` | W4 輝く満月と幻想的な夜空 | 1672×941 | #1, #3, #14, #19(#5b) |
| `env_roof_lab.png` | W5 月夜の天空スチーム工房 | 1672×941 | #2（博士の屋上ラボ前） |
| `env_steam_sea_street.png` | W6 蒸気に包まれた月夜の街路 | 1672×941 | 拡張用 |
| `env_vapor_lamp.png` | W7 蒸気ランプ設計図 | 1536×1024 | 拡張用 |
| `env_detail_railing.png` | W3 パネル0（IRON RAILING） | 469×363 | #6, #18 |
| `env_detail_steam_pipe.png` | W3 パネル1（STEAM PIPE） | 468×363 | #7 |
| `env_detail_iron_beam.png` | W3 パネル2（IRON BEAM） | 484×363 | #8 |
| `env_detail_brick_wall.png` | W3 パネル3（BRICK WALL） | 469×404 | #10, #11 |
| `env_detail_chimney.png` | W3 パネル4（CHIMNEY） | 468×404 | #12 |
| `env_detail_copper_roof.png` | W3 パネル5（COPPER ROOF） | 484×404 | #17 |
| `kv_steamheart.png` | 作品イメージ 蒸気都市の月夜大冒険 | 1672×941 | I2V・集合（未使用） |

## キャラ参照

| ファイル | 由来 | サイズ | VLM 検査 |
|---|---|---|---|
| `ref_dr_full.png` / `ref_dr_face.png` | 01_パフィントン博士 キャラクターシート（hero／FACE パネル） | 473×955 / 438×456 | clean |
| `ref_zeff_full.png` / `ref_zeff_face.png` | 02_ゼフ デザインシート | 376×989 / 407×440 | clean |
| `ref_lyra_full.png` / `ref_lyra_face.png` | 03_リラ 設定画 | 502×975 / 432×461 | clean |
| `ref_candela_full.png` / `ref_candela_face.png` | 04_カンテラ キャラクターシート | 441×928 / 407×461 | clean |
| `ref_heart_full.png` | 05_ステームハート コンセプトシート | 496×826 | clean |

## W3 パネルの切り出し座標（正規化）

`x = [(0.02,0.325), (0.34,0.645), (0.66,0.975)]`、`y(上段) = (0.075,0.405)`、`y(下段) = (0.50,0.895)`。
上が `0.05` だと W3 の見出し「ROOF TOP ELEMENTS」が入り、下を `0.44` にすると各パネルのラベルが入るため、この値で確定（`scripts/build_sp_storyboard.py` も同じ値）。

## タイトル文字の消去

キャラシートの見出し（"ZEFF" 等）は、切り出し前に**灰色文字だけを背景色で塗る**処理で除去した（`sat<32 かつ 28<lum<150` を 2px 膨張して塗る）。
