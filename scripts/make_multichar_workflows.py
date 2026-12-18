#!/usr/bin/env python3
"""Generate multi-character verification workflows from successful results.

Reuses make_expressiveness_workflows builders and mirrors to ComfyUI workflows.
usage: python3 make_multichar_workflows.py --phase p0 [--skip-existing]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_expressiveness_workflows as mw  # noqa: E402

HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
MANIFEST = os.path.join(REPO_ROOT, "prompts", "multi_character", "manifest.json")
RESULTS = os.path.join(ROOT, "verify_multi_character", "results.jsonl")
OUT_ROOTS = [os.path.join(REPO_ROOT, "workflows"),
             os.path.join(ROOT, "ComfyUI", "user", "default", "workflows")]
PHASE_DIR = {
    "p0": "06_multi_character/methods",
    "p1": "06_multi_character/conversation",
    "p2": "06_multi_character/action",
    "p3": "06_multi_character/three_person",
    "p4": "06_multi_character/five_person",
    "p5": "06_multi_character/control_camera",
}


def prompt_text(path):
    full = path if os.path.isabs(path) else os.path.join(REPO_ROOT, path)
    return open(full, encoding="utf-8").read().strip("\n")


def workflow_name(case):
    cid = case["id"]
    if case.get("mode", "pih3") == "pih3":
        return f"piH3_1_5_DWD_B65_multichar_{cid}.json"
    return f"h3_multichar_{cid}.json"


def adjust(wf, case, rec):
    cid = case["id"]
    for n in wf.get("nodes", []):
        t = n.get("type")
        if t == "SaveVideo" and n.get("widgets_values"):
            n["widgets_values"][0] = f"pih3/gui_mc_{cid}"
        if t == "MarkdownNote" and n.get("widgets_values"):
            extra = [
                "", "=== 複数人シーン検証（検証済み） ===",
                f"- phase: {case.get('phase')} / id: {cid} / mode: {case.get('mode')} / chars: {','.join(case.get('chars', []))}",
                f"- steps={case.get('steps')} / seed={case.get('seed')} / {case.get('width')}x{case.get('height')} / {case.get('frames')}f",
                f"- result: {rec.get('status')} / wall={rec.get('wall')}s / denoise={rec.get('denoise_s')}s / output={os.path.basename(rec.get('output',''))}",
                "- organization: workflows/README.md (06_multi_character)",
            ]
            n["widgets_values"] = [n["widgets_values"][0] + "\n" + "\n".join(extra)]
    wf["id"] = ("piH3-multichar-" if case.get("mode", "pih3") == "pih3" else "h3-multichar-") + cid
    return wf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="p0")
    ap.add_argument("--skip-existing", action="store_true")
    args = ap.parse_args()
    cases = {c["id"]: c for c in json.load(open(MANIFEST, encoding="utf-8"))}
    rows = [json.loads(l) for l in open(RESULTS, encoding="utf-8") if l.strip()]
    latest = {}
    for r in rows:
        if r.get("phase") == args.phase and r.get("ok"):
            latest[r["id"]] = r
    subdir = PHASE_DIR.get(args.phase)
    if not subdir:
        raise SystemExit(f"unknown phase {args.phase}")
    made = 0
    for cid, rec in latest.items():
        case = cases.get(cid)
        if not case:
            print("MISSING manifest case", cid)
            continue
        prompt = prompt_text(case["prompt_file"])
        try:
            _, wf = mw.build_case_workflow(case, prompt, rec)
        except Exception as e:
            print("FAIL build", cid, e)
            continue
        adjust(wf, case, rec)
        name = workflow_name(case)
        for root in OUT_ROOTS:
            d = os.path.join(root, subdir)
            os.makedirs(d, exist_ok=True)
            dest = os.path.join(d, name)
            if args.skip_existing and os.path.exists(dest):
                continue
            with open(dest, "w", encoding="utf-8") as f:
                json.dump(wf, f, ensure_ascii=False, indent=1)
        made += 1
        print("OK", os.path.join(subdir, name))
    print(json.dumps({"phase": args.phase, "workflows": made, "ok_results": len(latest)}))


if __name__ == "__main__":
    main()
