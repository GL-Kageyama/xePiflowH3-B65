#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v5 カタログ（AI動画でしか実現できない極端な演出 13 シーン × 3 パターン = 39 本）。

usage: python3 scripts/make_sp_v5_catalog.py
出力: prompts/steampunk_parkour_v5/{v5_*.txt, specs/v5_*.json, catalog_v5.json}
"""
import json
import os

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJ, "prompts", "steampunk_parkour_v5")
SPECS = os.path.join(OUT, "specs")
INP = "steamheart/"

STYLE = ("2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night. "
         "Extremely dynamic animation, impossible hand-drawn density, no text, no watermark.")
ZEFF = ("the slim 17-year-old thief with messy chestnut-brown hair, a cropped deep-teal hooded jacket, "
        "a thick long crimson-red scarf and cream fingerless gloves")
DR = ("the short round old inventor with a big cloud-like white mustache, brass goggles pushed up on his "
      "forehead, a burnt-brown leather apron and a round copper boiler backpack")
LYRA = ("the porcelain-white android girl with a white bob, large brass wings with glowing cyan edges, "
        "a glowing cyan core on her chest and blank cyan eyes")
CAT = "the chubby black-and-white tuxedo cat with big green eyes and a brass bell collar"
ORB = "a round brass orb with glowing cyan cores"
ROOFS = "on verdigris-green copper rooftops"

R = {"zeff": ["ref_zeff_full.png", "ref_zeff_face.png"],
     "dr": ["ref_dr_full.png", "ref_dr_face.png"],
     "lyra": ["ref_lyra_full.png", "ref_lyra_face.png"],
     "cat": ["ref_candela_full.png", "ref_candela_face.png"],
     "orb": ["ref_heart_full.png"]}
E = {"roofs": "env_course_panorama.png", "lab": "env_roof_lab.png", "sky": "env_night_sky.png",
     "city": "env_city_panorama.png", "rail": "env_detail_railing.png", "copper": "env_detail_copper_roof.png",
     "brick": "env_detail_brick_wall.png", "lamp": "env_vapor_lamp.png"}


def spec(nm, prompt, refs, frames, w=864, h=480):
    return {"name": nm,
            "prompt_file": f"projects/steampunk_parkour/prompts/steampunk_parkour_v5/{nm}.txt",
            "width": w, "height": h, "length": frames, "ref_image_size": "match",
            "images": [INP + x for x in refs], "guides": []}


# 13 シーン × 3 パターン。xvoc = 使う演出語彙（検品で実現度を採点する）
CS = [
    ("v5_cs01_a_city", 209, R["orb"] + [E["city"]],
     "An extreme worm's-eye wide-angle view: " + ORB + " hangs huge in the foreground while " + ROOFS +
     " converge violently upward into a tilted sky, and hundreds of separate steam trails erupt from every "
     "chimney at once, spiralling around the orb in a giant vortex",
     "Extreme low angle, slow rise then sudden fast push toward the orb. Roaring steam",
     "X1+X5", "煽り＋蒸気の奔流（渦）"),
    ("v5_cs01_b_city", 209, R["orb"] + R["zeff"] + [E["city"]],
     "A multi-layer shot: in the extreme foreground " + ZEFF + "'s boots pound the copper roof, in the middle "
     "distance " + ORB + " pulses on a pedestal, and far below a river of amber steam flows between chimney "
     "stacks, all three planes moving at the same time",
     "Snap zoom from the boots to the orb, then a whip pan across the city. Footfalls, wind",
     "X2+X9", "急移動＋多層同時"),
    ("v5_cs01_c_city", 277, R["orb"] + [E["city"]],
     "The whole steam city bends like a fisheye lens and slowly rolls 40 degrees, then the rooftops and the orb "
     "begin to dissolve into tens of thousands of glowing particles that stream upward and reform into " + ROOFS,
     "Rolling tilted camera, slow push. Deep sub-bass, shimmering particles",
     "X6+X10", "歪み＋粒子化"),
    ("v5_cs02_a_pride", 209, R["dr"] + R["orb"] + [E["lab"]],
     "An extreme low angle so " + DR + " towers over the lens; he thrusts " + ORB + " toward the camera and its "
     "cyan glare floods the frame while the closest fingers on the valve are drawn in obsessive detail, the "
     "background exploding into a wall of amber steam",
     "Extreme upward angle, snap zoom into the fingers then out. Steam burst, low hum",
     "X1+X4", "煽り＋繊細と大胆"),
    ("v5_cs02_b_pride", 209, R["dr"] + R["orb"] + [E["lab"]],
     "The camera rockets past the workshop lamps straight into " + DR + "'s face in half a second, he freezes "
     "mid-boast, then the image explodes forward again as he throws " + ORB + " upward and it hangs in slow motion",
     "Fast dolly past the lamps, freeze, then a sudden fast push. Whoosh, click, riser",
     "X2+X3", "急移動＋緩急"),
    ("v5_cs02_c_pride", 277, R["dr"] + R["orb"] + [E["lab"]],
     "Twelve ghosted afterimages of " + DR + " fan out across the frame as he swings " + ORB + " in a wide arc, "
     "each copy trailing cyan light, while hundreds of sparks and steam curls fill the space between them",
     "Slow orbit around the fan of afterimages. Shimmering hiss",
     "X7+X5", "多重残像＋大量エフェクト"),
    ("v5_cs03_a_steal", 209, R["zeff"] + R["orb"] + [E["copper"]],
     "A snap zoom from the whole roof straight onto " + ZEFF + "'s gloved fingers closing on the valve of " + ORB +
     ", every knuckle and thread drawn sharply while the background smears into streaks of amber light",
     "Snap zoom in, tiny recoil shake. Sharp cloth snap, hum",
     "X2+X4", "急移動＋繊細の接写"),
    ("v5_cs03_b_steal", 209, R["zeff"] + R["orb"] + [E["copper"]],
     "In one shot: extreme slow motion as the fingers touch " + ORB + ", then a violent burst of speed as " + ZEFF +
     " rips it away, then a hard freeze with his scarf frozen mid-air; in the background " + CAT +
     " on the railing turns its head",
     "Slow, whip-fast, then freeze frame. Riser, cloth rip, silence",
     "X3+X9", "緩急＋多層（背景の猫）"),
    ("v5_cs03_c_steal", 277, R["zeff"] + R["orb"] + [E["copper"]],
     "The copper roof plates warp like rubber as " + ZEFF + " snatches " + ORB + " and the tiles swim upward in a "
     "wave; a storm of cyan sparks and torn steam ribbons blasts outward from the pedestal",
     "Rolling wide-angle that bends, fast push. Metallic groan, burst of sparks",
     "X5+X6", "大量エフェクト＋空間の歪み"),
    ("v5_cs04_a_angry", 209, R["dr"] + [E["lab"]],
     "Extreme worm's-eye view from the roof floor: " + DR + " fills the sky, mouth wide open in a bellow, fists "
     "raised, while a hundred jets of steam blast from his boiler backpack in a fan behind him",
     "Extreme low angle, quick shake on each shout. Shout, steam jets",
     "X1+X5", "煽り＋奔流"),
    ("v5_cs04_b_angry", 209, R["dr"] + [E["lab"]],
     "Violent slow motion as " + DR + " slams his fist onto the pedestal, then a burst of speed as papers and "
     "sparks fly, then a freeze; behind him three translucent afterimages of his own rage echo across the wall",
     "Slow, burst, freeze. Impact, paper flutter",
     "X3+X7", "緩急＋残像"),
    ("v5_cs04_c_angry", 277, R["dr"] + [E["lab"]],
     "The camera rockets around " + DR + " in a half circle while he shouts: the workshop wall, the lamps, the "
     "city and the steam all smear into one spinning motion-blurred ribbon; sparks stream past the lens",
     "Fast orbiting camera with roll, ending on his face. Spinning whoosh, roar",
     "X2+X9+X5", "急移動＋多層＋大量"),
    ("v5_cs05_a_boot", 209, R["lyra"] + [E["sky"]],
     "Extreme close-up of " + LYRA + "'s porcelain boot touching the wet copper, a single drop of water and a "
     "thin wisp of steam drawn in obsessive detail, then the whole frame explodes with her wings unfolding "
     "into a wall of cyan light",
     "Macro hold, then violent pull back. Tick, then wing clap and gas hiss",
     "X4+X10", "繊細接写→粒子化の爆発"),
    ("v5_cs05_b_boot", 209, R["lyra"] + [E["sky"]],
     "From the roof surface the camera looks straight up: " + LYRA + " rises into a sky that shrinks into a tunnel, "
     "her wings snapping open in slow motion, then the image slams to full speed as she clears the chimney tops",
     "Extreme upward angle, slow then snap to fast rise. Servo whine, wing clack",
     "X1+X3", "煽り＋緩急"),
    ("v5_cs05_c_boot", 277, R["lyra"] + [E["city"]],
     "A single continuous move: the camera rolls upside down as " + LYRA + " launches, the city flips above and "
     "below, and dozens of steam plumes bend sideways in her wake while her wings throw off arcs of cyan sparks",
     "Full camera roll, fast ascend. Wind blast, wing ring",
     "X2+X6+X5", "急移動＋空間反転＋大量"),
    # ---------- cs06 逃走ダッシュ ----------
    ("v5_cs06_a_sprint", 209, R["zeff"] + [E["roofs"]],
     ZEFF + " sprints flat out and leaves a chain of eight ghosted afterimages strung along the ridge behind him, "
     "each one a beat behind the last, the whole row leaning into the next rooftop",
     "Fast side tracking, whip pan at the end. Rapid footfalls, wind",
     "X2+X7", "急移動＋残像の鎖"),
    ("v5_cs06_b_sprint", 209, R["zeff"] + [E["roofs"]],
     "Worm's-eye view across the roof: " + ZEFF + "'s boots are gigantic in the foreground, his body receding to a "
     "tiny figure far away, and a hundred thin steam trails whip past the lens in every direction",
     "Extreme low angle, tilt up and rush forward. Roaring wind, feet",
     "X1+X5", "煽り＋蒸気の奔流"),
    ("v5_cs06_c_sprint", 277, R["zeff"] + R["lyra"] + [E["roofs"]],
     "Itano-circus chase: " + ZEFF + " dashes across the ridge while " + LYRA + " rockets past him in the opposite "
     "direction, their paths crossing in an X; steam trails loop around them, the camera snaps to his wide eyes, "
     "then snaps back to a wide shot as they separate",
     "Sudden cross-cut orbit, snap zoom to the eyes, then back to wide. Doppler whoosh",
     "X3+X8", "緩急＋板野サーカス"),
    # ---------- cs07 追跡（板野サーカス） ----------
    ("v5_cs07_a_chase", 209, R["zeff"] + R["lyra"] + [E["roofs"]],
     "Itano-circus chase: an extreme close-up of " + LYRA + "'s cyan eye reflecting the running thief, then a violent "
     "pull-back reveals dozens of white steam trails criss-crossing the night sky between chimneys while " + ZEFF +
     " is a tiny figure leaping from ridge to ridge far below her",
     "Extreme close-up, then a violent pull back to a wide. Wing beat, steam roar",
     "X8", "急寄り→引き＋軌跡交錯（板野）"),
    ("v5_cs07_b_chase", 209, R["zeff"] + R["lyra"] + [E["roofs"]],
     "Itano-circus chase: " + LYRA + " dives through a huge boil of white steam and emerges right behind " + ZEFF +
     "'s shoulder, close enough that her wing edge fills a third of the frame; the steam behind them is ripped into "
     "hundreds of shreds and every rooftop lamp streaks past",
     "Chase camera snapping between the two, hard near-miss. Steam blast, wing ring",
     "X8+X5", "板野＋蒸気の奔流＋近接パス"),
    ("v5_cs07_c_chase", 277, R["zeff"] + R["lyra"] + [E["roofs"]],
     "Itano-circus chase with full camera roll: the horizon rotates upside down while " + LYRA + " and " + ZEFF +
     " cross each other twice in an X, their steam trails looping in a figure-eight that fills the whole sky, the "
     "rooftops spinning below them",
     "Full 360-degree rolling chase camera. Two doppler whooshes, roar",
     "X8+X2+X6", "板野＋急移動＋空間反転"),
    # ---------- cs08 跳躍 ----------
    ("v5_cs08_a_leap", 209, R["zeff"] + [E["sky"]],
     ZEFF + " hangs at the top of a huge leap: everything slows to a crawl for an instant, then the sky and rooftops "
     "bend upward into a fish-eye distortion as he snaps forward into the next roof at full speed",
     "Slow apex with bent wide-angle, then sudden fast fall. Air rush",
     "X3+X6", "緩急＋空間の歪み"),
    ("v5_cs08_b_leap", 209, R["zeff"] + R["lyra"] + [E["roofs"]],
     "Three simultaneous layers: in the foreground " + LYRA + "'s wing sweeps through the frame, in the middle " +
     ZEFF + " is mid-leap with his scarf looped above him, and in the far background a long freight train of steam "
     "crosses the skyline, all moving independently",
     "Extreme low angle holding all three, slow drift. Wing, wind, distant whistle",
     "X1+X9", "煽り＋多層同時"),
    ("v5_cs08_c_leap", 277, R["zeff"] + R["lyra"] + [E["sky"]],
     "Itano-circus leap: " + ZEFF + " detonates off the parapet, dozens of white steam trails loop around him like "
     "ribbons while " + LYRA + " slices past from the opposite side; the camera dives with him and the trails "
     "revolve around the lens",
     "Diving chase camera, fast roll. Big wind, trail roar",
     "X8+X5", "板野＋奔流（跳躍）"),
    # ---------- cs09 壁キック→落下 ----------
    ("v5_cs09_a_wall", 209, R["zeff"] + [E["brick"]],
     ZEFF + " kicks off the brick wall, the whole alley snaps past in half a second, then the world drops away and he "
     "falls in awful slow motion with his scarf trailing straight up",
     "Snap pan to the wall, then a sudden drop with the fall. Boot slap, wind",
     "X2+X3", "急移動＋緩急"),
    ("v5_cs09_b_wall", 209, R["zeff"] + [E["brick"]],
     "From the alley floor looking straight up: " + ZEFF + " clings to the wall high above, then drops, and six "
     "afterimages of his fall stack vertically down the frame",
     "Extreme low angle, hold, then track down fast. Scrape, rush of air",
     "X1+X7", "煽り＋残像"),
    ("v5_cs09_c_wall", 277, R["zeff"] + R["lyra"] + [E["brick"]],
     "Everything at once: " + ZEFF + " falls past the lens while " + LYRA + " dives after him, the bricks warp inward "
     "like a tunnel, and dozens of loose sheets of paper and steam bursts spiral up around them",
     "Falling camera with roll, wide-angle bend. Roar, paper flutter",
     "X5+X6+X9", "大量＋歪み＋多層"),
    # ---------- cs10 決めポーズ ----------
    ("v5_cs10_a_pose", 209, R["zeff"] + R["orb"] + [E["sky"]],
     "Extreme close-up of " + ZEFF + "'s gloved thumb wiping a speck from " + ORB + ", every scratch on the brass "
     "drawn razor sharp, then the frame floods with six ghosted copies of him as he snaps into his hero pose",
     "Macro hold, then a rapid pull back with afterimages. Cloth snap, hum",
     "X4+X7", "繊細→残像のポーズ"),
    ("v5_cs10_b_pose", 209, R["zeff"] + R["orb"] + [E["sky"]],
     "The camera whips past the chimneys and slams to a stop on " + ZEFF + " posing with " + ORB + " while a ring of "
     "white steam bursts outward from behind him and the sparks hang in the air",
     "Whip pan into a dead stop, slight push. Whoosh, steam ring",
     "X2+X5", "急移動＋大量エフェクト"),
    ("v5_cs10_c_pose", 277, R["zeff"] + R["orb"] + [E["sky"]],
     "The moon and the rooftops warp into a swirl behind " + ZEFF + " as he holds his pose, then his scarf, then his "
     "whole silhouette begins to break into glowing particles that stream away and snap back together",
     "Slow rolling tilt, slow push. Deep hum, particle shimmer",
     "X6+X10", "歪み＋粒子化"),
    # ---------- cs11 ズッコケ ----------
    ("v5_cs11_a_slip", 209, R["zeff"] + [E["copper"]],
     "Time crawls as " + ZEFF + "'s boot shoots forward on the wet copper, three ghosted copies of his face show the "
     "exact moment of realization, then time slams back and he crashes down at full speed",
     "Slow, then sharp snap with shake. Squeak, crash",
     "X3+X7", "緩急＋残像"),
    ("v5_cs11_b_slip", 209, R["zeff"] + [E["copper"]],
     "Worm's-eye from under the copper: " + ZEFF + "'s boot flies over the lens, his whole body tumbles above, while "
     "a geyser of white steam and sparks erupts with the impact",
     "Extreme low angle, quick shake. Impact, steam geyser",
     "X1+X5", "煽り＋蒸気"),
    ("v5_cs11_c_slip", 277, R["zeff"] + R["orb"] + [E["copper"]],
     "Three layers: " + ORB + " rolls up to the lens in the foreground, " + ZEFF + " tumbles behind it, and in the far "
     "background " + CAT + " on the railing watches; the camera slides sideways through all three",
     "Fast lateral tracking across the layers. Rolling hum, thud, tiny bell",
     "X2+X9", "急移動＋多層"),
    # ---------- cs12 猫が orb を ----------
    ("v5_cs12_a_snatch", 209, R["cat"] + R["orb"] + [E["copper"]],
     "Extreme macro of " + CAT + "'s whiskers and eye as it closes its mouth on " + ORB + "'s valve, each hair and "
     "each scratch of brass sharp, then the frame explodes into a thousand floating motes of cyan light",
     "Macro hold, then violent pull back into the motes. Soft chime, shimmer",
     "X4+X5", "繊細＋大量の光の粒"),
    ("v5_cs12_b_snatch", 209, R["cat"] + R["orb"] + [E["copper"]],
     "From under the cat's chin looking up: " + CAT + " looms gigantic, " + ORB + " swinging in its mouth, the moon "
     "spinning behind, then the image slams into fast motion as the cat leaps away",
     "Extreme low angle, slow then sudden leap. Purr, bell, whoosh",
     "X1+X3", "煽り＋緩急"),
    ("v5_cs12_c_snatch", 277, R["cat"] + R["orb"] + [E["copper"]],
     "The copper roof bends into a bowl around " + CAT + " and " + ORB + ", the tiles and the steam curling upward, "
     "while the orb's cyan light dissolves into particles that circle the cat like a ring",
     "Bent wide-angle with roll, slow pull back. Hum, particle shimmer",
     "X6+X10", "歪み＋粒子化"),
    # ---------- cs13 対決（板野サーカス最大） ----------
    ("v5_cs13_a_duel", 277, R["zeff"] + R["lyra"] + R["orb"],
     "Itano-circus duel: extreme close-up of " + ZEFF + "'s eye, then a violent pull back shows " + LYRA +
     " hovering a hand's width from him; she lunges, he ducks, and dozens of looping steam trails fill the sky "
     "behind them as the camera snaps between their faces three times",
     "Alternating extreme close-ups and wide, hard near-miss. Two doppler whooshes",
     "X8", "板野：急寄り↔引きの反復"),
    ("v5_cs13_b_duel", 277, R["zeff"] + R["lyra"] + R["orb"],
     "Itano-circus duel with spatial inversion: the camera rolls upside down as " + LYRA + " sweeps past " + ZEFF +
     ", the city flips above them, their steam trails weave a giant figure-eight, and for one instant the sky is "
     "below and the rooftops are above",
     "Full roll with the crossing, wide-angle bend. Long whoosh, roar",
     "X8+X2+X6", "板野＋急移動＋空間反転"),
    ("v5_cs13_c_duel", 294, R["zeff"] + R["lyra"] + R["orb"],
     "Everything at once: extreme worm's-eye angle, " + ZEFF + " and " + LYRA + " cross in an X overhead, both "
     "freezing mid-air, then exploding apart; hundreds of steam trails and cyan sparks spiral around them while "
     "the rooftops warp inward and multiple afterimages of both fan out across the sky",
     "Extreme low angle, slow apex, then violent separation with roll. Two whooshes, big roar",
     "X8+X3+X5+X9", "板野＋緩急＋大量＋多層（全部入り）"),
    # ---------- cs14 エンドカード ----------
    ("v5_cs14_a_end", 209, R["cat"] + R["orb"] + [E["sky"]],
     "Extreme low angle of " + CAT + " on the railing holding " + ORB + " in its mouth, gigantic against the moon, "
     "hundreds of tiny glowing motes drifting up around its silhouette",
     "Extreme low angle, slow push-in. Quiet hum, shimmer",
     "X1+X5", "煽り＋光の粒"),
    ("v5_cs14_b_end", 209, R["cat"] + R["orb"] + [E["sky"]],
     "The moon swings into frame as the camera rolls and settles on " + CAT + " with " + ORB + ", then time slows to "
     "a crawl as one mote drifts past the lens",
     "Rolling settle, then extreme slow motion. Quiet, single chime",
     "X6+X3", "空間反転＋緩急"),
    ("v5_cs14_c_end", 277, R["cat"] + R["orb"] + [E["sky"]],
     "The cat and the orb warp into a concentric swirl of sky and clouds, then break apart into thousands of glowing "
     "particles that stream upward into the moon",
     "Slow rolling tilt, long pull back. Deep hum, shimmer tail",
     "X6+X10", "歪み＋粒子化（余韻）"),
]


def main():
    os.makedirs(SPECS, exist_ok=True)
    cat = []
    for nm, fr, refs, act, cam, xvoc, note in CS:
        prompt = f"{STYLE} {act}. {cam}"
        open(os.path.join(OUT, nm + ".txt"), "w", encoding="utf-8").write(prompt + "\n")
        json.dump(spec(nm, prompt, refs, fr),
                  open(os.path.join(SPECS, nm + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        cat.append({"name": nm, "scene": nm.split("_")[1], "frames": fr,
                    "seconds": round(fr / 24.0, 2), "xvoc": xvoc, "note": note,
                    "refs": refs, "prompt": prompt, "camera_audio": cam})
    json.dump({"n": len(cat), "items": cat},
              open(os.path.join(OUT, "catalog_v5.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"wrote {len(cat)} prompts/specs -> {OUT}")
    from collections import Counter
    print("scenes:", len(Counter(x["scene"] for x in cat)),
          "long(277f+):", sum(1 for x in cat if x["frames"] >= 277))


if __name__ == "__main__":
    main()
