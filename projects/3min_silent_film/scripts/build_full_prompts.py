#!/usr/bin/env python3
"""Build Stage-2 pilot full prompts/specs/manifest (124f/209f, R2V)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import build_video_prompts as bp  # noqa: E402

FULL_DIR = PROJECT / "prompts" / "cuts"
MANIFEST = PROJECT / "results" / "full_manifest.json"
PILOT = ["S1-C1", "S2-C1", "S3-C2", "S6-C1", "S12-C1", "S12-C3"]
SEED_BASE = 7200

FULL_DESC = {
    "S1-C1": "High-angle view of a quiet summer waterside town path, completely empty of people: no townspeople, no children, no bystanders and no background figures. Only a large shallow puddle reflects the blue sky and towering white cumulonimbus clouds. Concentric ripples spread while a faint pastel-rainbow shadow glides beneath the reflection. A whale's tail breaks the water and a gigantic gentle whale with a rounded pale-rainbow iridescent body, a single tail fluke, two pectoral fins and a small calm eye leaps out of the puddle into the bright sky, scattering sparkling water and one tiny rainbow-tinted droplet. The camera holds still for a brief beat before the leap, then tilts smoothly upward to follow the whale.",
    "S2-C1": "Low-angle view across the surface of a large shallow puddle that mirrors the blue summer sky and a hovering pale-rainbow whale. The girl crouches at the water's edge and reaches her right hand toward the surface. She stops just before touching; her hand wavers in the air, then slowly lowers. The reflected whale slows until it almost stops. The girl raises her face to look up at the sky. The camera stays low and nearly still, holding about two seconds on the stopped hand.",
    "S3-C2": "On the waterside path, the boy in a blue T-shirt points up at the sky while the girl in a yellow dress nods. They begin to run together down the path. The camera pans from the boy's pointing finger up to a gigantic gentle rainbow whale drifting above the town, then swings back down to follow the two children as they start running.",
    "S6-C1": "Medium shot on a rocky hillside path. The small teal dragon with mint-green scales and pale-cyan wings peeks out from behind a rock, looks toward a gigantic gentle pale-rainbow whale in the sky, then spreads its wings and glides down to land beside the girl and boy. The boy raises one hand; the girl's eyes widen; the dragon tilts its head. The camera moves from the rock to a medium shot of the three.",
    "S12-C1": "Close-up of the open palms of the girl on the hilltop. A small pale-rainbow light particle falls from the sky into her hands and becomes a clear teardrop-shaped water drop with soft rainbow refraction. The drop rolls slightly and catches the sunlight in tiny reflections. The girl holds her palms open without reaching. The boy leans in to look, and the small teal dragon tilts its head and comes closer behind them. The camera pushes in on her palms and focuses on the drop, holding about two seconds.",
    "S12-C3": "Final static shot. In the foreground, the open palm of the girl holds one clear teardrop-shaped water drop with pale rainbow reflections. Beyond it, a shallow puddle on the hilltop mirrors the blue summer sky and white clouds; the girl, the boy and the small teal dragon stand still behind it. The wind stops; the girl's yellow ribbon and the grass become still. Light reflects once, strongly, inside the drop. The camera performs a slow steady pull-back from the palm and drop, then settles for the final two-second hold; the shot is calm but visibly moving, not frozen.",
}


def main() -> None:
    shots = bp.parse_shot_list()
    refs_map = bp.load_bundle_refs()
    FULL_DIR.mkdir(parents=True, exist_ok=True)
    cuts = []
    for idx, cid in enumerate(PILOT, start=1):
        info = shots[cid]
        refs = refs_map.get(cid, [])
        pics = bp.select_probe_pictures(cid, refs)
        prompt = bp.build_probe_prompt(cid, pics, body=FULL_DESC[cid])
        pp = FULL_DIR / f"{cid}.txt"
        pp.write_text(prompt, encoding="utf-8")
        sp = FULL_DIR / f"{cid}.spec.json"
        spec = {
            "prompt_file": f"prompts/cuts/{cid}.txt",
            "width": bp.WIDTH, "height": bp.HEIGHT, "length": info["frames"],
            "ref_image_size": "match",
            "images": [f"film_r2v/{p['rel']}" for p in pics],
            "name": f"full_{cid}", "guides": [],
        }
        bp.save_json(sp, spec)
        cuts.append({
            "id": cid, "scene": info["scene"], "frames": info["frames"],
            "seed": SEED_BASE + idx, "width": bp.WIDTH, "height": bp.HEIGHT,
            "fps": bp.FPS, "prompt_file": f"prompts/cuts/{cid}.txt",
            "spec_file": f"prompts/cuts/{cid}.spec.json",
            "cond_name": f"full_{cid}",
            "cond_cache": f"$XEPI_ROOT/cond_r2v/full_{cid}.pt",
            "output_prefix": f"pih3/film_v3/{cid}",
            "output": f"$XEPI_ROOT/ComfyUI/output/pih3/film_v3/{cid}_00001_.mp4",
            "hdd_output_rel": f"ComfyUI/output/pih3/film_v3/{cid}_00001_.mp4",
            "expected_chars": bp.EXPECTED[cid],
            "pictures": [
                {"picture": p["picture"], "kind": p["kind"], "rel": p["rel"], "char": p.get("char")}
                for p in pics
            ],
        })
    manifest = {
        "project": "3min_silent_film", "stage": "pilot",
        "generation_mode": "R2V_ref2va_turbo4step_full_pilot",
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0, "steps": 4, "sampler": "res_multistep",
        "scheduler": "simple", "cut_count": len(cuts),
        "frames_total": sum(c["frames"] for c in cuts),
        "cuts": cuts,
    }
    bp.save_json(MANIFEST, manifest)
    print(f"wrote {len(cuts)} full pilot prompts/specs to {FULL_DIR}")
    print(f"wrote {MANIFEST} frames={manifest['frames_total']}")


if __name__ == "__main__":
    main()
