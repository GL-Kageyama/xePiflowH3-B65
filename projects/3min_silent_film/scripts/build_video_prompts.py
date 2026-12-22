#!/usr/bin/env python3
"""Build shared prompt library and Stage-1 probe prompts/specs/manifest.

Outputs:
  prompts/shared/                     shared style/character/sound/motion/camera
  prompts/probe/<Cut>.txt             R2V probe prompt (22f asset conformance)
  prompts/probe/<Cut>.spec.json       R2V reference spec
  results/probe_manifest.json         cut metadata / cond name / output path
  $XEPI_ROOT/ComfyUI/input/film_r2v/  synced asset copies for LoadImage

Stage-1 probe is a short (22f = 0.917s at 24fps; fallback 39f) asset
conformance check. It is not the full-action shot; it verifies that the
dedicated cut references (style, cut ref_01/ref_02, character identity,
background/prop) are reproduced in the generated watercolor video.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
BUNDLES = PROJECT / "results" / "cut_ref_bundles.json"
SHOT_LIST = PROJECT / "storyboard" / "SHOT_LIST.md"
INPUT_ASSETS = ROOT / "ComfyUI" / "input" / "film_r2v"
PROBE_DIR = PROJECT / "prompts" / "probe"
SHARED_DIR = PROJECT / "prompts" / "shared"
MANIFEST = PROJECT / "results" / "probe_manifest.json"
PROBE_FRAMES = 22
FPS = 24
WIDTH, HEIGHT = 864, 480
SEED_BASE = 7100

CUT_IDS = [
    "S1-C1", "S1-C2", "S2-C1", "S2-C2", "S3-C1", "S3-C2",
    "S4-C1", "S4-C2", "S5-C1", "S5-C2", "S6-C1", "S6-C2", "S6-C3",
    "S7-C1", "S7-C2", "S8-C1", "S8-C2", "S9-C1", "S9-C2", "S9-C3",
    "S10-C1", "S10-C2", "S10-C3", "S11-C1", "S11-C2",
    "S12-C1", "S12-C2", "S12-C3",
]

EXPECTED = {
    "S1-C1": ["whale"], "S1-C2": ["girl", "whale"],
    "S2-C1": ["girl", "whale"], "S2-C2": ["girl", "whale"],
    "S3-C1": ["girl", "boy"], "S3-C2": ["girl", "boy", "whale"],
    "S4-C1": ["girl", "boy", "whale"], "S4-C2": ["whale", "girl", "boy"],
    "S5-C1": ["girl", "boy", "whale"], "S5-C2": ["girl", "boy", "whale"],
    "S6-C1": ["dragon", "girl", "boy", "whale"],
    "S6-C2": ["dragon", "whale", "girl", "boy"],
    "S6-C3": ["dragon", "girl", "boy", "whale"],
    "S7-C1": ["dragon", "whale", "girl", "boy"],
    "S7-C2": ["dragon", "whale", "girl", "boy"],
    "S8-C1": ["girl", "boy", "dragon", "whale"],
    "S8-C2": ["girl", "boy", "dragon", "whale"],
    "S9-C1": ["whale", "girl", "boy", "dragon"],
    "S9-C2": ["whale", "dragon", "girl", "boy"],
    "S9-C3": ["whale", "girl", "boy", "dragon"],
    "S10-C1": ["whale", "girl", "boy", "dragon"],
    "S10-C2": ["girl", "boy", "dragon"],
    "S10-C3": ["whale", "girl", "boy", "dragon"],
    "S11-C1": ["girl", "boy", "dragon", "whale"],
    "S11-C2": ["girl", "boy", "dragon", "whale"],
    "S12-C1": ["girl", "boy", "dragon"],
    "S12-C2": ["girl", "boy", "dragon"],
    "S12-C3": ["girl", "boy", "dragon"],
}

CHAR_DESC = {
    "girl": "a 10-year-old girl with a short brown bob, a yellow hair ribbon, a yellow dress with a white collar, white socks and brown shoes",
    "boy": "a 10-year-old boy with short black hair, a blue T-shirt, beige shorts and sneakers",
    "dragon": "a small young teal dragon with mint-green scales, large pale-cyan wings, short horns, bright eyes, a compact body and a short tail",
    "whale": "a gigantic gentle whale with a rounded pale-rainbow iridescent body, a single tail fluke, two pectoral fins and a small calm eye",
}
CHAR_SUBJECT = {"girl": 1, "boy": 2, "dragon": 3, "whale": 4}
CHAR_ORDER = ["girl", "boy", "dragon", "whale"]
CHAR_ASSET = {
    "girl": "characters/c01_girl_watercolor.png",
    "boy": "characters/c02_boy_watercolor.png",
    "dragon": "characters/c10_dragon_watercolor.png",
    "whale": "characters/whale_main.png",
}
STYLE = (
    "Loose, wet traditional watercolor painting on textured white watercolor "
    "paper: generous wet-on-wet pigment bleeding, color running and blooming "
    "into unpainted white paper, soft dissolved silhouettes, uneven translucent "
    "washes, visible brush marks and water blooms; leave large areas of bare "
    "white paper and let edges bleed and fade instead of staying closed. "
    "Paint the gigantic pale-rainbow whale as a soft translucent watercolor "
    "wash whose rainbow pigments bleed and dissolve into the wet paper; never "
    "a solid glossy rainbow gradient, crisp vector outline, cel-shaded or 3D "
    "form. Keep the watercolor medium obvious even in close-ups. Avoid clean "
    "digital cel shading, hard outlines, 3D CG and photographic rendering."
)
# cut-specific refs are primary; common backgrounds/characters/props are weak
# (only prop1 for drop cuts is attached as a low-priority hint).
WEAK_PROP_REL = "props/prop1_rainbow_drop.png"
NO_EXTRA = (
    "Only the subjects explicitly listed for this shot may appear. Do not add "
    "extra people, children, townspeople, bystanders, animals, crowds or "
    "background figures; keep the setting free of any unnamed character."
)
SOUND = (
    "Gentle summer breeze, soft rustling grass, quiet water ripples and a "
    "distant calm town ambience; no voices and no dialogue."
)
MOTION = (
    "Gentle natural secondary motion: a summer breeze moves grass and hair, "
    "ribbons and clothes flutter softly, characters blink and breathe, water "
    "ripples and distant clouds drift."
)
PROBE_DESC = {
    "S1-C1": "Wide watercolor view of a shallow puddle on a quiet summer town path, reflecting blue sky and towering white cumulonimbus clouds. A gigantic pale-rainbow whale rises from the puddle with a splash of sparkling water and rainbow-tinted droplets.",
    "S1-C2": "Side-profile close-up of the girl with a short brown bob, yellow ribbon and yellow dress beside the waterside path. A tiny pale-rainbow whale flies in the bright blue summer sky at the upper left, and its light is reflected near her face.",
    "S2-C1": "Low-angle view across a shallow puddle reflecting blue sky and a hovering pale-rainbow whale. The girl crouches at the water's edge and reaches one hand toward the surface.",
    "S2-C2": "Close-up of the puddle surface reflecting blue sky and white clouds, with the tail of a gigantic pale-rainbow whale gliding through the reflection. The girl in a yellow dress stands at the right edge and looks toward the sky.",
    "S3-C1": "On a quiet summer waterside town street, the boy in a blue T-shirt runs up beside the girl in a yellow dress and stops; both look up toward the bright sky.",
    "S3-C2": "On the waterside path, the boy in a blue T-shirt points up at the sky while the girl in a yellow dress nods; a gigantic pale-rainbow whale drifts above the town.",
    "S4-C1": "Side-tracking view of the boy and girl running through a sunlit waterside town street; a gigantic pale-rainbow whale glides slowly overhead, with houses, poles and tree shade behind them.",
    "S4-C2": "Low-angle view of a gigantic pale-rainbow whale crossing in front of towering white cumulonimbus clouds; the two small children run along the path far below.",
    "S5-C1": "The boy and girl climb a narrow grassy hill path in summer wind, with tall grass, tree shade and the distant town and water below; a gigantic pale-rainbow whale glides overhead.",
    "S5-C2": "On the grassy hillside, the boy and girl stand in the lower foreground looking up; directly above them, a gigantic pale-rainbow whale fills the upper half of the bright summer sky, curving slowly between white cumulus clouds.",
    "S6-C1": "On a rocky hillside path, a small teal dragon with pale-cyan wings peeks out beside the girl in a yellow dress and the boy in a blue T-shirt; a gigantic pale-rainbow whale floats in the bright sky.",
    "S6-C2": "High in the summer sky, the small teal dragon flies beside a gigantic pale-rainbow whale; far below on the hill path, the girl and boy run beneath them.",
    "S6-C3": "The small teal dragon lands beside the girl and boy on a grassy hill; the three stand together with the tail of a gigantic pale-rainbow whale visible in the bright sky behind them.",
    "S7-C1": "A towering white cumulonimbus cloud blocks the path of a gigantic pale-rainbow whale; the small teal dragon pushes at the cloud with its nose and wings. Far below, the boy points at the cloud and the girl watches from the grassy hill.",
    "S7-C2": "The small teal dragon flaps its pale-cyan wings at the edge of the cloud; a gap opens and sunlight pours through as the gigantic pale-rainbow whale glides into the light, with the girl and boy on the hill below.",
    "S8-C1": "Seen from behind on a grassy hilltop, the girl with a yellow ribbon, the boy in a blue T-shirt and the small teal dragon stand in a row facing a gigantic pale-rainbow whale that arcs through the vast bright summer sky.",
    "S8-C2": "Close-up of the girl's hand reaching up toward the sky and stopping in mid-air; the boy in a blue T-shirt watches her hand, the small teal dragon tilts its head behind them, and the tail of a gigantic pale-rainbow whale rests high in the sky.",
    "S9-C1": "Low on the grassy hilltop, a gigantic pale-rainbow whale turns and rises into the high summer sky, its tail sweeping clouds apart; the girl, the boy and the small teal dragon watch from below and step back.",
    "S9-C2": "High in the bright sky, the gigantic pale-rainbow whale swims along a long arc with a faint rainbow trail; the small teal dragon lags behind while the girl and boy stand far below on the hillside.",
    "S9-C3": "Fixed wide view high in the sky: the pale-rainbow whale is small in the distance above the clouds; the girl and boy stand on the grassy hilltop while the small teal dragon lands on the grass.",
    "S10-C1": "Telephoto view centered on the sky: the gigantic pale-rainbow whale circles slowly, its tail drawing a ring of pale rainbow light; the girl, boy and small teal dragon wave from the hilltop below.",
    "S10-C2": "Medium view on the hilltop: the girl with a yellow ribbon waves softly and the boy in a blue T-shirt waves broadly, while the small teal dragon's pale-cyan wings flutter in the wind.",
    "S10-C3": "Close-up of the head of the gigantic gentle pale-rainbow whale, its calm eye bright; tiny figures of the girl, boy and dragon stand on the green hill below under the bright sky.",
    "S11-C1": "Wide view on the grassy hilltop: the girl, the boy and the small teal dragon stand still as the gigantic pale-rainbow whale grows smaller in the distant bright summer sky.",
    "S11-C2": "High summer sky with white clouds, a faint distant pale-rainbow glow of the whale, and one small glowing rainbow-tinted light particle drifting down; the girl, boy and small teal dragon watch from the hilltop.",
    "S12-C1": "Close-up of the open palms of the girl on the hilltop holding one clear teardrop-shaped rainbow-tinted water drop; the boy leans in to look and the small teal dragon tilts its head beside them.",
    "S12-C2": "Medium view of the girl on the hilltop looking at the rainbow water drop in her hands and then up at the sky with a small smile; the boy looks up beside her and the small teal dragon lifts its wings behind them.",
    "S12-C3": "Final view: in the foreground the open palm of the girl holds one clear rainbow-tinted water drop; beyond it a shallow puddle mirrors the blue summer sky, and the girl, boy and small teal dragon stand still behind it on the grassy hilltop.",
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def parse_shot_list() -> dict:
    frames = {}
    if not SHOT_LIST.exists():
        return frames
    for line in SHOT_LIST.read_text(encoding="utf-8").splitlines():
        parts = [p.strip() for p in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
        if len(parts) < 4 or parts[0] not in CUT_IDS:
            continue
        m = re.match(r"(\d+)f", parts[2])
        if m:
            frames[parts[0]] = {"scene": int(parts[1]), "frames": int(m.group(1))}
    return frames


def load_bundle_refs() -> dict:
    doc = load_json(BUNDLES)
    return {b["cut"]: b.get("refs", []) for b in doc.get("bundles", [])}


DROP_CUTS = {"S11-C2", "S12-C1", "S12-C2", "S12-C3"}


def select_probe_pictures(cut: str, refs: list[dict]) -> list[dict]:
    """Select images: dedicated cut refs are strong; common assets stay weak.

    Common backgrounds/characters/props made unrelated scenes/characters leak
    into a cut, so they are not used as principal image references. Only the
    drop prop is attached (low priority) for drop-focused cuts.
    """
    by_role = {}
    for r in refs:
        by_role.setdefault(r.get("role"), []).append(r)
    pics = []

    def add(kind: str, rel: str, char=None):
        if rel and all(p["rel"] != rel for p in pics) and len(pics) < 4:
            pics.append({"kind": kind, "rel": rel, "char": char})

    mains = by_role.get("cut_main", [])
    if not mains:
        raise SystemExit(f"{cut}: missing dedicated cut_main reference")
    add("cut_main", mains[0]["rel"])
    extras = by_role.get("cut_extra", [])
    if extras:
        add("cut_extra", extras[0]["rel"])
    # Weak prop hint only; do not add common characters/backgrounds.
    prop_refs = []
    for role in sorted(by_role):
        if str(role).startswith("prop:"):
            prop_refs.append(by_role[role][0]["rel"])
    if prop_refs:
        add("prop", prop_refs[0])
    elif cut in DROP_CUTS:
        add("prop", WEAK_PROP_REL)
    return pics


def build_probe_prompt(cut: str, pics: list[dict], body: str | None = None) -> str:
    for i, p in enumerate(pics, start=1):
        p["picture"] = i
    lines = []
    for p in pics:
        role, n = p["kind"], p["picture"]
        if role == "cut_main":
            lines.append(
                f"<Picture {n}> is a loose cut-specific visual reference for this shot: "
                "use it only as a light hint for the characters, pale summer palette, "
                "setting and watercolor mood. Do NOT copy or trace its exact composition, "
                "poses, outlines, framing or drawing; the shot description below takes "
                "priority, and everything should be reinterpreted freely in loose, bleeding watercolor."
            )
        elif role == "cut_extra":
            lines.append(
                f"<Picture {n}> is a loose secondary reference for pose and action hints "
                "only; do not copy its composition or drawing. Reinterpret the action freely."
            )
        elif role == "prop":
            lines.append(
                f"<Picture {n}> is only a weak low-priority prop hint for the pale rainbow-tinted "
                "water drop: keep its clear teardrop shape and soft rainbow refraction, but do "
                "not copy its background, composition or scale, and do not let it override the "
                "dedicated cut references."
            )
        elif role == "character":
            ch = p["char"]
            lines.append(
                f"<Picture {n}> is a weak secondary identity hint for <Subject "
                f"{CHAR_SUBJECT[ch]}>; use only as a low-priority hint for appearance/outfit."
            )
        elif role == "background":
            lines.append(
                f"<Picture {n}> is a weak secondary atmosphere hint only; do not copy its "
                "composition or override the dedicated cut references."
            )
    for ch in CHAR_ORDER:
        if ch in EXPECTED[cut]:
            lines.append(f"<Subject {CHAR_SUBJECT[ch]}> is {CHAR_DESC[ch]}.")
    summary = (
        "[loose bleeding watercolor + light cut references + weak prop hint + new "
        "animated content] Render all subjects in loose, wet traditional watercolor "
        "with generous wet-on-wet bleeding, pigment dissolving into bare white paper, "
        "soft faded edges and translucent washes. Use the cut reference pictures only "
        "as light hints for characters, pale palette and setting — never reproduce or "
        "copy the reference image; keep the shot description and the loose watercolor "
        "style primary. The giant whale is a soft translucent watercolor wash with "
        "pale rainbow pigments bleeding into wet paper, not a solid glossy gradient. "
        "Any prop picture is only a weak secondary hint. Only the listed subjects may "
        "appear; do not add extra people, children, townspeople, bystanders, animals or "
        "crowds. Animate the shot described below; do not simply copy a still image."
    )
    retention = []
    for p in pics:
        role, n = p["kind"], p["picture"]
        if role == "cut_main":
            retention.append(f"<Picture {n}>: loose reference only - light hints for characters, palette, setting and watercolor mood; do NOT copy composition/drawing; prompt takes priority.")
        elif role == "cut_extra":
            retention.append(f"<Picture {n}>: loose reference only - pose/action hint; do NOT copy composition/drawing; reinterpret freely.")
        elif role == "prop":
            retention.append(f"<Picture {n}>: reference - weak prop hint only: rainbow water-drop shape and refraction; do not copy its background/composition.")
        elif role == "character":
            ch = p["char"]
            retention.append(f"<Picture {n}>: weak hint - appearance/outfit of <Subject {CHAR_SUBJECT[ch]}>; low priority.")
        elif role == "background":
            retention.append(f"<Picture {n}>: weak hint - atmosphere only; low priority.")
    for ch in CHAR_ORDER:
        if ch in EXPECTED[cut]:
            retention.append(f"<Subject {CHAR_SUBJECT[ch]}>: new - animated appearance in this cut.")
    return "\n".join([
        "Styl3_transf3r.",
        "subject_definitions:",
        *lines,
        "",
        "summary:",
        summary,
        "",
        "retention_analysis:",
        *retention,
        "",
        "detailed_description:",
        STYLE,
        NO_EXTRA,
        f"[Shot 1] {body if body is not None else PROBE_DESC[cut]} {MOTION}",
        "",
        f"overall_soundscape: {SOUND}",
        "",
        "non_diegetic_music: None.",
    ])


def write_shared() -> None:
    SHARED_DIR.mkdir(parents=True, exist_ok=True)
    (SHARED_DIR / "style_water.txt").write_text(STYLE + "\n", encoding="utf-8")
    (SHARED_DIR / "sound.txt").write_text(SOUND + "\n", encoding="utf-8")
    (SHARED_DIR / "motion_secondary.txt").write_text(MOTION + "\n", encoding="utf-8")
    (SHARED_DIR / "camera.txt").write_text(
        "Camera options: fixed wide, slow pan, tilt up, gentle push-in, side tracking.\n",
        encoding="utf-8",
    )
    save_json(SHARED_DIR / "characters.json", {
        "characters": {
            ch: {"h3": CHAR_DESC[ch], "asset": CHAR_ASSET[ch]} for ch in CHAR_ORDER
        }
    })


def sync_assets() -> None:
    """Copy project assets into ComfyUI input as real files (symlink is rejected)."""
    INPUT_ASSETS.mkdir(parents=True, exist_ok=True)
    for sub in ("style", "cuts", "characters", "backgrounds", "props"):
        src = PROJECT / "assets" / sub
        if not src.exists():
            continue
        dst = INPUT_ASSETS / sub
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)


def main() -> None:
    shot_info = parse_shot_list()
    refs_map = load_bundle_refs()
    PROBE_DIR.mkdir(parents=True, exist_ok=True)
    write_shared()
    sync_assets()
    cuts = []
    for idx, cid in enumerate(CUT_IDS, start=1):
        if cid not in shot_info:
            raise SystemExit(f"missing shot list entry for {cid}")
        refs = refs_map.get(cid, [])
        pics = select_probe_pictures(cid, refs)
        prompt = build_probe_prompt(cid, pics)
        prompt_path = PROBE_DIR / f"{cid}.txt"
        prompt_path.write_text(prompt, encoding="utf-8")
        spec_path = PROBE_DIR / f"{cid}.spec.json"
        spec = {
            "prompt_file": f"prompts/probe/{cid}.txt",
            "width": WIDTH,
            "height": HEIGHT,
            "length": PROBE_FRAMES,
            "ref_image_size": "match",
            "images": [f"film_r2v/{p['rel']}" for p in pics],
            "name": f"probe_{cid}",
            "guides": [],
        }
        save_json(spec_path, spec)
        cuts.append({
            "id": cid,
            "scene": shot_info[cid]["scene"],
            "frames": PROBE_FRAMES,
            "seed": SEED_BASE + idx,
            "width": WIDTH,
            "height": HEIGHT,
            "fps": FPS,
            "prompt_file": f"prompts/probe/{cid}.txt",
            "spec_file": f"prompts/probe/{cid}.spec.json",
            "cond_name": f"probe_{cid}",
            "cond_cache": f"$XEPI_ROOT/cond_r2v/probe_{cid}.pt",
            "output_prefix": f"pih3/film_probe/{cid}",
            "output": f"$XEPI_ROOT/ComfyUI/output/pih3/film_probe/{cid}_00001_.mp4",
            "hdd_output_rel": f"ComfyUI/output/pih3/film_probe/{cid}_00001_.mp4",
            "expected_chars": EXPECTED[cid],
            "pictures": [
                {"picture": p["picture"], "kind": p["kind"], "rel": p["rel"],
                 "char": p.get("char")}
                for p in pics
            ],
        })
    manifest = {
        "project": "3min_silent_film",
        "stage": "probe_asset_conformance",
        "generation_mode": "R2V_ref2va_turbo4step_probe",
        "frames_per_cut": PROBE_FRAMES,
        "duration_sec_per_cut": round(PROBE_FRAMES / FPS, 4),
        "model": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
        "lora": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
        "lora_strength": 1.0,
        "steps": 4,
        "sampler": "res_multistep",
        "scheduler": "simple",
        "cut_count": len(cuts),
        "frames_total": PROBE_FRAMES * len(cuts),
        "note": "Stage-1 asset conformance probe: short 22f (0.917s) R2V with dedicated cut references.",
        "style_sentence": STYLE,
        "cuts": cuts,
    }
    save_json(MANIFEST, manifest)
    status_path = PROJECT / "results" / "cut_status.json"
    if not status_path.exists():
        save_json(status_path, {
            "stage": "probe",
            "date": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
            "cuts": [
                {"id": c["id"], "probe": {"status": "pending", "approved": None},
                 "full": {"status": "pending"}, "scores": {}, "notes": []}
                for c in cuts
            ],
        })
    print(f"wrote shared prompts to {SHARED_DIR}")
    print(f"wrote {len(cuts)} probe prompts/specs to {PROBE_DIR}")
    print(f"wrote {MANIFEST}")
    print(f"wrote {status_path}")


if __name__ == "__main__":
    main()




