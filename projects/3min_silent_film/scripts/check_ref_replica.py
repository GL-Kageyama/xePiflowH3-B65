#!/usr/bin/env python3
"""Detect reference replicas in generated frames (reference policy check).

Policy: prompts/shared/reference_policy.json
  - no_replica  : reference image must NOT appear as-is in the video (character
                  design sheets, head/hands crops). Used for identity only.
  - anchor_ok   : near-copy allowed (backgrounds, whale, props).

For every candidate in a stage manifest: for each extracted frame (6 per cut)
and each no_replica reference used by that cut's spec, compute
  g = normalized grayscale correlation (96x54)
  l = layout correlation, e = edge correlation
and flag `ref_replica:<ref>` when
  (g >= 0.50 and e >= 0.50) or (l >= 0.75 and e >= 0.50) or g >= 0.85.

Output: results/<stage>_ref_replica.json
Usage: ~/ComfyUI/.venv/bin/python scripts/check_ref_replica.py \
           --manifest results/stage4_wave2_manifest.json --stage stage4_wave2
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import mech_checks as mc  # noqa: E402

POLICY_PATH = PROJECT / "prompts" / "shared" / "reference_policy.json"


def gvec(fp: Path, w: int = 96, h: int = 54) -> np.ndarray:
    a = np.asarray(Image.open(fp).convert("L").resize((w, h)), dtype=np.float32)
    a = (a - a.mean()) / (a.std() + 1e-6)
    return a.ravel()


def feat(fp: Path) -> dict:
    rgb = np.asarray(Image.open(fp).convert("RGB"), dtype=np.float32) / 255.0
    return {"g": gvec(fp), "l": mc.layout_vector(rgb), "e": mc.edge_vector(rgb)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--stage", required=True)
    ap.add_argument("--out", default="")
    ap.add_argument("--policy", default=str(POLICY_PATH))
    args = ap.parse_args()
    policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    rules = policy["reference_policy"]
    th = policy.get("thresholds", {})
    gmin, emin = th.get("gray_corr_min", 0.50), th.get("edge_corr_min", 0.50)
    lmin, gstrong = th.get("layout_corr_min", 0.75), th.get("gray_corr_strong", 0.85)

    manifest = json.loads((PROJECT / args.manifest).read_text(encoding="utf-8"))
    inp = mc.ROOT / "ComfyUI" / "input"
    out_path = PROJECT / (args.out or f"results/{args.stage}_ref_replica.json")
    cuts_out = []
    n_flagged = 0
    for cut in manifest["cuts"]:
        cid = cut["id"]
        spec = json.loads((PROJECT / cut["spec_file"]).read_text(encoding="utf-8"))
        refs = []
        for im in spec["images"]:
            rel = im.split("film_r2v/", 1)[-1]
            if rules.get(rel) == "no_replica":
                refs.append(rel)
        rfeat = {rel: feat(inp / "film_r2v" / rel) for rel in refs if (inp / "film_r2v" / rel).exists()}
        frames = sorted((mc.ROOT / "verify_film" / "stages" / args.stage / "frames" / cid).glob("f*.png"))
        flags, details, best = [], [], {"score": 0.0, "ref": None, "g": 0.0, "l": 0.0, "e": 0.0, "frame": None}
        for fr in frames:
            ff = feat(fr)
            for rel, rf in rfeat.items():
                g = float(np.dot(ff["g"], rf["g"]) / ff["g"].size)
                l = mc.corr(ff["l"], rf["l"])
                e = mc.corr(ff["e"], rf["e"])
                rep = (g >= gmin and e >= emin) or (l >= lmin and e >= emin) or (g >= gstrong)
                if g > best["score"]:
                    best = {"score": round(g, 3), "ref": rel, "g": round(g, 3), "l": round(l, 3),
                            "e": round(e, 3), "frame": fr.name.split("_")[0]}
                if rep:
                    tag = f"ref_replica:{rel.split('/')[-1]}"
                    if tag not in flags:
                        flags.append(tag)
                    details.append({"frame": fr.name.split("_")[0], "ref": rel, "g": round(g, 3),
                                    "l": round(l, 3), "e": round(e, 3)})
        if flags:
            n_flagged += 1
        cuts_out.append({"id": cid, "ok": not flags, "flags": flags, "details": details,
                         "best": best, "no_replica_refs": refs})
        print(f"REPLICA {cid:16s} {'FLAG ' + ','.join(flags) if flags else 'ok'}  best={best['score']} {best['ref']}")
    doc = {"stage": args.stage, "policy_version": policy.get("version"),
           "rules": {"gmin": gmin, "emin": emin, "lmin": lmin, "gstrong": gstrong},
           "count": len(cuts_out), "flagged_count": n_flagged, "cuts": cuts_out}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out_path} flagged={n_flagged}/{len(cuts_out)}")


if __name__ == "__main__":
    main()
