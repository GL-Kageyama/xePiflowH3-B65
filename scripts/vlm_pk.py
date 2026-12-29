#!/usr/bin/env python3
"""09 fast-motion-short rubric scoring with Qwen3-VL-8B (run after stopping H3 ComfyUI)."""
import json
import os
import sys
import time
from pathlib import Path
from PIL import Image

sys.path.insert(0, "/home/kage/xePiflowH3-B65/projects/3min_silent_film/scripts")
import vlm_audit as va  # noqa: E402

REPO = Path("/home/kage/xePiflowH3-B65")
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
R = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
EV = Path(R) / "verify_thirdparty" / "eval"
MAN = REPO / "prompts" / "film_steam" / "pk_manifest.json"
OUT = EV / "pk_vlm.json"

BEAT = {"c1": "起 (setup/beginning)", "c2": "承 (development)", "c3": "転 (turn/crisis)", "c4": "結 (resolution)"}

Q = (
    "Image 1 is a test strip from one AI-generated 5-second clip for a steampunk parkour short film. "
    "TOP row: 4 overview frames; BOTTOM row: 8 dense frames around the fastest moment.\n"
    "Scenario: world={world}; character={char}; action={action}; camera={camera}; method={method}.\n"
    "Fixed look: the CHARACTER must look 2D cel-shaded anime, the BACKGROUND must look photorealistic live-action.\n"
    "Score integers:\n"
    "  motion_complete (0-5): action readable/completed (0=absent,3=partial,5=clear)\n"
    "  speed_power (1-5): speed/power\n"
    "  structural_break (0-5): limb/face warping, 0=none\n"
    "  smear_ghost (0-5): trailing ghosts/double images, 0=none\n"
    "  temporal_consistency (0-5): flicker/identity change, 0=none\n"
    "  subject_preservation (0-5): character identity/appearance kept\n"
    "  style_match (1-5): matches the requested mixed style\n"
    "  style_separation (0-5): character clearly 2D anime AND background clearly photoreal live-action (0=mixed/collapsed, 5=clearly separated)\n"
    "  camera_readability (0-5): is the requested camera move readable (push-in/zoom/whip/tilt/tracking/aerial)?\n"
    "{beat_question}"
    "Return ONLY valid JSON with these keys plus a short \"notes\" string."
)
BEAT_Q = ("  beat_legibility (0-5): does the clip read as the story beat {beat}?\n")


def main():
    man = {c["id"]: c for c in json.load(open(MAN, encoding="utf-8"))}
    ids = list(man) + ["cont_sb1_c2", "cont_sb1_c3", "cont_sb1_c4"]
    res = {}
    if OUT.exists():
        try:
            res = json.load(open(OUT))
        except Exception:
            res = {}
    proc, model, dev = va.load_vlm("/home/kage/models/Qwen3-VL-8B-Instruct")
    for cid in ids:
        if cid in res:
            continue
        s = EV / f"pk_strip_{cid}.png"
        if not s.exists():
            print("MISSING strip", cid); continue
        c = man.get(cid, {})
        beatq = ""
        if cid.startswith("sb"):
            beatq = BEAT_Q.format(beat=BEAT.get(cid[-2:], "?"))
        q = Q.format(world=c.get("world", "W-A"), char=c.get("char", "ch1"), action=c.get("action", ""),
                     camera=c.get("camera", ""), method=c.get("method", "a"), beat_question=beatq)
        t0 = time.time()
        try:
            raw = va.ask(proc, model, dev, [Image.open(s).convert("RGB")], q, max_new_tokens=600)
        except Exception as ex:
            print("ERR", cid, ex); continue
        parsed = va.parse_json(raw) or {"raw": raw[:400]}
        res[cid] = {"parsed": parsed, "wall": round(time.time() - t0, 1)}
        print(cid, json.dumps(parsed, ensure_ascii=False)[:260], flush=True)
        json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("saved", OUT, "n", len(res))


if __name__ == "__main__":
    main()
