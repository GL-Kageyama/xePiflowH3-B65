# 過去・現行 参照候補ランキング

- 対象: 28カット・重複除去94枚（`/tmp/cuts_before_*` の過去生成＋現行 `assets/cuts`）
- 評価: Qwen3-VL-4B-Instruct（`results/ref_candidate_eval.json`、`scripts/evaluate_ref_candidates.py`）
- スコア: 必須キャラ +15/欠落 -25、必須アクション +10/欠落 -6、整合性ペナルティ（extra_people, 年齢, 髪, 色, 単数等）、caption補正
- 現行採用は current_role=main/extra で表示。過去候補は provenance（バックアップ元・manifest・seed）を記録

## S1-C1（候補2枚）

- 現行 main: 17 / 現行 extra: — / 最高: 17（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 17 | main | 6ad7ff434a | cuts_before_pass10 | 14001 | whale (欠:—) | — (欠:—) | — | This is a whimsical, watercolor-style illustration depicting a surreal and joyful scene. T |
| 2 | -23 | — | 94a740bf9d | cuts_before_charpass | — | — (欠:whale) | — (欠:—) | — | This is a vibrant, whimsical watercolor illustration depicting a fantastical scene where a |

## S1-C2（候補4枚）

- 現行 main: 26 / 現行 extra: -48 / 最高: 26（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 26 | main | 0b4a8e149d | cuts_before_pass10 | 9202 | girl,whale (欠:—) | — (欠:eye_closeup) | — | This is a whimsical, dreamlike illustration rendered in a soft, watercolor style, evoking  |
| 2 | -14 | — | e3405d1884 | cuts_before_pass16 | 46001 | girl (欠:whale) | — (欠:eye_closeup) | — | This is a soft, watercolor-style illustration depicting a tender, whimsical moment between |
| 3 | -32 | — | c5e9c020a2 | cuts_before_pass17 | 48001 | girl (欠:whale) | — (欠:eye_closeup) | girl_adult=Yes, any_teen_adult=Yes | This is a soft, dreamy watercolor illustration featuring a young girl in profile, gazing u |
| 4 | -48 | extra | 9a8ce78643 | cuts | — | — (欠:girl,whale) | eye_closeup (欠:—) | girl_adult=Yes | This is a delicate, close-up illustration in a soft watercolor style, focusing on a single |

## S10-C1（候補3枚）

- 現行 main: -80 / 現行 extra: -18 / 最高: -18（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -18 | extra | 546416966f | cuts_before_pass10 | 21008 | girl,boy (欠:dragon,whale) | — (欠:—) | — | This is a charming, watercolor-style illustration depicting two children on a hilltop unde |
| 2 | -80 | main | e9f733b208 | cuts_before_pass10 | 11021 | whale (欠:girl,boy,dragon) | — (欠:—) | boy_adult=Yes, any_teen_adult=Yes, rainbow_body=No | This is a dreamy, whimsical illustration rendered in a soft, watercolor style, evoking a s |
| 3 | -98 | — | 47790bbef0 | cuts_before_charpass | — | — (欠:girl,boy,dragon,whale) | — (欠:—) | — | This is a whimsical, watercolor-style illustration featuring a joyful and playful scene ce |

## S10-C2（候補2枚）

- 現行 main: 7 / 現行 extra: — / 最高: 7（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 7 | main | 0b73519c59 | cuts_before_pass10 | 12022 | girl,boy (欠:dragon) | — (欠:—) | — | This is a vibrant, watercolor-style illustration capturing a moment of pure joy and friend |
| 2 | -41 | — | c4b8e805e5 | cuts_before_charpass | — | boy (欠:girl,dragon) | — (欠:—) | bad_accessory=Yes | This is a vibrant, watercolor-style illustration capturing a cheerful, sunlit moment betwe |

## S10-C3（候補1枚）

