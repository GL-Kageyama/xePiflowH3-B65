#!/usr/bin/env python3
"""Stage-3 Wave 1 L4 arbitration: Qwen3-VL-32B on SINGLE full-res frames.

Montage is unreliable for 32B (reads tile #1), so use 1-2 original 864x480
frames per finalist. Targets are chosen from the 8B flags of each cut.

Results: results/stage3_wave1_arbitration_32b_frames.json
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
    ("S1-C2__s3s01", 2, "whale_and_profile", "yes",
     "Is the girl shown in side profile with a short brown bob, yellow ribbon and yellow dress, and is a "
     "pale-rainbow watercolor whale visible in the bright sky (pale translucent rainbow-washed body, "
     "not a solid dark-blue shape)? Answer yes only if both are correct."),
    ("S2-C2__s3s01", 1, "reflection_beat", "yes",
     "Does this frame show the shallow puddle surface reflecting the blue sky and clouds, with the whale's "
     "tail passing through that reflection (the whale as a reflection in the water, not floating in the "
     "sky or standing in the water)? Answer yes only if the reflection with the whale's tail is clear."),
    ("S2-C2__s3s01", 4, "girl_looks_up", "yes",
     "Is the girl standing at the edge of the puddle lifting her face to look toward the sky/whale "
     "direction (not crouching and staring down into the water)? Answer yes only if her gaze turns up."),
    ("S3-C1__s3s02", 2, "two_shot_look_up", "yes",
     "Are the girl and boy standing side by side on the waterside path, both looking up at the sky "
     "(the boy has stopped beside the girl and follows her gaze up)? Answer yes only if both are "
     "standing together and looking up."),
    ("S3-C1__s3s02", 2, "girl_design", "yes",
     "Is the girl a 10-year-old with a short brown bob, a yellow hair ribbon, and a yellow dress with a "
     "white collar and white socks, matching this design (not longer/wavy hair, not missing the ribbon)? "
     "Answer yes only if the design matches."),
    ("S4-C1__s3s03", 2, "running_side_by_side", "yes",
     "Are the girl in a yellow dress and the boy in a blue T-shirt running side by side along the "
     "waterside town path, with a gigantic whale gliding overhead? Answer yes only if both are running "
     "side by side with the whale above."),
    ("S4-C1__s3s03", 3, "whale_color", "yes",
     "Is the whale rendered as a soft translucent pale-rainbow watercolor (pale pastel body with faint "
     "rainbow tints and soft dissolved edges), not a solid glossy blue gradient? Answer yes only if it "
     "reads as pale-rainbow watercolor."),
    ("S4-C1__s3s03", 3, "girl_design", "yes",
     "Is the girl running with a SHORT brown bob haircut, a yellow hair ribbon, and a yellow dress "
     "(not shoulder-length or long hair)? Answer yes only if the short bob, ribbon and yellow dress are clear."),
    ("S4-C2__s3s02", 1, "low_angle_beat", "yes",
     "Does this low-angle frame show a gigantic pale-rainbow whale crossing in front of towering white "
     "cumulonimbus clouds in the bright summer sky, with two tiny children far below on the path? "
     "Answer yes only if the towering cumulonimbus, the huge whale, and the tiny children below are all readable."),
    ("S4-C2__s3s02", 1, "children_running", "yes",
     "At the bottom of the frame, are two tiny children (girl in yellow dress, boy in blue T-shirt) "
     "running along the path (not standing still in water)? Answer yes only if both small figures are present."),
]

TARGETS_V2 = [
    ("S3-C1__s3v2s02", 2, "two_shot_look_up", "yes",
     "Are the girl and boy standing side by side on the waterside path, both looking up at the sky "
     "(the boy has stopped beside the girl and follows her gaze up)? Answer yes only if both are "
     "standing together and looking up."),
    ("S4-C1__s3v2s02", 3, "running_side_by_side", "yes",
     "Are the girl in a yellow dress and the boy in a blue T-shirt running side by side along the "
     "waterside town path, with a gigantic pale-rainbow whale gliding overhead in the sky? Answer yes "
     "only if both are running side by side and the whale is clearly visible above."),
    ("S4-C2__s3v2s02", 1, "low_angle_beat", "yes",
     "Does this low-angle frame show a gigantic pale-rainbow whale crossing in front of towering white "
     "cumulonimbus clouds in the bright summer sky, with two tiny children far below on the path? "
     "Answer yes only if the towering cumulonimbus, the huge whale, and the tiny children below are all readable."),
    ("S4-C2__s3v2s02", 2, "children_running", "yes",
     "At the bottom of the frame, are two tiny children (girl in yellow dress, boy in blue T-shirt) "
     "running along the dry path (legs in motion, not standing still in water)? Answer yes only if both "
     "small figures are running along the path."),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="stage3_wave1")
    ap.add_argument("--out", default="")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--only", default="", help="comma list of candidate ids")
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

