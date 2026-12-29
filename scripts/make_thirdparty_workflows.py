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
    # ---- A0-4 follow-up (THIRD_PARTY_EXT_RESULTS_ja.md §9) ----
    {
        "id": "charswap_v11_4step", "name": "charswap_v11_4step", "subdir": "alissonerdx",
        "cond_type": "r2v", "cond_name": "a0_charswap",
        "frames": 124, "width": 864, "height": 480, "seed": 42, "steps": 4,
        "sampler": "res_multistep", "scheduler": "simple",
        "unet": BASE_UNET,
        "lora": "minimax_h3_character_swap_v1.1_ref2va_fro.safetensors", "lora_strength": 1.0,
        "lora2": TURBO, "lora2_strength": 1.0,
        "prompt_file": "prompts/thirdparty/a0_charswap_v11.txt",
        "rec": {"status": "success", "wall": 382.2, "denoise_s": None,
                "output": "tp_a4_cswap_4step_00001_.mp4"},
        "note": ("A0-4 Character Swap v1.1 4step variant (DMD 8step 版の高速・軽量代替). "
                 "4step + Ref2v turbo 4step: grid block16 1.0456 (vs 1.0763 for 8step), warm 115-260s, "
                 "swap verified by VLM/visual (PSNR 16.28 vs off), seed42/43 both OK; strength 1.0 recommended "
                 "(0.8 = less detail; 1.25 untested due to GPU DEVICE_LOST)."),
    },
    {
        "id": "lms_repair", "name": "lms_repair", "subdir": "alissonerdx",
        "cond_type": "r2v", "cond_name": "a0_lms_repair",
        "frames": 124, "width": 864, "height": 480, "seed": 42, "steps": 4,
        "sampler": "res_multistep", "scheduler": "simple",
        "unet": BASE_UNET,
        "lora": "minimax_h3_lms_v1.0_repair_fro99.safetensors", "lora_strength": 1.0,
        "lora2": TURBO, "lora2_strength": 1.0,
        "prompt_file": "prompts/thirdparty/a0_lms_repair.txt",
        "rec": {"status": "success", "wall": 249.2, "denoise_s": None,
                "output": "tp_a4_repair_00001_.mp4"},
        "note": ("A0-4 LMS v1.0 Repair fro99 (second-pass motion-artifact repair + sharpening). "
                 "cond `a0_lms_repair` = repair prompt + video guide a0_guide_src.mp4 (AddGuide frame_idx=0). "
                 "Adapted to our 4step turbo route (official: Pika turbo + 6step). "
                 "Objective: lap_var 84.2 (src 73.4), block16 1.0021, PSNR vs src 29.17dB."),
    },
    {
        "id": "singularity_v3_style", "name": "singularity_v3_style", "subdir": "singularity",
        "cond_type": "r2v", "cond_name": "s2_r2v_style",
        "frames": 124, "width": 864, "height": 480, "seed": 42, "steps": 4,
        "sampler": "res_multistep", "scheduler": "simple",
        "unet": "Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors",
        "lora": TURBO, "lora_strength": 1.0,
        "prompt_file": "prompts/express/s2_r2v_style.txt",
        "rec": {"status": "success", "wall": 117.1, "denoise_s": None,
                "output": "tp_a0_sing_style_00001_.mp4"},
        "note": ("A0-4 Singularity V3. cond `s2_r2v_style` reused (Stage 2 R2V style case). "
                 "Style case: lap_var 279.7->458.6, VLM B at seed42/43. Fast motion (wushu): proxy metrics "
                 "(lap -48%, diff -42%) were lower than base, but HUMAN visual review rated tp_a4_sing_wushu higher "
                 "(2026-12-29, RESULTS §9.6) - the lower numbers reflect fewer artifacts/noise, not weaker motion. "
                 "A2 plan (FAST_MOTION_PLAN_ja.md) deepens fast-motion evaluation."),
    },
]


def patch_and_write(case, nhead="=== Third-party ext A0 ==="):
    prompt_path = os.path.join(REPO_ROOT, case["prompt_file"])
    prompt = open(prompt_path, encoding="utf-8").read().strip("\n")
    _, wf = mew.build_standard_workflow(case, prompt, case["rec"])
    for n in wf.get("nodes", []):
        if n.get("type") == "UNETLoader":
            n["widgets_values"] = [case["unet"], "default"]
        if n.get("type") == "SaveVideo" and n.get("widgets_values"):
            n["widgets_values"][0] = f"pih3/gui_tp_{case['id']}"
        if n.get("type") == "MarkdownNote" and n.get("widgets_values"):
            n["widgets_values"] = [n["widgets_values"][0] + f"\n\n{nhead}\n- " + case["note"]]
    fname = case.get("wf_name") or f"h3_tp_{case['id']}.json"
    for base in OUT_ROOTS:
        d = os.path.join(base, "08_thirdparty_ext", case["subdir"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, fname), "w", encoding="utf-8") as f:
            json.dump(wf, f, ensure_ascii=False, indent=1)
        print("WROTE", os.path.join(d, fname))
    return fname


def load_a2_manifest(path):
    """Read prompts/fast_motion/a2_manifest.json -> cases with "wf": true (A2 fast-motion)."""
    p = path if os.path.isabs(path) else os.path.join(REPO_ROOT, path)
    if not os.path.exists(p):
        print("NO_MANIFEST", p)
        return []
    cases = []
    for c in json.load(open(p, encoding="utf-8")):
        if not c.get("wf"):
            continue
        rec = c.get("rec") or {"status": "success", "wall": None, "denoise_s": None, "output": ""}
        cases.append({
            "id": c["id"], "name": c.get("name", c["id"]), "subdir": c.get("subdir", "singularity"),
            "cond_type": "r2v", "cond_name": c.get("cond_name", "a2_" + c["id"]),
            "frames": c.get("frames", 124), "width": c.get("width", 864), "height": c.get("height", 480),
            "seed": c.get("seed", 42), "steps": c.get("steps", 4),
            "sampler": c.get("sampler", "res_multistep"), "scheduler": c.get("scheduler", "simple"),
            "unet": c.get("unet", "Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors"),
            "lora": c.get("lora", "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"),
            "lora_strength": c.get("lora_strength", 1.0),
            "prompt_file": c["prompt_file"], "rec": rec,
            "note": c.get("note", "A2 fast-motion case"),
            "wf_name": c.get("wf_name") or f"h3_tp_singularity_v3_a2_{c['id']}.json",
        })
    return cases


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="a0", choices=["a0", "a2"])
    ap.add_argument("--manifest", default="prompts/fast_motion/a2_manifest.json")
    a = ap.parse_args()
    if a.phase == "a2":
        for case in load_a2_manifest(a.manifest):
            patch_and_write(case, "=== A2 fast-motion (Singularity V3) ===")
    else:
        for case in A0_CASES:
            patch_and_write(case)


if __name__ == "__main__":
    main()