- 現行 main: 17 / 現行 extra: — / 最高: 17（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 17 | main | 5d898aeba7 | cuts_before_pass10 | 7023 | whale (欠:—) | — (欠:—) | — | This is a whimsical, watercolor-style illustration featuring a fantastical marine creature |

## S11-C1（候補5枚）

- 現行 main: -18 / 現行 extra: -18 / 最高: -18（/tmp/cuts_before_loop6）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -18 | — | f4f7b4ba51 | cuts_before_loop6 | — | girl,boy (欠:dragon,whale) | — (欠:—) | — | This is a gentle, watercolor-style illustration depicting a serene, idyllic moment between |
| 2 | -18 | main | 26b8f364f2 | cuts_before_pass10 | 16024 | girl,boy (欠:dragon,whale) | — (欠:—) | — | This is a soft, dreamy watercolor illustration depicting a tender, nostalgic moment betwee |
| 3 | -18 | — | 05f7d70558 | cuts_before_pass8 | 21009 | girl,boy (欠:dragon,whale) | — (欠:—) | — | This is a serene, dreamlike watercolor illustration depicting two children standing on a g |
| 4 | -18 | extra | bbae1665a7 | cuts_before_pass10 | 25009 | girl,boy (欠:dragon,whale) | — (欠:—) | — | This is a gentle, watercolor illustration depicting two children walking together on a sun |
| 5 | -26 | — | 59b3f42a75 | cuts_before_charpass | — | girl,boy (欠:dragon,whale) | — (欠:—) | girl_wings=Yes | This is a vibrant, whimsical watercolor illustration depicting a magical, outdoor scene fi |

## S11-C2（候補3枚）

- 現行 main: -73 / 現行 extra: — / 最高: -73（/tmp/cuts_before_charpass）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -73 | — | 700eece10f | cuts_before_charpass | — | — (欠:girl,boy,dragon) | — (欠:—) | — | This is a whimsical, dreamlike illustration rendered in a soft, watercolor style. The scen |
| 2 | -73 | main | a0a9848fc3 | cuts_before_pass10 | 11025 | — (欠:girl,boy,dragon) | — (欠:—) | — | This is a soft, dreamy, and ethereal illustration of a sky filled with clouds and a faint  |
| 3 | -73 | — | ee2c9b084d | cuts_before_pass16 | 46018 | — (欠:girl,boy,dragon) | — (欠:—) | — | This is a soft, dreamy, and ethereal illustration of a sky scene, rendered in a gentle wat |

## S12-C1（候補4枚）

- 現行 main: -75 / 現行 extra: -59 / 最高: -43（/tmp/cuts_before_pass8）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -43 | — | b00d9c5666 | cuts_before_pass8 | 21010 | — (欠:girl,boy,dragon) | single_drop,hand_child,drop_rainbow (欠:—) | — | This is a soft, dreamlike illustration rendered in a gentle watercolor style, evoking a se |
| 2 | -59 | extra | c4992437aa | cuts_before_pass10 | 29011 | — (欠:girl,boy,dragon) | hand_child,drop_rainbow (欠:single_drop) | — | This is a delicate, watercolor illustration of a human hand holding a soap bubble, rendere |
| 3 | -75 | — | e1cbd5fc4e | cuts_before_charpass | — | — (欠:girl,boy,dragon) | drop_rainbow (欠:single_drop,hand_child) | — | This is a delicate, watercolor-style illustration centered on a moment of gentle interacti |
| 4 | -75 | main | bac4fcd37d | cuts_before_pass10 | 11026 | — (欠:girl,boy,dragon) | hand_child (欠:single_drop,drop_rainbow) | — | This is a delicate, watercolor-style illustration centered on a moment of gentle interacti |

## S12-C2（候補4枚）

