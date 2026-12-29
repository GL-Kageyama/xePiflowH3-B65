#!/usr/bin/env python3
"""Generate A2 fast-motion prompts, encode specs and manifest (45 cases, Singularity V3 evaluation)."""
import json
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO_ROOT, "prompts", "fast_motion")
SPECS = os.path.join(OUT, "a2_specs")

REFS = {
    "c02": ("anime/characters/c02_boy_neutral.png", "a young boy with short black hair"),
    "c03": ("anime/characters/c03_woman_neutral.png", "a woman with short dark hair"),
    "c04": ("anime/characters/c04_man_neutral.png", "a young man with short black hair"),
    "c05": ("anime/characters/c05_oldwoman_neutral.png", "an elderly woman with grey hair"),
    "c06": ("anime/characters/c06_oldman_neutral.png", "an elderly man with grey hair"),
    "c07": ("anime/characters/c07_cat_neutral.png", "a cat"),
    "c08": ("anime/characters/c08_dog_neutral.png", "a dog"),
    "c09": ("anime/characters/c09_robot_neutral.png", "a robot"),
    "c10": ("anime/characters/c10_dragon_neutral.png", "a dragon"),
}

STYLES = {
    "live": ("realistic live-action cinematic style", "realistic live-action cinematic style"),
    "anime2d": ("2D cel-shaded anime style", "2D cel-shaded anime style with clean line art and flat colors"),
    "watercolor": ("hand-painted watercolor style",
                   "hand-painted watercolor illustration style with soft washes and visible paper texture"),
    "3d": ("3D CG animated style", "3D CG animated style with smooth shading and cinematic lighting"),
    "sketch": ("black-and-white pencil sketch style",
               "black-and-white pencil sketch style with cross-hatching and rough graphite lines"),
}

PLACES = {
    "gym": ("a gym with heavy bags", "a bright gymnasium with a boxing ring and heavy bags"),
    "gym_court": ("a gym basketball court", "an indoor gymnasium basketball court with polished floor"),
    "park": ("a grassy park lawn", "a sunny park lawn with trees"),
    "arcade": ("a shopping arcade in daytime", "a covered shopping arcade with shops on both sides"),
    "forest": ("a forest clearing", "a forest clearing surrounded by tall trees"),
    "forest_path": ("a forest path", "a narrow forest path among tall trees"),
    "station": ("a station platform", "a train station platform with pillars and signage"),
    "beach": ("a sandy beach with breaking waves", "a sandy beach with breaking waves"),
    "warehouse": ("an industrial warehouse", "an industrial warehouse with crates and steel beams"),
    "mountain": ("a mountain summit with strong wind", "a rocky mountain summit with strong wind"),
    "neon": ("a neon-lit city street after rain", "a neon-lit city street after rain"),
    "rooftop": ("a rooftop at night", "a tall building rooftop at night with city lights"),
    "pier": ("a container pier", "a container pier with stacked shipping containers"),
    "pool": ("an indoor swimming pool", "an indoor swimming pool with a high diving board"),
}

