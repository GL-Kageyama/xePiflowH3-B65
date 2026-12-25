#!/usr/bin/env python3
"""Assemble the Stage-4 Wave 2 final selection (7 cuts loop1 + S5-C1 loop2 fix).

S5-C1 loop1 was rejected (character design sheet c01 replicated in early frames:
ref_replica flag). S5-C1 loop2 (`stage4_wave2_v2`, S5-C1__s4v2s01) passes the
replica check and 32B arbitration.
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
FINAL = ROOT / "verify_film" / "stages" / "stage4_wave2_final"

PICKS = {
    "S5-C1": ("stage4_wave2_v2", "S5-C1__s4v2s01"),
    "S5-C2": ("stage4_wave2", "S5-C2__s4s03"),
    "S6-C2": ("stage4_wave2", "S6-C2__s4s03"),
    "S6-C3": ("stage4_wave2", "S6-C3__s4s01"),
    "S7-C1": ("stage4_wave2", "S7-C1__s4s01"),
    "S7-C2": ("stage4_wave2", "S7-C2__s4s01"),
    "S8-C1": ("stage4_wave2", "S8-C1__s4s01"),
    "S8-C2": ("stage4_wave2", "S8-C2__s4s01"),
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
    cache: dict[str, dict] = {}

    def loop_data(loop: str) -> dict:
        if loop not in cache:
            cache[loop] = {
                "manifest": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_manifest.json", {}) or {}).get("cuts", [])},
                "metrics": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_metrics.json", {}) or {}).get("cuts", [])},
                "mech": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_mech_checks.json", {}) or {}).get("cuts", [])},
                "vlm": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_frame_vlm_8b.json", {}) or {}).get("cuts", [])},
                "art": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_artimuse.json", {}) or {}).get("cuts", [])},
                "arb": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_arbitration_32b_frames.json", {}) or {}).get("candidates", [])},
                "rep": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_ref_replica.json", {}) or {}).get("cuts", [])},
                "sel": {c["selected_candidate"]: c for c in (load(PROJECT / f"results/{loop}_selection.json", {}) or {}).get("cuts", [])},
            }
        return cache[loop]

    rows = []
    for cut, (loop, cid) in PICKS.items():
        d = loop_data(loop)
        cand = d["manifest"][cid]
        out = ROOT / cand["hdd_output_rel"]
        digest = sha256(out)
        af = (d["art"].get(cid) or {}).get("frames") or []
        art_avg = round(sum(f.get("score", 0) for f in af) / len(af), 2) if af else None
        hr = ROOT / "verify_film" / "stages" / loop / "human_review" / f"{cid}.jpg"
        cmp_sheet = ROOT / "verify_film" / "stages" / loop / "compare" / f"{cut}_candidates.jpg"
        for src, dst in ((hr, FINAL / "human_review" / f"{cut}.jpg"),
                         (cmp_sheet, FINAL / "compare" / f"{cut}_candidates.jpg")):
            if src.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
        sel_entry = d["sel"].get(cid) or {}
        rep = d["rep"].get(cid) or {}
        rows.append({
            "cut": cut, "loop": loop, "candidate": cid, "seed": cand.get("seed"),
            "frames": cand["frames"], "width": cand["width"], "height": cand["height"],
            "prompt_file": cand["prompt_file"], "spec_file": cand["spec_file"],
            "cond_name": cand["cond_name"], "cond_cache": cand["cond_cache"],
            "output": str(out), "hdd_output_rel": cand["hdd_output_rel"],
            "sha256": digest, "size_mb": round(out.stat().st_size / 1048576, 3),
            "workflow_api": f"workflows/07_3min_silent_film/{'s4_wave2_v2' if loop.endswith('v2') else 's4_wave2'}/api/{cid}.json",
            "source_candidate": cand.get("source_candidate"),
            "inspection": {
                "tier0_ok": (d["metrics"].get(cid) or {}).get("ok"),
                "mech_flags": (d["mech"].get(cid) or {}).get("flags") or [],
                "nonref_flags": sel_entry.get("nonref_flags") or [],
                "consistency": sel_entry.get("consistency") or [],
                "artimuse_avg": art_avg,
                "vlm8_summary": (d["vlm"].get(cid) or {}).get("summary"),
                "arbitration_32b": {q: {k: v.get(k) for k in ("answer", "detail", "frame_idx", "t")}
                                    for q, v in ((d["arb"].get(cid) or {}).get("items") or {}).items()},
                "ref_replica": {"ok": rep.get("ok"), "flags": rep.get("flags") or [],
                                "best": rep.get("best")},
            },
            "human_approval": "pending",
        })
        print(f"FINAL {cut}: {cid} ({loop}) sha={digest[:12]}")
    sel_doc = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "stage": "stage4_wave2",
               "proposal_only": True, "human_approval_required": True,
               "note": ("Stage-4 Wave 2 final proposal: 7 cuts from loop1 (human OK) + S5-C1 regenerated "
                        "in loop2 after ref_replica (c01 design-sheet replica) rejection; S5-C1 s4v2s01 "
                        "passes replica check and 32B yes/yes. Human approval required for S5-C1 replacement."),
               "cut_count": len(rows), "cuts": rows}
    save(PROJECT / "results" / "stage4_wave2_final_selection.json", sel_doc)
    report = {"stage": "04_wave2", "stage_tag": "stage4_wave2", "status": "pending_human_approval",
              "loops": {"loop1": {"stage": "stage4_wave2", "candidates": 24},
                        "loop2": {"stage": "stage4_wave2_v2", "cuts": ["S5-C1"], "candidates": 3}},
              "gate": "8/8 arbitration yes; S5-C1 replaced; human approval pending",
              "count": len(rows), "cuts": rows}
    save(PROJECT / "results" / "stage4_wave2_stage_report_draft.json", report)
    FINAL.mkdir(parents=True, exist_ok=True)
    save(FINAL / "stage_report_draft.json", report)
    print(f"wrote final selection ({len(rows)} cuts) -> results/stage4_wave2_final_selection.json")


if __name__ == "__main__":
    main()

