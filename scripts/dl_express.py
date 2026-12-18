#!/usr/bin/env python3
"""Resumable downloader for expressiveness verification Stage 1/2 models.

usage: dl_express.py --stage stage1|stage2|all
Files go to $XEPI_ROOT/ComfyUI/models/<dir>/<dest>. Logs: $XEPI_ROOT/dl_express/dl_<stage>.log.
"""
import argparse
import os
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
LOG_DIR = os.path.join(ROOT, "dl_express")

EMBEDDINGS = ["art_is_explosion", "blooming_flowers", "bullet_time", "dark_magic", "fire_breath",
              "four_seasons", "kiss_camera", "spiral_ascent", "storm_magic", "truman_show"]

STAGE1 = [
    # (repo, file in repo, target model dir, destination filename)
    *[("Comfy-Org/MiniMax-H3", f"embeddings/minimaxh3_{n}.safetensors", "embeddings", f"minimaxh3_{n}.safetensors") for n in EMBEDDINGS],
    ("LBH-123-AI/Minimax_h3_latent_Upscaler", "minimax_h3_latent_upscaler_3d_conv_v1/minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors", "latent_upscale_models", "minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors"),
    ("Imagineer13/H3-Anti-Burn-LoRA", "h3_antiburn_universal_v1.safetensors", "loras", "h3_antiburn_universal_v1.safetensors"),
    ("larryvrh/MiniMax-H3-Turbo-Lora", "minimax_h3_turbo_v4_step600_ema.safetensors", "loras", "minimax_h3_turbo_v4_step600_ema.safetensors"),
    ("lightx2v/Minimax-h3-Turbo", "minimax_h3_fl2v_turbo_4step_v1.3_768p_comfyui_bf16.safetensors", "loras", "minimax_h3_fl2v_turbo_4step_v1.3_768p_comfyui_bf16.safetensors"),
    ("lightx2v/Minimax-h3-Turbo", "minimax_h3_fl2v_turbo_8step_v1.2_768p_comfyui_bf16.safetensors", "loras", "minimax_h3_fl2v_turbo_8step_v1.2_768p_comfyui_bf16.safetensors"),
    ("rzgar/minimax-h3_fl2v_8Step_motion_enhancer", "minimax-h3_fl2v_4Step_motion_enhancer.safetensors", "loras", "minimax-h3_fl2v_4Step_motion_enhancer.safetensors"),
    ("MATLOWAI/MiniMax-H3-Motion-Adapter", "temporal_expansion/minimax_h3_temporal_expansion_step375_r16.safetensors", "loras", "minimax_h3_temporal_expansion_step375_r16.safetensors"),
    ("JOKER141/MiniMax-H3-General-Motion-Continuity-Repair", "Motion_Repair_V2.safetensors", "loras", "Motion_Repair_V2.safetensors"),
    ("fal/MiniMax-H3-Realism-People-LoRA", "h3-realism-people-t2v-i2v-r2v.safetensors", "loras", "h3-realism-people-t2v-i2v-r2v.safetensors"),
    ("prithivMLmods/MiniMax-H3-Facial-Realism-CloseUp", "minimax-h3-facial-realism-closeup-cp2000.safetensors", "loras", "minimax-h3-facial-realism-closeup-cp2000.safetensors"),
    ("RunningHubAI/rh-minimax-h3-digicam-realism-improve-lora", "Minimax-H3-Digicam-Realism Improve Lora.safetensors", "loras", "Minimax-H3-Digicam-Realism_Improve_Lora.safetensors"),
    ("Jojocodex/minimax-h3-Camera-Motion-lora", "camera_motion_h3_lora_v1_3000_pruned.safetensors", "loras", "camera_motion_h3_lora_v1_3000_pruned.safetensors"),
    ("pablodawson/MiniMax-H3-360-Orbit-LoRA", "minimax_h3_flf2v_lora_v1.safetensors", "loras", "minimax_h3_flf2v_lora_v1.safetensors"),
    ("neph1/minimax_h3_handheld_shaky_camera", "handheld_h3_100.safetensors", "loras", "handheld_h3_100.safetensors"),
    ("Jojocodex/minimax-h3-spatial-physics-lora", "wushu_spatial_physics_clean_3000_pruned.safetensors", "loras", "wushu_spatial_physics_clean_3000_pruned.safetensors"),
    ("Jojocodex/minimax-h3-wushu-action-lora", "old/wushu_action_h3_lora_v5_3000_fl2va_no-adaln.safetensors", "loras", "wushu_action_h3_lora_v5_3000_fl2va_no-adaln.safetensors"),
    ("JOKER141/H3-Fight-Flow-Fight-Interaction-LoRA", "H3_Fight_Flow_V2.safetensors", "loras", "H3_Fight_Flow_V2.safetensors"),
    ("prithivMLmods/MiniMax-H3-I2V-Anime-Motion-LoRA", "MiniMax-H3-I2V-Anime-Motion-LoRA-1400.safetensors", "loras", "MiniMax-H3-I2V-Anime-Motion-LoRA-1400.safetensors"),
    ("Ashmotv/H3-Style-Transfer-LoRA", "Style_transfer_DS_step1080.safetensors", "loras", "Style_transfer_DS_step1080.safetensors"),
    ("akhaliq/MiniMax-H3-Anime-2D-Style-LoRA", "checkpoints/anime_anime2d_h3_v1_anime2d_h3_v1_000001750.safetensors", "loras", "anime_anime2d_h3_v1_000001750.safetensors"),
    ("akhaliq/MiniMax-H3-Claymation-Style-LoRA", "checkpoints/full_claymation_h3_v1_claymation_h3_v1_000001750.safetensors", "loras", "full_claymation_h3_v1_000001750.safetensors"),
    ("SOLRICKS/3D-Animation-Style-MiniMax-H3", "3dsrx_minimax_h3_rank16-step00001250.safetensors", "loras", "3dsrx_minimax_h3_rank16-step00001250.safetensors"),
    ("neonforestmist/Minimax_H3_Monet_Style_LoRA", "minimax-h3-monet-style-lora.safetensors", "loras", "minimax-h3-monet-style-lora.safetensors"),
    ("Inner-Reflections/MiniMax-H3-Looping-Sketch-Anime", "minimax_h3_looping_sketch_anime_v1.safetensors", "loras", "minimax_h3_looping_sketch_anime_v1.safetensors"),
    ("neph1/1980s_horror_movies_lora_minimax_h3_v2", "1980s_horror_2_h3_185.safetensors", "loras", "1980s_horror_2_h3_185.safetensors"),
    ("neph1/1920s_horror_movies_minimax_h3", "1920s_horror_h3_140.safetensors", "loras", "1920s_horror_h3_140.safetensors"),
]

