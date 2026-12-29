#!/usr/bin/env python3
"""Generate validated ComfyUI workflow JSONs for third-party extension verification (A0).

Reuses the standard-route builder in make_expressiveness_workflows (H3R2VCondLoad + LoRA/LoRA2),
patches the UNETLoader to the verified ref2va base, and writes to repo workflows/08_thirdparty_ext/
plus the mirrored ComfyUI user workflows tree.

Usage: python3 scripts/make_thirdparty_workflows.py [--phase a0]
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
OUT_ROOTS = [os.path.join(REPO_ROOT, "workflows"),
             os.path.join(ROOT, "ComfyUI", "user", "default", "workflows")]

BASE_UNET = "minimax_h3_ref2va_pruned_int8_convrot.safetensors"
TURBO = "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"
DMD = "minimax_h3_dmd_ref2va_8step_turbo_pruned.safetensors"

# Only accepted results are turned into workflows (see THIRD_PARTY_EXT_RESULTS_ja.md).
A0_CASES = [
    {
        "id": "charswap_v11", "name": "charswap_v11", "subdir": "alissonerdx",
        "cond_type": "r2v", "cond_name": "a0_charswap",
        "frames": 124, "width": 864, "height": 480, "seed": 42, "steps": 8,
        "sampler": "res_multistep", "scheduler": "simple",
        "unet": BASE_UNET,
        "lora": "minimax_h3_character_swap_v1.1_ref2va_fro.safetensors", "lora_strength": 1.0,
        "lora2": DMD, "lora2_strength": 1.0,
        "prompt_file": "prompts/thirdparty/a0_charswap_v11.txt",
        "rec": {"status": "success", "wall": 639.6, "denoise_s": None,
                "output": "tp_a0_charswap_s42_00001_.mp4"},
        "note": ("A0-2 Alissonerdx Character Swap v1.1 (trigger `body_swap:`). "
                 "cond `a0_charswap`: <Picture 1> = input/anime/characters/c03_woman_neutral.png, "
                 "video guide = input/thirdparty/a0_guide_src.mp4 (MiniMaxH3AddGuide frame_idx=0). "
                 "LoRA chain: CharacterSwap -> DMD 8step turbo. Source: Alissonerdx/Minimax-H3-ComfyUI (HF, 2026-12-27)."),
    },
    {
        "id": "lms_v1", "name": "lms_v1", "subdir": "alissonerdx",
        "cond_type": "r2v", "cond_name": "a0_lms",
        "frames": 124, "width": 864, "height": 480, "seed": 42, "steps": 4,
        "sampler": "res_multistep", "scheduler": "simple",
        "unet": BASE_UNET,
        "lora": "minimax_h3_lms_v1.0_r64.safetensors", "lora_strength": 1.0,
        "lora2": TURBO, "lora2_strength": 1.0,
        "prompt_file": "prompts/thirdparty/a0_lms.txt",
        "rec": {"status": "success", "wall": 268.7, "denoise_s": None,
                "output": "tp_a0_lms_s42_00001_.mp4"},
        "note": ("A0-3 Alissonerdx LMS v1.0 r64 (sharpening, caption prompt). "
                 "cond `a0_lms`: video guide = input/thirdparty/a0_guide_src.mp4 (AddGuide frame_idx=0), no image refs. "
                 "LoRA chain: LMS -> Ref2v turbo 4step. Source: Alissonerdx/Minimax-H3-ComfyUI (HF, 2026-12-27)."),
    },
]


def patch_and_write(case):
    prompt_path = os.path.join(REPO_ROOT, case["prompt_file"])
    prompt = open(prompt_path, encoding="utf-8").read().strip("\n")
    _, wf = mew.build_standard_workflow(case, prompt, case["rec"])
    for n in wf.get("nodes", []):
        if n.get("type") == "UNETLoader":
            n["widgets_values"] = [case["unet"], "default"]
        if n.get("type") == "SaveVideo" and n.get("widgets_values"):
            n["widgets_values"][0] = f"pih3/gui_tp_{case['id']}"
        if n.get("type") == "MarkdownNote" and n.get("widgets_values"):
            n["widgets_values"] = [n["widgets_values"][0] + "\n\n=== Third-party ext A0 ===\n- " + case["note"]]
    fname = f"h3_tp_{case['id']}.json"
    for base in OUT_ROOTS:
        d = os.path.join(base, "08_thirdparty_ext", case["subdir"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, fname), "w", encoding="utf-8") as f:
            json.dump(wf, f, ensure_ascii=False, indent=1)
        print("WROTE", os.path.join(d, fname))
    return fname


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="a0")
    ap.parse_args()
    for case in A0_CASES:
        patch_and_write(case)


if __name__ == "__main__":
    main()
