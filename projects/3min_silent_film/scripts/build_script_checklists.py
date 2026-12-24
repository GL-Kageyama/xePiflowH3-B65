#!/usr/bin/env python3
"""Build per-cut script checklists (JSON) for the multi-layer inspection (13.2).

Each checklist combines:
  - SHOT_LIST.md (Japanese action / camera / notes),
  - build_video_prompts.PROBE_DESC (English shot description),
  - cut_scene_specs.SCENES (camera / focus / wide / alt / detail),
  - expected/allowed characters, canonical outfits, required motifs,
  - single-question VLM prompts (used by vlm_frame_checks.py),
  - mechanical expectations (used by mech_checks.py).

Usage:
  python3 scripts/build_script_checklists.py

Outputs:
  results/script_checklists/<Cut>.json  (28 cut files)
  results/script_checklists/index.json
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import build_video_prompts as bp  # noqa: E402
from cut_scene_specs import SCENES  # noqa: E402

SHOT_LIST = PROJECT / "storyboard" / "SHOT_LIST.md"
OUT_DIR = PROJECT / "results" / "script_checklists"
VERSION = "script_checklist_v3"
ALLOWED_CHARS = ["girl", "boy", "dragon", "whale"]

# Script-context relations: partial-body shots where a foreground hand/arm must
# belong to the SAME character shown in the frame (avoid "two girls" / adult hand).
RELATION_CUTS = {
    "S12-C3": ("Image 1 is one frame of S12-C3. The foreground palm holding the rainbow-tinted drop "
               "must belong to the SAME girl who stands behind the puddle: it must be her own small "
               "child hand with a yellow dress sleeve. Exactly ONE girl is present in the whole frame "
               "(the one standing behind the puddle; the foreground hand/arm is part of that same girl, "
               "not a second girl). The boy and dragon stand behind. Answer yes ONLY if the foreground "
               "hand is a small child hand consistent with that same girl's yellow sleeve AND there is "
               "only one girl in the frame."),
    "S12-C1": ("Image 1 is one frame of S12-C1. The open palms holding the drop in the foreground must "
               "belong to the SAME girl shown with the boy and dragon: small child hands with yellow "
               "dress sleeves, never an adult hand and not the boy's hand. Exactly ONE girl is present. "
               "Answer yes only if the foreground hands are small child hands with yellow sleeves AND "
               "no second girl/adult hand appears."),
    "S8-C2": ("Image 1 is one frame of S8-C2. The raised hand stopping in mid-air must be the SAME "
              "girl's own small child hand with a yellow sleeve. Exactly ONE girl is present in the "
              "frame (do not show a separate second girl for the hand). Answer yes only if the hand is "
              "child-sized with a yellow sleeve and belongs to that one girl."),
    "S2-C1": ("Image 1 is one frame of S2-C1. The hand reaching toward the puddle must be the SAME "
              "crouching girl's own small child hand (yellow sleeve). Exactly ONE girl is present. "
              "Answer yes only if the hand is a small child hand belonging to that one girl, with no "
              "extra/adult hand."),
    "S3-C2": ("Image 1 is one frame of S3-C2. The pointing hand must be the SAME boy's own small child "
              "hand (blue T-shirt sleeve). Exactly ONE boy is present. Answer yes only if the pointing "
              "hand is a small child hand belonging to that one boy, with no extra/adult hand."),
    "S10-C2": ("Image 1 is one frame of S10-C2. The waving hands must belong to the same girl (yellow "
               "sleeve) and boy (blue sleeve) shown; exactly one girl and one boy are present; no extra "
               "or adult hands. Answer yes only if so."),
}
ARM_CUTS = {
    cid: ("Look at the hand holding the object in the foreground. Is the character's OWN arm visibly "
          "continuous within this frame from their body/shoulder and sleeve down to that hand (same "
          "yellow sleeve, connected wrist, one continuous limb), rather than a detached hand or arm "
          "entering from the frame edge or belonging to someone off-screen? Answer no if the hand "
          "appears detached/separate from the character's body.")
    for cid in RELATION_CUTS
}
DUP_QUESTION = ("Count the distinct characters in image 1. Is the same character duplicated as two "
                "separate figures — for example a foreground girl's hand/arm plus a separate background "
                "girl, or two separate girls when only one girl is expected, or two separate boys when "
                "only one boy is expected? Answer yes if such a duplication/extra same-character figure "
                "appears, otherwise no.")

# Cuts whose script requires the girl's / boy's hand as a key story element.
HAND_CUTS = {
    "S2-C1": "The visible hand must be the girl's small child hand reaching toward the puddle; no adult hand and no extra hand.",
    "S3-C2": "The pointing hand must be the boy's small child hand; no extra or adult hand.",
    "S8-C2": "The raised hand must be the girl's small child hand (yellow sleeve) stopping in mid-air while the boy watches; no extra or adult hand.",
    "S10-C2": "The waving hands must be the children's small hands (girl and boy); no adult hand and no extra hand.",
    "S12-C1": "The open palms holding the drop must be the girl's small child hands with yellow sleeves; no adult hands.",
    "S12-C3": "The foreground palm holding the drop must be the girl's small child hand with a yellow sleeve, not an adult hand; the girl, boy and dragon stand behind.",
}

# Cuts that focus on the rainbow water drop.
DROP_CUTS = {"S11-C2", "S12-C1", "S12-C2", "S12-C3"}

# Cuts where the puddle reflection is a required motif.
PUDDLE_CUTS = {"S1-C1", "S1-C2", "S2-C1", "S2-C2", "S12-C3"}

# Cut-specific story beats that were previously missed by the VLM/scan.
EXTRA_REQUIRED = {
    "S2-C2": "the tail of the whale crossing the puddle's sky reflection and breaking it into ripples",
    "S4-C2": "the two tiny children (girl and boy) far below the whale",
    "S5-C1": "the gigantic pale-rainbow whale visible in the bright sky above the climbing children",
    "S6-C2": "the small teal dragon flying beside the whale while the girl and boy run far below",
    "S6-C3": "the tail of the whale visible in the bright sky behind the three",
    "S11-C2": "the faint distant pale-rainbow whale/glow in the high summer sky and one glowing light particle drifting down",
    "S12-C3": "the girl's small forearm/hand with a yellow sleeve (child proportions), the rainbow drop in the palm, and the girl, boy and dragon standing behind the puddle",
}

OUTFIT = {
    "girl": "a plain yellow dress with a white collar and a yellow hair ribbon, short brown bob",
    "boy": "a blue T-shirt, beige shorts and short black hair",
    "dragon": "a small teal/mint-green dragon with large pale-cyan wings",
    "whale": "a gigantic rounded pale-rainbow whale (soft translucent watercolor wash, single tail fluke, pectoral fins, small calm eye)",
}

OUTFIT_QUESTION = {
    "girl": "Is the girl in this frame wearing a yellow dress and a yellow hair ribbon (short brown bob)? Ignore details too small to see in this frame.",
    "boy": "Is the boy in this frame wearing a blue T-shirt and beige shorts (short black hair)? Ignore details too small to see in this frame.",
    "dragon": "Is the dragon in this frame teal/mint-green with large pale-cyan wings? Ignore details too small to see in this frame.",
    "whale": "Is the whale in this frame (any visible part: body, tail, fin or eye) rendered as a soft translucent pale-rainbow watercolor, not a solid glossy gradient?",
}

def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def parse_shot_list_rows() -> dict:
    """Parse SHOT_LIST.md table rows: cut -> scene/frames/action_ja/camera_ja/notes_ja."""
    rows = {}
    if not SHOT_LIST.exists():
        return rows
    for line in SHOT_LIST.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            continue
        parts = [p.strip() for p in line.strip().strip("|").split("|")]
        if len(parts) < 8 or parts[0] not in bp.CUT_IDS:
            continue
        rows[parts[0]] = {
            "scene": int(parts[1]),
            "frames": int(parts[2].replace("f", "")),
            "sec": parts[3],
            "action_ja": parts[4],
            "camera_ja": parts[5],
            "mode": parts[6],
            "notes_ja": parts[7],
        }
    return rows


def cut_refs(cid: str) -> list[str]:
    spec_path = PROJECT / "prompts" / "ref_variants" / f"{cid}.spec.json"
    if not spec_path.exists():
        spec_path = PROJECT / "prompts" / "probe" / f"{cid}.spec.json"
    if not spec_path.exists():
        return []
    spec = load_json(spec_path)
    return [str(p).split("film_r2v/", 1)[-1] for p in spec.get("images", [])]


def build_checklist(cid: str, row: dict | None) -> dict:
    spec = SCENES[cid]
    expected = list(bp.EXPECTED[cid])
    refs = cut_refs(cid)
    required = []
    for ch in expected:
        if ch == "girl":
            required.append("girl: brown bob, yellow hair ribbon, yellow dress")
        elif ch == "boy":
            required.append("boy: black hair, blue T-shirt, beige shorts")
        elif ch == "dragon":
            required.append("small teal dragon with pale-cyan wings")
        elif ch == "whale":
            required.append("gigantic pale-rainbow whale (any visible part: body, tail, fin or eye counts)")
    if cid in DROP_CUTS:
        required.append("clear rainbow-tinted teardrop water drop")
    if cid in PUDDLE_CUTS:
        required.append("shallow puddle reflecting the blue summer sky")
    if cid in EXTRA_REQUIRED:
        required.append(EXTRA_REQUIRED[cid])

    questions = {
        "script_fidelity": (
            f"Does this single frame read as the shot: {bp.PROBE_DESC[cid]}?"
        ),
        "ref_composition": (
            "Image 1 is the generated frame; Image 2 is the cut reference image "
            "(a loose composition reference). Does image 1 follow the main layout/composition "
            "of image 2 (same placement of the main elements, horizon and big shapes), "
            "allowing free watercolor reinterpretation?"
        ),
        "character_identity": {
            ch: (
                "Image 1 is the generated frame; Image 2 is the canonical character reference. "
                f"Is {bp.CHAR_DESC[ch]} visible in image 1 and consistent with image 2? "
                + ("Any visible part of the whale (body, tail, fin or eye) counts as visible, and the whale "
                   "may appear distant or small; judge the main design and colors. "
                   if ch == "whale" else
                   "The character may appear small or distant; ignore details too small to see in this "
                   "frame and judge the main design and colors. ")
                + "Ignore details too small to see in this frame."
            ) for ch in expected
        },
        "outfit": {ch: OUTFIT_QUESTION[ch] for ch in expected},
        "hand_ownership": HAND_CUTS.get(cid),
        "extra_character": (
            "Allowed characters in this film are ONLY: girl, boy, small teal dragon, "
            "gigantic pale-rainbow whale. Expected in this cut: "
            + ", ".join(expected)
            + ". Are ANY other characters visible in this frame (extra people, adults, "
              "extra children, animals, townsfolk, bystanders, background figures)? "
              "Answer yes if any extra character appears, otherwise no."
        ),
    }
    relation = RELATION_CUTS.get(cid)
    if relation:
        questions["role_binding"] = relation
        questions["duplicate_character"] = DUP_QUESTION
    if cid in ARM_CUTS:
        questions["arm_connection"] = ARM_CUTS[cid]
    expected_persons = sum(1 for ch in expected if ch in ("girl", "boy"))
    return {
        "cut": cid,
        "version": VERSION,
        "scene": row["scene"] if row else None,
        "frames": row["frames"] if row else None,
        "sec": row["sec"] if row else None,
        "action_ja": row["action_ja"] if row else "",
        "camera_ja": row["camera_ja"] if row else "",
        "notes_ja": row["notes_ja"] if row else "",
        "action_en": bp.PROBE_DESC[cid],
        "camera_en": spec["camera"],
        "focus_en": spec["focus"],
        "wide_en": spec["wide"],
        "alt_en": spec["alt"],
        "detail_en": spec["detail"],
        "expected_characters": expected,
        "allowed_characters": ALLOWED_CHARS,
        "required_elements": required,
        "drop_motif": cid in DROP_CUTS,
        "puddle_motif": cid in PUDDLE_CUTS,
        "outfit_rules": {ch: OUTFIT[ch] for ch in expected},
        "hand_check": cid in HAND_CUTS,
        "extra_check": True,
        "relations": {
            "role_binding": relation,
            "arm_connection": ARM_CUTS.get(cid),
            "duplicate_character": DUP_QUESTION if relation else None,
        },
        "refs": refs,
        "prompt_file": f"prompts/ref_variants/{cid}.txt",
        "vlm_questions": questions,
        "mech_expectations": {
            "characters": expected,
            "expected_person_count": expected_persons,
            "yellow_expected": "girl" in expected,
            "blue_expected": "boy" in expected,
            "composition_refs": refs,
        },
    }


def main() -> None:
    rows = parse_shot_list_rows()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    index = []
    for cid in bp.CUT_IDS:
        cl = build_checklist(cid, rows.get(cid))
        path = OUT_DIR / f"{cid}.json"
        save_json(path, cl)
        index.append({"cut": cid, "path": str(path.relative_to(PROJECT)), "scene": cl["scene"]})
    save_json(OUT_DIR / "index.json", {
        "version": VERSION,
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "cut_count": len(index),
        "cuts": index,
    })
    print(f"wrote {len(index)} cut checklists -> {OUT_DIR}")


if __name__ == "__main__":
    main()