STAGE2 = [
    ("Comfy-Org/MiniMax-H3", "diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors", "diffusion_models", "minimax_h3_ref2va_pruned_int8_convrot.safetensors"),
    ("Comfy-Org/MiniMax-H3", "loras/minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors", "loras", "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"),
    ("Comfy-Org/MiniMax-H3", "model_patches/minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors", "model_patches", "minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors"),
    ("Comfy-Org/SDPose", "checkpoints/sdpose_wholebody_fp16.safetensors", "checkpoints", "sdpose_wholebody_fp16.safetensors"),
    ("Comfy-Org/SDPose", "diffusion_models/rt_detr_v4-x-hgnet_fp16.safetensors", "diffusion_models", "rt_detr_v4-x-hgnet_fp16.safetensors"),
    ("akatz-ai/MiniMax-H3-Character-Swap-LoRA", "h3_character_swap_v1.5.safetensors", "loras", "h3_character_swap_v1.5.safetensors"),
    ("Cseti/MiniMax-H3_Ref2VA-LoRA-CrossView-Warp_v1", "MiniMax-H3_Ref2VA-LoRA-CrossView-Warp_v1_3500.safetensors", "loras", "MiniMax-H3_Ref2VA-LoRA-CrossView-Warp_v1_3500.safetensors"),
    ("rzgar/minimax-h3_ref2va_8Step_motion_enhancer", "minimax-h3_ref2va_8Step_motion_enhancer.safetensors", "loras", "minimax-h3_ref2va_8Step_motion_enhancer.safetensors"),
    ("LiseTY/Minimax-H3-ref2v_Anime_2_Realism", "Anime2Realsim__H3.safetensors", "loras", "Anime2Realsim__H3.safetensors"),
    ("Jojocodex/wushu-action-v7-minimax-h3-fl2va-ref2va-lora", "wushu_h3_r2v_v7_2000.safetensors", "loras", "wushu_h3_r2v_v7_2000.safetensors"),
]


def log_line(f, msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    f.write(line + "\n")
    f.flush()


def download(entry, logf):
    repo, src, ddir, destname = entry
    dest_dir = os.path.join(ROOT, "ComfyUI", "models", ddir)
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, destname)
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        log_line(logf, f"SKIP {destname} ({os.path.getsize(dest) / 1e9:.2f} GB)")
        return
    part = dest + ".part"
    url = f"https://huggingface.co/{repo}/resolve/main/{urllib.parse.quote(src)}"
    headers = {"User-Agent": "Mozilla/5.0", "Accept-Encoding": "identity"}
    existing = os.path.getsize(part) if os.path.exists(part) else 0
    if existing:
        headers["Range"] = f"bytes={existing}-"
    log_line(logf, f"GET  {destname} <- {repo}/{src}" + (f" (resume {existing / 1e6:.1f} MB)" if existing else ""))
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=120) as r:
            status = getattr(r, "status", 200)
            mode = "ab" if (existing and status == 206) else "wb"
            total = int(r.headers.get("Content-Length", 0) or 0)
            if mode == "ab":
                total += existing
            done = existing if mode == "ab" else 0
            last = time.time()
            with open(part, mode) as f:
                while True:
                    chunk = r.read(1024 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    if time.time() - last > 10:
                        rate = (done - (existing if mode == "ab" else 0)) / max(time.time() - t0, 1e-6) / 1e6
                        pct = f"{done / total * 100:.1f}%" if total else "?"
                        log_line(logf, f"  ... {destname} {done / 1e6:.0f} MB ({pct}) {rate:.1f} MB/s")
                        last = time.time()
        os.replace(part, dest)
        sz = os.path.getsize(dest)
        log_line(logf, f"DONE {destname} {sz / 1e9:.2f} GB wall={time.time() - t0:.0f}s")
    except Exception as e:
        log_line(logf, f"ERR  {destname}: {e}")
        raise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["stage1", "stage2", "all"], default="all")
    args = ap.parse_args()
    os.makedirs(LOG_DIR, exist_ok=True)
    stages = {"stage1": STAGE1, "stage2": STAGE2}
    if args.stage == "all":
        todo = [("stage1", STAGE1), ("stage2", STAGE2)]
    else:
        todo = [(args.stage, stages[args.stage])]
    for name, entries in todo:
        with open(os.path.join(LOG_DIR, f"dl_{name}.log"), "a", encoding="utf-8") as logf:
            log_line(logf, f"=== {name}: {len(entries)} files ===")
            for e in entries:
                try:
                    download(e, logf)
                except Exception as ex:
                    log_line(logf, f"SKIP_FAILED {e[3]}: {ex}")
            log_line(logf, f"=== {name} DONE ===")


if __name__ == "__main__":
    main()

