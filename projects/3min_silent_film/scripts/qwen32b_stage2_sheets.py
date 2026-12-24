#!/usr/bin/env python3
"""Stage-2 L4 arbitration: Qwen3-VL-32B on 6-frame progression sheets.

For each selected candidate (default: results/<stage>_selection.json):
  Q1  acting/script progression on the 6-frame sheet (1 question per cut)
  Q2  cut-specific suspicious aspect (hand ownership / whale colour / 4 characters)

2 questions per candidate = 12 questions for the 6 pilot cuts (approx 30-50 min).
H3 ComfyUI must be stopped; 8B / ArtiMuse must not be loaded.
Results: results/<stage>_arbitration_32b_sheets.json (cache in frame_audit_cache).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import mech_checks as mc  # noqa: E402
import vlm_audit as va  # noqa: E402
import vlm_frame_checks as vf  # noqa: E402

MODEL = "/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FW, FH = 576, 320

Q2 = {
    "S1-C1": ("whale_color", "Look at the whale in the later frames. Is the whale a soft, translucent, "
              "pale-rainbow watercolor (pale pastel body with faint rainbow tints, soft dissolved edges) "
              "rather than a solid blue or saturated glossy shape? Answer yes only if it reads as pale "
              "rainbow watercolor."),
    "S2-C1": ("whale_and_girl", "Is the girl a 10-year-old with a short brown bob, yellow hair ribbon and "
              "yellow dress, and is the whale a gigantic pale-rainbow watercolor whale consistent with "
              "the design? Answer yes only if both are recognizable and consistent."),
    "S3-C2": ("pointing_hand", "In the frames where the boy points at the sky, is the pointing hand the "
              "SAME boy's own small child hand connected to his body/blue T-shirt sleeve (not a detached "
              "or adult hand), and is there exactly ONE boy and ONE girl in the frame? Answer yes only if so."),
    "S6-C1": ("four_characters", "Are all four characters present and correct in this cut: girl (yellow "
              "dress, yellow ribbon, brown bob), boy (blue T-shirt, beige shorts, black hair), small teal "
              "dragon with pale wings, and gigantic pale-rainbow whale? Answer yes only if all four are "
              "visible at some point and no extra characters appear."),
    "S12-C1": ("hands_ownership", "Look at the hands holding the rainbow drop. Are they SMALL CHILD hands "
               "with yellow dress sleeves belonging to the same girl shown with the boy and dragon (never "
               "large adult hands, and not the boy's hands)? Answer yes only if the hands are the girl's "
               "child hands."),
    "S12-C3": ("hand_and_identity", "Look at the foreground hand holding the rainbow drop and the girl behind "
               "it. Is the foreground hand the SAME girl's own small child hand with a yellow dress sleeve "
               "(one continuous arm, exactly ONE girl, not a second/background girl), with the boy and dragon "
               "across the puddle? Answer yes only if so."),
}


def build_sheet(cid: str, frames_dir: Path, out: Path) -> Path:
    files = sorted(frames_dir.glob("f*.png"))[:6]
    canvas = Image.new("RGB", (FW * 3, FH * 2), (255, 255, 255))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype(FONT, 16)
    except Exception:
        font = ImageFont.load_default()
    for i, fp in enumerate(files):
        im = Image.open(fp).convert("RGB")
        im.thumbnail((FW - 2, FH - 2))
        cx, cy = (i % 3) * FW, (i // 3) * FH
        canvas.paste(im, (cx + (FW - im.width) // 2, cy + (FH - im.height) // 2))
        d.rectangle([cx + 4, cy + 4, cx + 92, cy + 26], fill=(20, 20, 20))
        d.text((cx + 8, cy + 6), f"#{i + 1}", font=font, fill=(255, 255, 255))
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, quality=92)
    return out


def strip_shot(q: str) -> str:
    m = re.search(r"the shot:\s*(.+?)\.?$", q.strip(), re.S)
    return m.group(1).strip() if m else q


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="stage2_pilot")
    ap.add_argument("--manifest", default="")
    ap.add_argument("--selection", default="")
    ap.add_argument("--candidates", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--model", default=MODEL)
    args = ap.parse_args()
    st = args.stage
    manifest = mc.load_json(PROJECT / (args.manifest or f"results/{st}_manifest.json"))
    by_id = {c["id"]: c for c in manifest["cuts"]}
    if args.candidates:
        ids = [x.strip() for x in args.candidates.split(",") if x.strip()]
    else:
        sel = mc.load_json(PROJECT / (args.selection or f"results/{st}_selection.json"))
        ids = [c["selected_candidate"] for c in sel.get("cuts", [])]
    out_path = PROJECT / (args.out or f"results/{st}_arbitration_32b_sheets.json")
    result = {"stage": st, "model_id": args.model, "date": time.strftime("%Y-%m-%d %H:%M:%S"),
              "mode": "6-frame progression sheet, 2 questions per candidate",
              "note": "L4 arbitration for finalists only; human gate decides adoption.",
              "candidates": []}
    proc = model = dev = None
    t_all = time.time()
    for cid in ids:
        cut = by_id.get(cid)
        if not cut:
            print("SKIP unknown", cid, flush=True)
            continue
        base = cut.get("base_cut") or cid
        cl = mc.load_json(PROJECT / "results/script_checklists" / f"{base}.json")
        mc.extract_frames(mc.ROOT / cut["hdd_output_rel"],
                          mc.ROOT / "verify_film/stages" / st / "frames" / cid,
                          cut["frames"] / cut["fps"], 6)
        sheet = build_sheet(cid, mc.ROOT / "verify_film/stages" / st / "frames" / cid,
                            mc.ROOT / "verify_film/stages" / st / "sheets32b" / f"{cid}_sheet6.jpg")
        desc = strip_shot(cl["vlm_questions"]["script_fidelity"])
        qs = [
            {"qid": "acting_progression", "answer_ok": "yes",
             "prompt": ("Image 1 is a 6-frame progression sheet (chronological, left-to-right, top-to-bottom) "
                        f"of ONE generated clip for cut {base}. Shot: {desc} Do the 6 frames, as a "
                        "progression, read as this shot (who / where / what action starts, develops and ends "
                        "as described)? Answer yes only if the acting/action and camera beat are readable "
                        "across the progression; minor watercolor softness is fine."),
             "images": ["frame"]},
        ]
        q2 = Q2.get(base)
        if q2:
            qs.append({"qid": q2[0], "answer_ok": "yes", "prompt": q2[1], "images": ["frame"]})
        rec = {"id": cid, "base_cut": base, "seed": cut.get("seed"),
               "sheet": str(sheet), "items": {}}
        for q in qs:
            if proc is None:
                t0 = time.time()
                proc, model, dev = va.load_vlm(args.model)
                print(f"LOADED {args.model} device={dev} wall={time.time() - t0:.1f}s", flush=True)
            r = vf.ask_item(proc, model, dev, q, sheet, cl,
                            model_key=Path(args.model).name, force=False)
            rec["items"][q["qid"]] = {k: r.get(k) for k in ("answer", "detail", "ok", "cached", "wall")}
            print(f"{cid} {q['qid']}: {r.get('answer')} ok={r.get('ok')} wall={r.get('wall')}s | "
                  f"{str(r.get('detail'))[:100]}", flush=True)
        result["candidates"].append(rec)
        result["wall"] = round(time.time() - t_all, 1)
        out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"DONE {cid} (total {result['wall']}s)", flush=True)
    print(f"wrote {out_path}", flush=True)


if __name__ == "__main__":
    main()

