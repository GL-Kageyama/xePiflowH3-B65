#!/usr/bin/env python3
"""Generate GUI workflows for 10_shot_direction from prompts/shot_direction/rd_manifest.json.

Only cases with "wf": true are written (R2V standard route: Singularity V3 + ref2v_turbo_4step, 4step, 864x480/124f/seed42).
Output: workflows/10_shot_direction/h3_rd_<id>.json + mirror under $XEPI_ROOT/ComfyUI/user/default/workflows/.
I2V continuation cases (mode i2va) are NOT written here (see results doc for the procedure).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_expressiveness_workflows as mew  # noqa: E402

REPO_ROOT = os.path.dirname(HERE)
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
OUT_ROOTS = [os.path.join(REPO_ROOT, "workflows"), os.path.join(ROOT, "ComfyUI", "user", "default", "workflows")]
SUB = "10_shot_direction"
UNET = "Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors"
LORA = "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"


def load_cases(manifest_path):
    p = manifest_path if os.path.isabs(manifest_path) else os.path.join(REPO_ROOT, manifest_path)
    if not os.path.exists(p):
        print("NO_MANIFEST", p)
        return []
    out = []
    for c in json.load(open(p, encoding="utf-8")):
        if not c.get("wf") or c.get("mode", "r2v") != "r2v":
            continue
        rec = c.get("rec") or {"status": "success", "wall": None, "denoise_s": None, "output": ""}
        out.append({
            "id": c["id"], "name": c["id"], "subdir": SUB,
            "cond_type": "r2v", "cond_name": c.get("cond_name", f"rd_{c['id']}"),
            "frames": 124, "width": 864, "height": 480, "seed": 42, "steps": 4,
            "sampler": "res_multistep", "scheduler": "simple",
            "unet": c.get("unet", UNET),
            "lora": c.get("lora", LORA), "lora_strength": c.get("lora_strength", 1.0),
            "prompt_file": c["prompt_file"], "rec": rec,
            "note": c.get("note", "10 shot-direction catalog case"),
            "wf_name": c.get("wf_name") or f"h3_rd_{c['id']}.json",
        })
    return out


def patch_and_write(case):
    prompt_path = os.path.join(REPO_ROOT, case["prompt_file"])
    prompt = open(prompt_path, encoding="utf-8").read().strip("\n")
    _, wf = mew.build_standard_workflow(case, prompt, case["rec"])
    for n in wf.get("nodes", []):
        if n.get("type") == "UNETLoader":
            n["widgets_values"] = [case["unet"], "default"]
        if n.get("type") == "SaveVideo" and n.get("widgets_values"):
            n["widgets_values"][0] = f"pih3/gui_rd_{case['id']}"
        if n.get("type") == "MarkdownNote" and n.get("widgets_values"):
            n["widgets_values"] = [n["widgets_values"][0] + "\n\n=== 10 shot-direction (staged cut) ===\n- " + case["note"]]
    fname = case.get("wf_name") or f"h3_rd_{case['id']}.json"
    for base in OUT_ROOTS:
        d = os.path.join(base, SUB)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, fname), "w", encoding="utf-8") as f:
            json.dump(wf, f, ensure_ascii=False, indent=1)
        print("WROTE", os.path.join(d, fname))
    return fname


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="prompts/shot_direction/rd_manifest.json")
    a = ap.parse_args()
    cases = load_cases(a.manifest)
    if not cases:
        print("no wf:true cases (nothing to do)")
        return
    for case in cases:
        patch_and_write(case)


if __name__ == "__main__":
    main()
