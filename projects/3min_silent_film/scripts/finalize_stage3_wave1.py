#!/usr/bin/env python3
"""Assemble the Stage-3 Wave 1 final selection (loop1 + loop2 fixes).

Final picks:
  S1-C2  loop1  S1-C2__s3s01
  S2-C2  loop1  S2-C2__s3s01
  S3-C1  loop2  S3-C1__s3v2s02   (v2 fixed: both look up at the sky)
  S4-C1  loop2  S4-C1__s3v2s02   (v2 fixed: whale visible overhead in side view)
  S4-C2  loop2  S4-C2__s3v2s02   (v2 fixed: children running on the path, cumulonimbus)

Writes results/stage3_wave1_final_selection.json, results/stage3_wave1_stage_report_draft.json,
and copies the human-review / compare sheets to
$XEPI_ROOT/verify_film/stages/stage3_wave1_final/{human_review,compare}/.
Human approval is still required (no approved/ copy yet).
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
FINAL = ROOT / "verify_film" / "stages" / "stage3_wave1_final"

PICKS = {
    "S1-C2": ("stage3_wave1", "S1-C2__s3s01"),
    "S2-C2": ("stage3_wave1", "S2-C2__s3s01"),
    "S3-C1": ("stage3_wave1_v2", "S3-C1__s3v2s02"),
    "S4-C1": ("stage3_wave1_v2", "S4-C1__s3v2s02"),
    "S4-C2": ("stage3_wave1_v2", "S4-C2__s3v2s02"),
}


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
    rows = []
    for cut, (loop, cid) in PICKS.items():
        manifest = load(PROJECT / f"results/{loop}_manifest.json")
        cand = next(c for c in manifest["cuts"] if c["id"] == cid)
        metrics = {c["id"]: c for c in (load(PROJECT / f"results/{loop}_metrics.json", {}) or {}).get("cuts", [])}
        mech = {c["id"]: c for c in (load(PROJECT / f"results/{loop}_mech_checks.json", {}) or {}).get("cuts", [])}
        vlm = {c["id"]: c for c in (load(PROJECT / f"results/{loop}_frame_vlm_8b.json", {}) or {}).get("cuts", [])}
        art = {c["id"]: c for c in (load(PROJECT / f"results/{loop}_artimuse.json", {}) or {}).get("cuts", [])}
        arb = {c["id"]: c for c in (load(PROJECT / f"results/{loop}_arbitration_32b_frames.json", {}) or {}).get("candidates", [])}
        sel = {c["selected_candidate"]: c for c in (load(PROJECT / f"results/{loop}_selection.json", {}) or {}).get("cuts", [])}
        out = ROOT / cand["hdd_output_rel"]
        digest = sha256(out)
        af = (art.get(cid) or {}).get("frames") or []
        art_avg = round(sum(f.get("score", 0) for f in af) / len(af), 2) if af else None
        hr = ROOT / "verify_film" / "stages" / loop / "human_review" / f"{cid}.jpg"
        cmp_sheet = ROOT / "verify_film" / "stages" / loop / "compare" / f"{cut}_candidates.jpg"
        for src, dst in ((hr, FINAL / "human_review" / f"{cut}.jpg"),
                         (cmp_sheet, FINAL / "compare" / f"{cut}_candidates.jpg")):
            if src.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
        rows.append({
            "cut": cut, "loop": loop, "candidate": cid, "seed": cand.get("seed"),
            "frames": cand["frames"], "width": cand["width"], "height": cand["height"],
            "prompt_file": cand["prompt_file"], "spec_file": cand["spec_file"],
            "cond_name": cand["cond_name"], "cond_cache": cand["cond_cache"],
            "output": str(out), "hdd_output_rel": cand["hdd_output_rel"],
            "sha256": digest, "size_mb": round(out.stat().st_size / 1048576, 3),
            "workflow_api": f"workflows/07_3min_silent_film/{'s3_wave1' if loop == 'stage3_wave1' else 's3_wave1_v2'}/api/{cid}.json",
            "source_candidate": cand.get("source_candidate"),
            "inspection": {
                "tier0_ok": (metrics.get(cid) or {}).get("ok"),
                "mech_flags": (mech.get(cid) or {}).get("flags") or [],
                "nonref_flags": (sel.get(cid) or {}).get("nonref_flags") or [],
                "consistency": (sel.get(cid) or {}).get("consistency") or [],
                "artimuse_avg": art_avg,
                "vlm8_summary": (vlm.get(cid) or {}).get("summary"),
                "arbitration_32b": {q: {k: v.get(k) for k in ("answer", "detail", "frame_idx", "t")}
                                    for q, v in ((arb.get(cid) or {}).get("items") or {}).items()},
            },
            "human_approval": "pending",
        })
        print(f"FINAL {cut}: {cid} ({loop}) sha={digest[:12]}")

    sel_doc = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "stage": "stage3_wave1",
               "proposal_only": True, "human_approval_required": True,
               "note": ("Stage-3 Wave 1 final proposal after loop1 (5 cuts x 3 seeds) and loop2 "
                        "(3 cuts fixed x 3 seeds). 32B single-frame arbitration yes for all checks. "
                        "Human approval required before 03_wave1/approved."),
               "cut_count": len(rows), "cuts": rows}
    save(PROJECT / "results" / "stage3_wave1_final_selection.json", sel_doc)
    report = {"stage": "03_wave1", "stage_tag": "stage3_wave1",
              "status": "pending_human_approval",
              "loops": {"loop1": {"stage": "stage3_wave1", "candidates": 15},
                        "loop2": {"stage": "stage3_wave1_v2", "candidates": 9}},
              "gate": "5/5 arbitration yes; human approval pending",
              "count": len(rows), "cuts": rows}
    save(PROJECT / "results" / "stage3_wave1_stage_report_draft.json", report)
    FINAL.mkdir(parents=True, exist_ok=True)
    save(FINAL / "stage_report_draft.json", report)
    print(f"wrote final selection ({len(rows)} cuts) -> results/stage3_wave1_final_selection.json")
    print(f"sheets -> {FINAL}/human_review")


if __name__ == "__main__":
    main()

