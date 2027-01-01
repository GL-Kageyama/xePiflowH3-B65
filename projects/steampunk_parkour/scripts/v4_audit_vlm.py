#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4 カタログの VLM 検品（1 カット 1 問）: 人物一致・破綻・迫力・にじみ。

usage: python3 scripts/v4_audit_vlm.py [--names a b] [--out results/v4_audit.json]
出力: results/v4_audit.json  {name: {characters, match_reference, artifacts, smear, drama, note}}
※ H3 を止めてから実行。
"""
import argparse
import json
import os
import sys

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(PROJ, "assets")
STRIPS = os.path.join(PROJ, "qa", "strips")
CAT = os.path.join(PROJ, "prompts", "steampunk_parkour_v4", "catalog_v4.json")
IMPL = "/home/kage/xePiflowH3-B65/scripts"
sys.path.insert(0, IMPL)
import audit_common as ac  # noqa: E402

MODEL = "/home/kage/models/Qwen3-VL-8B-Instruct"
REFMAP = {"ref_zeff_full.png": "ref_zeff_full.png", "ref_dr_full.png": "ref_dr_full.png",
          "ref_lyra_full.png": "ref_lyra_full.png", "ref_candela_full.png": "ref_candela_full.png"}

Q = ("Image 1 is a 4-frame contact sheet (t=0.1s, 1.6s, 3.2s, 4.8s) from one shot of a 2D anime short film. "
     "Images 2 and 3 are character/asset reference sheets for the characters that SHOULD appear in this shot.\n"
     "Audit the shot. Reply ONLY with a JSON object:\n"
     '{"characters": [names you actually see], '
     '"match_reference": 0-5 (5 = the character looks exactly like the reference: hair, clothes, colours, props; '
     '0 = completely different person or unreadable), '
     '"artifacts": 0-5 (0 = clean; 5 = broken hands/faces, duplicated limbs, melting), '
     '"smear": 0-5 (0 = crisp; 5 = heavy motion smear or mush), '
     '"drama": 0-5 (5 = striking, cinematic, full of impact; 0 = flat and dull), '
     '"note": "one short sentence"}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--names", nargs="*", default=[])
    ap.add_argument("--out", default=os.path.join(PROJ, "results", "v4_audit.json"))
    args = ap.parse_args()
    cat = {x["name"]: x for x in json.load(open(CAT, encoding="utf-8"))["items"]}
    names = args.names or sorted(cat)
    out = ac.load_json(args.out, {}) or {}
    proc, model, dev = ac.vlm_load(MODEL)
    from PIL import Image
    for n in names:
        if n in out and out[n].get("match_reference") is not None:
            continue
        sp = os.path.join(STRIPS, n + ".png")
        if not os.path.exists(sp):
            print("NO_STRIP", n, flush=True)
            continue
        imgs = [Image.open(sp).convert("RGB")]
        refs = [r for r in cat[n]["refs"] if r in REFMAP][:2]
        for r in refs:
            rp = os.path.join(ASSETS, r)
            if os.path.exists(rp):
                imgs.append(Image.open(rp).convert("RGB"))
        while len(imgs) < 3:
            imgs.append(imgs[0])
        raw = ac.vlm_ask(proc, model, dev, imgs, Q, max_new_tokens=260)
        d = ac.parse_json(raw) or {}
        d["note"] = (d.get("note") or raw[:120]).replace("\n", " ")[:200]
        out[n] = d
        json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(n, json.dumps(d, ensure_ascii=False)[:220], flush=True)
    print("scored", len([k for k in out if out[k].get("match_reference") is not None]))


if __name__ == "__main__":
    main()
