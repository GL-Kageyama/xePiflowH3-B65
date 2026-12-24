#!/usr/bin/env python3
"""Per-frame single-question VLM screening for the multi-layer inspection (13.2).

For each candidate frame (full resolution) and each checklist item, ask ONE
yes/no question to a VLM and store {"answer","detail"} in a cache keyed by
frame sha + reference sha + question id + model + rubric.

Checklist items:
  script_fidelity, ref_composition, character_identity:<char>,
  outfit:<char>, hand_ownership, extra_character

The default model is Qwen3-VL-4B-Instruct, which is used for SCREENING ONLY
(4B passes are not final approval). Use --vlm-id to run the 8B/32B model.

Usage:
  ~/ComfyUI/.venv/bin/python scripts/vlm_frame_checks.py \
      --manifest results/ref_variants_manifest.json --stage ref_variants \
      [--only S1-C1,S12-C3] [--frames 3] [--max-candidates N] \
      [--questions script_fidelity,ref_composition,character_identity,outfit,hand_ownership,extra_character] \
      [--vlm-id /home/kage/models/Qwen3-VL-4B-Instruct] [--out results/ref_variants_frame_vlm.json]
"""
from __future__ import annotations

import argparse
import hashlib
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

RUBRIC = "frame_q_v2"
CHECKLIST_DIR = PROJECT / "results" / "script_checklists"
CACHE_DIR = PROJECT / "results" / "frame_audit_cache"
CHAR_ASSETS = mc.CHAR_ASSETS

SYSTEM = """You are a strict single-question reviewer for a silent watercolor anime film cut.
{context}
Focus ONLY on the question below. Base your answer only on what is actually visible in image 1.
If image 2 is present it is a reference (loose composition reference or canonical character design), not a target to copy exactly.
Return ONLY valid JSON: {{"answer": "yes" or "no", "detail": "one short sentence of visible evidence"}}
Question: {question}"""


def build_questions(cl: dict) -> list[dict]:
    qs = []
    qs.append({"qid": "script_fidelity", "answer_ok": "yes",
               "prompt": cl["vlm_questions"]["script_fidelity"], "images": ["frame"]})
    if cl.get("refs"):
        qs.append({"qid": "ref_composition", "answer_ok": "yes",
                   "prompt": cl["vlm_questions"]["ref_composition"],
                   "images": ["frame", "ref:0"]})
    for ch, text in cl["vlm_questions"]["character_identity"].items():
        qs.append({"qid": f"character_identity:{ch}", "answer_ok": "yes",
                   "prompt": text, "images": ["frame", f"char:{ch}"]})
    for ch, text in cl["vlm_questions"]["outfit"].items():
        qs.append({"qid": f"outfit:{ch}", "answer_ok": "yes",
                   "prompt": text, "images": ["frame"]})
    hand = cl["vlm_questions"].get("hand_ownership")
    if hand:
        qs.append({"qid": "hand_ownership", "answer_ok": "yes",
                   "prompt": f"{hand} Does this frame satisfy that requirement?",
                   "images": ["frame"]})
    qs.append({"qid": "extra_character", "answer_ok": "no",
               "prompt": cl["vlm_questions"]["extra_character"], "images": ["frame"]})
    if cl["vlm_questions"].get("role_binding"):
        qs.append({"qid": "role_binding", "answer_ok": "yes",
                   "prompt": cl["vlm_questions"]["role_binding"], "images": ["frame"]})
    if cl["vlm_questions"].get("duplicate_character"):
        qs.append({"qid": "duplicate_character", "answer_ok": "no",
                   "prompt": cl["vlm_questions"]["duplicate_character"], "images": ["frame"]})
    if cl["vlm_questions"].get("arm_connection"):
        qs.append({"qid": "arm_connection", "answer_ok": "yes",
                   "prompt": cl["vlm_questions"]["arm_connection"], "images": ["frame"]})
    return qs