MOTIONS = {
    "man_punch": ("throws a rapid combination of fast punches at a heavy bag",
                  "throws a rapid combination of fast punches at a heavy bag with sharp footwork, full-body shot",
                  "Sharp punches, exhales and the creak of the heavy bag.", "A driving percussive beat.", "格闘"),
    "boy_dash_jump": ("sprints across and leaps high",
                      "bursts into a full-speed sprint and leaps high with knees tucked at the end, wide shot",
                      "Quick footsteps and a sharp jump landing.", "An energetic upbeat rhythm.", "走る/跳ぶ"),
    "oldwoman_spin": ("performs a fast dancing turn with continuous spins",
                      "spins rapidly in a series of dancing turns with a fluttering skirt and raised arms, medium shot",
                      "Cloth swirl and soft footsteps.", "A light graceful waltz.", "回る/踊る"),
    "oldman_staff": ("spins a long wooden staff at high speed and swings it in sharp arcs",
                     "rotates a long wooden staff at high speed over the head and swings it in sharp cutting arcs, wide shot",
                     "Whistling staff whooshes and crisp strikes.", "A rhythmic taiko pulse.", "武術/道具"),
    "dog_run_leap": ("sprints at full speed and leaps to catch a flying disc",
                     "sprints rapidly and leaps into the air to catch a flying disc, low tracking shot",
                     "Fast nails on the ground and a cheerful bark.", "An upbeat playful rhythm.", "動物"),
    "robot_spin_punch": ("spins rapidly and unleashes a flurry of fast punches",
                         "spins rapidly on its base and throws a rapid flurry of punches with mechanical joints, medium shot",
                         "Mechanical whirs and metallic impacts.", "An electronic action beat.", "機械"),
    "dragon_dive": ("dives rapidly, banks sharply and lands",
                    "swoops down rapidly, banks sharply in mid-air and lands with wings spread, wide sweeping shot",
                    "A rushing wind and a deep resonant roar.", "An epic orchestral swell.", "幻想/飛行"),
    "two_chase": ("chases the other at full speed, weaving around",
                  "<Subject 1> chases <Subject 2> at full speed; they weave past each other and skid to a stop, dynamic wide shot",
                  "Quick footsteps and playful laughter.", "A lively playful tune.", "複数人/走る"),
    "skate_slalom": ("carves fast slalom turns on a skateboard",
                     "carves rapid slalom turns on a skateboard, low-angle tracking shot",
                     "Wheels rumbling and scraping on wet pavement.", "A hip-hop inflected beat.", "乗る"),
    "beach_wave": ("runs through the surf, kicking up water spray",
                   "sprints through shallow surf, kicking up bright water spray, low tracking shot",
                   "Splashing waves and fast footsteps in water.", "A bright coastal tune.", "走る/水"),
    "forest_flip": ("runs, leaps and flips to grab a branch",
                    "runs forward, jumps and executes a backflip to catch a tree branch, wide shot",
                    "Leaves rustling and a thud of landing.", "An adventurous orchestral phrase.", "跳ぶ/回る"),
    "rooftop_drop": ("leaps from a high rooftop and lands cleanly",
                     "leaps off the rooftop edge, drops quickly and lands in a crouch, dramatic wide shot",
                     "Wind rush and a solid landing thud.", "A tense cinematic pulse.", "落ちる"),
}
MOTIONS.update({
    "pool_dive": ("dives from a high board into the pool with a big splash",
                  "dives from a high diving board into the pool with a big splash, wide shot",
                  "Pool water splashing loudly.", "A light sporty rhythm.", "水/飛ぶ"),
    "dash": ("sprints across the frame at full speed",
             "sprints across the frame at full speed from left to right, panning wide shot",
             "Fast footsteps and wind.", "A driving beat.", "走る"),
    "flip": ("runs and performs a backflip",
             "takes a running start and performs a backflip, wide shot",
             "Footsteps and a quick landing.", "An energetic percussion.", "跳ぶ/回る"),
    "dance_spin": ("spins rapidly in a dance turn",
                   "spins rapidly in a series of dance turns, arms extended, medium shot",
                   "Cloth flutter and light footsteps.", "A graceful waltz.", "回る/踊る"),
    "dance_fast": ("performs a fast dance routine",
                   "performs a rapid dance routine with sharp arm movements and quick footwork, medium wide shot",
                   "Tap shoes and rhythmic claps.", "A fast dance groove.", "踊る"),
    "throw": ("hurls a heavy ball with a powerful throw",
              "winds up and hurls a heavy ball in a powerful throw, the ball arcs and drops, wide shot",
              "A grunt and the ball thudding down.", "A tense rhythmic pulse.", "投げる"),
    "jumpdown": ("jumps down from a high platform and lands",
                 "jumps down from a high platform and lands in a crouch, wide shot",
                 "Air rush and a firm landing.", "A punchy percussion.", "落ちる"),
    "rope": ("skips rope very fast with double unders",
             "skips rope at high speed with double-unders, full-body shot",
             "Rope whipping quickly on the floor.", "An upbeat rhythm.", "跳ぶ"),
    "turn_dash": ("spins around sharply and bursts into a sprint",
                  "spins around sharply and bursts into a sprint away from camera, wide shot",
                  "Quick pivot and fast footsteps.", "A driving beat.", "走る/切り返し"),
    "cloth_turn": ("spins as the long coat and hair whip wildly",
                   "spins sharply as the long coat and hair whip wildly in the wind, medium shot",
                   "Strong wind and snapping cloth.", "A dramatic ambient swell.", "布/物理"),
    "whip_pan": ("is revealed by a fast whip-pan",
                 "the camera whips rapidly across and locks onto <Subject 1>, who reacts quickly, dynamic shot",
                 "A whoosh of camera motion and ambient platform noise.", "A sharp percussive accent.", "カメラ"),
    "cat_leap": ("leaps from the ground onto a tree branch",
                 "crouches then leaps quickly onto a tree branch, low-angle shot",
                 "Soft paw thuds and leaves rustling.", "A light playful tune.", "動物"),
    "cloth_staff": ("spins a staff while the coat whips in the wind",
                    "swings a long staff in fast arcs as the long coat whips in the wind, wide shot",
                    "Staff whooshes and strong wind.", "A dramatic percussive swell.", "布+棒術"),
})
# id, refs, style, place, motion, block
CASES = [
    ("s1_man_gym_punch", ["c04"], "live", "gym", "man_punch", "subject"),
    ("s2_boy_park_dash_jump", ["c02"], "live", "park", "boy_dash_jump", "subject"),
    ("s3_oldwoman_arcade_spin", ["c05"], "live", "arcade", "oldwoman_spin", "subject"),
    ("s4_oldman_forest_staff", ["c06"], "live", "forest", "oldman_staff", "subject"),
    ("s5_two_station_chase", ["c03", "c04"], "live", "station", "two_chase", "subject"),
    ("s6_dog_beach_run", ["c08"], "live", "beach", "dog_run_leap", "subject"),
    ("s7_robot_warehouse_spin_punch", ["c09"], "live", "warehouse", "robot_spin_punch", "subject"),
    ("s8_dragon_mountain_dive", ["c10"], "live", "mountain", "dragon_dive", "subject"),
    ("p1_neon_skate", ["c03"], "live", "neon", "skate_slalom", "place"),
    ("p2_beach_wave_splash", ["c03"], "live", "beach", "beach_wave", "place"),
    ("p3_forest_flip", ["c03"], "live", "forest", "forest_flip", "place"),
    ("p4_rooftop_drop", ["c03"], "live", "rooftop", "rooftop_drop", "place"),
    ("p5_pool_dive", ["c03"], "live", "pool", "pool_dive", "place"),
    ("m1_neon_dash", ["c03"], "live", "neon", "dash", "motion"),
    ("m2_gym_flip", ["c03"], "live", "gym_court", "flip", "motion"),
    ("m3_park_dance_spin", ["c03"], "live", "park", "dance_spin", "motion"),
    ("m4_rooftop_dance", ["c03"], "live", "rooftop", "dance_fast", "motion"),
    ("m5_pier_throw", ["c03"], "live", "pier", "throw", "motion"),
    ("m6_warehouse_jumpdown", ["c03"], "live", "warehouse", "jumpdown", "motion"),
    ("m7_gym_rope", ["c03"], "live", "gym_court", "rope", "motion"),
    ("m8_arcade_turn_dash", ["c03"], "live", "arcade", "turn_dash", "motion"),
    ("m9_mountain_cloth", ["c03"], "live", "mountain", "cloth_turn", "motion"),
    ("m10_station_whip", ["c03"], "live", "station", "whip_pan", "motion"),
    ("t1_park_spin_anime", ["c03"], "anime2d", "park", "dance_spin", "style"),
    ("t2_park_spin_watercolor", ["c03"], "watercolor", "park", "dance_spin", "style"),
    ("t3_park_spin_3d", ["c03"], "3d", "park", "dance_spin", "style"),
    ("t4_park_spin_sketch", ["c03"], "sketch", "park", "dance_spin", "style"),
    ("x1_anime_man_gym_punch", ["c04"], "anime2d", "gym", "man_punch", "cross"),
    ("x2_watercolor_boy_forest_dash", ["c02"], "watercolor", "forest_path", "boy_dash_jump", "cross"),
    ("x3_two_neon_chase", ["c03", "c04"], "live", "neon", "two_chase", "cross"),
    ("x4_3d_robot_warehouse_spin_punch", ["c09"], "3d", "warehouse", "robot_spin_punch", "cross"),
    ("x5_dog_beach_splash", ["c08"], "live", "beach", "dog_run_leap", "cross"),
    ("x6_watercolor_oldwoman_park_spin", ["c05"], "watercolor", "park", "oldwoman_spin", "cross"),
    ("x7_anime_oldman_forest_staff", ["c06"], "anime2d", "forest", "oldman_staff", "cross"),
    ("x8_3d_dragon_mountain_dive", ["c10"], "3d", "mountain", "dragon_dive", "cross"),
    ("x9_sketch_dog_park_leap", ["c08"], "sketch", "park", "dog_run_leap", "cross"),
    ("x10_anime_two_arcade_chase", ["c03", "c04"], "anime2d", "arcade", "two_chase", "cross"),
    ("x11_watercolor_robot_rooftop_spin", ["c09"], "watercolor", "rooftop", "robot_spin_punch", "cross"),
    ("x12_3d_boy_gym_flip", ["c02"], "3d", "gym_court", "flip", "cross"),
    ("x13_oldwoman_beach_wave", ["c05"], "live", "beach", "beach_wave", "cross"),
    ("x14_anime_cat_park_leap", ["c07"], "anime2d", "park", "cat_leap", "cross"),
    ("x15_sketch_oldman_station_staff", ["c06"], "sketch", "station", "oldman_staff", "cross"),
    ("x16_3d_robot_pool_dive", ["c09"], "3d", "pool", "pool_dive", "cross"),
    ("x17_watercolor_oldman_mountain_cloth_staff", ["c06"], "watercolor", "mountain", "cloth_staff", "cross"),
    ("x18_dragon_neon_dive", ["c10"], "live", "neon", "dragon_dive", "cross"),
]
def build_prompt(refs, style, place, motion):
    st_short, st_long = STYLES[style]
    pl_short, pl_long = PLACES[place]
    m_sum, m_det, sound, music, _cls = MOTIONS[motion]
    if len(refs) == 1:
        _, desc = REFS[refs[0]]
        subj_def = (f"<Picture 1> is the identity reference for <Subject 1>, {desc}.\n"
                    f"<Subject 1> is {desc} from <Picture 1>.")
        ret = ("<Picture 1>: reference - identity of <Subject 1>.\n"
               "<Subject 1>: fully_preserved - identity and appearance preserved while performing the fast motion.")
        summ = (f"[reference image + action] <Subject 1> {m_sum} in {pl_short}, {st_short}, "
                "preserving identity from <Picture 1>.")
    else:
        d1, d2 = REFS[refs[0]][1], REFS[refs[1]][1]
        subj_def = (f"<Picture 1> is the identity reference for <Subject 1>, {d1}.\n"
                    f"<Picture 2> is the identity reference for <Subject 2>, {d2}.\n"
                    "<Subject 1> is the person from <Picture 1>. <Subject 2> is the person from <Picture 2>.")
        ret = ("<Picture 1>: reference - identity of <Subject 1>.\n"
               "<Picture 2>: reference - identity of <Subject 2>.\n"
               "<Subject 1> and <Subject 2>: fully_preserved - identities preserved while performing the fast motion.")
        summ = (f"[reference images + action] <Subject 1> {m_sum} in {pl_short}, {st_short}, "
                "preserving identities from <Picture 1> and <Picture 2>.")
    det = m_det if m_det.startswith("<Subject") else "<Subject 1> " + m_det
    return (
        "a2_fast_motion\n"
        "subject_definitions:\n" + subj_def + "\n\n"
        "summary:\n" + summ + "\n\n"
        "retention_analysis:\n" + ret + "\n\n"
        "detailed_description:\n"
        f"The target video is in {st_long}.\n"
        f"[Shot 1] {det} The setting is {pl_long}. The camera follows the fast motion smoothly.\n\n"
        f"overall_soundscape: {sound}\n"
        f"non_diegetic_music: {music}\n"
    )


