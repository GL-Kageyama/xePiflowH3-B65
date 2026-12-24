#!/usr/bin/env python3
"""Stage-2 L4 arbitration, corrected: Qwen3-VL-32B on SINGLE full-res frames.

Finding 2026-12-24: 32B (SDNQ uint4) mostly reads tile #1 of a 6-frame montage,
so montage arbitration is unreliable. Use 1-2 original 864x480 frames per cut.

Targets (selected candidates): S1-C1 whale colour + main beat, S6-C1 four
characters, S12-C1 hand ownership + drop beat, S12-C3 hand ownership.

Results: results/<stage>_arbitration_32b_frames.json (cache: frame_audit_cache)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import mech_checks as mc  # noqa: E402
import vlm_audit as va  # noqa: E402
import vlm_frame_checks as vf  # noqa: E402

MODEL = "/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32"

TARGETS = [
    ("S1-C1__s2s02", 4, "whale_color", "yes",
     "Is the whale a soft, translucent pale-rainbow watercolor whale (pale pastel body with faint "
     "rainbow tints, soft dissolved edges), not a solid saturated blue shape? Any visible part counts."),
    ("S1-C1__s2s02", 4, "main_beat", "yes",
     "Does this frame read as the main beat of the shot: a gigantic whale breaching / leaping out of "
     "the puddle into the sky with a splash, in soft watercolor?"),
    ("S6-C1__s2s02", 2, "four_characters", "yes",
     "Are all four characters visible in this frame and correct: girl (yellow dress, yellow ribbon, "
     "brown bob), boy (blue T-shirt, beige shorts, black hair), small teal dragon with pale wings, "
     "and a gigantic pale-rainbow whale? Answer yes only if all four are visible and no extra people."),
    ("S12-C1__s2s02", 1, "drop_beat", "yes",
     "Do the girl's open palms hold one clear teardrop-shaped rainbow-tinted water drop (the other "
     "beats of the shot: boy looking in and dragon beside them)? Answer yes if the open palms with "
     "a drop are clearly readable."),
    ("S12-C1__s2s02", 4, "hands_ownership", "yes",
     "Are the hands holding the rainbow drop SMALL CHILD hands with yellow dress sleeves belonging to "
     "the girl (not large adult hands, not the boy's hands)? Answer yes only if child-sized girl hands."),
    ("S12-C3__s2s01", 1, "hand_and_identity", "yes",
     "Is the foreground hand holding the rainbow drop the SAME girl's own small child hand with a "
     "yellow dress sleeve (one continuous arm, exactly ONE girl, no second background girl), with the "
     "boy and dragon across the puddle? Answer yes only if so."),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="stage2_pilot")
    ap.add_argument("--out", default="")
    ap.add_argument("--model", default=MODEL)
    args = ap.parse_args()
    st = args.stage
    manifest = mc.load_json(PROJECT / f"results/{st}_manifest.json")
    by_id = {c["id"]: c for c in manifest["cuts"]}
    out_path = PROJECT / (args.out or f"results/{st}_arbitration_32b_frames.json")
    result = {"stage": st, "model_id": args.model, "date": time.strftime("%Y-%m-%d %H:%M:%S"),
              "mode": "single full-res frames (montage rejected)",
              "candidates": []}
    proc = model = dev = None
    t_all = time.time()
    per_cand: dict[str, dict] = {}
    for cid, fidx, qid, ans_ok, prompt in TARGETS:
        cut = by_id[cid]
        base = cut.get("base_cut") or cid
        cl = mc.load_json(PROJECT / "results/script_checklists" / f"{base}.json")
        frames = mc.extract_frames(mc.ROOT / cut["hdd_output_rel"],
                                   mc.ROOT / "verify_film/stages" / st / "frames" / cid,
                                   cut["frames"] / cut["fps"], 6)
        fr = frames[fidx]
        if proc is None:
            t0 = time.time()
            proc, model, dev = va.load_vlm(args.model)
            print(f"LOADED {args.model} device={dev} wall={time.time() - t0:.1f}s", flush=True)
        q = {"qid": qid, "answer_ok": ans_ok, "prompt": prompt, "images": ["frame"]}
        r = vf.ask_item(proc, model, dev, q, Path(fr["file"]), cl,
                        model_key=Path(args.model).name, force=False)
        rec = per_cand.setdefault(cid, {"id": cid, "base_cut": base, "seed": cut.get("seed"),
                                        "items": {}})
        rec["items"][qid] = {**{k: r.get(k) for k in ("answer", "detail", "ok", "cached", "wall")},
                             "frame_idx": fidx, "t": fr["t"]}
        print(f"{cid} f{fidx} {qid}: {r.get('answer')} ok={r.get('ok')} wall={r.get('wall')}s | "
              f"{str(r.get('detail'))[:110]}", flush=True)
        result["candidates"] = list(per_cand.values())
        result["wall"] = round(time.time() - t_all, 1)
        out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out_path} wall={result['wall']}s", flush=True)


if __name__ == "__main__":
    main()
