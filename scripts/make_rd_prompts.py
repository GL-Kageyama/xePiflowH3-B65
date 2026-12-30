#!/usr/bin/env python3
"""Generate 10 shot-direction catalog: 24 prompts, R2V specs and manifest (prompts/shot_direction/).

Every case is a 'staged' 5s cut: 2-stage camera + reveal/reaction/insert/foreground layering.
Group C chain cases with mode 'i2va' are I2V continuations (no R2V spec / cond).
"""
import json
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO_ROOT, "prompts", "shot_direction")
SPECS = os.path.join(OUT, "rd_specs")

BG = {
    "a1": ("W-A", "rooftops of a steampunk city (brass pipes, water tanks, chimneys, railings, high above the streets)",
           "photorealistic live-action cinematic steampunk city rooftops with brass pipes, water tanks, chimneys and railings; high above the streets; daytime clear light"),
    "a2": ("W-A", "a steampunk market street (canopies, shops, steam vents)",
           "photorealistic live-action cinematic steampunk market street with canopies, shopfronts, brass pipes and steam vents; daytime"),
    "a3": ("W-A", "the interior of a giant clock tower (huge brass gears, shafts, steam pipes)",
           "photorealistic live-action cinematic interior of a giant clock tower with enormous brass gears, rotating shafts and steam pipes; dramatic shafts of light"),
    "a4": ("W-A", "steel beams and a hanging crane high between towers",
           "photorealistic live-action cinematic steel beams and a hanging crane high between steampunk towers; the city far below"),
    "b1": ("W-B", "a wet cobblestone street at night lit by gas lamps (steam vents, red brick shops)",
           "photorealistic live-action cinematic wet cobblestone street at night lit by gas lamps, steam vents and red brick shops; steampunk"),
    "b2": ("W-B", "an old train station platform and iron viaduct at night (steam locomotive)",
           "photorealistic live-action cinematic old train station platform and iron viaduct at night with a steam locomotive and gas lamps; steampunk"),
    "b3": ("W-B", "an airship dock at night (moored airships, brass gangways, gas lamps)",
           "photorealistic live-action cinematic airship dock at night with moored airships, brass gangways and gas lamps; steampunk"),
    "c1": ("W-C", "stone steps of a Japanese shrine with a torii gate (cherry blossoms, steam machinery)",
           "photorealistic live-action cinematic Japanese shrine stone steps with a torii gate, cherry blossoms, steam machinery and brass pipes; wa-steampunk"),
    "c3": ("W-C", "a narrow onsen-town street at dusk (wooden buildings, lanterns, steam vents)",
           "photorealistic live-action cinematic narrow onsen-town street at dusk with wooden buildings, lanterns, steam vents and brass pipes; wa-steampunk"),
}

CHAR = {
    "ch1": "young courier girl with short black hair, brass goggles, worn brown leather jacket, satchel",
    "ch2": "young male mechanic with short brown hair, work overalls, tool belt, goggles pushed up",
    "ch3": "elderly inventor man with white beard, round glasses, long coat, cane",
    "ch5": "brass clockwork android girl with visible gears at the joints and a porcelain face",
}

STYLE_RULE_1 = ("STYLE RULE: the character <Subject 1> is rendered in 2D cel-shaded anime style with clean line art; "
                "the environment and background are photorealistic live-action cinematic steampunk. Keep these two looks separate.")
STYLE_RULE_2 = ("STYLE RULE: both <Subject 1> and <Subject 2> are rendered in 2D cel-shaded anime style with clean line art; "
                "the environment and background are photorealistic live-action cinematic steampunk. Keep the anime characters "
                "and the live-action environment clearly separate.")

