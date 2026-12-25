#!/usr/bin/env python3
"""Approve Stage-4 Wave 2 (human gate cleared 2026-12-25; S5-C1 replacement OK).

Reads results/stage4_wave2_final_selection.json and:
  1. copies the 8 picks to $XEPI_ROOT/verify_film/stages/04_wave2/approved/
  2. copies human-review / compare sheets to 04_wave2/sheets/
  3. writes 04_wave2/stage_report.json (+ results/stage4_wave2_stage_report.json)
  4. marks results/stage4_wave2_final_selection.json approved
  5. adds stage4_wave2 entries to results/cut_status.json
"""
from __future__ import annotations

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
STAGE_DIR = ROOT / "verify_film" / "stages" / "04_wave2"
FINAL = ROOT / "verify_film" / "stages" / "stage4_wave2_final"
APPROVED_AT = "2026-12-25"


def load(p: Path, default=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def save(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main() -> None:
    sel = load(PROJECT / "results" / "stage4_wave2_final_selection.json")
    for sub in ("approved", "rejected", "sheets"):
        (STAGE_DIR / sub).mkdir(parents=True, exist_ok=True)
    rows = []
    for c in sel["cuts"]:
        cut = c["cut"]
        src = Path(c["output"])
        variant = c["candidate"].split("__")[-1]
        dst = STAGE_DIR / "approved" / f"{cut}_{c['seed']}_{variant}.mp4"
        shutil.copy2(src, dst)
        digest = sha256(dst)
        if digest != c["sha256"]:
            print(f"WARN sha mismatch {cut}: {digest[:12]} != {c['sha256'][:12]}")
        hr = FINAL / "human_review" / f"{cut}.jpg"
        cmp_sheet = FINAL / "compare" / f"{cut}_candidates.jpg"
        for s, name in ((hr, f"{cut}_human_review.jpg"), (cmp_sheet, f"{cut}_candidates.jpg")):
            if s.exists():
                shutil.copy2(s, STAGE_DIR / "sheets" / name)
        rows.append({
            "cut": cut, "candidate": c["candidate"], "loop": c["loop"], "seed": c["seed"],
            "frames": c["frames"], "width": c["width"], "height": c["height"],
            "approved": str(dst), "sha256": digest,
            "size_mb": round(dst.stat().st_size / 1048576, 3),
            "prompt_file": c["prompt_file"], "spec_file": c["spec_file"],
            "cond_name": c["cond_name"], "cond_cache": c["cond_cache"],
            "workflow_api": c["workflow_api"],
            "inspection": c["inspection"],
            "human_approval": APPROVED_AT,
        })
        print(f"APPROVED {cut} -> {dst.name} sha={digest[:12]}")
    report = {
        "stage": "04_wave2", "stage_tag": "stage4_wave2",
        "approved_at": APPROVED_AT,
        "approved_by": "human gate (user) 2026-12-25: 7 cuts OK; S5-C1 replacement (loop2 s4v2s01) OK",
        "gate": "8/8 approved",
        "human_approval": APPROVED_AT,
        "selection": "results/stage4_wave2_final_selection.json",
        "inspection_summary": "qa/STAGE4_WAVE2_INSPECTION.md",
        "loops": {"loop1": {"stage": "stage4_wave2", "candidates": 24},
                  "loop2": {"stage": "stage4_wave2_v2", "cuts": ["S5-C1"], "candidates": 3}},
        "note": ("S5-C1 loop1 was rejected at the human gate for replicating the c01 character "
                 "design sheet (ref_replica); S5-C1 loop2 (s4v2s01) passes replica check and 32B. "
                 "New reference-replica inspection flow added (prompts/shared/reference_policy.json, "
                 "scripts/check_ref_replica.py)."),
        "count": len(rows), "cuts": rows,
    }
    save(STAGE_DIR / "stage_report.json", report)
    save(PROJECT / "results" / "stage4_wave2_stage_report.json", report)

    sel["approved"] = True
    sel["approved_at"] = APPROVED_AT
    sel["approved_by"] = "human gate (user) 2026-12-25"
    sel["proposal_only"] = False
    sel["human_approval_required"] = False
    for c, row in zip(sel["cuts"], rows):
        c["approved"] = True
        c["approved_file"] = row["approved"]
        c["approved_sha256"] = row["sha256"]
        c["human_approval"] = APPROVED_AT
    save(PROJECT / "results" / "stage4_wave2_final_selection.json", sel)

    cs = load(PROJECT / "results" / "cut_status.json")
    cs["stage"] = "stage4_wave2"
    cs["date"] = time.strftime("%Y-%m-%d %H:%M:%S")
    by_cut = {x["id"]: x for x in cs["cuts"]}
    for row in rows:
        entry = by_cut.get(row["cut"])
        if entry is None:
            entry = {"id": row["cut"]}
            cs["cuts"].append(entry)
            by_cut[row["cut"]] = entry
        insp = row["inspection"]
        entry["stage4_wave2"] = {
            "verdict": "approved", "candidate": row["candidate"], "loop": row["loop"],
            "seed": row["seed"], "approved": row["approved"], "sha256": row["sha256"],
            "frames": row["frames"], "artimuse_mean": insp.get("artimuse_avg"),
            "nonref_flags": insp.get("nonref_flags") or [],
            "consistency": insp.get("consistency") or [],
            "mech_flags": insp.get("mech_flags") or [],
            "ref_replica": insp.get("ref_replica"),
            "arbitration_32b": {q: v["answer"] for q, v in (insp.get("arbitration_32b") or {}).items()},
            "human_approval": APPROVED_AT,
        }
        notes = entry.setdefault("notes", [])
        notes.append(f"{APPROVED_AT}: Stage 4 Wave 2 approved -> {row['candidate']}")
    save(PROJECT / "results" / "cut_status.json", cs)
    print(f"DONE: {len(rows)} approved -> {STAGE_DIR}")


if __name__ == "__main__":
    main()
