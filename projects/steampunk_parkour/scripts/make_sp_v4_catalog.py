#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4 カタログ（シーン × パターン）のプロンプト・spec を生成する。

usage: python3 scripts/make_sp_v4_catalog.py
出力: prompts/steampunk_parkour_v4/{v4_*.txt, specs/v4_*.json, catalog_v4.json}
"""
import json
import os

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJ, "prompts", "steampunk_parkour_v4")
SPECS = os.path.join(OUT, "specs")
INP = "steamheart/"

STYLE = "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night."
ZEFF = ("the slim 17-year-old thief with messy chestnut-brown hair, a cropped deep-teal hooded jacket, "
        "a thick long crimson-red scarf and cream fingerless gloves")
DR = ("the short round old inventor with a big cloud-like white mustache, brass goggles pushed up on his "
      "forehead, a burnt-brown leather apron and a round copper boiler backpack")
LYRA = ("the porcelain-white android girl with a white bob, large brass wings with glowing cyan edges, "
        "a glowing cyan core on her chest and blank cyan eyes")
CAT = "the chubby black-and-white tuxedo cat with big green eyes and a brass bell collar"
ORB = "a round brass orb with glowing cyan cores"
ROOFS = "on verdigris-green copper rooftops"
CITY = "a sea of white steam glowing amber from the sunken streets below, iron chimneys and glass-globe vapor lamps"

R = {"zeff": ["ref_zeff_full.png", "ref_zeff_face.png"],
     "dr": ["ref_dr_full.png", "ref_dr_face.png"],
     "lyra": ["ref_lyra_full.png", "ref_lyra_face.png"],
     "cat": ["ref_candela_full.png", "ref_candela_face.png"],
     "orb": ["ref_heart_full.png"]}
E = {"roofs": "env_course_panorama.png", "lab": "env_roof_lab.png", "sky": "env_night_sky.png",
     "city": "env_city_panorama.png", "rail": "env_detail_railing.png", "copper": "env_detail_copper_roof.png",
     "pipe": "env_detail_steam_pipe.png", "beam": "env_detail_iron_beam.png",
     "brick": "env_detail_brick_wall.png", "sea": "env_steam_sea_street.png", "lamp": "env_vapor_lamp.png"}


def spec(nm, prompt, refs, frames=124, w=864, h=480):
    return {"name": nm,
            "prompt_file": f"projects/steampunk_parkour/prompts/steampunk_parkour_v4/{nm}.txt",
            "width": w, "height": h, "length": frames, "ref_image_size": "match",
            "images": [INP + x for x in refs], "guides": []}


# P1: 別演出（v3 の 18 シーンに別アングル・別カメラのパターンを追加）
P1 = [
    ("v4_p1_city_crane", 124, R["orb"] + [E["city"]],
     "a sweeping high crane shot rising over " + ROOFS + ", " + ORB + " pulsing somewhere far below in a workshop "
     "window, " + CITY, "High crane rising, slow tilt down. Distant thunder rolls",
     "v3 sp32 の別演出（俯瞰クレーン）"),
    ("v4_p1_orb_glass", 124, R["orb"] + [E["lamp"]],
     "extreme close-up of " + ORB + " seen through a thick curved glass dome, amber lamp reflections sliding over the "
     "brass shell while the cyan core breathes brighter and dimmer", "Very slow push-in, otherwise static. Soft hum",
     "v3 sp18 の別演出（ガラス越し）"),
    ("v4_p1_dr_pride_low", 124, R["dr"] + R["orb"] + [E["lab"]],
     DR + " holds " + ORB + " high above his head and beams with pride, seen from a low angle so the orb's cyan glare "
     "rims his face; his boiler backpack vents a puff of steam", "Low angle, quick upward tilt. Steam hiss",
     "v3 sp33 の別演出（ローアングル）"),
    ("v4_p1_steal_pillar", 124, R["zeff"] + R["orb"] + [E["copper"]],
     "from behind a stone pillar, " + ZEFF + " reaches out and snatches " + ORB + " from a pedestal; his scarf whips "
     "past the lens", "Static foreground pillar, whip-fast hand. Cloth snap", "v3 sp34 の別演出（柱の陰）"),
    ("v4_p1_dr_angry_wide", 124, R["dr"] + [E["lab"]],
     DR + " shakes both fists and bellows in front of the rooftop workshop, a wide shot with the whole roof and the "
     "steam city behind him; the window shutters rattle", "Wide shot, small punch-in on the shout. Stomp, shout",
     "v3 sp02 の別演出（ワイド）"),
    ("v4_p1_lyra_rise_back", 124, R["lyra"] + [E["sky"]],
     "seen from behind, " + LYRA + " rises into the night sky as her brass wings snap open, cyan light spilling "
     "across the rooftops; the full moon behind her", "Slow rise with the character, tilt up. Wing clack",
     "v3 sp03 の別演出（後ろ姿）"),
    ("v4_p1_lyra_glide_side", 124, R["lyra"] + [E["city"]],
     LYRA + " glides left to right in a fast side tracking shot, wings wide, white steam trailing, with " + CITY,
     "Fast side tracking. Wind rush", "v3 sp19 の別演出（真横）"),
    ("v4_p1_vault_rail", 124, R["zeff"] + [E["rail"]],
     "low angle looking up through an iron railing: " + ZEFF + " plants one hand and vaults clean over it, scarf "
     "flying, " + CITY, "Low angle, fast pan right. Glove slap, breath", "v3 sp06 の別演出（ローアングル）"),
    ("v4_p1_slide_tilt", 124, R["zeff"] + [E["copper"]],
     ZEFF + " slides on his hip across wet copper roof plates with sparks around his boot, seen in a steep vertical "
     "tilt that follows him from above", "Vertical tilt down following the slide. Metal scrape",
     "v3 sp07 の別演出（縦ティルト）"),
    ("v4_p1_gapjump_below", 124, R["zeff"] + [E["sky"]],
     "from far below looking up, " + ZEFF + " leaps across a gap between roofs and hangs in the air against the big "
     "softened moon, scarf spread like wings", "Static, slight upward drift. Wind, distant bells",
     "v3 sp09 の別演出（真下から）"),
    ("v4_p1_wallkick_wide", 124, R["zeff"] + [E["brick"]],
     "a wide shot of a narrow brick canyon: " + ZEFF + " kicks off the left wall, crosses to the right wall and "
     "rebounds, two quick contact points, scarf trailing", "Wide, quick whip pan left to right. Boot impact x2",
     "v3 sp10 の別演出（ワイド）"),
    ("v4_p1_pose_moon", 124, R["zeff"] + R["orb"] + [E["sky"]],
     "silhouette shot: " + ZEFF + " stands on the roof edge holding " + ORB + " at his hip, framed against the big "
     "softened moon and drifting steam clouds; the cyan core is the only bright light", "Very slow push-in. Quiet wind",
     "v3 sp14 の別演出（月のシルエット）"),
    ("v4_p1_slip_below", 124, R["zeff"] + [E["copper"]],
     "seen from below, " + ZEFF + " slips on the wet copper, feet shooting out from under him, arms windmilling "
     "comically, the roofs tilting behind", "Static low angle, small shake on impact. Squeak, thud",
     "v3 sp15 の別演出（真下から）"),
    ("v4_p1_orbroll_fore", 124, R["orb"] + [E["copper"]],
     "extreme low angle: " + ORB + " rolls toward the lens across copper roof panels, cyan glow smearing on the wet "
     "metal, the dark sky and chimneys above", "Very slow push-in along the roll. Small rolling hum",
     "v3 sp16 の別演出（orb 目線）"),
    ("v4_p1_candela_shadow", 124, R["cat"] + R["orb"] + [E["copper"]],
     "low angle as " + CAT + " trots into frame toward " + ORB + ", looking bigger than it is; its shadow stretches "
     "long across the copper", "Low angle slow push-in. Tiny bell jingle", "v3 sp17 の別演出（影）"),
    ("v4_p1_snatch_front", 124, R["cat"] + R["orb"] + [E["copper"]],
     "front view: " + CAT + " takes the top valve of " + ORB + " gently in its mouth and lifts it, the cyan glow "
     "lighting its white muzzle and whiskers", "Static, slight push-in. Soft bell chime",
     "v3 sp45 の別演出（正面）"),
    ("v4_p1_feed_side", 124, R["zeff"] + R["cat"] + [E["roofs"]],
     "a flat side-on two-shot " + ROOFS + ": " + ZEFF + " crouches low with one gloved hand out offering a small "
     "piece of dried food, " + CAT + " walks in from the right and sniffs his palm", "Static, very slow push-in. Quiet wind",
     "v3 sp21 の別演出（真横 2 ショット）"),
    ("v4_p1_endcard_close", 124, R["cat"] + R["orb"] + [E["sky"]],
     "a closer end-card: " + CAT + " sits on an iron railing holding " + ORB + " in its mouth, the cyan glow lighting "
     "its face, the big softened moon behind; empty night sky above for a title", "Very slow push-in. Quiet hum",
     "v3 sp48 の別演出（寄り）"),
]

# P2: 長尺（8.7〜12.3 秒・1 カット内で 2 段の動き）
P2 = [
    ("v4_p2_j1_long", 209, R["zeff"] + [E["roofs"]],
     ZEFF + " sprints three hard strides along the ridge, plants his foot and launches himself across the gap, "
     "hanging in the air with his scarf streaming, then reaching for the far roof edge",
     "Side tracking that rises with the jump. Footfalls, wind", "sp01 の長尺化（助走→跳躍→空中）"),
    ("v4_p2_run_long", 209, R["zeff"] + [E["roofs"]],
     ZEFF + " runs hard away from the workshop, glances back over his shoulder with a cocky grin, then leaps over a "
     "chimney stack and keeps running", "Fast side tracking, small whip pan on the glance. Footfalls, wind",
     "sp04 の長尺化（逃走→振り返り→跳躍）"),
    ("v4_p2_vault_long", 277, R["zeff"] + [E["rail"]],
     ZEFF + " runs along the roof, plants one hand on an iron railing and vaults over it, lands in a crouch, then "
     "rises and snaps his head to the right where a shadow falls",
     "Side tracking that follows him over the railing. Glove slap, boots, wind", "sp06 の長尺化（走る→vault→着地→見上げる）"),
    ("v4_p2_slide_long", 209, R["zeff"] + [E["copper"]],
     ZEFF + " drops and slides on his hip across wet copper plates, coming up onto one knee at the far end, then "
     "sprints on without stopping", "Low tracking with the slide, rising as he climbs to his feet. Metal scrape",
     "sp07 の長尺化（滑る→立ち上がる→走る）"),
    ("v4_p2_drop_roll_long", 277, R["zeff"] + [E["copper"]],
     ZEFF + " drops from the roof edge into the lower courtyard, tucks into a roll, comes up on his feet, shakes his "
     "scarf straight and looks up at the roofs", "Vertical tilt following the drop, holds on the rise. Thud, cloth",
     "sp13 の長尺化（落下→ロール→立ち上がり→見上げる）"),
    ("v4_p2_pose_long", 209, R["zeff"] + R["orb"] + [E["sky"]],
     ZEFF + " straightens up " + ROOFS + " and settles into a smug hero pose holding " + ORB + ", then looks down at "
     "it, and his grin widens as the cyan light flickers on his face", "Very slow push-in. Quiet wind",
     "sp14 の長尺化（ポーズ→orb を見る→笑う）"),
    ("v4_p2_slip_long", 209, R["zeff"] + [E["copper"]],
     ZEFF + " slips on the wet copper, falls flat on his back, lies still for a beat, then props himself up on his "
     "elbows and gives a sheepish grin", "Static, slight push-in. Squeak, thud",
     "sp15 の長尺化（滑る→倒れる→起き上がる）"),
    ("v4_p2_lyra_rise_long", 294, R["lyra"] + [E["sky"]],
     "close on " + LYRA + "'s boot as it settles on the roof edge, then her whole body rises into frame as the brass "
     "wings unfold with cyan edges, her chest core pulsing, until she hovers against the moon",
     "Slow vertical rise from boot to face. Servo whine, wing clack", "sp35→sp03 の長尺化（起動→翼→浮上）"),
    ("v4_p2_sneak_long", 209, R["zeff"] + [E["copper"]],
     ZEFF + " creeps on hands and knees along the roof edge, stops, closes one eye to peek down over the pediment, "
     "then grins and wiggles his fingers", "Very slow push-in. Quiet wind, a single breath",
     "sp43 の長尺化（忍び寄る→覗く→ほくそ笑む）"),
    ("v4_p2_relief_long", 209, R["dr"] + [E["lab"]],
     DR + " stares out over the steam city, rubs one hand over his mustache, lets his shoulders drop with a sigh, "
     "then a small warm smile appears", "Very slow push-in. Quiet hum, distant steam",
     "sp46 の長尺化（見る→ため息→微笑む）"),
]

# P3: 新機軸（未使用の動き・カメラ）
P3 = [
    ("v4_p3_wallrun", 124, R["zeff"] + [E["brick"]],
     ZEFF + " runs horizontally along a vertical brick wall, body sideways to the ground, three steps of contact, "
     "scarf streaming, then leaps away at the end", "Side tracking that tilts with the wall. Boot scrapes, wind",
     "新機軸: wall-run（壁走り）"),
    ("v4_p3_climb", 124, R["zeff"] + [E["pipe"]],
     "low angle: " + ZEFF + " climbs a run of brass pipes and a chain ladder bolted to a chimney stack, hand over "
     "hand, looking down once, then up toward the roof edge", "Low angle, slow tilt up with him. Pipe rattle",
     "新機軸: climb（パイプ登り）"),
    ("v4_p3_longvault", 124, R["zeff"] + [E["roofs"]],
     ZEFF + " runs and takes a long dive-vault over a wide gap, body horizontal and outstretched, both hands reaching "
     "the far parapet", "Side tracking, slight slow-down at the apex. Wind rush", "新機軸: long vault"),
    ("v4_p3_slide_roll", 124, R["zeff"] + [E["copper"]],
     ZEFF + " slides on his hip across the copper and flows straight into a shoulder roll, coming up on one knee with "
     "his scarf settling", "Low tracking with the slide, dropping with the roll. Metal scrape, cloth",
     "新機軸: slide→roll 連結"),
    ("v4_p3_whippan_cat", 124, R["cat"] + [E["rail"]],
     "the head of " + CAT + " snaps from left to right as its eyes lock on something off-screen, ears swivelling, the "
     "amber vapor lamps smearing across the frame with the whip", "Fast whip pan with the turn. Tiny bell",
     "新機軸: whip pan（猫）"),
    ("v4_p3_tilt_lyra_up", 124, R["lyra"] + [E["city"]],
     "a vertical tilt rising from the amber-lit street far below up along the steam clouds to " + LYRA + " hovering "
     "against the night sky, wings lit cyan", "Vertical tilt up, fast. Wind, distant city hum",
     "新機軸: 縦追従ティルト（リラ）"),
    ("v4_p3_overhead_chase", 124, R["zeff"] + [E["roofs"]],
     "a top-down crane shot far above the roofs: " + ZEFF + " runs left to right along a ridge between chimneys, his "
     "scarf and the steam clouds pointing the way", "Top-down crane, tracking left to right. Footfalls, wind",
     "新機軸: 俯瞰追走（クレーン）"),
    ("v4_p3_snapzoom_pull", 124, R["dr"] + [E["lab"]],
     DR + "'s face as he leans in with a suspicious squint, then a quick snap zoom on his eyes followed by a fast "
     "pull back revealing the empty pedestal", "Snap zoom in, fast pull back. Riser, steam hiss",
     "新機軸: 急寄り→引き（2 段）"),
]

# 対決（逃走者ゼフ × 追跡者リラ）: 8 シーン × 3 パターン = 24 本。参照は 4 枚（env なし）
Z2 = R["zeff"] + R["lyra"]
DUEL = [
    # ---- dz01 屋根の上で対峙 ----
    ("v4_dz01_a_standoff", 124, Z2 + [E["roofs"]],
     "A tense two-shot " + ROOFS + ": on the left " + ZEFF + " stands with " + ORB + " clutched to his chest, on the "
     "right " + LYRA + " hovers just above the roof with her wings half spread and steam curling between them; a wide "
     "gap of empty roof separates them", "Static wide two-shot, very slow push-in. Wind, distant chimneys",
     "対決 dz01-A 対峙（真横・間合い）"),
    ("v4_dz01_b_standoff_long", 209, Z2 + [E["roofs"]],
     "A high-angle two-shot " + ROOFS + ": " + ZEFF + " on the left hugging " + ORB + ", " + LYRA + " on the right "
     "landing lightly; the camera then pushes in fast until both faces fill the frame, then pulls back as the steam "
     "swirls up between them", "High angle → fast push-in to the two faces → pull back. Steam hiss, wind",
     "対決 dz01-B 長尺（俯瞰→急寄り→引き）"),
    ("v4_dz01_c_standoff_whip", 124, Z2 + [E["roofs"]],
     "The camera whips sideways along the copper roof and stops on " + ZEFF + " holding " + ORB + ", then " + LYRA +
     " slams into frame from the right with her wings thrown wide and her hair blown back, stopping a hand's width "
     "from him", "Whip pan right into the two-shot, hard stop. Wing clack, wind gust",
     "対決 dz01-C whip pan でリラが飛び込む"),
    # ---- dz02 急接近 ----
    ("v4_dz02_a_dashin", 124, Z2 + [E["copper"]],
     "Side two-shot: " + LYRA + " skims in low from the right with a burst of white steam, " + ZEFF + " stumbles "
     "backwards on the left grabbing at his scarf, the space between them shrinking fast", 
     "Fast side tracking with her, small push-in. Steam burst, boots scrape", "対決 dz02-A 急接近（真横）"),
    ("v4_dz02_b_pass", 277, Z2 + [E["roofs"]],
     "Side two-shot: " + LYRA + " rushes in from the right and passes " + ZEFF + " closely enough to blow his scarf "
     "sideways, she brakes hard and turns in the air, he spins around to face her again, both now breathing hard",
     "Fast side tracking, whip pan with the turn, hold on both. Wind, wing brake", "対決 dz02-B 長尺（接近→すれ違い→振り返り）"),
    ("v4_dz02_c_shadow_tilt", 124, Z2 + [E["copper"]],
     "A vertical tilt following a fast shadow that slides over the copper roof and lands on " + ZEFF + " looking up in "
     "alarm, then reveals " + LYRA + " descending right above him with wings spread", "Vertical tilt down, fast. Whoosh",
     "対決 dz02-C 縦ティルト（落ちる影）"),
    # ---- dz03 空中の追いかけ ----
    ("v4_dz03_a_aerial", 124, Z2 + [E["roofs"]],
     "A high overhead shot: " + LYRA + " sweeps from the upper right with her wings fully spread while " + ZEFF +
     " leaps left to right across a gap far below her, scarf and steam trailing; the two are stacked in the same frame",
     "Overhead crane tracking left to right. Wind, wing beat", "対決 dz03-A 空中（俯瞰追走）"),
    ("v4_dz03_b_aerial_long", 209, Z2 + [E["sky"]],
     "A wide night shot: " + ZEFF + " launches off a roof and hangs in the air, " + LYRA + " rises into the same "
     "frame from the right until they level out side by side against the big softened moon, then she dives and he "
     "drops away", "Wide, slow rise with the leap, then fast follow as they part. Wind",
     "対決 dz03-B 長尺（跳躍→空中で並ぶ→離れる）"),
    ("v4_dz03_c_aerial_low", 124, Z2 + [E["sky"]],
     "A low angle from below: " + ZEFF + " flies overhead from left to right, filling the frame, with " + LYRA +
     " diving after him just behind, both silhouetted against the moon and steam clouds",
     "Low angle facing up, fast tracking. Wind rush", "対決 dz03-C 低角トラッキング（真下から）"),
    # ---- dz04 壁際に追い詰められる ----
    ("v4_dz04_a_cornered", 124, Z2 + [E["brick"]],
     "Over-the-shoulder two-shot: in the foreground the back of " + LYRA + "'s shoulder and wing, beyond her " +
     ZEFF + " is backed against a brick wall holding " + ORB + " behind him, chest heaving",
     "Static over-the-shoulder, slow push-in. Wind, brick dust", "対決 dz04-A 壁際（肩越し）"),
    ("v4_dz04_b_closing", 277, Z2 + [E["brick"]],
     "A two-shot at the wall: " + LYRA + " steps closer to " + ZEFF + ", cage of brass wing around him, he holds " +
     ORB + " behind his back, then she leans in and he breaks into a defiant grin",
     "Slow push-in as she closes in, hold on his grin. Wing creak, breath",
     "対決 dz04-B 長尺（詰める→囁く→笑う）"),
    ("v4_dz04_c_orbit", 124, Z2 + [E["brick"]],
     "A 360-degree orbit shot around " + ZEFF + " backed against the brick wall and " + LYRA + " facing him, the "
     "camera circling both of them while the amber city light sweeps behind",
     "Full 360-degree circular orbit. Wind, low hum", "対決 dz04-C 360°オービット（768×768）", 768, 768),
    # ---- dz05 にらみ合い（顔） ----
    ("v4_dz05_a_eyeline", 124, Z2 + [E["sky"]],
     "A tight two-shot of two faces in profile, " + ZEFF + "'s face on the left and " + LYRA + "'s face on the right "
     "facing each other across a narrow gap, shallow depth of field, the cyan light of the orb flickering on both",
     "Static, very slow push-in. Quiet wind", "対決 dz05-A にらみ合い（両顔プロフィール）"),
    ("v4_dz05_b_eyeline_long", 209, Z2 + [E["sky"]],
     "Tight two-shot of the two faces: " + ZEFF + " narrows his eyes, " + LYRA + "'s cyan pupils contract, the camera "
     "drifts from their eyes down to the glowing " + ORB + " between them, then back up to her face",
     "Slow drift down to the orb and back up. Quiet hum", "対決 dz05-B 長尺（視線→目→orb→顔）"),
    ("v4_dz05_c_snap", 124, Z2 + [E["sky"]],
     "A quick snap zoom from a medium two-shot into " + ZEFF + "'s eyes, then a fast pull back revealing both of them "
     "standing motionless, " + LYRA + " in the air", "Snap zoom in, fast pull back. Riser", "対決 dz05-C 急寄り→引き"),
    # ---- dz06 手が伸びる ----
    ("v4_dz06_a_reach", 124, Z2 + [E["copper"]],
     "Close two-shot at chest height: " + ZEFF + " clutches " + ORB + " on the left while " + LYRA + "'s pale hand "
     "reaches in from the right and he twists his torso away, the cyan light sliding across both",
     "Static, quick small push-in. Cloth strain, servo whir", "対決 dz06-A 手が伸びる（胸元）"),
    ("v4_dz06_b_reach_long", 277, Z2 + [E["copper"]],
     "Close two-shot: " + LYRA + "'s hand reaches toward " + ORB + " in " + ZEFF + "'s arms, he twists and ducks away, "
     "she catches only the edge of his scarf, then he plants his feet again and grins",
     "Tight tracking with the twist, hold on the grin. Cloth snap, servo",
     "対決 dz06-B 長尺（伸びる→かわす→立て直す）"),
    ("v4_dz06_c_angleflip", 124, Z2 + [E["copper"]],
     "The camera starts high overhead on the two of them and snaps down to a low angle beside the copper roof as " +
     LYRA + "'s hand sweeps past " + ZEFF + " and he ducks under it", "Fast high-to-low angle change. Whoosh",
     "対決 dz06-C 俯瞰→低角の急角度チェンジ"),
    # ---- dz07 決着の一瞬 ----
    ("v4_dz07_a_offer", 124, Z2 + [E["sky"]],
     "Two-shot: " + ZEFF + " holds " + ORB + " out toward " + LYRA + " with both hands, offering it, while she stops "
     "dead in the air and her wings hold still; steam drifts between them",
     "Static, slow push-in. Wind stops, quiet hum", "対決 dz07-A 決着（差し出す）"),
    ("v4_dz07_b_offer_long", 209, Z2 + [E["sky"]],
     "Two-shot: " + ZEFF + " extends " + ORB + " toward " + LYRA + ", she reaches for it, then he snatches it back "
     "with a wide grin and she tilts her head, puzzled", "Slow push-in, hold on both reactions. Cloth snap",
     "対決 dz07-B 長尺（差し出す→引っ込める→笑う）"),
    ("v4_dz07_c_silhouette", 124, Z2 + [E["sky"]],
     "Silhouette two-shot against the big softened moon: " + ZEFF + " on the left holding " + ORB + " between them, " +
     LYRA + " on the right with her wings lowered; the cyan core is the only bright light on both figures",
     "Very slow push-in. Quiet wind", "対決 dz07-C 逆光シルエット"),
    # ---- dz08 対決のあと ----
    ("v4_dz08_a_sidebyside", 124, Z2 + R["cat"] + [E["roofs"]],
     "Two-shot " + ROOFS + ": " + ZEFF + " and " + LYRA + " stand shoulder to shoulder, both looking down to the right "
     "at " + CAT + " holding " + ORB + " in its mouth; nobody moves",
     "Static wide-ish two-shot, slow push-in. Quiet wind, a tiny bell", "対決 dz08-A 対決のあと（並ぶ）"),
    ("v4_dz08_b_sidebyside_long", 209, Z2 + R["cat"] + [E["roofs"]],
     "Two-shot " + ROOFS + ": " + ZEFF + " and " + LYRA + " stand together watching " + CAT + ", then " + LYRA +
     " crouches down beside the cat and points at it, " + ZEFF + " shrugs",
     "Slow push-in, small tilt down to the cat. Quiet, tiny bell", "対決 dz08-B 長尺（並ぶ→しゃがむ→指す）"),
    ("v4_dz08_c_overhead", 124, Z2 + R["cat"] + [E["roofs"]],
     "A high overhead shot: " + ZEFF + " and " + LYRA + " stand on either side of " + CAT + " which sits in the "
     "middle holding " + ORB + ", the three of them grouped on the copper roof with steam drifting past",
     "Overhead, very slow pull back. Quiet wind", "対決 dz08-C 俯瞰（3 者＋orb）"),
]


def entry_tuple(e):
    """(name, frames, refs, action, camera, note[, w, h]) を正規化。"""
    if len(e) >= 8:
        nm, fr, refs, act, cam, note, w, h = e[:8]
    else:
        nm, fr, refs, act, cam, note = e[:6]
        w, h = 864, 480
    return nm, fr, refs, act, cam, note, w, h


def main():
    os.makedirs(SPECS, exist_ok=True)
    cat = []
    for grp, lst in (("p1", P1), ("p2", P2), ("p3", P3), ("duel", DUEL)):
        for e in lst:
            nm, fr, refs, act, cam, note, w, h = entry_tuple(e)
            prompt = f"{STYLE} {act}. {cam}"
            open(os.path.join(OUT, nm + ".txt"), "w", encoding="utf-8").write(prompt + "\n")
            json.dump(spec(nm, prompt, refs, fr, w, h),
                      open(os.path.join(SPECS, nm + ".json"), "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
            cat.append({"name": nm, "group": grp, "frames": fr, "seconds": round(fr / 24.0, 2),
                        "w": w, "h": h, "refs": refs, "note": note,
                        "camera_audio": cam, "prompt": prompt})
    json.dump({"n": len(cat), "items": cat},
              open(os.path.join(OUT, "catalog_v4.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    from collections import Counter
    c = Counter(x["group"] for x in cat)
    lng = sum(1 for x in cat if x["frames"] > 124)
    print(f"wrote {len(cat)} prompts/specs -> {OUT}")
    print(dict(c), "long(>=209f):", lng)


if __name__ == "__main__":
    main()


