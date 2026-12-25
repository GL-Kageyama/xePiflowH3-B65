#!/usr/bin/env python3
"""Stage-5 Wave 3 loop2 (v2) L4 arbitration: Qwen3-VL-32B on single full-res frames.

Rechecks the 4 regenerated cuts (S9-C3, S10-C2, S11-C1, S11-C2) at early and
late frames. Results: results/stage5_wave3_v2_arbitration_32b_frames.json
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
    ("S9-C3__s5v2s03", 3, "whale_small_distant", "yes",
     "In this high wide sky shot, is the gigantic pale-rainbow whale SMALL and distant above the white "
     "clouds, with the two children tiny on the hilltop below and the dragon resting there? Answer yes "
     "only if the whale is small in the distance (not large and close) and the hill below is visible."),
    ("S10-C2__s5v2s01", 2, "waving_no_whale", "yes",
     "Are the girl raising her small hand and waving and the boy waving big with his arm, with the small "
     "teal dragon beside them on the hilltop, and is there NO whale body visible in this frame? Answer "
     "yes only if both children are waving and no whale is shown."),
    ("S10-C2__s5v2s01", 4, "waving_no_whale_late", "yes",
     "Are the girl raising her small hand and waving and the boy waving big with his arm, with the small "
     "teal dragon beside them on the hilltop, and is there NO whale body visible in this frame? Answer "
     "yes only if both children are waving and no whale is shown."),
    ("S11-C1__s5v2s01", 2, "sendoff_wide", "yes",
     "On the hilltop, is the girl standing with her hand raised, the boy pausing with his hand half-lowered, "
     "and the small teal dragon resting with folded wings, while the whale is small and far in the "
     "distance of the sky? Answer yes only if the poses and the distant whale are readable."),
    ("S11-C1__s5v2s01", 4, "sendoff_wide_late", "yes",
     "On the hilltop, is the girl standing with her hand raised, the boy pausing with his hand half-lowered, "
     "and the small teal dragon resting with folded wings, while the whale is small and far in the "
     "distance of the sky? Answer yes only if the poses and the distant whale are readable."),
    ("S11-C2__s5v2s01", 2, "particle_falling", "yes",
     "Is the whale faint and distant in the sky (only a pale rainbow glow), with a single small pale "
     "rainbow-tinted light particle drifting down below the clouds? Answer yes only if the falling light "
     "particle is visible."),
    ("S11-C2__s5v2s01", 4, "particle_falling_late", "yes",
     "Is the whale faint and distant in the sky (only a pale rainbow glow), with a single small pale "
     "rainbow-tinted light particle drifting down below the clouds? Answer yes only if the falling light "
     "particle is visible."),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="stage5_wave3_v2")
    ap.add_argument("--out", default="")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    st = args.stage
    manifest = mc.load_json(PROJECT / f"results/{st}_manifest.json")
    by_id = {c["id"]: c for c in manifest["cuts"]}
    wanted = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    out_path = PROJECT / (args.out or f"results/{st}_arbitration_32b_frames.json")
    result = {"stage": st, "model_id": args.model, "date": time.strftime("%Y-%m-%d %H:%M:%S"),
              "mode": "single full-res frames (montage rejected)", "candidates": []}
    proc = model = dev = None
    t_all = time.time()
    per_cand: dict[str, dict] = {}
    for cid, fidx, qid, ans_ok, prompt in TARGETS:
        if wanted and cid not in wanted:
            continue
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
