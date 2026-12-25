#!/usr/bin/env python3
"""Stage-4 Wave 2 L4 arbitration: Qwen3-VL-32B on SINGLE full-res frames.

Targets are the 8 selected Wave-2 finalists (loop1). Montage is not used
(32B reads tile #1 only). Results: results/<stage>_arbitration_32b_frames.json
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

TARGETS_V1 = [
    ("S5-C1__s4s01", 3, "hill_climb_whale", "yes",
     "Are the girl (yellow dress, short brown bob, yellow ribbon) and the boy (blue T-shirt) seen from "
     "behind climbing a grassy hill path, with the gigantic pale-rainbow whale clearly visible in the "
     "sky as a soft pastel rainbow watercolor (not a solid glossy blue shape)? Answer yes only if both "
     "children and the pale-rainbow whale are clearly visible."),
    ("S5-C2__s4s03", 3, "breath_pause", "yes",
     "Have the two children stopped on the hillside catching their breath, with the girl pressing her "
     "hair and the boy lifting his face, while the gigantic pale-rainbow whale turns between the clouds "
     "above? Answer yes only if the paused action and the whale are readable."),
    ("S6-C2__s4s03", 2, "dragon_beside_whale", "yes",
     "Is the small teal dragon flying beside the gigantic pale-rainbow whale in the sky (wings flapping "
     "to keep up), with the two children running as small figures far below on the hill path? Answer "
     "yes only if the dragon beside the whale and the small children below are visible."),
    ("S6-C3__s4s01", 2, "dragon_joins_pair", "yes",
     "Is the small teal dragon beside the girl and the boy on the hill path (having made a loop), with "
     "the girl smiling and the boy nodding, and the gigantic pale-rainbow whale drifting ahead in the "
     "sky? Answer yes only if all three plus the whale are readable."),
    ("S7-C1__s4s01", 4, "cloud_push", "yes",
     "Is the small teal dragon pushing the big white cloud with its nose and wings while the gigantic "
     "pale-rainbow whale waits in front of the cloud? Answer yes only if the dragon is pushing/leaning "
     "on the cloud and the whale is pale-rainbow watercolor, not solid blue."),
    ("S7-C2__s4s01", 4, "light_gap", "yes",
     "Has the cloud opened a gap with a bright shaft of light pouring through, with the gigantic "
     "pale-rainbow whale gliding into that light and the small teal dragon holding its wings spread? "
     "Answer yes only if the gap with light shaft, the whale entering it, and the dragon are readable."),
    ("S8-C1__s4s01", 2, "hilltop_wide", "yes",
     "Are the girl (yellow dress, yellow ribbon), the boy (blue T-shirt) and the small teal dragon seen "
     "from behind standing still on the hilltop, with the wind moving grass and ribbon, and the gigantic "
     "pale-rainbow whale arcing high in the sky? Answer yes only if all three plus the whale are readable."),
    ("S8-C2__s4s01", 1, "hand_reach_stop", "yes",
     "Is the girl's own small child hand with a yellow sleeve reaching up toward the whale and stopping "
     "in mid-air (the hand hovering, not grabbing), with the boy watching her hand and the small dragon "
     "looking at them? Answer yes only if the raised small child hand in a yellow sleeve is clearly "
     "visible and stopped in mid-air."),
    ("S8-C2__s4s01", 2, "hand_ownership", "yes",
     "Is the raised hand a SMALL CHILD hand with a yellow dress sleeve belonging to the same girl shown "
     "in the frame (not an adult hand, not the boy's hand, no extra hand/person)? Answer yes only if it "
     "is clearly the girl's own child hand."),
]

TARGETS_V2 = [
    ("S5-C1__s4v2s01", 3, "hill_climb_whale", "yes",
     "Are the girl (yellow dress, short brown bob, yellow ribbon) and the boy (blue T-shirt) seen from "
     "behind climbing a grassy hill path, with the gigantic pale-rainbow whale clearly visible in the "
     "sky as a soft pastel rainbow watercolor (not a solid glossy blue shape)? Answer yes only if both "
     "children and the pale-rainbow whale are clearly visible."),
    ("S5-C1__s4v2s01", 0, "no_design_sheet_replica", "yes",
     "Are the two children shown from BEHIND (backs to the camera, walking up the hill path in a wide "
     "landscape), with NO front-facing standing figure with clasped hands and NO white-paper portrait "
     "background? Answer yes only if both children are seen from behind within the landscape."),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="stage4_wave2")
    ap.add_argument("--out", default="")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--only", default="")
    ap.add_argument("--targets", default="v1", choices=["v1", "v2"])
    args = ap.parse_args()
    targets = TARGETS_V1 if args.targets == "v1" else TARGETS_V2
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
    for cid, fidx, qid, ans_ok, prompt in targets:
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