def resolve_images(specs: list[str], frame_path: Path, cl: dict) -> list[Path]:
    imgs = []
    for spec in specs:
        if spec == "frame":
            p = Path(frame_path)
        elif spec.startswith("ref:"):
            idx = int(spec.split(":", 1)[1])
            rels = cl.get("refs") or []
            p = PROJECT / "assets" / rels[idx] if idx < len(rels) else None
        elif spec.startswith("char:"):
            ch = spec.split(":", 1)[1]
            p = PROJECT / "assets" / CHAR_ASSETS[ch] if ch in CHAR_ASSETS else None
        else:
            p = None
        if p is not None and p.exists():
            imgs.append(p)
    return imgs


def normalize(parsed) -> dict | None:
    if not isinstance(parsed, dict):
        return None
    a = str(parsed.get("answer", "")).strip().lower()
    if a.startswith("yes"):
        a = "yes"
    elif a.startswith("no"):
        a = "no"
    else:
        return None
    return {"answer": a, "detail": str(parsed.get("detail", ""))[:300]}

def ask_item(processor, model, device, q: dict, frame_path: Path, cl: dict,
             model_key: str, force: bool = False) -> dict:
    imgs = resolve_images(q["images"], frame_path, cl)
    key_parts = [mc.sha256(Path(frame_path))]
    key_parts += [mc.sha256(p) for p in imgs if str(p) != str(frame_path)]
    key_parts += [q["qid"], hashlib.sha256(q["prompt"].encode()).hexdigest()[:16],
                  model_key, RUBRIC]
    cache_path = CACHE_DIR / (hashlib.sha256("|".join(key_parts).encode()).hexdigest() + ".json")
    if cache_path.exists() and not force:
        rec = json.loads(cache_path.read_text(encoding="utf-8"))
        rec["cached"] = True
        return rec
    context = (f"Cut: {cl['cut']}. Expected characters in this cut: "
               f"{', '.join(cl['expected_characters'])}. Allowed characters only: "
               f"{', '.join(cl['allowed_characters'])}.")
    text = SYSTEM.format(context=context, question=q["prompt"])
    t0 = time.time()
    raw = va.ask(processor, model, device,
                 [Image.open(p).convert("RGB") for p in imgs], text, max_new_tokens=160)
    parsed = normalize(va.parse_json(raw))
    rec = {
        "qid": q["qid"], "model_key": model_key,
        "answer": parsed["answer"] if parsed else None,
        "detail": parsed["detail"] if parsed else "",
        "ok": bool(parsed and parsed["answer"] == q["answer_ok"]),
        "parse_error": parsed is None,
        "raw": None if parsed else raw[:500],
        "wall": round(time.time() - t0, 1),
        "cached": False,
    }
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="results/ref_variants_manifest.json")
    ap.add_argument("--stage", default="ref_variants")
    ap.add_argument("--only", default="")
    ap.add_argument("--frames", type=int, default=3, choices=[3, 6])
    ap.add_argument("--questions", default=("script_fidelity,ref_composition,character_identity,"
                                             "outfit,hand_ownership,extra_character,"
                                             "role_binding,duplicate_character,arm_connection"))
    ap.add_argument("--vlm-id", default=None)
    ap.add_argument("--out", default="")
    ap.add_argument("--max-candidates", type=int, default=0)
    ap.add_argument("--selected-from", default="",
                    help="selection JSON; only run each cut's selected_candidate")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    mc.ensure_checklists()
    model_id = args.vlm_id or va.MODEL_ID
    model_key = Path(model_id.rstrip("/")).name
    prefixes = [x.strip() for x in args.questions.split(",") if x.strip()]
    manifest = mc.load_json(PROJECT / args.manifest)
    wanted = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    selected_ids = None
    if args.selected_from:
        sel = mc.load_json(PROJECT / args.selected_from)
        selected_ids = {c["selected_candidate"] for c in sel.get("cuts", [])}
    out_path = PROJECT / (args.out or f"results/{args.stage}_frame_vlm.json")
    processor = model = device = None
    cuts_out = []
    n_done = 0
    t0 = time.time()
    for cut in manifest["cuts"]:
        cid = cut.get("base_cut") or cut["id"]
        if wanted and cut["id"] not in wanted and cid not in wanted:
            continue
        if selected_ids is not None and cut["id"] not in selected_ids:
            continue
        if args.max_candidates and n_done >= args.max_candidates:
            break
        cl = mc.load_json(CHECKLIST_DIR / f"{cid}.json")
        qs = [q for q in build_questions(cl)
              if any(q["qid"] == p or q["qid"].startswith(p + ":") for p in prefixes)]
        video = mc.ROOT / cut["hdd_output_rel"]
        rec = {"id": cut["id"], "base_cut": cid, "seed": cut.get("seed"),
               "model_id": model_id, "ok": False, "errors": [],
               "frames": [], "summary": {}, "flags": []}
        if not video.exists():
            rec["errors"].append("video missing")
            cuts_out.append(rec)
            continue
        duration = cut["frames"] / cut["fps"]
        frames_dir = mc.ROOT / "verify_film" / "stages" / args.stage / "frames" / cut["id"]
        frames = mc.extract_frames(video, frames_dir, duration, args.frames)
        if not frames:
            rec["errors"].append("frame extraction failed")
            cuts_out.append(rec)
            continue
        tc = time.time()
        for fr in frames:
            items = {}
            for q in qs:
                if processor is None:
                    processor, model, device = va.load_vlm(model_id)
                    print(f"VLM model={model_id} device={device}", flush=True)
                r = ask_item(processor, model, device, q, Path(fr["file"]), cl,
                             model_key, force=args.force)
                items[q["qid"]] = {
                    "answer": r.get("answer"),
                    "detail": r.get("detail", ""),
                    "ok": bool(r.get("ok", False)),
                    "cached": bool(r.get("cached", False)),
                    "parse_error": bool(r.get("parse_error", False)),
                }
            rec["frames"].append({"idx": fr["idx"], "t": fr["t"], "file": fr["file"],
                                  "items": items})
        summary, flags = {}, []
        for q in qs:
            qid = q["qid"]
            vals = [it["items"][qid] for it in rec["frames"] if qid in it["items"]]
            yes = sum(1 for v in vals if v["answer"] == "yes")
            no = sum(1 for v in vals if v["answer"] == "no")
            summary[qid] = {"yes": yes, "no": no, "total": len(vals),
                            "ok": all(v["ok"] for v in vals)}
            if any(not v["ok"] for v in vals):
                flags.append(qid)
        rec.update({"summary": summary, "flags": flags, "ok": True,
                    "wall": round(time.time() - tc, 1)})
        cuts_out.append(rec)
        n_done += 1
        print(f"VLMFRAME {cut['id']} frames={len(rec['frames'])} wall={rec['wall']}s flags={flags}",
              flush=True)
        mc.save_json(out_path, {
            "stage": args.stage, "date": time.strftime("%Y-%m-%d %H:%M:%S"),
            "rubric": RUBRIC, "model_id": model_id, "model_key": model_key,
            "model_role": "screen_only" if "4B" in model_key else "final_review_candidate",
            "note": ("4B results are screening only; final approval needs a 7B/8B+ model, "
                     "multi-model consensus and human visual review."),
            "manifest": args.manifest, "frames_per_cut": args.frames, "questions": prefixes,
            "count": len(cuts_out),
            "ok_count": sum(1 for r in cuts_out if r["ok"]),
            "cuts": cuts_out,
        })
    print(f"VLMFRAME_DONE ok={sum(1 for r in cuts_out if r['ok'])}/{len(cuts_out)} "
          f"wall={time.time() - t0:.1f}s -> {out_path}")


if __name__ == "__main__":
    main()