- 現行 main: 7 / 現行 extra: — / 最高: 7（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 7 | main | 2c4af17d2d | cuts_before_pass10 | 11027 | girl,boy (欠:dragon) | — (欠:—) | — | This is a charming, watercolor-style illustration depicting two children sharing a quiet,  |
| 2 | 7 | — | 5c92f1f6e5 | cuts_before_pass14 | 41017 | girl,boy (欠:dragon) | — (欠:—) | — | This is a charming, watercolor-style illustration depicting a tender, innocent moment betw |
| 3 | -33 | — | 39fbcbd0c7 | cuts_before_pass16 | 46020 | girl (欠:boy,dragon) | — (欠:—) | — | This is a charming, watercolor-style illustration of a young girl in a serene, natural set |
| 4 | -44 | — | d73cdfec2b | cuts_before_charpass | — | girl (欠:boy,dragon) | — (欠:—) | boy_adult=Yes, caption_age_words=True | This is a tender, watercolor-style illustration depicting a heartwarming interaction betwe |

## S12-C3（候補4枚）

- 現行 main: -59 / 現行 extra: — / 最高: -59（/tmp/cuts_before_charpass）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -59 | — | 01880b2b19 | cuts_before_charpass | — | — (欠:girl,boy,dragon) | hand_child,drop_rainbow (欠:single_drop) | — | This is a delicate, watercolor-style illustration centered on a single, large, teardrop-sh |
| 2 | -59 | main | 94e0252652 | cuts_before_pass10 | 11028 | — (欠:girl,boy,dragon) | hand_child,drop_rainbow (欠:single_drop) | — | This is a soft, dreamy illustration rendered in a gentle watercolor style, evoking a sense |
| 3 | -59 | — | 9464dd90e6 | cuts_before_pass10 | 29012 | — (欠:girl,boy,dragon) | hand_child,drop_rainbow (欠:single_drop) | — | This is a delicate, watercolor-style illustration centered on a single, gentle action. **M |
| 4 | -91 | — | ddef8c6c93 | cuts_before_pass8 | 21011 | — (欠:girl,boy,dragon) | — (欠:single_drop,hand_child,drop_rainbow) | — | This is a soft, dreamy watercolor illustration that evokes a sense of tranquility and gent |

## S2-C1（候補4枚）

- 現行 main: -8 / 現行 extra: 2 / 最高: 2（/tmp/cuts_before_charpass）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 2 | — | c563c6cc4b | cuts_before_charpass | — | girl (欠:whale) | reaching_water (欠:—) | — | This is a charming, watercolor-style illustration depicting a young girl interacting with  |
| 2 | 2 | — | 22f4747caf | cuts_before_pass12 | 33001 | girl (欠:whale) | reaching_water (欠:—) | — | This is a gentle, watercolor-style illustration depicting a young girl in a serene, sunlit |
| 3 | 2 | extra | fea5cea855 | cuts_before_pass13 | 35001 | girl (欠:whale) | reaching_water (欠:—) | — | This is a gentle, watercolor-style illustration depicting a young girl interacting with wa |
| 4 | -8 | main | efbb4f09f5 | cuts_before_pass10 | 12003 | girl (欠:whale) | reaching_water (欠:—) | extra_people=Yes | This is a soft, watercolor-style illustration depicting a tender, innocent moment. **Main  |

## S2-C2（候補5枚）

- 現行 main: -44 / 現行 extra: — / 最高: -44（/tmp/cuts_before_charpass）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -44 | — | 33b6fd136e | cuts_before_charpass | — | — (欠:girl,whale) | puddle_reflection (欠:whale_tail_visible) | — | This is a dreamy, ethereal illustration rendered in a soft, watercolor style, evoking a se |
| 2 | -44 | main | 55fd9280b6 | cuts_before_pass10 | 13004 | — (欠:girl,whale) | puddle_reflection (欠:whale_tail_visible) | — | This is a serene, tranquil landscape painting rendered in a soft, watercolor style. The im |
| 3 | -44 | — | b626f06c9f | cuts_before_pass8 | 21001 | — (欠:girl,whale) | puddle_reflection (欠:whale_tail_visible) | — | This is a stylized, abstract watercolor painting that evokes a sense of tranquility, myste |
| 4 | -44 | — | bc22e3a9fd | cuts_before_pass10 | 29001 | — (欠:girl,whale) | puddle_reflection (欠:whale_tail_visible) | — | This is a delicate watercolor illustration centered on a single, dynamic water droplet. ** |
| 5 | -44 | — | 10c88dc525 | cuts_before_pass14 | 41002 | — (欠:girl,whale) | whale_tail_visible (欠:puddle_reflection) | — | This is a delicate, stylized illustration of a whale, rendered in a soft watercolor style  |

