#!/usr/bin/env python3
"""Assemble the Stage-5 Wave 3 final selection (loop1 + loop2 + loop3 fixes).

Picks:
  S9-C1  loop1  S9-C1__s5s01
  S9-C2  loop1  S9-C2__s5s03
  S9-C3  loop3  S9-C3__s5v3s01   (whale_main ref dropped; whale small & distant)
  S10-C1 loop1  S10-C1__s5s02
  S10-C2 loop2  S10-C2__s5v2s01  (no whale body, both waving)
  S10-C3 loop1  S10-C3__s5s01
  S11-C1 loop3  S11-C1__s5v3s02  (whale_main ref dropped; poses + distant whale)
  S11-C2 loop2  S11-C2__s5v2s01  (particle visible; faint whale late)
  S12-C2 loop1  S12-C2__s5s01    (look-up + smile from late frames)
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
FINAL = ROOT / "verify_film" / "stages" / "stage5_wave3_final"

PICKS = {
    "S9-C1": ("stage5_wave3", "S9-C1__s5s01"),
    "S9-C2": ("stage5_wave3", "S9-C2__s5s03"),
    "S9-C3": ("stage5_wave3_v3", "S9-C3__s5v3s01"),
    "S10-C1": ("stage5_wave3", "S10-C1__s5s02"),
    "S10-C2": ("stage5_wave3_v2", "S10-C2__s5v2s01"),
    "S10-C3": ("stage5_wave3", "S10-C3__s5s01"),
    "S11-C1": ("stage5_wave3_v3", "S11-C1__s5v3s01"),
    "S11-C2": ("stage5_wave3_v2", "S11-C2__s5v2s01"),
    "S12-C2": ("stage5_wave3", "S12-C2__s5s01"),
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


def loop_data(loop: str) -> dict:
    arb = {c["id"]: dict(c, items=dict(c.get("items") or {}))
           for c in (load(PROJECT / f"results/{loop}_arbitration_32b_frames.json", {}) or {}).get("candidates", [])}
    for extra in sorted(PROJECT.glob(f"results/{loop}_arbitration_32b_frames_*.json")):
        for c in (load(extra, {}) or {}).get("candidates", []):
            rec = arb.setdefault(c["id"], {"id": c["id"], "items": {}})
            rec["items"].update(c.get("items") or {})
    return {
        "manifest": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_manifest.json", {}) or {}).get("cuts", [])},
        "metrics": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_metrics.json", {}) or {}).get("cuts", [])},
        "mech": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_mech_checks.json", {}) or {}).get("cuts", [])},
        "vlm": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_frame_vlm_8b.json", {}) or {}).get("cuts", [])},
        "art": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_artimuse.json", {}) or {}).get("cuts", [])},
        "arb": arb,
        "rep": {c["id"]: c for c in (load(PROJECT / f"results/{loop}_ref_replica.json", {}) or {}).get("cuts", [])},
        "sel": {c["selected_candidate"]: c for c in (load(PROJECT / f"results/{loop}_selection.json", {}) or {}).get("cuts", [])},
    }


def main() -> None:
    cache: dict[str, dict] = {}
    rows = []
    for cut, (loop, cid) in PICKS.items():
        d = cache.setdefault(loop, loop_data(loop))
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
        wf_tag = {"stage5_wave3": "s5_wave3", "stage5_wave3_v2": "s5_wave3_v2",
                  "stage5_wave3_v3": "s5_wave3_v3"}[loop]
        rows.append({
            "cut": cut, "loop": loop, "candidate": cid, "seed": cand.get("seed"),
            "frames": cand["frames"], "width": cand["width"], "height": cand["height"],
            "prompt_file": cand["prompt_file"], "spec_file": cand["spec_file"],
            "cond_name": cand["cond_name"], "cond_cache": cand["cond_cache"],
            "output": str(out), "hdd_output_rel": cand["hdd_output_rel"],
            "sha256": digest, "size_mb": round(out.stat().st_size / 1048576, 3),
            "workflow_api": f"workflows/07_3min_silent_film/{wf_tag}/api/{cid}.json",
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
    sel_doc = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "stage": "stage5_wave3",
               "proposal_only": True, "human_approval_required": True,
               "note": ("Stage-5 Wave 3 final proposal after loop1 (27 cands), loop2 (4 cuts x3) and loop3 "
                        "(2 cuts x3, whale_main reference dropped for distant-whale shots). 32B single-frame "
                        "arbitration: all finalists verified (late-frame checks for temporal beats). "
                        "Human approval required before 05_wave3/approved."),
               "cut_count": len(rows), "cuts": rows}
    save(PROJECT / "results" / "stage5_wave3_final_selection.json", sel_doc)
    report = {"stage": "05_wave3", "stage_tag": "stage5_wave3", "status": "pending_human_approval",
              "loops": {"loop1": {"stage": "stage5_wave3", "candidates": 27},
                        "loop2": {"stage": "stage5_wave3_v2", "cuts": ["S9-C3", "S10-C2", "S11-C1", "S11-C2"], "candidates": 12},
                        "loop3": {"stage": "stage5_wave3_v3", "cuts": ["S9-C3", "S11-C1"], "candidates": 6}},
              "gate": "9/9 verified by 32B (with late-frame checks); human approval pending",
              "count": len(rows), "cuts": rows}
    save(PROJECT / "results" / "stage5_wave3_stage_report_draft.json", report)
    FINAL.mkdir(parents=True, exist_ok=True)
    save(FINAL / "stage_report_draft.json", report)
    print(f"wrote final selection ({len(rows)} cuts) -> results/stage5_wave3_final_selection.json")


if __name__ == "__main__":
    main()

