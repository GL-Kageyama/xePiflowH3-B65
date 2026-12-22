#!/usr/bin/env python3
"""Aggregate probe/full metrics + VLM audit, archive approved artifacts by stage.

Usage:
  ~/ComfyUI/.venv/bin/python scripts/report_cut_status.py \
      --manifest results/probe_manifest.json --stage probe
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
STAGE_DIRS = {"probe": "01_probe", "pilot": "02_pilot", "wave1": "03_wave1",
              "wave2": "04_wave2", "wave3": "05_wave3", "full": "06_final"}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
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
    ap.add_argument("--manifest", default="results/probe_manifest.json")
    ap.add_argument("--stage", default="probe")
    args = ap.parse_args()
    manifest = load_json(PROJECT / args.manifest)
    metrics_path = PROJECT / "results" / f"{args.stage}_metrics.json"
    vlm_path = PROJECT / "results" / f"{args.stage}_vlm_audit.json"
    metrics = {r["id"]: r for r in load_json(metrics_path)["cuts"]} if metrics_path.exists() else {}
    vlm = {r["id"]: r for r in load_json(vlm_path)["cuts"]} if vlm_path.exists() else {}
    stage_dir = ROOT / "verify_film" / "stages" / STAGE_DIRS.get(args.stage, args.stage)
    for sub in ("approved", "rejected", "sheets"):
        (stage_dir / sub).mkdir(parents=True, exist_ok=True)
    rows = []
    for cut in manifest["cuts"]:
        cid = cut["id"]
        video = ROOT / cut["hdd_output_rel"]
        m = metrics.get(cid, {})
        a = vlm.get(cid, {}).get("vlm") or {}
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
        verdict = "pending"
        errors = list(m.get("errors") or [])
        if not video.exists():
            verdict, errors = "fail", errors + ["video missing"]
        elif not a:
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
        approved = None
        rejected = None
        if video.exists():
            dest_name = f"{cid}_{cut['seed']}_v1.mp4"
            if verdict in ("pass", "borderline"):
                dest = stage_dir / "approved" / dest_name
                shutil.copy2(video, dest)
                approved = str(dest)
            else:
                dest = stage_dir / "rejected" / f"{cid}_attempt01_{sha256(video)[:8]}.mp4"
                shutil.copy2(video, dest)
                rejected = str(dest)
        rows.append({
            "id": cid, "verdict": verdict, "scores": scores,
            "issues": issues, "missing_expected_characters": missing,
            "metrics": m, "approved": approved, "rejected": rejected,
            "errors": errors, "video": str(video),
            "video_sha256": sha256(video) if video.exists() else None,
            "vlm": a,
        })
        print(f"REPORT {cid}: {verdict} scores={scores} missing={missing} issues={issues[:2]}")
    report = {
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "stage": args.stage,
        "cut_count": len(rows),
        "verdict_counts": {
            v: sum(1 for r in rows if r["verdict"] == v)
            for v in sorted({r["verdict"] for r in rows})
        },
        "ok": all(r["verdict"] in ("pass", "borderline") for r in rows),
        "cuts": rows,
    }
    save_json(PROJECT / "results" / f"film_{args.stage}_report.json", report)
    save_json(stage_dir / f"{args.stage}_stage_report.json", report)
    status_path = PROJECT / "results" / "cut_status.json"
    status = load_json(status_path) if status_path.exists() else {"cuts": []}
    by_id = {r["id"]: r for r in status.get("cuts", [])}
    for r in rows:
        rec = by_id.setdefault(r["id"], {"id": r["id"]})
        rec["probe" if args.stage == "probe" else "full"] = {
            "verdict": r["verdict"], "scores": r["scores"],
            "issues": r["issues"], "approved": r["approved"],
            "rejected": r["rejected"],
        }
        rec["scores"] = r["scores"]
        by_id[r["id"]] = rec
    status["stage"] = args.stage
    status["date"] = report["date"]
    status["cuts"] = [by_id[c["id"]] for c in manifest["cuts"] if c["id"] in by_id]
    save_json(status_path, status)
    print(f"STAGE {args.stage}: {report['verdict_counts']} ok={report['ok']}")
    print("wrote", PROJECT / "results" / f"film_{args.stage}_report.json", stage_dir / f"{args.stage}_stage_report.json")
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
