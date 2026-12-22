#!/usr/bin/env python3
"""Rank Stage-1 probe candidates, create per-cut comparison sheets, and propose best.

This only proposes selections; human approval is required before Stage 1 is
locked and Stage 2 begins.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PROJECT = Path(__file__).resolve().parents[1]
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
STAGE_DIR = ROOT / "verify_film" / "stages" / "01_probe"
CAND_SHEETS = ROOT / "verify_film" / "stages" / "probe_candidates" / "sheets"
# User explicitly liked S12-C2 c01 atmosphere (2026-12-23); keep it when valid.
USER_PREFERRED_CANDIDATE = {"S12-C2": 1}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def font(size: int, bold: bool = False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    if Path(p).exists():
        return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def assess(metric: dict, vlm: dict) -> dict:
    a = (vlm or {}).get("vlm") or {}
    issues = list(a.get("issues") or [])
    scores = {}
    for k in ("style_match", "asset_vibe_match", "watercolor_consistency",
              "character_consistency", "character_presence", "composition_match",
              "script_alignment", "motion_appeal", "within_shot_consistency",
              "content_validity"):
        v = a.get(k)
        if isinstance(v, int):
            scores[k] = v
    missing = a.get("missing_expected_characters") or []
    unexpected = a.get("unexpected_characters") or []
    errors = list(metric.get("errors") or [])
    if not metric.get("ok", False):
        verdict = "fail"
        errors.append("metrics not ok")
    elif not vlm:
        verdict = "pending"
        errors.append("VLM audit missing")
    elif missing:
        verdict = "fail"
        issues.append("missing expected characters: " + ", ".join(map(str, missing)))
        errors.append("missing expected characters")
    elif unexpected or a.get("extra_people"):
        verdict = "fail"
        if unexpected:
            issues.append("unexpected characters: " + ", ".join(map(str, unexpected)))
        if a.get("extra_people"):
            issues.append("extra people detected")
        errors.append("unexpected/extra characters")
    elif not scores:
        verdict = "fail"
        errors.append("VLM scores missing")
    elif min(scores.values()) <= 2:
        verdict = "fail"
    elif min(scores.values()) <= 3:
        verdict = "borderline"
    elif issues or a.get("artifact_check") not in ("ok", "none", "pass", None, ""):
        verdict = "borderline"
    else:
        verdict = "pass"
    return {"verdict": verdict, "scores": scores, "issues": issues,
            "missing_expected_characters": missing,
            "unexpected_characters": unexpected, "errors": errors, "vlm": a}


def make_compare(cid: str, rows: list[dict], out: Path) -> bool:
    imgs = []
    for r in rows:
        p = Path(r["grid"])
        if not p.exists():
            continue
        im = Image.open(p).convert("RGB")
        imgs.append((r, im))
    if not imgs:
        return False
    width = 900
    scaled = []
    for r, im in imgs:
        h = max(1, int(im.height * width / im.width))
        scaled.append((r, im.resize((width, h))))
    bar = 42
    height = sum(im.height + bar for _, im in scaled) + 8
    canvas = Image.new("RGB", (width, height), (250, 248, 242))
    d = ImageDraw.Draw(canvas)
    y = 4
    for r, im in scaled:
        text = (f"{r['id']}  seed={r['seed']}  verdict={r['verdict']}  "
                f"scores={r['scores']}  issues={len(r['issues'])}")
        d.rectangle([0, y, width, y + bar - 1], fill=(245, 242, 232))
        d.text((8, y + 8), text[:130], font=font(17, True), fill=(30, 30, 30))
        y += bar
        canvas.paste(im, (0, y))
        y += im.height + 4
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, quality=90)
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="results/probe_candidates_manifest.json")
    ap.add_argument("--metrics", default="results/probe_candidates_metrics.json")
    ap.add_argument("--vlm", default="results/probe_candidates_vlm_audit.json")
    ap.add_argument("--out", default="results/probe_candidate_selection.json")
    ap.add_argument("--selected-manifest", default="results/probe_selected_manifest.json")
    ap.add_argument("--proposed-dir", default="")
    ap.add_argument("--compare-dir", default="")
    ap.add_argument("--sheets-dir", default="")
    args = ap.parse_args()
    manifest = load_json(PROJECT / args.manifest)
    metrics = {r["id"]: r for r in load_json(PROJECT / args.metrics)["cuts"]}
    vlm = {r["id"]: r for r in load_json(PROJECT / args.vlm)["cuts"]}
    proposed = Path(args.proposed_dir) if args.proposed_dir else STAGE_DIR / "proposed"
    compare_dir = Path(args.compare_dir) if args.compare_dir else STAGE_DIR / "candidates"
    cand_sheets = (Path(args.sheets_dir) if args.sheets_dir else
                   ROOT / "verify_film" / "stages" / manifest.get("stage", "probe_candidates") / "sheets")
    proposed.mkdir(parents=True, exist_ok=True)
    compare_dir.mkdir(parents=True, exist_ok=True)

    groups: dict[str, list[dict]] = {}
    order = []
    for cut in manifest["cuts"]:
        base = cut.get("base_cut") or cut["id"]
        if base not in groups:
            groups[base] = []
            order.append(base)
        cid = cut["id"]
        row = assess(metrics.get(cid, {}), vlm.get(cid, {}))
        row.update({
            "id": cid, "base_cut": base, "candidate": cut.get("candidate", 1),
            "seed": cut["seed"], "video": str(ROOT / cut["hdd_output_rel"]),
            "hdd_output_rel": cut["hdd_output_rel"],
            "grid": str(cand_sheets / f"{cid}_grid.jpg"),
            "refs": str(cand_sheets / f"{cid}_refs.jpg"),
        })
        row["score_sum"] = sum(row["scores"].values()) if row["scores"] else -1
        row["score_min"] = min(row["scores"].values()) if row["scores"] else -1
        groups[base].append(row)

    vr = {"pass": 3, "borderline": 2, "fail": 1, "pending": 0}
    selected_rows = []
    selected_cuts = []
    for base in order:
        rows = groups[base]
        ranked = sorted(rows, key=lambda r: (
            vr.get(r["verdict"], 0), r["score_sum"], r["score_min"],
            -len(r["issues"]), 1 if r["candidate"] == 1 else 0,
        ), reverse=True)
        best = ranked[0]
        pref = USER_PREFERRED_CANDIDATE.get(base)
        if pref:
            preferred = next((r for r in rows if r["candidate"] == pref), None)
            if preferred and preferred["verdict"] in ("pass", "borderline"):
                best = preferred
        for r in rows:
            r["rank"] = ranked.index(r) + 1
        compare = compare_dir / f"{base}_compare.jpg"
        ok_compare = make_compare(base, sorted(rows, key=lambda r: r["candidate"]), compare)
        src = Path(best["video"])
        dest = proposed / f"{base}_{best['seed']}_v1.mp4"
        if src.exists():
            shutil.copy2(src, dest)
        source_cut = next(c for c in manifest["cuts"] if c["id"] == best["id"])
        sc = dict(source_cut)
        sc["id"] = base
        sc["selected_candidate"] = best["id"]
        sc["candidate_count"] = len(rows)
        sc["selection_reason"] = (
            f"rank1: {best['verdict']} sum={best['score_sum']} "
            f"min={best['score_min']} issues={len(best['issues'])}"
        )
        if USER_PREFERRED_CANDIDATE.get(base) == best["candidate"]:
            sc["selection_reason"] += "; user-preferred candidate 1"
        selected_cuts.append(sc)
        selected_rows.append({
            "id": base, "selected_candidate": best["id"],
            "selected_seed": best["seed"], "selected_verdict": best["verdict"],
            "selected_scores": best["scores"], "score_sum": best["score_sum"],
            "selected_video": best["video"],
            "proposed_path": str(dest),
            "compare_sheet": str(compare) if ok_compare else None,
            "selected_reason": sc["selection_reason"],
            "candidates": [
                {k: r.get(k) for k in (
                    "id", "candidate", "seed", "verdict", "scores", "score_sum",
                    "score_min", "issues", "missing_expected_characters",
                    "unexpected_characters", "rank", "video", "grid",
                )} for r in ranked
            ],
        })
        print(f"SELECT {base}: {best['id']} {best['verdict']} "
              f"sum={best['score_sum']} min={best['score_min']} "
              f"candidates={[(r['id'], r['verdict'], r['score_sum']) for r in ranked]}")

    report = {
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "stage": "probe_candidates",
        "proposal_only": True,
        "human_approval_required": True,
        "note": "Selections are proposals. Stage 1 is locked only after human approval; do not start Stage 2 yet.",
        "cut_count": len(selected_rows),
        "candidates_per_cut": manifest.get("candidates_per_cut"),
        "selected_verdict_counts": {
            v: sum(1 for r in selected_rows if r["selected_verdict"] == v)
            for v in sorted({r["selected_verdict"] for r in selected_rows})
        },
        "selected_ok": all(r["selected_verdict"] in ("pass", "borderline") for r in selected_rows),
        "cuts": selected_rows,
    }
    save_json(PROJECT / args.out, report)
    save_json(PROJECT / args.selected_manifest, {
        "project": manifest.get("project", "3min_silent_film"),
        "stage": "probe_selected",
        "date": report["date"],
        "human_approval_required": True,
        "cut_count": len(selected_cuts),
        "cuts": selected_cuts,
    })
    sel_vlm = []
    sel_metrics = []
    for r in selected_rows:
        cid = r["selected_candidate"]
        base = r["id"]
        if cid in vlm:
            rec = dict(vlm[cid]); rec["id"] = base; rec["candidate_id"] = cid
            sel_vlm.append(rec)
        if cid in metrics:
            rec = dict(metrics[cid]); rec["id"] = base; rec["candidate_id"] = cid
            sel_metrics.append(rec)
    save_json(PROJECT / "results" / "probe_selected_vlm_audit.json", {
        "stage": "probe_selected", "date": report["date"], "cuts": sel_vlm})
    save_json(PROJECT / "results" / "probe_selected_metrics.json", {
        "stage": "probe_selected", "date": report["date"],
        "ok_count": sum(1 for r in sel_metrics if r.get("ok")),
        "count": len(sel_metrics), "cuts": sel_metrics})
    print("wrote", PROJECT / args.out, "|", PROJECT / args.selected_manifest)
    print("proposal only; human approval required before Stage 1 approval / Stage 2")


if __name__ == "__main__":
    main()
