#!/usr/bin/env python3
"""Approve Stage-2 pilot candidates (human gate cleared 2026-12-24).

Actions:
  1. Archive the 2026-12-23 old pilot under 02_pilot/superseded/dec23_old_pilot/
  2. Copy the 6 approved candidates to 02_pilot/approved/<Cut>_<seed>_<variant>.mp4
  3. Copy human-review / comparison sheets to 02_pilot/sheets/
  4. Write 02_pilot/stage_report.json (+ repo copy results/stage2_pilot_stage_report.json)
  5. Mark results/stage2_pilot_selection.json as approved
  6. Update results/cut_status.json (stage2_pilot section; mark old 'full' superseded)

Usage:
  python3 scripts/approve_stage2_pilot.py [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
STAGE_DIR = ROOT / "verify_film" / "stages" / "02_pilot"
INSPECT_DIR = ROOT / "verify_film" / "stages" / "stage2_pilot"
ARCHIVE = STAGE_DIR / "superseded" / "dec23_old_pilot"
APPROVED_AT = "2026-12-24"


def load(path: Path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    dry = args.dry_run

    sel = load(PROJECT / "results" / "stage2_pilot_selection.json")
    manifest = load(PROJECT / "results" / "stage2_pilot_manifest.json")
    by_id = {c["id"]: c for c in manifest["cuts"]}
    metrics = {c["id"]: c for c in (load(PROJECT / "results" / "stage2_pilot_metrics.json", {})
                                    or {}).get("cuts", [])}
    vlm8 = {c["id"]: c for c in (load(PROJECT / "results" / "stage2_pilot_frame_vlm_8b.json", {})
                                 or {}).get("cuts", [])}
    arb = {c["id"]: c for c in (load(PROJECT / "results" /
                                      "stage2_pilot_arbitration_32b_frames.json", {})
                                or {}).get("candidates", [])}

    # 1) archive the old (2026-12-23) reference pilot
    marker = ARCHIVE / ".archived"
    if not dry and not marker.exists():
        for sub in ("approved", "sheets"):
            src, dst = STAGE_DIR / sub, ARCHIVE / sub
            dst.mkdir(parents=True, exist_ok=True)
            for f in sorted(src.iterdir()):
                if f.is_file():
                    shutil.move(str(f), str(dst / f.name))
        p = STAGE_DIR / "pilot_stage_report.json"
        if p.exists():
            ARCHIVE.mkdir(parents=True, exist_ok=True)
            shutil.move(str(p), str(ARCHIVE / p.name))
        ARCHIVE.mkdir(parents=True, exist_ok=True)
        marker.write_text(f"archived {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    for sub in ("approved", "sheets"):
        (STAGE_DIR / sub).mkdir(parents=True, exist_ok=True)

    # 2/3) approved artifacts + sheets
    rows = []
    for c in sel["cuts"]:
        cut = by_id[c["selected_candidate"]]
        variant = cut.get("variant") or c["selected_candidate"].split("__")[-1]
        out = ROOT / cut["hdd_output_rel"]
        dst = STAGE_DIR / "approved" / f"{c['id']}_{c['selected_seed']}_{variant}.mp4"
        if not dry:
            shutil.copy2(out, dst)
        digest = sha256(dst if dst.exists() else out)
        hr = INSPECT_DIR / "human_review" / f"{c['selected_candidate']}.jpg"
        cmp_sheet = INSPECT_DIR / "compare" / f"{c['id']}_candidates.jpg"
        for src, name in ((hr, f"{c['id']}_human_review.jpg"),
                          (cmp_sheet, f"{c['id']}_candidates.jpg")):
            if src.exists() and not dry:
                shutil.copy2(src, STAGE_DIR / "sheets" / name)
        rows.append({
            "cut": c["id"], "candidate": c["selected_candidate"], "variant": variant,
            "seed": c["selected_seed"], "frames": cut["frames"], "width": cut["width"],
            "height": cut["height"], "fps": cut["fps"],
            "output": str(out), "approved": str(dst), "sha256": digest,
            "size_mb": round(dst.stat().st_size / 1048576, 3) if dst.exists() else None,
            "prompt_file": cut["prompt_file"], "spec_file": cut["spec_file"],
            "cond_name": cut["cond_name"], "cond_cache": cut["cond_cache"],
            "workflow_api": f"workflows/07_3min_silent_film/s2_pilot/api/{c['selected_candidate']}.json",
            "inspection": {
                "tier0_ok": (metrics.get(c["selected_candidate"]) or {}).get("ok"),
                "nonref_flags": c["nonref_flags"], "consistency": c["consistency"],
                "mech_flags": c["mech_flags"], "ref_composition_flag": bool(c["ref_flags"]),
                "artimuse_mean": c["artimuse_avg"],
                "vlm8_yes_counts": (vlm8.get(c["selected_candidate"]) or {}).get("summary"),
                "arbitration_32b": {q: {k: v.get(k) for k in ("answer", "detail", "frame_idx", "t")}
                                    for q, v in ((arb.get(c["selected_candidate"]) or {})
                                                 .get("items") or {}).items()},
            },
            "human_approval": APPROVED_AT,
        })
        print(f"APPROVED {c['id']} -> {dst.name} sha={digest[:12]}")

    # 4) stage report (HDD + repo copy)
    report = {
        "stage": "02_pilot", "stage_tag": "stage2_pilot",
        "approved_at": APPROVED_AT,
        "approved_by": "human gate (user) 2026-12-24: 6 human_review sheets OK",
        "gate": "6/6 approved",
        "human_approval": APPROVED_AT,
        "selection": "results/stage2_pilot_selection.json",
        "inspection_summary": "qa/STAGE2_PILOT_INSPECTION.md",
        "inspection_layers": {
            "tier0": "18/18 OK", "mech": "18/18 (composition_low x3)",
            "vlm_8b_frame_1q": "18/18, 6 frames",
            "artimuse": "reference only",
            "arbitration_32b": "single full-res frames (montage rejected)",
        },
        "archive": {"old_pilot_20261223": str(ARCHIVE)},
        "note": ("Old 2026-12-23 reference pilot archived. Stage-2 approved candidates are "
                 "from the 2026-12-24 R2V full-length run (18 candidates, 6 cuts x 3 seeds)."),
        "count": len(rows), "cuts": rows,
    }
    if not dry:
        save(STAGE_DIR / "stage_report.json", report)
        save(PROJECT / "results" / "stage2_pilot_stage_report.json", report)

        # 5) selection JSON -> approved
        sel["approved"] = True
        sel["approved_at"] = APPROVED_AT
        sel["approved_by"] = "human gate (user) 2026-12-24"
        sel["proposal_only"] = False
        sel["human_approval_required"] = False
        for c, row in zip(sel["cuts"], rows):
            c["approved"] = True
            c["approved_file"] = row["approved"]
            c["approved_sha256"] = row["sha256"]
        save(PROJECT / "results" / "stage2_pilot_selection.json", sel)

        # 6) cut_status.json
        cs = load(PROJECT / "results" / "cut_status.json")
        cs["stage"] = "stage2_pilot"
        cs["date"] = time.strftime("%Y-%m-%d %H:%M:%S")
        by_cut = {c["id"]: c for c in cs["cuts"]}
        for row in rows:
            entry = by_cut.get(row["cut"])
            if entry is None:
                entry = {"id": row["cut"]}
                cs["cuts"].append(entry)
                by_cut[row["cut"]] = entry
            old_full = entry.get("full")
            if isinstance(old_full, dict) and old_full.get("approved"):
                entry["full_superseded_20261223"] = old_full
                entry["full"] = {
                    "verdict": "superseded",
                    "note": "2026-12-23 old pilot (reference only). See stage2_pilot for the approved version.",
                    "approved": None,
                }
            entry["stage2_pilot"] = {
                "verdict": "approved",
                "candidate": row["candidate"], "seed": row["seed"],
                "approved": row["approved"], "sha256": row["sha256"],
                "nonref_flags": row["inspection"]["nonref_flags"],
                "consistency": row["inspection"]["consistency"],
                "mech_flags": row["inspection"]["mech_flags"],
                "artimuse_mean": row["inspection"]["artimuse_mean"],
                "arbitration_32b": {q: v["answer"]
                                    for q, v in row["inspection"]["arbitration_32b"].items()},
                "human_approval": APPROVED_AT,
            }
            notes = entry.setdefault("notes", [])
            notes.append(f"{APPROVED_AT}: Stage 2 (02_pilot) approved -> {row['candidate']}")
        save(PROJECT / "results" / "cut_status.json", cs)

    print(f"DRY-RUN: {len(rows)} cuts" if dry else f"DONE: {len(rows)} approved -> {STAGE_DIR}")


if __name__ == "__main__":
    main()

