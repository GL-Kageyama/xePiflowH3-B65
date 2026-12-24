#!/usr/bin/env python3
"""Run strict Qwen3-VL-4B audio-free probe/full audit with frame-sheet caching.

Usage:
  ~/ComfyUI/.venv/bin/python scripts/vlm_audit.py \
      --manifest results/probe_manifest.json --stage probe [--only S1-C1] [--force]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
from pathlib import Path

from PIL import Image

PROJECT = Path(__file__).resolve().parents[1]
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
MODEL_ID = os.environ.get("VLM_ID", "/home/kage/models/Qwen3-VL-4B-Instruct")
RUBRIC = "probe_v6"
STAGE_DIRS = {"probe": "01_probe", "pilot": "02_pilot", "wave1": "03_wave1",
              "wave2": "04_wave2", "wave3": "05_wave3", "full": "06_final"}

PROMPT = """You are a strict reviewer for a silent watercolor anime film.
Image 1 is a multi-frame progression sheet of ONE generated cut (chronological, left-to-right, top-to-bottom).
Image 2 is the dedicated reference sheet for this cut: the cut-specific reference images (ref_01/ref_02), used only as loose visual hints, and, if present, one weak prop hint. Common backgrounds/characters are intentionally not used as image references.

Cut: {cid}
Expected on-screen characters in this probe: {expected}
Shot description: {desc}

IMPORTANT character visibility note:
- The "whale" is the gigantic pale-rainbow whale. If ANY part of the whale (body, tail, fin, fluke, or eye) is visible — even if large, soft, translucent, or blending into the watercolor clouds/background — you MUST include "whale" in visible_characters and MUST NOT list "whale" in missing_expected_characters.
- Do not omit small or background characters from visible_characters.
- character_presence = 5 when all expected characters are visible; 4 if all are present with minor ambiguity; 3 or lower only when an expected character is genuinely absent.

