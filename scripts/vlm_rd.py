#!/usr/bin/env python3
"""10 shot-direction rubric scoring with Qwen3-VL-8B (+ 2 reference anchors). Run after stopping H3 ComfyUI."""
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
MAN = REPO / "prompts" / "shot_direction" / "rd_manifest.json"
OUT = EV / "rd_vlm.json"

EL = {"1": "2-stage camera (scale change)", "2": "a new element appears in frame",
      "3": "acting reaction", "4": "foreground/background layering", "5": "insert -> eyeline",
      "6": "continues the previous cut"}

Q = (
    "Image 1 is a test strip from one AI-generated 5-second clip for a steampunk parkour short film. "
    "TOP row: 4 overview frames (start, 1/3, 2/3, end); BOTTOM row: 8 dense frames around the fastest moment.\n"
    "This clip is supposed to be a RICHLY STAGED cut. Planned staging: {action}\nPlanned camera: {camera}\n"
    "Planned staging elements: {elements}\n"
    "Fixed look: the CHARACTER must look 2D cel-shaded anime, the BACKGROUND must look photorealistic live-action.\n"
    "Be STRICT. Most AI clips are mediocre: use 4-6 for average, 7-8 for good, 9-10 ONLY if it clearly matches "
    "an award-level staged film cut. Do not give 8+ easily.\n"
    "Score integers:\n"
    "  staging_depth (0-10): how many staging elements clearly read together in ONE continuous shot "
    "(2-stage camera with a real scale change, reveal of a new element, acting reaction, foreground layering, "
    "insert->eyeline). 0=flat single action, 5=average, 9-10=reference-level multi-beat staging.\n"
    "  reveal_clarity (0-5): if something new appears/turns on/opens, how clear is it (0=none/absent)\n"
    "  reaction_acting (0-5): how clearly the character's reaction (turn/gasp/awe/stare) reads\n"
    "  camera_dynamics (0-5): how dynamic and readable the camera work is (two stages visible)\n"
    "  motion_complete (0-5): planned action readable/completed (0=absent,3=partial,5=clear)\n"
    "  structural_break (0-5): limb/face warping, 0=none\n"
    "  smear_ghost (0-5): trailing ghosts/double images, 0=none\n"
    "  style_separation (0-5): character clearly 2D anime AND background clearly photoreal (0=collapsed)\n"
    "Return ONLY valid JSON with these keys plus a short \"notes\" string."
)


def main():
    man = {c["id"]: c for c in json.load(open(MAN, encoding="utf-8"))}
    anchors = {"anchor_c3": EV / "pk_strip_cont_sb1_c3.png", "anchor_c4": EV / "pk_strip_cont_sb1_c4.png"}
    res = {}
    if OUT.exists():
        try:
            res = json.load(open(OUT))
        except Exception:
            res = {}
    proc, model, dev = va.load_vlm("/home/kage/models/Qwen3-VL-8B-Instruct")

    for name, path in anchors.items():
        if name in res or not path.exists():
            continue
        q = Q.format(action="(reference cut: wide rooftop -> pursuer rises behind her -> two-shot -> extreme close-up of goggles)",
                     camera="wide to close 2-stage, with a whip to the pursuer",
                     elements="2-stage camera, reveal, acting reaction, continues the previous cut")
        raw = va.ask(proc, model, dev, [Image.open(path).convert("RGB")], q, max_new_tokens=600)
        res[name] = {"parsed": va.parse_json(raw) or {"raw": raw[:400]}}
        print(name, json.dumps(res[name]["parsed"], ensure_ascii=False)[:200], flush=True)
        json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)

    for cid, c in man.items():
        if cid in res:
            continue
        s = EV / f"rd_strip_{cid}.png"
        if not s.exists():
            print("MISSING strip", cid)
            continue
        elems = ", ".join(EL.get(e.strip(), e) for e in (c.get("elements") or "").split(",") if e.strip()) or "(base cut, no extra)"
        q = Q.format(action=c["action"], camera=c["camera"], elements=elems)
        t0 = time.time()
        try:
            raw = va.ask(proc, model, dev, [Image.open(s).convert("RGB")], q, max_new_tokens=600)
        except Exception as ex:
            print("ERR", cid, ex)
            continue
        res[cid] = {"parsed": va.parse_json(raw) or {"raw": raw[:400]}, "wall": round(time.time() - t0, 1)}
        print(cid, json.dumps(res[cid]["parsed"], ensure_ascii=False)[:220], flush=True)
        json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("saved", OUT, "n", len(res))


if __name__ == "__main__":
    main()
