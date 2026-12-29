#!/usr/bin/env python3
"""L4 arbitration with Qwen3-VL-32B (SDNQ uint4) for selected candidates.

Limited operation (see docs/verification/07_3min_silent_film/INSPECTION_METHOD_ja.md):
the 32B model takes 55-133 s per single question on this machine (eager
attention), so only finalists / contradictions / important cuts are run.

Usage (H3 ComfyUI must be stopped; 8B / ArtiMuse must not be loaded):
  ~/ComfyUI/.venv/bin/python scripts/qwen32b_arbitrate.py \
      --stage stage2_pilot --selection results/stage2_pilot_selection.json \
      [--candidates S1-C1__s2s01,S12-C3__s2s01] [--frames 1|2|3] \
      [--questions script_fidelity,hand_ownership,role_binding,duplicate_character]

Reuses the 1Q question prompts + prompt-hash cache of vlm_frame_checks
(model_key = model directory name, so caches never collide with 8B/4B).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import mech_checks as mc  # noqa: E402
import vlm_audit as va  # noqa: E402
import vlm_frame_checks as vf  # noqa: E402

MODEL = "/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32"
QMAP = {
    "script_fidelity": ["script_fidelity"],
    "ref_composition": ["ref_composition"],
    "character_identity": ["character_identity:"],
    "outfit": ["outfit:"],
    "hand_ownership": ["hand_ownership"],
    "extra_character": ["extra_character"],
    "role_binding": ["role_binding"],
    "duplicate_character": ["duplicate_character"],
    "arm_connection": ["arm_connection"],
}


def pick(qs: list[dict], names: list[str]) -> list[dict]:
    out = []
    for q in qs:
        qid = q["qid"]
        for n in names:
            if qid == n or (n.endswith(":") and qid.startswith(n)):
                out.append(q)
                break
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="stage2_pilot")
    ap.add_argument("--manifest", default="")
    ap.add_argument("--selection", default="")
    ap.add_argument("--candidates", default="")
    ap.add_argument("--frames", type=int, default=1, choices=[1, 2, 3, 6])
    ap.add_argument("--questions", default="script_fidelity,hand_ownership,"
                                           "role_binding,duplicate_character,"
                                           "character_identity,outfit,extra_character")
    ap.add_argument("--out", default="")
    ap.add_argument("--model", default=MODEL)
    args = ap.parse_args()
    st = args.stage
    manifest = mc.load_json(PROJECT / (args.manifest or f"results/{st}_manifest.json"))
    by_id = {c["id"]: c for c in manifest["cuts"]}
    if args.candidates:
        ids = [x.strip() for x in args.candidates.split(",") if x.strip()]
    elif args.selection:
        sel = mc.load_json(PROJECT / args.selection)
        ids = [c["selected_candidate"] for c in sel.get("cuts", [])]
    else:
        raise SystemExit("--candidates or --selection required")
    names = [n.strip() for n in args.questions.split(",") if n.strip()]
    out_path = PROJECT / (args.out or f"results/{st}_arbitration_32b.json")
    proc = model = dev = None
    result = {"stage": st, "model_id": args.model, "frames_per_candidate": args.frames,
              "questions": names, "date": time.strftime("%Y-%m-%d %H:%M:%S"),
              "note": "L4 arbitration: limited finalists / contradictions only. "
                      "Not a final gate; human review decides.",
              "candidates": []}
    t_all = time.time()
    for cid in ids:
        cut = by_id.get(cid)
        if not cut:
            print("SKIP unknown", cid)
            continue
        base = cut.get("base_cut") or cid
        cl = mc.load_json(PROJECT / "results/script_checklists" / f"{base}.json")
        qs = pick(vf.build_questions(cl), names)
        frames = mc.extract_frames(mc.ROOT / cut["hdd_output_rel"],
                                   mc.ROOT / "verify_film/stages" / st / "frames" / cid,
                                   cut["frames"] / cut["fps"], 6)[: args.frames]
        rec = {"id": cid, "base_cut": base, "seed": cut.get("seed"), "frames": [],
               "summary": {}}
        for fr in frames:
            items = {}
            for q in qs:
                if proc is None:
                    t0 = time.time()
                    proc, model, dev = va.load_vlm(args.model)
                    print(f"LOADED {args.model} device={dev} wall={time.time() - t0:.1f}s",
                          flush=True)
                r = vf.ask_item(proc, model, dev, q, Path(fr["file"]), cl,
                                model_key=Path(args.model).name, force=False)
                items[q["qid"]] = {k: r.get(k) for k in ("answer", "detail", "ok", "cached")}
                print(f"{cid} f{fr['idx']} {q['qid']}: {r.get('answer')} "
                      f"ok={r.get('ok')} wall={r.get('wall')}s | {str(r.get('detail'))[:90]}",
                      flush=True)
            rec["frames"].append({"idx": fr["idx"], "t": fr["t"], "items": items})
        for q in qs:
            qid = q["qid"]
            vals = [f["items"][qid] for f in rec["frames"] if qid in f["items"]]
            rec["summary"][qid] = {
                "yes": sum(1 for v in vals if v.get("answer") == "yes"),
                "no": sum(1 for v in vals if v.get("answer") == "no"),
                "total": len(vals),
                "ok": all(v.get("ok") for v in vals) if vals else False,
            }
        result["candidates"].append(rec)
        result["wall"] = round(time.time() - t_all, 1)
        out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
        print(f"DONE {cid} (total wall {result['wall']}s)", flush=True)
    print(f"wrote {out_path}", flush=True)


if __name__ == "__main__":
    main()