CASES = [
    # ---- R: reveal + reaction ----
    dict(id="r1_pursuer_night", group="R", bg="b1", chars=["ch2"], elements="1,2,3",
         action="stops on the wet night street as a huge brass clockwork pursuer rises up behind him; he spins around, eyes wide, and gasps",
         camera="the camera holds a wide medium shot with him small in the street while the pursuer rises behind him, then snaps into a fast crash push-in on his face",
         sound="Heavy mechanical clanks and a sharp gasp."),
    dict(id="r2_airship_tilt", group="R", bg="a1", chars=["ch1"], elements="1,2,3",
         action="stands on the rooftop as a huge steampunk airship passes overhead; she looks up in awe and then turns back toward the camera",
         camera="the camera starts close on her face, tilts up fast to the airship passing overhead, then whips back down and pushes in on her face",
         sound="A deep airship engine drone and wind."),
    dict(id="r3_floor_gives", group="R", bg="a3", chars=["ch2"], elements="1,2,3",
         action="the iron plate under his feet drops away and he falls into the clock tower, arms flailing",
         camera="the camera holds a medium shot as the floor gives way, then plunges into a steep top-down view following him down",
         sound="Rending metal and a long falling shout."),
    dict(id="r4_gate_opens", group="R", bg="b2", chars=["ch5"], elements="1,2,3",
         action="stands with her back to the camera in front of a closed iron gate; the gate swings open with blinding light and she turns her head toward it",
         camera="the camera starts behind her in a medium wide shot, pushes toward the opening gate, then swings around to her face",
         sound="Grinding iron and a swell of light hum."),
    dict(id="r5_steam_reveal", group="R", bg="a2", chars=["ch1"], elements="1,2,3,4",
         action="the thick steam clears to reveal a clockwork pursuer standing in the market; she freezes and gasps",
         camera="the camera looks across the market through drifting steam, then the instant the steam clears it pushes in fast on her face",
         sound="A hiss of steam and a sharp breath."),
    dict(id="r6_shadow_wall", group="R", bg="b1", chars=["ch3"], elements="1,2,3",
         action="a giant shadow of a mechanical pursuer creeps across the brick wall; the old inventor turns around in alarm",
         camera="the camera pans along the brick wall following the creeping shadow, then swings to the old inventor's face and pushes in fast",
         sound="Slow heavy footsteps and a creak of metal."),
    # ---- I: insert + eyeline ----
    dict(id="i1_gear_to_face", group="I", bg="a3", chars=["ch3"], elements="1,3,5",
         action="his hands turn a small brass gear, then he looks up and stares at a glowing steam core between the giant gears",
         camera="the camera starts on a tight insert of his hands and the gear, rises to his face, then pushes toward the glowing core",
         sound="A soft click of brass and a rising hum."),
    dict(id="i2_key_grab", group="I", bg="a2", chars=["ch1"], elements="1,3,5",
         action="a brass key falls through the air; her hand darts out and catches it, and she looks up",
         camera="the camera follows the falling key down, holds tight on her hand catching it, then rises to her face",
         sound="A metallic clink and a sharp breath."),
    dict(id="i3_window_figure", group="I", bg="b2", chars=["ch2"], elements="1,3,5",
         action="he notices a dark figure moving behind the station window; he turns his head toward it and stares",
         camera="the camera starts on the window where a figure moves in the dark, cuts to his face, then pushes toward the window",
         sound="Distant station echoes and a low hum."),
    dict(id="i4_edge_look", group="I", bg="a4", chars=["ch1"], elements="1,3,5",
         action="her boots stop at the edge of a steel beam; she looks down at the city far below",
         camera="the camera starts tight on her boots at the beam edge, then pulls back and up into a high wide view of the beams and the streets far below",
         sound="Wind and a distant city rumble."),
    dict(id="i5_core_glow", group="I", bg="a3", chars=["ch5"], elements="1,3,5",
         action="the steam core set in her chest begins to glow; light spills across her porcelain face and she looks down at it",
         camera="the camera starts on an insert of her chest as the core ignites, rises to her face, and pushes in as the glow lights it",
         sound="A swelling energy hum."),
    dict(id="i6_robot_eye_on", group="I", bg="b1", chars=["ch5"], elements="1,3,5",
         action="the clockwork android's eyes ignite with light; she raises her head and stares straight ahead",
         camera="the camera holds an extreme close-up on the eyes as they light up, then snaps into a tight push-in on her face",
         sound="A sharp electrical ignite and a servo whir."),
    # ---- F: foreground layering ----
    dict(id="f1_pipe_through", group="F", bg="a1", chars=["ch1"], elements="1,4",
         action="sprints past behind a row of brass pipes and bursts out into the open",
         camera="the camera holds a fixed wide shot with thick brass pipes in the foreground; as she bursts out from behind them it swings into a fast tracking medium close-up beside her",
         sound="Fast footsteps and a whoosh."),
    dict(id="f2_crossing", group="F", bg="a1", chars=["ch2", "ch5"], elements="2,4",
         action="in the background a clockwork android marches forward while he dashes across the foreground from left to right, glancing back at it",
         camera="the camera holds on the android advancing in the background through the foreground pipes, then whips after him as he crosses the foreground and pushes in",
         sound="Marching metal steps and rapid running."),
    dict(id="f3_gear_gap", group="F", bg="a3", chars=["ch3"], elements="1,4",
         action="peers through the gap between two giant spinning gears; a gear turns across and hides him, then he appears again",
         camera="the camera looks through the gap between the giant gears; a gear rotates across and blocks the view, then the camera pushes in as he reappears",
         sound="Deep gear rumbling and a held breath."),
    dict(id="f4_steam_emerge", group="F", bg="a2", chars=["ch1"], elements="1,4",
         action="bursts out of a thick cloud of steam, running toward the camera",
         camera="the camera holds a fixed wide shot through heavy steam; the moment she emerges it pushes in fast alongside her",
         sound="A burst of steam and running footsteps."),
    dict(id="f5_birds_flurry", group="F", bg="a1", chars=["ch1"], elements="1,2,4",
         action="a flock of pigeons explodes into the air in the foreground as she sprints through them",
         camera="the camera holds a medium shot behind the pigeons; they burst across the foreground and hide her, then the camera pushes in through the feathers onto her running figure",
         sound="A rush of wings and fast footsteps."),
    dict(id="f6_ots_pursuer", group="F", bg="a1", chars=["ch1", "ch5"], elements="3,4",
         action="she sees the clockwork android closing in behind her; she stares at it over her shoulder and then turns to run",
         camera="the camera holds an over-the-shoulder medium shot past her shoulder onto the android, pushes in slightly, then swings to her face",
         sound="Heavy approaching steps and a sharp breath."),
    # ---- C: continuity chains (a = base R2V, b = I2V continuation) ----
    dict(id="c1a_run", group="C1", bg="a1", chars=["ch1"], elements="",
         action="sprints across the rooftop at full speed",
         camera="the camera tracks alongside her at speed",
         sound="Fast footsteps and wind."),
    dict(id="c1b_turn", group="C1", chars=["ch1"], bg=None, mode="i2va", elements="1,2,3,6",
         action="she glances back over her shoulder as a clockwork pursuer rises over the roof edge behind her",
         camera="the camera starts tracking, whips to the pursuer behind her, then snaps into a fast crash push-in on her face",
         sound="Mechanical clanks and a sharp whoosh."),
    dict(id="c2a_reach", group="C2", bg="a3", chars=["ch2"], elements="",
         action="spots a glowing steam core deep between the giant gears and reaches his hand into the gap",
         camera="the camera holds a medium shot and pushes in on his hand reaching between the gears",
         sound="Soft ticking gears and a faint hum."),
    dict(id="c2b_react", group="C2", chars=["ch2"], bg=None, mode="i2va", elements="1,2,3,6",
         action="the instant his fingers touch the core the machinery roars to life and he recoils",
         camera="the gears lurch into motion and the camera snaps into a rapid push-in on his startled face",
         sound="A grinding roar and a sharp gasp."),
    dict(id="c3a_gate", group="C3", bg="b2", chars=["ch1"], elements="",
         action="stands in front of a closed iron gate with her back to the camera, catching her breath",
         camera="the camera holds a steady medium wide shot from behind her",
         sound="Fast breathing and distant station steam."),
    dict(id="c3b_open", group="C3", chars=["ch1"], bg=None, mode="i2va", elements="1,2,3,6",
         action="the iron gate grinds open and blinding light floods over her; she lifts her head and turns",
         camera="the gate opens and light spills in; the camera pushes through the light and swings around to her face",
         sound="Grinding iron and a swell of light hum."),
]


