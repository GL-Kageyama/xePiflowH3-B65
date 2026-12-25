#!/usr/bin/env python3
"""Approve Stage-5 Wave 3 (run ONLY after the human gate clears the 9 sheets).

Reads results/stage5_wave3_final_selection.json and:
  1. copies the 9 picks to $XEPI_ROOT/verify_film/stages/05_wave3/approved/<Cut>_<seed>_<variant>.mp4
  2. copies human-review / compare sheets to 05_wave3/sheets/
  3. writes 05_wave3/stage_report.json (+ results/stage5_wave3_stage_report.json)
  4. marks results/stage5_wave3_final_selection.json approved
  5. adds stage5_wave3 entries to results/cut_status.json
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
STAGE_DIR = ROOT / "verify_film" / "stages" / "05_wave3"
FINAL = ROOT / "verify_film" / "stages" / "stage5_wave3_final"
APPROVED_AT = time.strftime("%Y-%m-%d")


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
    sel = load(PROJECT / "results" / "stage5_wave3_final_selection.json")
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
        "stage": "05_wave3", "stage_tag": "stage5_wave3",
        "approved_at": APPROVED_AT,
        "approved_by": "human gate (user)",
        "gate": "9/9 approved",
        "human_approval": APPROVED_AT,
        "selection": "results/stage5_wave3_final_selection.json",
        "inspection_summary": "qa/STAGE5_WAVE3_INSPECTION.md",
        "loops": {"loop1": {"stage": "stage5_wave3", "candidates": 27},
                  "loop2": {"stage": "stage5_wave3_v2",
                            "cuts": ["S9-C3", "S10-C2", "S11-C1", "S11-C2"], "candidates": 12},
                  "loop3": {"stage": "stage5_wave3_v3", "cuts": ["S9-C3", "S11-C1"], "candidates": 6}},
        "note": ("Loop2 fixed S10-C2 (no whale body, both waving) and S11-C2 (falling light particle, "
                 "faint whale late). Loop3 dropped the whale_main reference for the distant-whale shots "
                 "(S9-C3, S11-C1), renumbered <Picture N>, and fixed the tiny far-away whale and poses. "
                 "Final selection mixes loop1 (5), loop2 (2) and loop3 (2)."),
        "count": len(rows), "cuts": rows,
    }
    save(STAGE_DIR / "stage_report.json", report)
    save(PROJECT / "results" / "stage5_wave3_stage_report.json", report)

    sel["approved"] = True
    sel["approved_at"] = APPROVED_AT
    sel["approved_by"] = "human gate (user)"
    sel["proposal_only"] = False
    sel["human_approval_required"] = False
    for c, row in zip(sel["cuts"], rows):
        c["approved"] = True
        c["approved_file"] = row["approved"]
        c["approved_sha256"] = row["sha256"]
        c["human_approval"] = APPROVED_AT
    save(PROJECT / "results" / "stage5_wave3_final_selection.json", sel)

    cs = load(PROJECT / "results" / "cut_status.json")
    cs["stage"] = "stage5_wave3"
    cs["date"] = time.strftime("%Y-%m-%d %H:%M:%S")
    by_cut = {x["id"]: x for x in cs["cuts"]}
    for row in rows:
        entry = by_cut.get(row["cut"])
        if entry is None:
            entry = {"id": row["cut"]}
            cs["cuts"].append(entry)
            by_cut[row["cut"]] = entry
        insp = row["inspection"]
        entry["stage5_wave3"] = {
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
        notes.append(f"{APPROVED_AT}: Stage 5 Wave 3 approved -> {row['candidate']}")
    save(PROJECT / "results" / "cut_status.json", cs)
    print(f"DONE: {len(rows)} approved -> {STAGE_DIR}")


if __name__ == "__main__":
    main()