## S3-C1（候補3枚）

- 現行 main: -20 / 現行 extra: 36 / 最高: 42（/tmp/cuts_before_pass12）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 42 | — | 43597cf18e | cuts_before_pass12 | 33003 | girl,boy (欠:—) | boy_running (欠:—) | — | This is a charming, watercolor-style illustration capturing a moment of joyful, carefree m |
| 2 | 36 | extra | 0c12df67f9 | cuts_before_pass13 | 35003 | girl,boy (欠:—) | boy_running (欠:—) | girl_long_hair=Yes | This is a charming, watercolor-style illustration capturing a moment of pure, carefree joy |
| 3 | -20 | main | e34d55b6a0 | cuts_before_pass10 | 6005 | boy (欠:girl) | — (欠:boy_running) | girl_long_hair=Yes | This is a beautifully rendered, watercolor-style illustration depicting a serene, sunlit s |

## S3-C2（候補5枚）

- 現行 main: -39 / 現行 extra: -23 / 最高: 1（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 1 | — | fca2e8e165 | cuts_before_pass10 | 29002 | girl,boy (欠:whale) | — (欠:boy_pointing) | — | This is a vibrant, watercolor-style illustration depicting two young children in a sunlit, |
| 2 | -5 | — | 14ead1e0ca | cuts_before_loop6 | — | girl,boy (欠:whale) | — (欠:boy_pointing) | girl_long_hair=Yes | This is a charming, watercolor-style illustration depicting a tender, quiet moment between |
| 3 | -23 | extra | 51cca6b247 | cuts | — | boy (欠:girl,whale) | boy_pointing (欠:—) | — | This is a gentle, watercolor-style illustration of a young boy standing on a small mound o |
| 4 | -39 | main | f4ff8ea47b | cuts_before_pass10 | 16006 | boy (欠:girl,whale) | — (欠:boy_pointing) | — | This is a charming, watercolor-style illustration depicting two children in a sunlit, narr |
| 5 | -68 | — | f276996543 | cuts_before_charpass | — | boy (欠:girl,whale) | boy_pointing (欠:—) | extra_people=Yes, girl_long_hair=Yes, boy_adult=Yes, girl_adult=Yes, any_teen_adult=Yes, caption_age_words=True | This is a vibrant, watercolor-style illustration depicting a cheerful, sunlit street scene |

## S4-C1（候補3枚）

- 現行 main: 1 / 現行 extra: — / 最高: 17（/tmp/cuts_before_pass12）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 17 | — | f6627549bd | cuts_before_pass12 | 33005 | girl,boy (欠:whale) | children_running (欠:—) | — | This is a charming, watercolor-style illustration depicting a sunlit, nostalgic street sce |
| 2 | 7 | — | d1bcb187b6 | cuts_before_charpass | — | girl,boy (欠:whale) | children_running (欠:—) | bad_accessory=Yes | This is a vibrant, cheerful illustration in a cartoon or anime style, capturing a moment o |
| 3 | 1 | main | 3ce7165066 | cuts_before_pass10 | 12007 | girl,boy (欠:whale) | — (欠:children_running) | — | This is a warm, nostalgic, and charming watercolor-style illustration depicting two childr |

## S4-C2（候補2枚）

