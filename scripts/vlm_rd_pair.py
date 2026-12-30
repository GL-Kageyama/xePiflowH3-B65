#!/usr/bin/env python3
"""10 shot-direction: pairwise staging comparison vs the reference cut (pk_cont_sb1_c3),
run in BOTH orders to cancel positional bias. Run after stopping H3 ComfyUI."""
import json
import os
import sys
import time
from pathlib import Path
from PIL import Image

sys.path.insert(0, "/home/kage/xePiflowH3-B65/projects/3min_silent_film/scripts")
import vlm_audit as va  # noqa: E402

HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
R = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
EV = Path(R) / "verify_thirdparty" / "eval"
MAN = Path("/home/kage/xePiflowH3-B65/prompts/shot_direction/rd_manifest.json")
OUT = EV / "rd_vlm_pair.json"
REF = EV / "pk_strip_cont_sb1_c3.png"

Q = (
    "These are two strips from AI-generated 5-second cuts for a steampunk parkour short film "
    "(TOP row: 4 overview frames start/mid/mid/end; BOTTOM row: 8 dense frames).\n"
    "Image {a} = reference cut (wide rooftop -> a clockwork pursuer rises behind her -> two-shot -> extreme close-up).\n"
    "Image {b} = new cut.\n"
    "Which cut has the RICHER multi-beat staging inside ONE continuous shot? Judge: (1) a real 2-stage camera move "
    "with scale change, (2) a new element appearing/turning on, (3) a clear acting reaction, (4) foreground layering, "
    "(5) insert->eyeline. Ignore which style looks prettier; judge STAGING only. Both are 2D-anime-on-photoreal.\n"
    "Return ONLY JSON: {{\"prefer\": \"{a}\"|\"{b}\"|\"tie\", \"reason\": \"...\"}}"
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
    ref = Image.open(REF).convert("RGB")
    for c in man:
        cid = c["id"]
        if cid in res:
            continue
        s = EV / f"rd_strip_{cid}.png"
        if not s.exists():
            print("MISSING", cid)
            continue
        cand = Image.open(s).convert("RGB")
        rec = {}
        for tag, imgs, a, b in (("ref_first", [ref, cand], "1", "2"), ("cand_first", [cand, ref], "1", "2")):
            q = Q.format(a=a, b=b)
            t0 = time.time()
            try:
                raw = va.ask(proc, model, dev, imgs, q, max_new_tokens=250)
            except Exception as ex:
                print("ERR", cid, tag, ex)
                continue
            p = va.parse_json(raw) or {}
            pref = str(p.get("prefer", "")).strip()
            rec[tag] = {"prefer": pref, "reason": (p.get("reason") or "")[:200], "wall": round(time.time() - t0, 1)}
        # map to candidate result
        r1, r2 = rec.get("ref_first", {}).get("prefer"), rec.get("cand_first", {}).get("prefer")
        w1 = "cand" if r1 == "2" else ("ref" if r1 == "1" else "tie")
        w2 = "cand" if r2 == "1" else ("ref" if r2 == "2" else "tie")
        if w1 == w2 == "cand":
            rel = "above"
        elif w1 == w2 == "ref":
            rel = "below"
        else:
            rel = "same"
        res[cid] = {"rounds": rec, "ref_first": w1, "cand_first": w2, "relative": rel}
        print(cid, rel, w1, w2, flush=True)
        json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("saved", OUT, "n", len(res))


if __name__ == "__main__":
    main()
