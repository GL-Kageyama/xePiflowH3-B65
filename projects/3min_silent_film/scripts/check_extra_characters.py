#!/usr/bin/env python3
"""Targeted VLM check for unexpected/extra characters in selected ref variants."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vlm_audit as va  # noqa: E402
from PIL import Image  # noqa: E402

PROJECT = HERE.parent
ROOT = va.ROOT
SHEETS = ROOT / "verify_film" / "stages" / "ref_variants" / "sheets"
PROMPT = """You are auditing a watercolor anime film cut for UNEXPECTED characters.
Image 1 is a 3-frame progression sheet of the generated cut.
The ONLY allowed characters in this film are: girl (brown bob, yellow ribbon, yellow dress), boy (black hair, blue T-shirt, beige shorts), small teal dragon (mint-green scales, pale-cyan wings), gigantic pale-rainbow whale.
Expected characters in this specific cut: {expected}.
{story}
Inspect all frames carefully, including background figures and tiny figures. List EVERY human/humanoid/animal/character you see. Flag any character that is NOT the allowed girl/boy/dragon/whale, any duplicate/extra child/adult/animal, any wrong design, and any extra person in the background. Return ONLY JSON:
{{"visible": [""], "extra_characters": [""], "duplicate_or_wrong_design": [""], "people_count_estimate": 0, "verdict": "ok|extra_detected", "notes": ""}}"""


def main() -> None:
    sel = json.load(open(PROJECT / "results" / "ref_variants_selection.json"))
    man = json.load(open(PROJECT / "results" / "ref_variants_manifest.json"))
    by = {c["id"]: c for c in man["cuts"]}
    processor, model, device = va.load_vlm()
    print("VLM ready", flush=True)
    out = []
    for cut in sel["cuts"]:
        cid = cut["id"]
        cand = cut["selected_candidate"]
        grid = SHEETS / f"{cand}_grid.jpg"
        if not grid.exists():
            print("SKIP", cid, grid, flush=True)
            continue
        expected = ", ".join(by[cand].get("expected_chars", []))
        story = "Shot description: " + " ".join(by[cand]["prompt_file"] and Path(PROJECT / by[cand]["prompt_file"]).read_text(encoding="utf-8").splitlines()[0].split("Scene/action (from the screenplay):")[-1].split("Camera:")[0].split())
        text = PROMPT.format(expected=expected, story=story)
        raw = va.ask(processor, model, device, [Image.open(grid).convert("RGB")], text, max_new_tokens=700)
        parsed = va.parse_json(raw) or {"raw": raw[:1000]}
        out.append({"cut": cid, "candidate": cand, "expected": expected, "result": parsed})
        print(cid, cand, parsed.get("verdict"), "extra=", parsed.get("extra_characters"), "dup/wrong=", parsed.get("duplicate_or_wrong_design"), "notes=", str(parsed.get("notes"))[:120], flush=True)
        (PROJECT / "results" / "ref_variants_extra_char_audit.json").write_text(
            json.dumps({"date": time.strftime("%Y-%m-%d %H:%M:%S"), "cuts": out}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    print("DONE", len(out), flush=True)


if __name__ == "__main__":
    main()
