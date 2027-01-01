#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v5 カタログの VLM 検品: 人物一致・破綻・**極端さ**・迫力・にじみ（1 カット 1 問）。

usage: python3 scripts/v5_audit_vlm.py [--names ...] [--out results/v5_audit.json]
出力: results/v5_audit.json {name: {match_reference, artifacts, smear, extreme, drama, x_hits, note}}
※ H3 を止めてから実行。
"""
import argparse
import json
import os
import sys

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(PROJ, "assets")
STRIPS = os.path.join(PROJ, "qa", "strips")
CAT = os.path.join(PROJ, "prompts", "steampunk_parkour_v5", "catalog_v5.json")
sys.path.insert(0, "/home/kage/xePiflowH3-B65/scripts")
import audit_common as ac  # noqa: E402

MODEL = "/home/kage/models/Qwen3-VL-8B-Instruct"
XVOC = {
    "X1": "extreme worm's-eye / low-angle perspective with huge foreshortened foreground",
    "X2": "violent camera movement (snap zoom, whip pan, fast dolly, camera roll)",
    "X3": "extreme speed ramp (slow motion then sudden burst, or freeze)",
    "X4": "mixing razor-sharp delicate detail with a huge bold effect in the same frame",
    "X5": "massive number of effects (hundreds of steam trails, sparks, particles)",
    "X6": "warped / bent perspective or the scene turned upside down",
    "X7": "multiple afterimages / ghost copies of the same character in one frame",
    "X8": "Itano-circus chase: crossing trajectories, near-miss passes, huge steam trail loops, "
          "snap from extreme close-up to wide",
    "X9": "three or more layers of simultaneous action (fore/mid/background all moving)",
    "X10": "character or object dissolving into / re-forming from particles",
}
Q = ("Image 1 is a 4-frame contact sheet (t=0.1/1.6/3.2/4.8s) from one shot of a 2D anime short film. "
     "Images 2 and 3 are the character/asset references that SHOULD appear.\n"
     "This shot is SUPPOSED to use these extreme staging ideas: {want} ({xvoc}).\n"
     "Reply ONLY with JSON:\n"
     '{{"match_reference": 0-5 (5 = looks exactly like the reference), '
     '"artifacts": 0-5 (0 = clean; 5 = broken hands/faces, melting), '
     '"smear": 0-5 (0 = crisp; 5 = mush), '
     '"extreme": 0-5 (5 = an impossible, wildly dynamic AI-only image; 0 = ordinary static anime), '
     '"drama": 0-5 (5 = striking and cinematic), '
     '"x_hits": ["which of {codes} you can actually see"], '
     '"note": "one short sentence"}}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--names", nargs="*", default=[])
    ap.add_argument("--out", default=os.path.join(PROJ, "results", "v5_audit.json"))
    args = ap.parse_args()
    cat = {x["name"]: x for x in json.load(open(CAT, encoding="utf-8"))["items"]}
    names = args.names or sorted(cat)
    out = ac.load_json(args.out, {}) or {}
    proc, model, dev = ac.vlm_load(MODEL)
    from PIL import Image
    for n in names:
        if n in out and out[n].get("extreme") is not None:
            continue
        sp = os.path.join(STRIPS, n + ".png")
        if not os.path.exists(sp):
            print("NO_STRIP", n, flush=True)
            continue
        it = cat[n]
        imgs = [Image.open(sp).convert("RGB")]
        for r in [x for x in it["refs"] if x.startswith("ref_")][:2]:
            rp = os.path.join(ASSETS, r)
            if os.path.exists(rp):
                imgs.append(Image.open(rp).convert("RGB"))
        while len(imgs) < 3:
            imgs.append(imgs[0])
        codes = it["xvoc"].split("+")
        want = "; ".join(XVOC.get(c, c) for c in codes)
        q = Q.format(want=it["note"], xvoc=want, codes=", ".join(codes))
        raw = ac.vlm_ask(proc, model, dev, imgs, q, max_new_tokens=280)
        d = ac.parse_json(raw) or {}
        d["note"] = (d.get("note") or raw[:120]).replace("\n", " ")[:200]
        out[n] = d
        json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(n, json.dumps(d, ensure_ascii=False)[:220], flush=True)
    print("scored", len([k for k in out if out[k].get("extreme") is not None]))


if __name__ == "__main__":
    main()