- 現行 main: -33 / 現行 extra: -57 / 最高: -33（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -33 | main | 16042c3586 | cuts_before_pass10 | 9008 | whale (欠:girl,boy) | — (欠:—) | — | This is a vibrant, whimsical watercolor illustration of a fantastical whale soaring throug |
| 2 | -57 | extra | 085163c67e | cuts_before_pass10 | 19002 | boy (欠:girl,whale) | — (欠:—) | girl_long_hair=Yes, boy_adult=Yes, girl_adult=Yes | This is a serene, watercolor-style illustration depicting a tranquil moment between two ch |

## S5-C1（候補1枚）

- 現行 main: 14 / 現行 extra: — / 最高: 14（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 14 | main | 569c6c2dd0 | cuts_before_pass10 | 9309 | girl,boy (欠:—) | — (欠:—) | boy_adult=Yes, girl_adult=Yes | This is a vibrant, watercolor-style illustration capturing a moment of youthful joy and fr |

## S5-C2（候補3枚）

- 現行 main: 42 / 現行 extra: 42 / 最高: 42（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 42 | main | 6bbded176f | cuts_before_pass10 | 11010 | girl,boy (欠:—) | looking_up (欠:—) | — | This is a charming, watercolor-style illustration depicting two children walking together  |
| 2 | 42 | extra | 04b254ca11 | cuts_before_pass12 | 33007 | girl,boy (欠:—) | looking_up (欠:—) | — | This is a charming, watercolor-style illustration depicting a serene, idyllic moment betwe |
| 3 | 34 | — | 28f226ba98 | cuts_before_charpass | — | girl,boy (欠:—) | looking_up (欠:—) | bad_accessory=Yes | This is a beautifully rendered, whimsical illustration in a soft, watercolor-inspired styl |

## S6-C1（候補7枚）

- 現行 main: 25 / 現行 extra: -23 / 最高: 25（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 25 | main | 51759a22a7 | cuts_before_pass10 | 15011 | girl,boy,dragon (欠:—) | — (欠:dragon_peeking) | girl_wings=Yes, dragon_young=No, dragon_fullbody=No | This is a beautifully rendered watercolor illustration depicting a serene, magical moment  |
| 2 | -3 | — | 4a1a093c8f | cuts_before_charpass | — | girl,dragon (欠:boy) | — (欠:dragon_peeking) | dragon_young=No | This is a whimsical, watercolor-style illustration depicting a magical, airborne scene set |
| 3 | -23 | extra | 5d08899de0 | cuts | — | dragon (欠:girl,boy) | dragon_peeking (欠:—) | — | This is a delicate, watercolor illustration of a fantastical creature, rendered in a soft, |
| 4 | -39 | — | c91fc33c4e | cuts_before_pass8 | 19003 | dragon (欠:girl,boy) | — (欠:dragon_peeking) | — | This is a delicate, watercolor-style illustration of a small, fantastical dragon in a sere |
| 5 | -39 | — | b7bd4dcb62 | cuts_before_pass10 | 29004 | dragon (欠:girl,boy) | — (欠:dragon_peeking) | — | This is a delicate, whimsical watercolor illustration of a small, stylized dragon in a ser |
| 6 | -39 | — | ad2c0631ed | cuts_before_pass14 | 41008 | dragon (欠:girl,boy) | — (欠:dragon_peeking) | — | This is a delicate and serene watercolor illustration featuring a small, stylized dragon a |

## S6-C2（候補5枚）

- 現行 main: -58 / 現行 extra: -58 / 最高: -58（/tmp/cuts_before_loop6）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -58 | — | acc2fb4074 | cuts_before_loop6 | — | dragon (欠:girl,boy,whale) | — (欠:—) | — | This is a beautifully rendered watercolor illustration featuring a serene, ethereal scene  |
| 2 | -58 | main | dd498bde58 | cuts_before_pass10 | 16012 | dragon (欠:girl,boy,whale) | — (欠:—) | — | This is a beautifully rendered watercolor illustration of a fantastical creature soaring t |
| 3 | -58 | — | 5583461386 | cuts_before_pass8 | 21004 | dragon (欠:girl,boy,whale) | — (欠:—) | — | This is a delicate, watercolor illustration of a fantastical, winged creature soaring thro |
| 4 | -58 | extra | 73845ce991 | cuts_before_pass10 | 23004 | dragon (欠:girl,boy,whale) | — (欠:—) | — | This is a beautifully rendered watercolor illustration of a fantastical, dragon-like creat |
| 5 | -62 | — | d01acd7db5 | cuts_before_charpass | — | dragon (欠:girl,boy,whale) | — (欠:—) | dragon_young=No | This is a vibrant, stylized illustration of a majestic dragon soaring through a dreamy sky |

