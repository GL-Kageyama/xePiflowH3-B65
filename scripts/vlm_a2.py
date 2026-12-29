#!/usr/bin/env python3
"""A2 rubric scoring with Qwen3-VL-8B (run after stopping H3 ComfyUI)."""
import json
import os
import sys
import time
from pathlib import Path
from PIL import Image

sys.path.insert(0, "/home/kage/xePiflowH3-B65/projects/3min_silent_film/scripts")
import vlm_audit as va  # noqa: E402

REPO = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
R = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
EV = Path(R) / "verify_thirdparty" / "eval"
MAN = REPO / "prompts" / "fast_motion" / "a2_manifest.json"
OUT = EV / "a2_vlm.json"

Q = (
    "Image 1 is a fast-motion test strip from one AI-generated 5-second clip: the TOP row shows 4 overview frames "
    "(0%, 33%, 67%, 100%) and the BOTTOM row shows 8 dense consecutive frames around the fastest moment. "
    "Scenario: {place}; motion: {motion}; style: {style}.\n"
    "Score the clip on these criteria (integers):\n"
    "  motion_complete (0-5): is the action fully readable/completed (kick extends, run crosses frame, spin completes, object flies/falls)? 0=absent, 3=partial, 5=clear\n"
    "  speed_power (1-5): perceived speed/power/impact\n"
    "  structural_break (0-5): limb melting/duplication/warping/face collapse, 0=none\n"
    "  smear_ghost (0-5): trailing ghosts/double images/motion smear artifacts, 0=none\n"
    "  temporal_consistency (0-5): flicker, identity change mid-clip, stutter; 0=none\n"
    "  subject_preservation (0-5): identity/appearance kept; 0=broken, 5=preserved\n"
    "  style_match (1-5): does it look like the requested style?\n"
    "Return ONLY valid JSON with these keys plus a short \"notes\" string."
)


def main():
    man = json.load(open(MAN, encoding="utf-8"))
    res = {}
    if OUT.exists():
        try:
            res = json.load(open(OUT))
        except Exception:
            res = {}
    proc, model, dev = va.load_vlm("/home/kage/models/Qwen3-VL-8B-Instruct")
    for c in man:
        cid = c["id"]
        if cid in res:
            continue
        s = EV / f"a2_strip_{cid}.png"
        if not s.exists():
            print("MISSING strip", cid); continue
        q = Q.format(place=c.get("place"), motion=c.get("motion"), style=c.get("style"))
        t0 = time.time()
        try:
            raw = va.ask(proc, model, dev, [Image.open(s).convert("RGB")], q, max_new_tokens=500)
        except Exception as ex:
            print("ERR", cid, ex); continue
        parsed = va.parse_json(raw) or {"raw": raw[:400]}
        res[cid] = {"parsed": parsed, "wall": round(time.time() - t0, 1)}
        print(cid, json.dumps(parsed, ensure_ascii=False)[:300], flush=True)
        json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("saved", OUT, "n", len(res))


if __name__ == "__main__":
    main()