def build_prompt(c):
    chars = c["chars"]
    if c.get("bg"):
        bg_short, bg_long = BG[c["bg"]][1], BG[c["bg"]][2]
    else:
        bg_short, bg_long = "a steampunk city", "photorealistic live-action cinematic steampunk city"
    lines = []
    if len(chars) == 1:
        lines.append("<Picture 1> is the identity reference for <Subject 1>: %s, 2D cel-shaded anime character." % CHAR[chars[0]])
        if c.get("bg"):
            lines.append("<Picture 2> is the background reference: %s (photorealistic live-action environment)." % bg_short)
        ret = ("<Picture 1>: reference - identity and 2D cel-shaded anime character style of <Subject 1>.\n"
               "<Picture 2>: reference - photorealistic live-action background and environment.")
        summ = ("[reference images + action] <Subject 1> %s in %s; the character is 2D cel-shaded anime, "
                "the background is photorealistic live-action." % (c["action"], bg_short))
        rule = STYLE_RULE_1
        shot = "[Shot 1] <Subject 1> %s. The setting is %s. Camera: %s." % (c["action"], bg_long, c["camera"])
    else:
        lines.append("<Picture 1> is the identity reference for <Subject 1>: %s, 2D cel-shaded anime character." % CHAR[chars[0]])
        lines.append("<Picture 2> is the identity reference for <Subject 2>: %s, 2D cel-shaded anime character." % CHAR[chars[1]])
        lines.append("<Picture 3> is the background reference: %s (photorealistic live-action environment)." % bg_short)
        ret = ("<Picture 1>: reference - identity and 2D cel-shaded anime character style of <Subject 1>.\n"
               "<Picture 2>: reference - identity and 2D cel-shaded anime character style of <Subject 2>.\n"
               "<Picture 3>: reference - photorealistic live-action background and environment.")
        summ = ("[reference images + action] <Subject 1> and <Subject 2> %s in %s; both characters are 2D cel-shaded anime, "
                "the background is photorealistic live-action." % (c["action"], bg_short))
        rule = STYLE_RULE_2
        shot = "[Shot 1] <Subject 1> and <Subject 2>: %s. The setting is %s. Camera: %s." % (c["action"], bg_long, c["camera"])
    return (
        "rd_shot_direction\n"
        "subject_definitions:\n" + "\n".join(lines) + "\n\n"
        "summary:\n" + summ + "\n\n"
        "retention_analysis:\n" + ret + "\n\n"
        "detailed_description:\n" + rule + "\n" + shot + "\n\n"
        "overall_soundscape: " + c["sound"] + "\n"
        "non_diegetic_music: A driving steampunk adventure score.\n"
    )


