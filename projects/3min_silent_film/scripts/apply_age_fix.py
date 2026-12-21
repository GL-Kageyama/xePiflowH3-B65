#!/usr/bin/env python3
"""Apply age/character-setting fix selections for S1-C2, S4-C2 extra, S10-C1 main."""
import json
import os
import shutil

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
ASSETS = os.path.join(PROJECT, "assets", "cuts")
MANIFEST = os.path.join(PROJECT, "results", "cut_assets_manifest.json")
EVAL = "/tmp/fix_assets5/eval.json"
CAPTIONS = os.path.join(PROJECT, "results", "cut_assets_vlm_captions.json")
AUDIT = os.path.join(PROJECT, "results", "cut_assets_vlm_audit.json")
ECAPTIONS = os.path.join(PROJECT, "results", "cut_extra_assets_vlm_captions.json")
EAUDIT = os.path.join(PROJECT, "results", "cut_extra_assets_vlm_audit.json")
OUT = os.path.join(PROJECT, "results", "age_fix_selection.json")

SELECTIONS = [
    {"cid": "S1-C2", "filename": "ref_01.png", "cand": "S1-C2_68001.png",
     "reason": "age/character fix: child girl (6-8), short brown hair, yellow ribbon, white collar, no red ribbon/blue collar; whale present"},
    {"cid": "S4-C2", "filename": "ref_02.png", "cand": "S4-C2_65001.png",
     "reason": "age/character fix: girl 6-8 / boy 8-10, short hair, no boy_adult/girl_adult flags, looking up at sky"},
    {"cid": "S10-C1", "filename": "ref_01.png", "cand": "S10-C1_69001.png",
     "reason": "age fix: whale-only rainbow circling image (no children in main); children are in ref_02 (boy 6-8/girl 8-10)"},
]


def extract_meta(path):
    im = Image.open(path)
    g = json.loads(im.info.get("prompt", "{}"))
    ks = next((n for n in g.values() if n.get("class_type") == "KSampler"), None)
    if not ks:
        return {}
    inp = ks.get("inputs", {})
    lat = g.get(str(inp["latent_image"][0]), {}).get("inputs", {}) if "latent_image" in inp else {}
    return {
        "seed": inp.get("seed"),
        "prompt": g.get(str(inp["positive"][0]), {}).get("inputs", {}).get("text"),
        "negative": g.get(str(inp["negative"][0]), {}).get("inputs", {}).get("text"),
        "width": lat.get("width"), "height": lat.get("height"),
    }


def main():
    ev = json.load(open(EVAL, encoding="utf-8"))
    m = json.load(open(MANIFEST, encoding="utf-8"))
    caps = json.load(open(CAPTIONS, encoding="utf-8"))
    auds = json.load(open(AUDIT, encoding="utf-8"))
    ecaps = json.load(open(ECAPTIONS, encoding="utf-8"))
    eauds = json.load(open(EAUDIT, encoding="utf-8"))
    records = []
    for sel in SELECTIONS:
        cid, fname, ckey = sel["cid"], sel["filename"], sel["cand"]
        src = os.path.join("/tmp/fix_assets5/cand", ckey)
        rec = ev[ckey]
        meta = extract_meta(src)
        target = os.path.join(ASSETS, cid, fname)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(src, target)
        audit = {k: v for k, v in rec["audit"].items() if k != "ages"}
        if fname == "ref_01.png":
            for r in m["cuts"]:
                if r["id"] == cid:
                    r.update({
                        "path": os.path.abspath(target), "seed": meta.get("seed"),
                        "prompt": meta.get("prompt"), "negative": meta.get("negative"),
                        "width": meta.get("width") or 1344, "height": meta.get("height") or 768,
                        "bytes": os.path.getsize(target),
                        "history_source": src, "provenance_note": sel["reason"],
                    })
                    break
            caps[cid] = rec["caption"]
            auds[cid] = audit
        else:
            entry = next((r for r in m.get("extra_assets", []) if r["id"] == cid and r["filename"] == fname), None)
            if entry is None:
                entry = {"id": cid, "filename": fname, "status": "success"}
                m.setdefault("extra_assets", []).append(entry)
            entry.update({
                "path": os.path.abspath(target), "seed": meta.get("seed"),
                "prompt": meta.get("prompt"), "negative": meta.get("negative"),
                "width": meta.get("width") or 1344, "height": meta.get("height") or 768,
                "bytes": os.path.getsize(target),
                "history_source": src, "provenance_note": sel["reason"],
            })
            key = f"{cid}/{fname}"
            ecaps[key] = rec["caption"]
            eauds[key] = audit
        records.append({"cid": cid, "filename": fname, "cand": ckey, "seed": meta.get("seed"),
                        "ages": rec.get("ages"), "audit": rec["audit"], "reason": sel["reason"]})
        print("applied", cid, fname, "seed", meta.get("seed"), flush=True)
    for path, data in [(MANIFEST, m), (CAPTIONS, caps), (AUDIT, auds), (ECAPTIONS, ecaps), (EAUDIT, eauds)]:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"date": "2026-12-21", "selection": records}, f, ensure_ascii=False, indent=2)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