def main():
    os.makedirs(SPECS, exist_ok=True)
    manifest = []
    for cid, refs, style, place, motion, block in CASES:
        prompt = build_prompt(refs, style, place, motion)
        pfile = f"prompts/fast_motion/a2_{cid}.txt"
        with open(os.path.join(REPO_ROOT, pfile), "w", encoding="utf-8") as f:
            f.write(prompt)
        images = [REFS[r][0] for r in refs]
        spec = {"name": f"a2_{cid}", "prompt_file": pfile, "width": 864, "height": 480, "length": 124,
                "ref_image_size": "match", "images": images, "guides": []}
        sfile = f"prompts/fast_motion/a2_specs/a2_{cid}.json"
        json.dump(spec, open(os.path.join(REPO_ROOT, sfile), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        manifest.append({
            "id": cid, "cond_name": f"a2_{cid}", "prompt_file": pfile, "spec_file": sfile,
            "images": images, "block": block, "style": style, "place": place, "motion": motion,
            "class": MOTIONS[motion][4], "refs": refs, "wf": False, "rec": None, "note": "",
        })
    mpath = os.path.join(OUT, "a2_manifest.json")
    json.dump(manifest, open(mpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("manifest", mpath, "cases", len(manifest))


if __name__ == "__main__":
    main()




