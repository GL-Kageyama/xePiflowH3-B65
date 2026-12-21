#!/usr/bin/env python3
"""Finalize cut asset manifest with QC results and known reverted provenance."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
MANIFEST = os.path.join(PROJECT, "results", "cut_assets_manifest.json")
CAPTIONS = os.path.join(PROJECT, "results", "cut_assets_vlm_captions.json")
AUDIT = os.path.join(PROJECT, "results", "cut_assets_vlm_audit.json")
EXTRA_CAPTIONS = os.path.join(PROJECT, "results", "cut_extra_assets_vlm_captions.json")
EXTRA_AUDIT = os.path.join(PROJECT, "results", "cut_extra_assets_vlm_audit.json")

EXTRA_KEEP = {
    "S1-C2/ref_02.png",
    "S2-C1/ref_02.png",
    "S3-C1/ref_02.png",
    "S3-C2/ref_02.png",
    "S4-C1/ref_02.png",
    "S4-C2/ref_02.png",
    "S5-C2/ref_02.png",
    "S6-C1/ref_02.png",
    "S6-C2/ref_02.png",
    "S7-C2/ref_02.png",
    "S8-C2/ref_02.png",
    "S9-C3/ref_02.png",
    "S10-C1/ref_02.png",
    "S11-C1/ref_02.png",
    "S12-C1/ref_02.png",
}

EXTRA_SUPPLEMENT = {
    "S3-C2/ref_02.png": ["characters/c01_girl_watercolor.png"],
    "S6-C1/ref_02.png": ["characters/c10_dragon_watercolor.png"],
    "S6-C2/ref_02.png": ["characters/whale_main.png"],
    "S9-C3/ref_02.png": ["characters/c10_dragon_watercolor.png"],
    "S10-C1/ref_02.png": ["characters/c10_dragon_watercolor.png"],
    "S11-C1/ref_02.png": ["characters/c10_dragon_watercolor.png", "characters/whale_main.png"],
}

EXTRA_NOTES = {
    "S1-C2/ref_02.png": "Qwen3-VL: eye close-up; eye_closeup=Yes, whale_reflection=No (reflection not confirmed; whale via ref_01/whale_main)",
    "S2-C1/ref_02.png": "Qwen3-VL: girl crouching + reaching water; girl_crouching=Yes reaching_water=Yes girl=Yes",
    "S3-C1/ref_02.png": "Qwen3-VL: historical seed33003; both children running, short hair (girl_long_hair=No), ages boy 10-12/girl 8-10, no flags",
    "S3-C2/ref_02.png": "Qwen3-VL: boy solo pointing; boy_pointing=Yes boy=Yes boy_shorts=Yes (girl via ref_01 and c01 supplement)",
    "S4-C1/ref_02.png": "Qwen3-VL: historical seed33005; two children running, ages 6-8, no flags (whale via whale_main)",
    "S4-C2/ref_02.png": "Qwen3-VL: seed66008; girl=Yes boy=Yes, short hair, ages boy 8-10/girl 6-8, children_small=Yes, no flags; gazing upward at sky",
    "S5-C2/ref_02.png": "Qwen3-VL: boy + girl looking up; looking_up=Yes boy_shorts=Yes girl=Yes boy=Yes",
    "S6-C1/ref_02.png": "Qwen3-VL: dragon peeking; dragon=Yes young=Yes teal=Yes single=Yes fullbody=Yes dragon_peeking=Yes (caption: perched on boulder/long body; canonical design via c10)",
    "S6-C2/ref_02.png": "Qwen3-VL: dragon=Yes young=Yes teal=Yes single=Yes fullbody=Yes; whale via common ref",
    "S7-C2/ref_02.png": "Qwen3-VL: dragon=Yes young=Yes teal=Yes single=Yes fullbody=Yes",
    "S8-C2/ref_02.png": "Qwen3-VL: girl + boy hand raised; girl_hand_forward=Yes hand_reaching=No boy_shorts=Yes (single-hand reaching in ref_01)",
    "S9-C3/ref_02.png": "Qwen3-VL: dragon on ground; dragon=Yes young=Yes teal=Yes single=Yes fullbody=Yes dragon_on_ground=Yes (caption: walking/running on slope)",
    "S10-C1/ref_02.png": "Qwen3-VL: girl + boy on hill (waving); age estimate boy 6-8/girl 8-10; dragon via common ref, whale in ref_01",
    "S11-C1/ref_02.png": "Qwen3-VL: girl + boy on hill; dragon/whale via common refs",
    "S12-C1/ref_02.png": "Qwen3-VL: historical seed21010; teardrop single rainbow drop in cupped child hands; single_drop=Yes hand_child=Yes drop_rainbow=Yes",
}

BASE_POS = "masterpiece, best quality, traditional watercolor illustration, anime style, watercolor (medium), paper texture, summer daytime, modern fantasy, soft colors"
OLD_BASE_NEG = "lowres, bad anatomy, bad hands, text, error, missing fingers, extra digits, worst quality, low quality, signature, watermark, username, blurry, nsfw, photorealistic, 3d, cel shading, flat color, dark, night, border, frame, multiple panels, split image, red bandana, bandana, hat, cap, feather, headwear, extra accessories, glasses, backpack, yellow shorts, red shorts"
EXPANDED_BASE_NEG = "lowres, bad anatomy, bad hands, text, error, missing fingers, extra digits, worst quality, low quality, signature, watermark, username, blurry, nsfw, photorealistic, 3d, cel shading, flat color, dark, night, border, frame, multiple panels, split image, red bandana, bandana, hat, cap, feather, headwear, extra accessories, glasses, backpack, yellow shorts, red shorts, adult, teenager, mature female, mature male, tall, long hair, extra people, multiple girls, multiple boys, crowd, background people, bystander, red ribbon, red bow, blue ribbon, blue bow, fairy wings, girl flying, chibi, overly cute, giant dragon, adult dragon, large dragon, realistic dragon, sharp spikes, many horns, long dragon, serpentine dragon, bird, bat, dolphin, fish, shark, eel, slender, thin, long body, multiple whales, extra fins, extra tails"

PROVENANCE = {
    "S4-C2": {
        "seed": 9008,
        "prompt": BASE_POS + ", whale, rainbow body, iridescent, pink orange yellow green blue violet, flying, blue sky, cumulonimbus clouds, full body, solo, no humans",
        "negative": OLD_BASE_NEG,
        "note": "reverted to pre-character-pass backup (whale + rainbow, no children)",
    },
    "S12-C1": {
        "seed": 11026,
        "prompt": BASE_POS + ", close-up, small child's hand, open palm, holding one round rainbow water droplet, translucent water drop, blue sky background, white clouds, watercolor, no humans",
        "negative": EXPANDED_BASE_NEG + ", palm leaves, leaves, plant, tropical, multiple droplets, water drops, splash, dripping, adult hand, large hand, white background",
        "note": "reverted to pass-1 backup (hand + single droplet; prop1 via common ref)",
    },
    "S12-C3": {
        "seed": 11028,
        "prompt": BASE_POS + ", close-up, child's hand in the foreground, holding one rainbow water droplet, puddle reflecting summer sky in the background, blue sky, white clouds, watercolor, no humans",
        "negative": EXPANDED_BASE_NEG + ", palm leaves, leaves, plant, multiple droplets, water drops, splash, dripping, adult hand, large hand, white background",
        "note": "reverted to pass-1 backup (hand + single droplet; BG1/prop1 via common refs)",
    },
}

SUPPLEMENT = {
    "S1-C1": ["backgrounds/bg1_waterside_puddle.png", "backgrounds/bg3_sky_cumulonimbus.png"],
    "S1-C2": ["backgrounds/bg1_waterside_puddle.png", "characters/whale_main.png"],
    "S2-C1": ["backgrounds/bg1_waterside_puddle.png", "characters/whale_main.png"],
    "S2-C2": ["backgrounds/bg1_waterside_puddle.png", "characters/c01_girl_watercolor.png", "characters/whale_main.png", "cuts/S1-C1/ref_01.png"],
    "S3-C1": ["backgrounds/bg1_waterside_puddle.png"],
    "S3-C2": ["backgrounds/bg1_waterside_puddle.png", "backgrounds/bg3_sky_cumulonimbus.png", "characters/whale_main.png"],
    "S4-C1": ["backgrounds/bg1_waterside_puddle.png", "characters/whale_main.png", "cuts/S3-C1/ref_02.png", "cuts/S5-C1/ref_01.png"],
    "S4-C2": ["backgrounds/bg3_sky_cumulonimbus.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png"],
    "S5-C1": ["backgrounds/bg2_hilltop.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png"],
    "S5-C2": ["backgrounds/bg2_hilltop.png", "backgrounds/bg3_sky_cumulonimbus.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png"],
    "S6-C1": ["backgrounds/bg2_hilltop.png", "characters/c10_dragon_watercolor.png", "cuts/S7-C2/ref_02.png"],
    "S6-C2": ["backgrounds/bg3_sky_cumulonimbus.png", "characters/whale_main.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png"],
    "S6-C3": ["backgrounds/bg2_hilltop.png", "backgrounds/bg3_sky_cumulonimbus.png", "characters/c10_dragon_watercolor.png", "characters/whale_main.png"],
    "S7-C1": ["backgrounds/bg3_sky_cumulonimbus.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png", "cuts/S3-C2/ref_02.png"],
    "S7-C2": ["backgrounds/bg3_sky_cumulonimbus.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png", "characters/c10_dragon_watercolor.png", "characters/whale_main.png"],
    "S8-C1": ["backgrounds/bg2_hilltop.png", "backgrounds/bg3_sky_cumulonimbus.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png", "characters/c10_dragon_watercolor.png"],
    "S8-C2": ["backgrounds/bg2_hilltop.png", "backgrounds/bg3_sky_cumulonimbus.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png", "characters/c10_dragon_watercolor.png", "characters/whale_main.png"],
    "S9-C1": ["backgrounds/bg3_sky_cumulonimbus.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png", "characters/c10_dragon_watercolor.png", "cuts/S6-C2/ref_02.png"],
    "S9-C2": ["backgrounds/bg3_sky_cumulonimbus.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png", "characters/c10_dragon_watercolor.png", "characters/whale_main.png", "cuts/S6-C2/ref_02.png"],
    "S9-C3": ["backgrounds/bg2_hilltop.png", "backgrounds/bg3_sky_cumulonimbus.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png", "characters/c10_dragon_watercolor.png"],
    "S10-C1": ["backgrounds/bg2_hilltop.png", "backgrounds/bg3_sky_cumulonimbus.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png", "characters/c10_dragon_watercolor.png"],
    "S10-C2": ["backgrounds/bg2_hilltop.png", "backgrounds/bg3_sky_cumulonimbus.png", "characters/c10_dragon_watercolor.png"],
    "S10-C3": ["backgrounds/bg3_sky_cumulonimbus.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png", "characters/c10_dragon_watercolor.png"],
    "S11-C1": ["backgrounds/bg2_hilltop.png", "backgrounds/bg3_sky_cumulonimbus.png", "characters/c10_dragon_watercolor.png", "characters/whale_main.png"],
    "S11-C2": ["backgrounds/bg3_sky_cumulonimbus.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png", "characters/c10_dragon_watercolor.png", "props/prop1_rainbow_drop.png"],
    "S12-C1": ["backgrounds/bg2_hilltop.png", "props/prop1_rainbow_drop.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png", "characters/c10_dragon_watercolor.png"],
    "S12-C2": ["backgrounds/bg2_hilltop.png", "backgrounds/bg3_sky_cumulonimbus.png", "props/prop1_rainbow_drop.png", "characters/c10_dragon_watercolor.png", "cuts/S12-C1/ref_02.png"],
    "S12-C3": ["props/prop1_rainbow_drop.png", "backgrounds/bg1_waterside_puddle.png", "backgrounds/bg2_hilltop.png", "characters/c01_girl_watercolor.png", "characters/c02_boy_watercolor.png", "characters/c10_dragon_watercolor.png", "cuts/S12-C1/ref_02.png"],
}

NOTES = {
    "S1-C1": "Qwen3-VL: whale=Yes rainbow_body=Yes whale_tail_visible=Yes; caption calls it blue whale but audit rainbow Yes",
    "S1-C2": "Qwen3-VL: main seed68002; girl=Yes ages6-8 short brown hair, yellow ribbon, white collar, red_blue=No; whale present (whale=No; rainbow via whale_main); eye_closeup via ref_02",
    "S2-C1": "Qwen3-VL: historical main seed33001 selected; girl=Yes girl_crouching=Yes reaching_water=Yes extra_people=No; yellow bow; whale via whale_main",
    "S2-C2": "Qwen3-VL: puddle_reflection=Yes; BG1 + whale_main supplements (tail)",
    "S3-C1": "Qwen3-VL: main girl_long_hair=Yes; historical extra ref_02 seed33003 has both children running and short hair; girl via ref_02/c01",
    "S3-C2": "user selected S3-C2_00013 (seed 29002) as main; girl+boy=Yes, ages 10-12, short hair, yellow ribbon/dress, boy shorts, no flags; boy pointing via ref_02 (boy solo)",
    "S4-C1": "Qwen3-VL: main two children; historical extra ref_02 seed33005 children_running=Yes ages6-8; whale via whale_main",
    "S4-C2": "Qwen3-VL: whale=Yes rainbow_body=Yes; children via common refs/ref_02",
    "S5-C1": "Qwen3-VL: regenerated child-explicit seed62009; ages girl 6-8/boy 6-8; girl/boy=Yes, boy_adult/girl_adult/any_teen_adult=No, children_running=Yes",
    "S5-C2": "Qwen3-VL: girl=Yes boy=Yes; looking-up via ref_02",
    "S6-C1": "Qwen3-VL: main includes large dragon (dragon=Yes teal=Yes young=No); compact design via c10; peeking via ref_02",
    "S6-C2": "Qwen3-VL: dragon=Yes young=Yes teal=Yes; whale via whale_main; rainbow_body=No in main",
    "S6-C3": "Qwen3-VL: main girl+boy=Yes; dragon via c10; whale via whale_main; extra removed (large dragon not fit)",
    "S7-C1": "Qwen3-VL: dragon=Yes young=Yes teal=Yes single=Yes fullbody=Yes; boy pointing via S3-C2 ref_02",
    "S7-C2": "Qwen3-VL: whale=Yes rainbow_body=Yes; dragon via c10/ref_02; main dragon_teal=No (no dragon in main)",
    "S8-C1": "Qwen3-VL: main whale=Yes; children/dragon via c01/c02/c10; extra removed (serpentine/large dragon + age flags)",
    "S8-C2": "Qwen3-VL: hand_reaching=Yes (main); girl_hand_forward via ref_02; characters/whale via common refs",
    "S9-C1": "Qwen3-VL: whale=Yes rainbow_body=Yes; dragon via c10/S6-C2 ref_02",
    "S9-C2": "Qwen3-VL: historical main seed9219 selected; whale=Yes rainbow_body=Yes; kids/dragon via common/cross refs",
    "S9-C3": "Qwen3-VL: whale=Yes rainbow_body=Yes; dragon on ground via ref_02",
    "S10-C1": "Qwen3-VL: main seed69021 whale-only; whale=Yes rainbow_body=Yes, no children; children via ref_02 (boy 6-8/girl 8-10); dragon via c10",
    "S10-C2": "Qwen3-VL: girl=Yes boy=Yes; arms raised/waving",
    "S10-C3": "Qwen3-VL: whale=Yes rainbow_body=Yes",
    "S11-C1": "Qwen3-VL: girl=Yes boy=Yes; dragon/whale via common refs",
    "S11-C2": "Qwen3-VL: sky/clouds; light particle cut; prop1 supplement",
    "S12-C1": "Qwen3-VL: main sphere (single_drop No); historical extra ref_02 seed21010 teardrop with single_drop=Yes hand_child=Yes drop_rainbow=Yes; prop1",
    "S12-C2": "Qwen3-VL: girl=Yes boy=Yes; small object; prop1 supplement",
    "S12-C3": "Qwen3-VL: single_drop=No drop_rainbow=Yes; prop1 covers teardrop; BG1/S12-C1 ref_02",
}


def main():
    m = json.load(open(MANIFEST, encoding="utf-8"))
    caps = json.load(open(CAPTIONS, encoding="utf-8"))
    aud = json.load(open(AUDIT, encoding="utf-8"))
    for r in m["cuts"]:
        cid = r["id"]
        if cid in PROVENANCE:
            p = PROVENANCE[cid]
            r["seed"] = p["seed"]
            r["prompt"] = p["prompt"]
            r["negative"] = p["negative"]
            r["provenance_note"] = p["note"]
        r["qc"] = "adopted"
        r["vlm_caption"] = caps.get(cid, "")
        r["char_audit"] = aud.get(cid, {})
        r["supplement_refs"] = SUPPLEMENT.get(cid, [])
        r["qc_note"] = NOTES.get(cid, "")
    ecaps = json.load(open(EXTRA_CAPTIONS, encoding="utf-8")) if os.path.exists(EXTRA_CAPTIONS) else {}
    eaud = json.load(open(EXTRA_AUDIT, encoding="utf-8")) if os.path.exists(EXTRA_AUDIT) else {}
    kept_extras = []
    for r in m.get("extra_assets", []):
        key = f"{r['id']}/{r['filename']}"
        if key not in EXTRA_KEEP:
            continue
        r["qc"] = "adopted"
        r["vlm_caption"] = ecaps.get(key, "")
        r["char_audit"] = eaud.get(key, {})
        r["supplement_refs"] = EXTRA_SUPPLEMENT.get(key, [])
        r["qc_note"] = EXTRA_NOTES.get(key, "")
        kept_extras.append(r)
    m["extra_assets"] = kept_extras
    m["review"] = {
        "date": "2026-12-21",
        "vlm_model": "Qwen3-VL-4B-Instruct",
        "vlm_model_path": "/home/kage/models/Qwen3-VL-4B-Instruct",
        "previous_vlm": "HuggingFaceTB/SmolVLM-500M-Instruct (results/smolvlm500/)",
        "history_selection": "results/history_selection.json / qa/HISTORY_SELECTION.md (5 historical refs adopted from 94 candidates)",
        "criteria": "assets/characters/CHARACTER_SETTINGS.md",
        "rounds": [11001, 12001, 13001, 14001, 15001, 16001, 17001],
        "accepted": len(m["cuts"]),
        "notes": "28/28 adopted. Characters missing from a cut are covered by assets listed in supplement_refs. Re-audited with Qwen3-VL-4B-Instruct.",
        "extra_assets": {
            "date": "2026-12-21",
            "vlm_model": "Qwen3-VL-4B-Instruct",
            "count": len(kept_extras),
            "seed_bases": [18001, 20001, 22001, 24001, 26001, 28001, 30001, 32001, 34001, 36001, 38001, 40001, 43001, 45001, 47001, 49001, 51001, 53001],
            "notes": "Additional per-cut assets (ref_02.png) for cuts needing another character or action. Adopted 16 cuts; S1-C1, S2-C2, S4-C1, S9-C2, S10-C2, S11-C2, S12-C2 and S12-C3 rejected (covered by common/cross-cut refs).",
        },
    }
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    print("updated", MANIFEST, len(m["cuts"]))


if __name__ == "__main__":
    main()