## S6-C3（候補3枚）

- 現行 main: -18 / 現行 extra: 22 / 最高: 22（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 22 | extra | 27ee4e86da | cuts_before_pass10 | 19005 | girl,boy,dragon (欠:whale) | — (欠:—) | — | This is a whimsical, watercolor-style illustration depicting a serene and magical moment b |
| 2 | -18 | main | 17699f1389 | cuts_before_pass10 | 16013 | girl,boy (欠:dragon,whale) | — (欠:—) | — | This is a charming, watercolor-style illustration depicting a tender, innocent moment betw |
| 3 | -24 | — | dbcb77ebca | cuts_before_charpass | — | girl,boy (欠:dragon,whale) | — (欠:—) | girl_long_hair=Yes | This is a vibrant, whimsical illustration rendered in a soft watercolor style, depicting a |

## S7-C1（候補3枚）

- 現行 main: -39 / 現行 extra: — / 最高: -39（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -39 | main | 2b4bd39e4d | cuts_before_pass10 | 17014 | dragon (欠:girl,boy) | — (欠:boy_pointing) | — | This is a watercolor illustration of a fantastical dragon soaring through the sky. **Main  |
| 2 | -43 | — | 85f57a2ace | cuts_before_charpass | — | dragon (欠:girl,boy) | — (欠:boy_pointing) | dragon_young=No | This is a beautifully rendered watercolor illustration of a majestic dragon soaring throug |
| 3 | -43 | — | 056ea95f83 | cuts_before_loop7 | — | dragon (欠:girl,boy) | — (欠:boy_pointing) | dragon_fullbody=No | This is a beautifully rendered watercolor illustration of a dragon soaring through the sky |

## S7-C2（候補5枚）

- 現行 main: -58 / 現行 extra: -58 / 最高: -58（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -58 | main | f651b3514f | cuts_before_pass10 | 16015 | whale (欠:girl,boy,dragon) | — (欠:—) | — | This is a whimsical, dreamlike illustration rendered in a soft watercolor style. The main  |
| 2 | -58 | — | 971e202cdf | cuts_before_pass8 | 19006 | dragon (欠:girl,boy,whale) | — (欠:—) | — | This is a beautifully rendered watercolor illustration of a majestic, ethereal dragon soar |
| 3 | -58 | extra | c19ce5deb8 | cuts_before_pass10 | 23006 | dragon (欠:girl,boy,whale) | — (欠:—) | — | This is a beautifully rendered watercolor illustration of a dragon soaring through a soft, |
| 4 | -64 | — | 2020bba9a8 | cuts_before_loop6 | — | whale (欠:girl,boy,dragon) | — (欠:—) | rainbow_body=No | This is a whimsical, dreamlike illustration rendered in a soft, watercolor style. The scen |
| 5 | -66 | — | 2de6a4ea6f | cuts_before_charpass | — | whale (欠:girl,boy,dragon) | — (欠:—) | multiple_whales=Yes | This is a whimsical, dreamlike illustration rendered in a soft, watercolor style, depictin |

## S8-C1（候補3枚）