def main():
    os.makedirs(SPECS, exist_ok=True)
    manifest = []
    for c in CASES:
        cid = c["id"]
        pfile = "prompts/shot_direction/rd_%s.txt" % cid
        open(os.path.join(REPO_ROOT, pfile), "w", encoding="utf-8").write(build_prompt(c))
        mode = c.get("mode", "r2v")
        images = []
        sfile = None
        if mode == "r2v":
            images = ["film_steam/char_%s.png" % ch for ch in c["chars"]] + ["film_steam/bg_%s.png" % c["bg"]]
            sfile = "prompts/shot_direction/rd_specs/rd_%s.json" % cid
            spec = {"name": "rd_%s" % cid, "prompt_file": pfile, "width": 864, "height": 480, "length": 124,
                    "ref_image_size": "match", "images": images, "guides": []}
            json.dump(spec, open(os.path.join(REPO_ROOT, sfile), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        manifest.append({
            "id": cid, "cond_name": "rd_%s" % cid if mode == "r2v" else None, "mode": mode,
            "prompt_file": pfile, "spec_file": sfile, "group": c["group"],
            "world": BG[c["bg"]][0] if c.get("bg") else "-", "bg": c.get("bg") or "-",
            "chars": c["chars"], "elements": c.get("elements", ""),
            "action": c["action"], "camera": c["camera"], "refs": images,
            "prev": None, "first": None, "wf": False, "rec": None, "note": "",
        })
    base_by_group = {m["group"]: m["id"] for m in manifest if m["mode"] == "r2v"}
    for m in manifest:
        if m["mode"] == "i2va":
            m["prev"] = "rd_%s" % base_by_group[m["group"]]
            m["first"] = "shot_direction/cont_%s.png" % m["id"]
    json.dump(manifest, open(os.path.join(OUT, "rd_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("cases", len(manifest), "r2v", sum(1 for m in manifest if m["mode"] == "r2v"),
          "i2va", sum(1 for m in manifest if m["mode"] == "i2va"))


if __name__ == "__main__":
    main()

