#!/usr/bin/env python3
"""Stage 6: assemble the final film from the 28 approved cuts + editable EDL.

Outputs
  results/stage6_edit_manifest.json      machine-readable EDL (order, timecodes, approved files,
                                         candidate/seed/sha256, candidate pools for swaps)
  results/stage6_cut_selection_table.md  human-readable "which candidate was adopted" table
  results/stage6_swap_candidates.json    per-cut candidate pool (for later cut swaps)
  results/stage6_ffprobe_report.json     ffprobe results of the built movies
  $XEPI_ROOT/verify_film/stages/06_final/{with_audio,silent}/film_v1_*.mp4

Swapping a cut later
  1) edit results/stage6_edit_manifest.json (approved_file / candidate / seed / sha256), or
     run: python3 scripts/assemble_film.py --swap S9-C3=/path/to/other.mp4 --make-edl
  2) re-run: python3 scripts/assemble_film.py --build
  The table + EDL are regenerated from the manifest; the movie is re-concatenated.

Trial post-processing (grid fix / upscale)
  python3 scripts/assemble_film.py --build --out-subdir trials \
      --name film_v1_silent_gblur04 --audio-mode silent --vf "gblur=sigma=0.4"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
STAGE06 = ROOT / "verify_film" / "stages" / "06_final"
EDL_PATH = PROJECT / "results" / "stage6_edit_manifest.json"
TABLE_PATH = PROJECT / "results" / "stage6_cut_selection_table.md"
POOL_PATH = PROJECT / "results" / "stage6_swap_candidates.json"
FFPROBE_PATH = PROJECT / "results" / "stage6_ffprobe_report.json"
FPS = 24
W, H = 864, 480

STAGE_REPORTS = [
    ("02_pilot", "stage2_pilot"),
    ("03_wave1", "stage3_wave1"),
    ("04_wave2", "stage4_wave2"),
    ("05_wave3", "stage5_wave3"),
]
LOOP_MANIFESTS = {
    "stage2_pilot": ["results/stage2_pilot_manifest.json"],
    "stage3_wave1": ["results/stage3_wave1_manifest.json", "results/stage3_wave1_v2_manifest.json"],
    "stage4_wave2": ["results/stage4_wave2_manifest.json", "results/stage4_wave2_v2_manifest.json"],
    "stage5_wave3": ["results/stage5_wave3_manifest.json", "results/stage5_wave3_v2_manifest.json",
                     "results/stage5_wave3_v3_manifest.json"],
}
S01_APPROVED_TITLE = "クジラを追って"  # working title was 空飛ぶクジラ（仮）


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


def ffprobe(p: Path) -> dict:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(p)],
        capture_output=True, text=True)
    if r.returncode != 0:
        return {"error": r.stderr.strip()[:300]}
    d = json.loads(r.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    fr = v.get("r_frame_rate", "0/1")
    num, den = (int(x) for x in fr.split("/")) if "/" in fr else (0, 1)
    return {
        "duration": round(float(d.get("format", {}).get("duration", 0)), 4),
        "size_mb": round(float(d.get("format", {}).get("size", 0)) / 1048576, 3),
        "bit_rate": int(d.get("format", {}).get("bit_rate", 0) or 0),
        "video_codec": v.get("codec_name"), "width": v.get("width"), "height": v.get("height"),
        "fps": round(num / den, 3) if den else None, "nb_frames": int(v.get("nb_frames") or 0),
        "pix_fmt": v.get("pix_fmt"),
        "has_audio": a is not None,
        "audio": {"codec": a.get("codec_name"), "sample_rate": int(a.get("sample_rate", 0) or 0),
                  "channels": a.get("channels")} if a else None,
    }


def shot_order() -> list[tuple[str, int, int]]:
    """(cut, scene, frames) in screenplay order from storyboard/SHOT_LIST.md."""
    sys.path.insert(0, str(HERE))
    import build_video_prompts as bp  # noqa: E402
    shots = bp.parse_shot_list()
    return [(c, s["scene"], s["frames"]) for c, s in shots.items()]


def approved_reports() -> dict:
    """cut -> approved entry from the 4 stage reports."""
    out = {}
    for stage_dir, stage_tag in STAGE_REPORTS:
        rep = load(PROJECT / "results" / f"{stage_tag}_stage_report.json", {}) or {}
        for c in rep.get("cuts", []):
            out[c["cut"]] = {**c, "stage_dir": stage_dir, "stage_tag": stage_tag,
                             "stage_report": f"results/{stage_tag}_stage_report.json"}
    return out


def candidate_pools() -> dict:
    """cut -> list of all pipeline candidates (id, seed, loop, hdd path)."""
    pools: dict[str, list] = {}
    for stage_tag, mpaths in LOOP_MANIFESTS.items():
        for mp in mpaths:
            man = load(PROJECT / mp, {}) or {}
            loop = man.get("stage") or Path(mp).stem
            for c in man.get("cuts", []):
                hdd = ROOT / c["hdd_output_rel"]
                pools.setdefault(c.get("base_cut") or c["id"], []).append({
                    "candidate": c["id"], "loop": loop, "seed": c.get("seed"),
                    "variant": c.get("variant"), "width": c.get("width"), "height": c.get("height"),
                    "frames": c.get("frames"),
                    "source_hdd": str(hdd), "exists": hdd.exists(),
                    "size_mb": round(hdd.stat().st_size / 1048576, 3) if hdd.exists() else None,
                    "workflow_api": c.get("workflow_api"), "prompt_file": c.get("prompt_file"),
                    "spec_file": c.get("spec_file"), "cond_name": c.get("cond_name"),
                })
    return pools


def make_edl(verbose: bool = True) -> dict:
    reports = approved_reports()
    pools = candidate_pools()
    rows, start = [], 0
    for order, (cut, scene, frames) in enumerate(shot_order(), start=1):
        ap = reports.get(cut)
        if not ap:
            print(f"WARN no approved entry for {cut}")
            continue
        f = Path(ap["approved"])
        if not f.exists():
            print(f"WARN missing approved file {cut}: {f}")
            continue
        app_sha = sha256(f)
        act = (load(PROJECT / "results" / "script_checklists" / f"{cut}.json", {}) or {}).get("action_ja", "")
        alt = [p for p in pools.get(cut, []) if p["candidate"] != ap["candidate"] and p.get("exists")]
        rows.append({
            "order": order, "cut": cut, "scene": scene, "frames": frames,
            "fps": FPS, "width": W, "height": H,
            "start_frame": start, "start_sec": round(start / FPS, 4),
            "end_frame": start + frames, "end_sec": round((start + frames) / FPS, 4),
            "duration_sec": round(frames / FPS, 4),
            "action_ja": act,
            "stage": ap["stage_dir"], "stage_tag": ap["stage_tag"],
            "approved_file": str(f), "candidate": ap["candidate"], "variant": ap.get("variant"),
            "seed": ap.get("seed"), "loop": ap.get("loop"),
            "sha256": app_sha, "sha256_matches_report": app_sha == ap.get("sha256"),
            "size_mb": round(f.stat().st_size / 1048576, 3),
            "prompt_file": ap.get("prompt_file"), "spec_file": ap.get("spec_file"),
            "cond_name": ap.get("cond_name"), "cond_cache": ap.get("cond_cache"),
            "workflow_api": ap.get("workflow_api"),
            "human_approval": ap.get("human_approval"),
            "alternatives": [{"candidate": p["candidate"], "loop": p["loop"], "seed": p["seed"],
                              "source_hdd": p["source_hdd"]} for p in alt],
        })
        start += frames
    total = sum(r["frames"] for r in rows)
    edl = {
        "project": "3min_silent_film", "title": S01_APPROVED_TITLE, "stage": "06_final",
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "fps": FPS, "width": W, "height": H, "cut_count": len(rows),
        "total_frames": total, "duration_sec": round(total / FPS, 4),
        "note": ("Edit decision list for Stage 6. Each cut points at an approved file in "
                 "$XEPI_ROOT/verify_film/stages/<NN_wave>/approved/. To swap a cut, change "
                 "approved_file/candidate/seed/sha256 here (or use --swap) and re-run "
                 "'python3 scripts/assemble_film.py --build'."),
        "cuts": rows,
    }
    save(EDL_PATH, edl)
    pool_doc = {"date": edl["date"], "note": "Candidate pool per cut for swapping (paths under $XEPI_ROOT).",
                "cut_count": len(pools), "cuts": {c: pools[c] for c in [r["cut"] for r in rows]}}
    save(POOL_PATH, pool_doc)
    write_table(edl)
    if verbose:
        print(f"EDL: {len(rows)} cuts, {total} frames, {edl['duration_sec']}s -> {EDL_PATH}")
        bad = [r["cut"] for r in rows if not r["sha256_matches_report"]]
        if bad:
            print(f"WARN sha256 mismatch vs stage report: {bad}")
    return edl


def write_table(edl: dict) -> None:
    lines = [
        f"# Stage 6 最終編集 採用表 — {edl['title']}（{edl['date']}）",
        "",
        f"- 28カット / {edl['total_frames']}f / {edl['duration_sec']}秒 @ {edl['fps']}fps / {edl['width']}×{edl['height']}",
        "- 本表は `results/stage6_edit_manifest.json`（EDL）から自動生成。**採用元はすべて `$XEPI_ROOT/verify_film/stages/<NN_wave>/approved/` の確定ファイル**",
        "",
        "| # | Cut | Scene | 秒 | タイムコード | frames | 採用ファイル（approved） | 候補ID | seed | Loop | ステージ | sha256 |",
        "|---:|---|---:|---:|---|---:|---|---|---:|---|---|---|",
    ]
    for r in edl["cuts"]:
        t0, t1 = r["start_sec"], r["end_sec"]
        tc = f"{int(t0 // 60)}:{t0 % 60:05.2f}–{int(t1 // 60)}:{t1 % 60:05.2f}"
        lines.append(
            f"| {r['order']} | {r['cut']} | {r['scene']} | {r['duration_sec']:.2f} | {tc} | {r['frames']} | "
            f"`{Path(r['approved_file']).name}` | `{r['candidate']}` | {r['seed']} | {r['loop'] or '-'} | "
            f"{r['stage']} | `{r['sha256'][:12]}` |")
    lines += [
        "",
        "## 差し替え方法（カット単位）",
        "",
        "1. 差し替え候補を選ぶ: `results/stage6_swap_candidates.json`（各カットの全候補：候補ID・seed・Loop・HDDパス）や",
        "   `results/stage5_wave3_final_selection.json` 等の確定前選好を参照。",
        "2. EDL を書き換える: `python3 scripts/assemble_film.py --swap <Cut>=<mp4への絶対パス> --make-edl`",
        "   （または `results/stage6_edit_manifest.json` の該当行の `approved_file` を直接編集）",
        "3. 再連結: `python3 scripts/assemble_film.py --build` → `06_final/{with_audio,silent}/film_v1_*.mp4` を再生成",
        "4. 元の承認ファイルに戻す場合は `results/<stage>_stage_report.json` の `approved` を指定。",
        "",
        "## ステージ別の確定ファイル（参照）",
        "",
        "| stage | approved dir |",
        "|---|---|",
    ]
    for stage_dir, stage_tag in STAGE_REPORTS:
        lines.append(f"| {stage_tag} | `$XEPI_ROOT/verify_film/stages/{stage_dir}/approved/` |")
    lines += ["", "## カット別 脚本アクション（参考）", ""]
    for r in edl["cuts"]:
        lines.append(f"- **{r['cut']}** ({r['order']}, {r['duration_sec']:.2f}s): {r['action_ja'][:160]}")
    TABLE_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def concat_list(edl: dict, path: Path) -> None:
    lines = ["ffconcat version 1.0"]
    for r in edl["cuts"]:
        p = str(r["approved_file"]).replace("'", "'\\''")
        lines.append(f"file '{p}'")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_one(edl: dict, out: Path, audio: bool, vf: str, crf: int) -> dict:
    out.parent.mkdir(parents=True, exist_ok=True)
    lst = out.parent / f".{out.stem}.concat.txt"
    concat_list(edl, lst)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst)]
    copy_mode = (not vf)
    if copy_mode:
        cmd += ["-c:v", "copy"]
        if audio:
            cmd += ["-c:a", "copy"]
        else:
            cmd += ["-an"]
    else:
        cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p"]
        if audio:
            cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "32000"]
        else:
            cmd += ["-an"]
    cmd += ["-movflags", "+faststart", str(out)]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    wall = round(time.time() - t0, 1)
    if r.returncode != 0:
        print(f"FAIL {out.name}: {r.stderr.strip()[-400:]}")
        return {"ok": False, "error": r.stderr.strip()[-400:]}
    info = ffprobe(out)
    ok = (info.get("nb_frames") == edl["total_frames"]
          and info.get("has_audio") == audio)
    print(f"BUILT {out.name} ok={ok} frames={info.get('nb_frames')}/{edl['total_frames']} "
          f"dur={info.get('duration')} audio={info.get('has_audio')} wall={wall}s "
          f"size={info.get('size_mb')}MB")
    lst.unlink(missing_ok=True)
    return {"ok": ok, "wall": wall, "file": str(out), "ffprobe": info}


def apply_swap(edl: dict, swap: str) -> dict:
    cut, _, path = swap.partition("=")
    cut, path = cut.strip(), path.strip()
    f = Path(path)
    if not f.exists():
        print(f"WARN swap target missing: {f}")
        return edl
    for r in edl["cuts"]:
        if r["cut"] == cut:
            r["approved_file"] = str(f)
            r["candidate"] = f"swap:{f.stem}"
            r["seed"] = None
            r["sha256"] = sha256(f)
            r["size_mb"] = round(f.stat().st_size / 1048576, 3)
            r["sha256_matches_report"] = None
            print(f"SWAP {cut} -> {f}")
            break
    else:
        print(f"WARN swap cut not found: {cut}")
    return edl


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--make-edl", action="store_true")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--swap", action="append", default=[])
    ap.add_argument("--vf", default="", help="video filter (trial re-encode; empty = stream copy)")
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--audio-mode", default="both", choices=["both", "with_audio", "silent"])
    ap.add_argument("--out-subdir", default="", help="custom output subdir under 06_final (trial builds)")
    ap.add_argument("--name", default="film_v1", help="output name prefix")
    ap.add_argument("--edl", default="", help="alternative EDL json (e.g. results/stage8_manual_edit_manifest.json)")
    ap.add_argument("--report", default="", help="write ffprobe report to this path (relative to project)")
    args = ap.parse_args()
    edl_path = Path(args.edl) if args.edl else EDL_PATH
    if args.edl and not edl_path.is_absolute():
        edl_path = PROJECT / edl_path

    if args.make_edl or not edl_path.exists():
        edl = make_edl()
    else:
        edl = load(edl_path)
    if args.swap:
        for s in args.swap:
            edl = apply_swap(edl, s)
        edl["date"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save(edl_path, edl)
        write_table(edl)
        print(f"EDL updated -> {edl_path}")
    if not args.build:
        return
    jobs = []
    if args.out_subdir:
        base = STAGE06 / args.out_subdir
        if args.audio_mode == "both":
            jobs += [(base / f"{args.name}_with_audio.mp4", True),
                     (base / f"{args.name}_silent.mp4", False)]
        else:
            jobs.append((base / f"{args.name}.mp4", args.audio_mode == "with_audio"))
    else:
        jobs.append((STAGE06 / "with_audio" / f"{args.name}_with_audio.mp4", True))
        jobs.append((STAGE06 / "silent" / f"{args.name}_silent.mp4", False))
    results = []
    for out, audio in jobs:
        res = build_one(edl, out, audio, args.vf, args.crf)
        results.append({"file": str(out), "audio": audio, "vf": args.vf, **res})
    rep = {"date": time.strftime("%Y-%m-%d %H:%M:%S"),
           "source_edl": str(edl_path), "total_frames_expected": edl["total_frames"],
           "duration_expected": edl["duration_sec"], "movies": results}
    if args.report:
        save(PROJECT / args.report, rep)
        print(f"wrote {PROJECT / args.report}")
    if not args.out_subdir:
        save(FFPROBE_PATH, rep)
        save(STAGE06 / "reports" / "ffprobe_report.json", rep)
        print(f"wrote {FFPROBE_PATH}")


if __name__ == "__main__":
    main()