This is NOT a full-action review, but it DOES pre-check the same 8 inspection viewpoints used for full generation, adapted to a short 22f probe (technical specs are checked separately by ffprobe/Tier 0):
- style_match: matches the loose, wet traditional watercolor style (bare white paper, generous wet-on-wet bleeding, soft dissolved edges, translucent washes); the whale must be a soft bleeding watercolor wash, not a solid glossy gradient.
- asset_vibe_match: matches the cut's intended characters, pale summer palette and setting from the cut references as loose hints; do NOT require copying the reference composition or drawing, and do not penalize free reinterpretation.
- watercolor_consistency: watercolor paper grain, generous pigment bleeding, white paper breathing room, translucent washes and soft hand-painted edges are preserved; no photo/3D/hard cel-shading drift.
- character_consistency: visible characters match the cut reference designs and character definitions (outfits, colors, species).
- character_presence: all expected on-screen characters listed above are visible; list missing ones.
- composition_match: framing/setting/prop placement is plausible for the shot description and loosely related to the cut references; the references must NOT be copied exactly; the weak prop hint must not override the shot.
- script_alignment: the representative beat of the shot description (who / where / what action) is readable in this short probe.
- motion_appeal: visible natural change/gesture/ambient motion across the frames (breeze, hair, breathing, ripples, camera drift); not a frozen still and not chaotic.
- within_shot_consistency: characters, outfits, colors, background and watercolor style stay consistent across the frames of this shot.
- content_validity (絵柄の妥当性): 5 if the picture correctly expresses this cut's theme and story beat: all expected characters are visibly present with correct roles, required action/gaze/props/setting are readable, and there are no contradictions, wrong subjects, missing key elements or extra characters. Story/theme fidelity is primary. Children's faces visible is a secondary verification-level check, not a hard failure when the action/gaze faithfully follows the story. Lower if required story content is missing/wrong; this is independent of style quality.
- interpretation_summary: one short sentence describing the composition/interpretation used (e.g., low-angle, close-up, wide, over-the-shoulder, white-paper minimal).
- artifact_check: extra people, wrong costumes, fused limbs, text/watermark, or severe artifacts.
- visible_characters: list EVERY visible named/unnamed character, including small background people, children and animals (not only the expected ones).
- unexpected_characters: list any people/characters visible that are NOT in the expected list (for example a woman in a red coat, townspeople, bystanders, extra children); use [] if none. If ANY unexpected person/animal appears, even small in the background, set extra_people true, set character_presence <= 2, add a clear issue, and set verdict to "fail".
Be strict but do not invent defects. Use scores 1-5 (5 only if flawless; 4 good with minor issue; 3 noticeable issue; 2 major; 1 failed).
Return ONLY valid JSON with these keys:
{{
  "caption": "",
  "frame_notes": ["frame1", "frame2", "frame3", "frame4"],
  "style_match": 0,
  "asset_vibe_match": 0,
  "watercolor_consistency": 0,
  "character_consistency": 0,
  "character_presence": 0,
  "composition_match": 0,
  "script_alignment": 0,
  "motion_appeal": 0,
  "within_shot_consistency": 0,
  "content_validity": 0,
  "interpretation_summary": "",
  "artifact_check": "ok",
  "extra_people": false,
  "visible_characters": [],
  "missing_expected_characters": [],
  "unexpected_characters": [],
  "issues": [],
  "strengths": [],
  "verdict": "pass"
}}"""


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


def ask(processor, model, device, images, text, max_new_tokens=900):
    import torch
    content = [{"type": "image"} for _ in images] + [{"type": "text", "text": text}]
    messages = [{"role": "user", "content": content}]
    prompt = processor.apply_chat_template(messages, add_generation_prompt=True)
    inputs = processor(text=prompt, images=images, return_tensors="pt").to(device)
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    return processor.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()


def parse_json(raw: str):
    s = raw.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    try:
        return json.loads(s)
    except Exception:
        pass
    a, b = s.find("{"), s.rfind("}")
    if a >= 0 and b > a:
        try:
            return json.loads(s[a:b + 1])
        except Exception:
            return None
    return None


def reconcile_character_fields(parsed, expected: list[str]):
    """Fix VLM list/score contradictions when visible_characters is explicit."""
    if not isinstance(parsed, dict):
        return parsed
    visible = [str(x) for x in (parsed.get("visible_characters") or [])]
    if not visible:
        return parsed
    def seen(exp: str) -> bool:
        e = exp.lower()
        return any(e in v.lower() or v.lower() in e for v in visible)
    missing = [e for e in expected if not seen(e)]
    if missing != (parsed.get("missing_expected_characters") or []):
        parsed["missing_expected_characters"] = missing
        parsed["normalization"] = "missing_expected_characters reconciled with visible_characters"
    if not missing and isinstance(parsed.get("character_presence"), int) and parsed["character_presence"] < 4:
        parsed["character_presence"] = 4
        parsed["normalization"] = (parsed.get("normalization", "") +
                                   "; visible_characters contains all expected, presence raised to 4").strip("; ")
    return parsed


def _ensure_sdnq(mid: str) -> None:
    """Register the SDNQ quantizer for pre-quantized SDNQ checkpoints (13.6)."""
    if "sdnq" not in mid.lower():
        return
    try:
        import sdnq  # noqa: F401
    except ImportError:
        import sys
        p = "/home/kage/models/sdnq_pkg"
        if Path(p).exists():
            sys.path.insert(0, p)
            import sdnq  # noqa: F401
        else:
            raise


def load_vlm(model_id: str | None = None):
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor
    mid = model_id or MODEL_ID
    device = "xpu" if torch.xpu.is_available() else "cpu"
    _ensure_sdnq(mid)
    processor = AutoProcessor.from_pretrained(mid)
    model = AutoModelForImageTextToText.from_pretrained(
        mid, dtype=torch.bfloat16, low_cpu_mem_usage=True
    )
    model = model.to(device)
    model.eval()
    return processor, model, device


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="results/probe_manifest.json")
    ap.add_argument("--stage", default="probe")
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    manifest = load_json(PROJECT / args.manifest)
    wanted = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    stage_dir = STAGE_DIRS.get(args.stage, args.stage)
    sheets = ROOT / "verify_film" / "stages" / stage_dir / "sheets"
    cache_dir = PROJECT / "results" / "audit_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    out_path = PROJECT / "results" / f"{args.stage}_vlm_audit.json"
    existing = load_json(out_path) if out_path.exists() else {"stage": args.stage, "cuts": []}
    by_id = {r["id"]: r for r in existing.get("cuts", [])}
    processor = model = device = None
    for cut in manifest["cuts"]:
        cid = cut["id"]
        if wanted and cid not in wanted:
            continue
        video = ROOT / cut["hdd_output_rel"]
        grid_path = sheets / f"{cid}_grid.jpg"
        ref_path = sheets / f"{cid}_refs.jpg"
        if not video.exists() or not grid_path.exists() or not ref_path.exists():
            print(f"SKIP {cid}: missing video/sheet")
            continue
        digest = sha256(video)
        cache_path = cache_dir / f"{digest}__{RUBRIC}.json"
        if cache_path.exists() and not args.force:
            result = load_json(cache_path)
            by_id[cid] = result
            print(f"AUDIT CACHE {cid}")
        else:
            if processor is None:
                processor, model, device = load_vlm()
                print(f"VLM model={MODEL_ID} device={device}", flush=True)
            prompt = (PROJECT / cut["prompt_file"]).read_text(encoding="utf-8")
            m = re.search(r"\[Shot 1\]\s*(.*?)(?:\n\n|\Z)", prompt, re.S)
            desc = " ".join(m.group(1).split()) if m else ""
            text = PROMPT.format(
                cid=cid, expected=", ".join(cut.get("expected_chars", [])), desc=desc
            )
            t0 = time.time()
            raw = ask(processor, model, device,
                      [Image.open(grid_path).convert("RGB"), Image.open(ref_path).convert("RGB")],
                      text)
            parsed = reconcile_character_fields(parse_json(raw), cut.get("expected_chars", []))
            wall = round(time.time() - t0, 1)
            result = {
                "id": cid, "video_sha256": digest, "stage": args.stage,
                "review_wall_sec": wall, "vlm": parsed,
                "vlm_raw": None if parsed else raw,
                "reviewed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            save_json(cache_path, result)
            by_id[cid] = result
            print(f"AUDIT {cid} ({wall}s): {parsed.get('verdict') if parsed else 'PARSE_ERROR'} "
                  f"issues={parsed.get('issues') if parsed else raw[:180]}", flush=True)
        ordered = [by_id[c["id"]] for c in manifest["cuts"] if c["id"] in by_id]
        save_json(out_path, {"stage": args.stage, "date": time.strftime("%Y-%m-%d %H:%M:%S"),
                             "rubric": RUBRIC, "cuts": ordered})
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()

