#!/usr/bin/env python3
"""Generate validated ComfyUI long-duration workflow files from verify_long results.

Reads $XEPI_ROOT/verify_long/results.jsonl (phase=sweep, ok=true), clones the
cached workflow template, sets H3CondLoad length (frames), SaveVideo prefix and
MarkdownNote with measured timings, validates structure, and installs to:
  ~/xePiflowH3-B65/workflows/01_long_duration/
  $XEPI_ROOT/ComfyUI/user/default/workflows/01_long_duration/
"""
import copy
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
RESULTS = os.path.join(ROOT, "verify_long", "results.jsonl")
BASE_WF = os.path.join(REPO_ROOT, "workflows", "00_base", "piH3_1_5_DWD_B65_cached.json")
OUT_DIRS = [os.path.join(REPO_ROOT, "workflows", "01_long_duration"),
            os.path.join(ROOT, "ComfyUI", "user", "default", "workflows", "01_long_duration")]


def sec_label(frames):
    return f"{int(frames/24*10+0.5)/10:.1f}s"


def load_successful():
    if not os.path.exists(RESULTS):
        return []
    rows = [json.loads(l) for l in open(RESULTS, encoding="utf-8") if l.strip()]
    out = {}
    for r in rows:
        if r.get("phase") == "sweep" and r.get("ok"):
            out[r["frames"]] = r  # latest per frames
    return [out[k] for k in sorted(out)]


def find_node(wf, ntype):
    for n in wf["nodes"]:
        if n.get("type") == ntype:
            return n
    return None


def validate_workflow(wf, expect_frames):
    errs = []
    nodes = wf["nodes"]
    ids = [n["id"] for n in nodes]
    if len(ids) != len(set(ids)):
        errs.append("duplicate node ids")
    byid = {n["id"]: n for n in nodes}
    for l in wf["links"]:
        lid, o, oslot, t, tslot, typ = l
        if o not in byid:
            errs.append(f"link {lid}: origin node {o} missing")
        elif oslot >= len(byid[o].get("outputs", [])):
            errs.append(f"link {lid}: origin slot invalid")
        elif lid not in (byid[o]["outputs"][oslot].get("links") or []):
            errs.append(f"link {lid}: not in origin outputs")
        if t not in byid:
            errs.append(f"link {lid}: target node {t} missing")
        elif tslot >= len(byid[t].get("inputs", [])):
            errs.append(f"link {lid}: target slot invalid")
        elif byid[t]["inputs"][tslot].get("link") != lid:
            errs.append(f"link {lid}: target input mismatch")
    cond = find_node(wf, "H3CondLoad")
    if not cond:
        errs.append("H3CondLoad node missing")
    else:
        wv = cond.get("widgets_values") or []
        if len(wv) < 4 or wv[3] != expect_frames:
            errs.append(f"H3CondLoad length {wv[3] if len(wv)>3 else None} != {expect_frames}")
        sha = hashlib.sha1(str(wv[0]).encode()).hexdigest()
        if not os.path.exists(os.path.join(ROOT, "cond", sha + ".pt")):
            errs.append(f"cond cache missing for prompt sha1={sha}")
    return errs


def build_workflow(base, rec):
    wf = copy.deepcopy(base)
    frames = int(rec["frames"])
    label = sec_label(frames)
    width = int(rec.get("width", 864))
    height = int(rec.get("height", 480))
    suffix = "" if (width, height) == (864, 480) else f"_{width}x{height}"
    name = f"piH3_1_5_DWD_B65_cached_{frames}f_{label}{suffix}.json"
    cond = find_node(wf, "H3CondLoad")
    wv = cond["widgets_values"]
    prompt = wv[0]
    cond["widgets_values"] = [prompt, width, height, frames]
    save = find_node(wf, "SaveVideo")
    if save:
        save["widgets_values"][0] = f"pih3/gui_long_{frames}f"
    note = find_node(wf, "MarkdownNote")
    if note:
        lines = note["widgets_values"][0].splitlines()
        sha = hashlib.sha1(prompt.encode()).hexdigest()
        extra = [
            "",
            f"=== 長尺検証済み設定（{rec.get('ts','')}） ===",
            f"- case: {rec.get('name')} / frames={frames} ({frames/24:.2f}s @24fps) / {width}x{height} / seed={rec.get('seed')} / 2step (pi-H3 1.5 DWD)",
            f"- result: {rec.get('status')} / wall={rec.get('wall')}s / denoise={rec.get('denoise_s')}s / prompt_executed={rec.get('prompt_executed_s')}s",
            f"- VRAM: loaded={rec.get('vram_loaded_mb')}MB usable={rec.get('vram_usable_mb')}MB offloaded={rec.get('vram_offloaded_mb')}MB lowvram_patches={rec.get('lowvram_patches')}",
            f"- cgroup: memory.peak={rec.get('memory.peak')} swap.peak={rec.get('memory.swap.peak')}",
            f"- output: {os.path.basename(rec.get('output',''))} ({rec.get('size')} bytes) / video_frames={rec.get('video_frames')} / audio_dur={rec.get('audio_duration')}s",
            f"- cond sha1={sha} (TE unused, COND_CACHE)",
            "- 注意: 362 frames は訓練範囲上限（17k+5グリッド）。これより長い尺は未検証。",
        ]
        note["widgets_values"] = ["\n".join(lines + extra)]
    wf["id"] = f"piH3-1.5-DWD-B65-cached-{frames}f"
    return name, wf


def main():
    include_124 = "--include-124" in sys.argv
    base = json.load(open(BASE_WF, encoding="utf-8"))
    recs = load_successful()
    if not recs:
        print("no successful sweep results in", RESULTS)
        sys.exit(1)
    made = 0
    for rec in recs:
        frames = int(rec["frames"])
        if frames == 124 and not include_124:
            continue
        if frames > 362:
            # 379f is an out-of-training-grid exploration, not a practical workflow.
            continue
        name, wf = build_workflow(base, rec)
        errs = validate_workflow(wf, frames)
        if errs:
            print(f"INVALID {name}: {errs}")
            sys.exit(1)
        for d in OUT_DIRS:
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                json.dump(wf, f, ensure_ascii=False, indent=1)
        made += 1
        print(f"OK {name} frames={frames} ({frames/24:.2f}s) -> {OUT_DIRS[0]} & {OUT_DIRS[1]}")
    print(f"generated {made} long workflows")


if __name__ == "__main__":
    main()
