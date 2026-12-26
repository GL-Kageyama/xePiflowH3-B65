#!/usr/bin/env python3
"""Build the Stage 8 manual-edit EDL (20 cuts, order from クジラ2.mp4 analysis).

Input : results/stage8_manual_edit_analysis.json (segments from analyze_manual_edit.py)
        results/stage6_edit_manifest.json (metadata of the 28 approved clips)
        results/stage2_pilot_manifest.json (metadata for the outside candidate S2-C1__s2s02)
Output: results/stage8_manual_edit_manifest.json  (same schema as stage6 EDL, usable by
        `scripts/assemble_film.py --edl results/stage8_manual_edit_manifest.json --build`)
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow")
ANA = PROJECT / "results" / "stage8_manual_edit_analysis.json"
EDL6 = PROJECT / "results" / "stage6_edit_manifest.json"
MAN2 = PROJECT / "results" / "stage2_pilot_manifest.json"
OUT = PROJECT / "results" / "stage8_manual_edit_manifest.json"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main() -> None:
    ana = json.loads(ANA.read_text(encoding="utf-8"))
    edl6 = json.loads(EDL6.read_text(encoding="utf-8"))
    man2 = {c["id"]: c for c in json.loads(MAN2.read_text(encoding="utf-8"))["cuts"]}
    by_cut = {r["cut"]: r for r in edl6["cuts"]}
    rows, start = [], 0
    for seg in ana["cuts"]:
        cut, cand = seg["cut"], seg["candidate"]
        if cand in man2 and not cand.endswith(tuple()):  # outside candidate (S2-C1__s2s02)
            c = man2[cand]
            f = ROOT / c["hdd_output_rel"]
            meta = {"stage": "02_pilot", "stage_tag": "stage2_pilot", "loop": "stage2_pilot",
                    "seed": c["seed"], "prompt_file": c.get("prompt_file"), "spec_file": c.get("spec_file"),
                    "cond_name": c.get("cond_name"), "cond_cache": c.get("cond_cache"),
                    "workflow_api": None, "sha256_report": None, "variant": c.get("variant")}
        else:
            b = by_cut[cut]
            f = Path(b["approved_file"])
            meta = {"stage": b["stage"], "stage_tag": b["stage_tag"], "loop": b.get("loop"),
                    "seed": b.get("seed"), "prompt_file": b.get("prompt_file"),
                    "spec_file": b.get("spec_file"), "cond_name": b.get("cond_name"),
                    "cond_cache": b.get("cond_cache"), "workflow_api": b.get("workflow_api"),
                    "sha256_report": b.get("sha256"), "variant": b.get("variant")}
        digest = sha256(f)
        frames = int(seg["src_frames"])
        b0 = by_cut[cut]
        rows.append({
            "order": seg["order"], "cut": cut, "scene": b0["scene"], "frames": frames,
            "fps": 24, "width": 864, "height": 480,
            "start_frame": start, "start_sec": round(start / 24, 4),
            "end_frame": start + frames, "end_sec": round((start + frames) / 24, 4),
            "duration_sec": round(frames / 24, 4),
            "action_ja": b0.get("action_ja", ""),
            "stage": meta["stage"], "stage_tag": meta["stage_tag"],
            "approved_file": str(f), "candidate": cand, "variant": meta["variant"],
            "seed": meta["seed"], "loop": meta["loop"],
            "sha256": digest,
            "sha256_matches_report": (digest == meta["sha256_report"]) if meta["sha256_report"] else None,
            "size_mb": round(f.stat().st_size / 1048576, 3),
            "prompt_file": meta["prompt_file"], "spec_file": meta["spec_file"],
            "cond_name": meta["cond_name"], "cond_cache": meta["cond_cache"],
            "workflow_api": meta["workflow_api"],
            "route": seg["route"],
            "mac_export_start_sec": seg["export_start_sec"],
            "mac_export_end_sec": seg["export_end_sec"],
            "match_score_mean": seg["match_score_mean"], "match_score_min": seg["match_score_min"],
            "human_approval": "manual edit arrangement 2026-12-26 (クジラ2.mp4 analysis)",
            "alternatives": b0.get("alternatives", []),
        })
        start += frames
    edl = {
        "project": "3min_silent_film",
        "title": "クジラを追って — 手動カット割り版 (v2 manual)", "working_title": "空飛ぶクジラ（仮）",
        "stage": "stage8_manual_edit", "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "fps": 24, "width": 864, "height": 480, "cut_count": len(rows),
        "total_frames": start, "duration_sec": round(start / 24, 4),
        "source_export": ana["export"], "analysis": "results/stage8_manual_edit_analysis.json",
        "note": ("EDL for the manual (iMovie) arrangement from クジラ2.mp4: 20 cuts, 8 cuts dropped "
                 "(S2-C2, S5-C2, S9-C2, S9-C3, S10-C3, S11-C1, S11-C2, S12-C3), order changed, "
                 "S2-C1 uses outside candidate S2-C1__s2s02 (sha256 identical to the desktop file). "
                 "All clips are used at full length."),
        "cuts": rows,
    }
    OUT.write_text(json.dumps(edl, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    bad = [r["cut"] for r in rows if r["sha256_matches_report"] is False]
    print(f"wrote {OUT}: {len(rows)} cuts, {start} frames, {edl['duration_sec']}s; sha mismatch={bad}")
    for r in rows:
        print(f"{r['order']:2d} {r['cut']:7s} {r['candidate']:18s} {r['frames']:3d}f {r['start_sec']:7.2f}-"
              f"{r['end_sec']:7.2f}s {r['approved_file'].split('/')[-1]}")


if __name__ == "__main__":
    main()