- 現行 main: -58 / 現行 extra: 4 / 最高: 12（/tmp/cuts_before_charpass）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | 12 | — | 0db5546bed | cuts_before_charpass | — | girl,boy,dragon (欠:whale) | — (欠:—) | girl_long_hair=Yes, dragon_fullbody=No | This is a vibrant, whimsical illustration rendered in a soft, watercolor-style anime aesth |
| 2 | 4 | extra | 7687880c0a | cuts_before_pass10 | 19007 | girl,boy,dragon (欠:whale) | — (欠:—) | girl_long_hair=Yes, boy_adult=Yes, dragon_fullbody=No | This is a soft, dreamlike watercolor illustration depicting a serene and magical moment. * |
| 3 | -58 | main | 725152f60a | cuts_before_pass10 | 14016 | whale (欠:girl,boy,dragon) | — (欠:—) | — | This is a whimsical, dreamlike illustration rendered in a soft, watercolor style. The main |

## S8-C2（候補3枚）

- 現行 main: -86 / 現行 extra: -14 / 最高: -14（/tmp/cuts_before_pass14）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -14 | — | 26194b2d3e | cuts_before_pass14 | 41013 | girl,boy (欠:dragon,whale) | girl_hand_forward (欠:hand_reaching) | — | This is a charming, watercolor-style illustration depicting a joyful, playful moment betwe |
| 2 | -14 | extra | ce4f43593e | cuts_before_pass15 | 44013 | girl,boy (欠:dragon,whale) | girl_hand_forward (欠:hand_reaching) | — | This is a charming, watercolor-style illustration depicting two children enjoying a sunny  |
| 3 | -86 | main | e79cb1001b | cuts_before_pass10 | 6017 | — (欠:girl,boy,dragon,whale) | hand_reaching,girl_hand_forward (欠:—) | any_teen_adult=Yes | This is a soft, dreamlike watercolor illustration centered on a single, stylized human han |

## S9-C1（候補1枚）

- 現行 main: -58 / 現行 extra: — / 最高: -58（/tmp/cuts_before_pass10）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -58 | main | 6101a07ec3 | cuts_before_pass10 | 6018 | whale (欠:girl,boy,dragon) | — (欠:—) | — | This is a whimsical, dreamlike watercolor illustration featuring a fantastical scene where |

## S9-C2（候補3枚）

- 現行 main: -98 / 現行 extra: — / 最高: -58（/tmp/cuts_before_charpass）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -58 | — | cb3537c2df | cuts_before_charpass | — | whale (欠:girl,boy,dragon) | — (欠:—) | — | This is a whimsical, dreamlike illustration rendered in a soft, watercolor style. The main |
| 2 | -98 | main | 3b0ae3d3b8 | cuts_before_pass10 | 11019 | — (欠:girl,boy,dragon,whale) | — (欠:—) | — | This is a whimsical, dreamlike illustration rendered in a soft, watercolor-style aesthetic |
| 3 | -98 | — | 416f30b344 | cuts_before_pass16 | 46015 | — (欠:girl,boy,dragon,whale) | — (欠:—) | — | This is a whimsical, dreamlike illustration rendered in a soft, watercolor style. The main |

## S9-C3（候補3枚）

- 現行 main: -64 / 現行 extra: -48 / 最高: -48（/tmp/cuts_before_qwen_fix）

| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |
|---:|---:|---|---|---|---:|---|---|---|---|
| 1 | -48 | extra | 68950f066d | cuts_before_qwen_fix | 54017 | dragon (欠:girl,boy,whale) | dragon_on_ground (欠:—) | — | This is a vibrant, stylized illustration of a fantastical creature, rendered in a soft, wa |
| 2 | -64 | main | 913f76b883 | cuts_before_pass10 | 11020 | whale (欠:girl,boy,dragon) | — (欠:dragon_on_ground) | — | This is a whimsical, dreamlike watercolor illustration featuring a fantastical scene. **Ma |
| 3 | -104 | — | eff3f72204 | cuts_before_charpass | — | — (欠:girl,boy,dragon,whale) | — (欠:dragon_on_ground) | — | This is a whimsical, dreamlike illustration rendered in a soft, watercolor style. The scen |

