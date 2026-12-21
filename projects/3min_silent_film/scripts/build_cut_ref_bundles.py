#!/usr/bin/env python3
"""Build per-cut reference bundles (multiple refs per cut) and verify coverage.

Outputs:
  results/cut_ref_bundles.json
  qa/CUT_REF_BUNDLES.md

The bundle lists every reference image intended for a cut:
  style + cut ref_01 + cut ref_02 (if any) + common characters/backgrounds/props
  + cross-cut refs (action/group/dragon references from other cuts).
Each reference includes a SHA256 for reproducibility checks.
"""
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
ASSETS = os.path.join(PROJECT, "assets")
MANIFEST = os.path.join(PROJECT, "results", "cut_assets_manifest.json")
COMMON_AUDIT = os.path.join(PROJECT, "results", "common_assets_vlm_audit.json")
PROMPTS_ASSETS = os.path.join(PROJECT, "prompts", "assets.json")
OUT_JSON = os.path.join(PROJECT, "results", "cut_ref_bundles.json")
OUT_MD = os.path.join(PROJECT, "qa", "CUT_REF_BUNDLES.md")
STYLE_REF = "style/style_ref_water.png"

# Requirements derived from storyboard/SHOT_LIST.md (characters / backgrounds / props / action).
CUT_REQUIRED = {
    "S1-C1": {"chars": ["whale"], "bgs": ["bg1", "bg3"], "props": [], "actions": []},
    "S1-C2": {"chars": ["girl", "whale"], "bgs": ["bg1"], "props": [], "actions": ["eye_closeup"]},
    "S2-C1": {"chars": ["girl", "whale"], "bgs": ["bg1"], "props": [], "actions": ["reaching_water"]},
    "S2-C2": {"chars": ["girl", "whale"], "bgs": ["bg1"], "props": [], "actions": ["puddle_reflection", "whale_tail_visible"]},
    "S3-C1": {"chars": ["girl", "boy"], "bgs": ["bg1"], "props": [], "actions": ["boy_running"]},
    "S3-C2": {"chars": ["girl", "boy", "whale"], "bgs": ["bg1", "bg3"], "props": [], "actions": ["boy_pointing"]},
    "S4-C1": {"chars": ["girl", "boy", "whale"], "bgs": ["bg1"], "props": [], "actions": ["children_running"]},
    "S4-C2": {"chars": ["girl", "boy", "whale"], "bgs": ["bg3"], "props": [], "actions": []},
    "S5-C1": {"chars": ["girl", "boy"], "bgs": ["bg2"], "props": [], "actions": []},
    "S5-C2": {"chars": ["girl", "boy"], "bgs": ["bg2", "bg3"], "props": [], "actions": ["looking_up"]},
    "S6-C1": {"chars": ["girl", "boy", "dragon"], "bgs": ["bg2"], "props": [], "actions": ["dragon_peeking"]},
    "S6-C2": {"chars": ["girl", "boy", "dragon", "whale"], "bgs": ["bg3"], "props": [], "actions": []},
    "S6-C3": {"chars": ["girl", "boy", "dragon", "whale"], "bgs": ["bg2", "bg3"], "props": [], "actions": []},
    "S7-C1": {"chars": ["girl", "boy", "dragon"], "bgs": ["bg3"], "props": [], "actions": ["boy_pointing"]},
    "S7-C2": {"chars": ["girl", "boy", "dragon", "whale"], "bgs": ["bg3"], "props": [], "actions": []},
    "S8-C1": {"chars": ["girl", "boy", "dragon", "whale"], "bgs": ["bg2", "bg3"], "props": [], "actions": []},
    "S8-C2": {"chars": ["girl", "boy", "dragon", "whale"], "bgs": ["bg2", "bg3"], "props": [], "actions": ["hand_reaching", "girl_hand_forward"]},
    "S9-C1": {"chars": ["girl", "boy", "dragon", "whale"], "bgs": ["bg3"], "props": [], "actions": []},
    "S9-C2": {"chars": ["girl", "boy", "dragon", "whale"], "bgs": ["bg3"], "props": [], "actions": []},
    "S9-C3": {"chars": ["girl", "boy", "dragon", "whale"], "bgs": ["bg2", "bg3"], "props": [], "actions": ["dragon_on_ground"]},
    "S10-C1": {"chars": ["girl", "boy", "dragon", "whale"], "bgs": ["bg2", "bg3"], "props": [], "actions": []},
    "S10-C2": {"chars": ["girl", "boy", "dragon"], "bgs": ["bg2", "bg3"], "props": [], "actions": []},
    "S10-C3": {"chars": ["whale"], "bgs": ["bg3"], "props": [], "actions": []},
    "S11-C1": {"chars": ["girl", "boy", "dragon", "whale"], "bgs": ["bg2", "bg3"], "props": [], "actions": []},
    "S11-C2": {"chars": ["girl", "boy", "dragon"], "bgs": ["bg3"], "props": ["prop1"], "actions": []},
    "S12-C1": {"chars": ["girl", "boy", "dragon"], "bgs": ["bg2"], "props": ["prop1"], "actions": ["single_drop", "hand_child", "drop_rainbow"]},
    "S12-C2": {"chars": ["girl", "boy", "dragon"], "bgs": ["bg2", "bg3"], "props": ["prop1"], "actions": []},
    "S12-C3": {"chars": ["girl", "boy", "dragon"], "bgs": ["bg1", "bg2"], "props": ["prop1"], "actions": ["single_drop", "hand_child", "drop_rainbow"]},
}

CHAR_PATH = {
    "characters/c01_girl_watercolor.png": "girl",
    "characters/c02_boy_watercolor.png": "boy",
    "characters/c10_dragon_watercolor.png": "dragon",
    "characters/whale_main.png": "whale",
}
BG_PATH = {
    "backgrounds/bg1_waterside_puddle.png": "bg1",
    "backgrounds/bg2_hilltop.png": "bg2",
    "backgrounds/bg3_sky_cumulonimbus.png": "bg3",
}
PROP_PATH = {
    "props/prop1_rainbow_drop.png": "prop1",
}
def rel_asset(path):
    p = path.replace("\\", "/")
    if "/assets/" in p:
        p = p.split("/assets/", 1)[1]
    elif p.startswith("assets/"):
        p = p[len("assets/"):]
    return p


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def role_of(rel, cid):
    if rel == STYLE_REF:
        return "style"
    if rel.startswith("cuts/"):
        other = rel.split("/")[1]
        fname = rel.split("/")[-1]
        if other == cid:
            return "cut_main" if fname == "ref_01.png" else "cut_extra"
        return "cross_ref"
    if rel in CHAR_PATH:
        return "character:" + CHAR_PATH[rel]
    if rel in BG_PATH:
        return "background:" + BG_PATH[rel]
    if rel in PROP_PATH:
        return "prop:" + PROP_PATH[rel]
    return "other"


def is_positive(v):
    s = str(v).strip().lower()
    return bool(s) and not s.startswith("no") and s not in ("false", "n/a")


def main():
    m = json.load(open(MANIFEST, encoding="utf-8"))
    cuts = {r["id"]: r for r in m["cuts"]}
    extras = {}
    audit_by_rel = {}
    seed_by_rel = {}
    for r in m["cuts"]:
        rel = rel_asset(r["path"])
        audit_by_rel[rel] = r.get("char_audit", {})
        seed_by_rel[rel] = r.get("seed")
    for r in m.get("extra_assets", []):
        rel = rel_asset(r["path"])
        audit_by_rel[rel] = r.get("char_audit", {})
        seed_by_rel[rel] = r.get("seed")
        extras.setdefault(r["id"], []).append(r)
    common_audit = {}
    if os.path.exists(COMMON_AUDIT):
        common_audit = json.load(open(COMMON_AUDIT, encoding="utf-8"))
        for rel, aud in common_audit.items():
            audit_by_rel[rel] = aud
    if os.path.exists(PROMPTS_ASSETS):
        pa = json.load(open(PROMPTS_ASSETS, encoding="utf-8"))
        for x in pa.get("assets", []):
            if x.get("filename") is not None:
                seed_by_rel[rel_asset(x["filename"])] = x.get("seed")

    role_order = {"style": 0, "cut_main": 1, "cut_extra": 2, "character": 3, "background": 4, "prop": 5, "cross_ref": 6}
    bundles = []
    md_rows = []
    for cid, req in CUT_REQUIRED.items():
        cand = [STYLE_REF, f"cuts/{cid}/ref_01.png"]
        if extras.get(cid):
            for r in extras[cid]:
                cand.append(rel_asset(r["path"]))
        main_r = cuts.get(cid, {})
        cand += [rel_asset(x) for x in main_r.get("supplement_refs", [])]
        for r in extras.get(cid, []):
            cand += [rel_asset(x) for x in r.get("supplement_refs", [])]
        seen = set()
        ordered = []
        for rel in cand:
            if rel in seen:
                continue
            seen.add(rel)
            ordered.append(rel)
        ordered.sort(key=lambda x: (role_order.get(role_of(x, cid).split(":")[0], 9), x))

        refs = []
        chars_found, bgs_found, props_found, actions_found = set(), set(), set(), set()
        for rel in ordered:
            abspath = os.path.join(ASSETS, rel)
            role = role_of(rel, cid)
            entry = {
                "rel": rel,
                "path": "assets/" + rel,
                "role": role,
                "exists": os.path.exists(abspath),
                "sha256": sha256(abspath) if os.path.exists(abspath) else None,
                "seed": seed_by_rel.get(rel),
            }
            refs.append(entry)
            if rel in CHAR_PATH:
                chars_found.add(CHAR_PATH[rel])
            if rel in BG_PATH:
                bgs_found.add(BG_PATH[rel])
            if rel in PROP_PATH:
                props_found.add(PROP_PATH[rel])
            for k, v in audit_by_rel.get(rel, {}).items():
                if is_positive(v):
                    actions_found.add(k)
                if k in ("girl", "boy", "dragon", "whale") and str(v).strip().lower().startswith("yes"):
                    chars_found.add(k)
        chars_found |= {c for c in ("girl", "boy", "dragon", "whale") if any(f"character:{c}" == e["role"] for e in refs)}
        missing = {
            "characters": sorted(set(req["chars"]) - chars_found),
            "backgrounds": sorted(set(req["bgs"]) - bgs_found),
            "props": sorted(set(req["props"]) - props_found),
            "actions": sorted(set(req["actions"]) - actions_found),
            "files": [e["rel"] for e in refs if not e["exists"]],
        }
        has_missing = any(missing.values())
        bundles.append({
            "cut": cid,
            "required": req,
            "coverage": {
                "characters": sorted(chars_found),
                "backgrounds": sorted(bgs_found),
                "props": sorted(props_found),
                "actions": sorted(actions_found),
            },
            "missing": missing,
            "status": "review" if has_missing else "pass",
            "refs": refs,
        })
        missing_bits = []
        for k in ("characters", "backgrounds", "props", "actions", "files"):
            if missing[k]:
                missing_bits.append(f"{k}:{','.join(missing[k])}")
        md_rows.append(
            f"| {cid} | {len(refs)} | {('review' if has_missing else 'pass')} | "
            f"{', '.join(req['chars']) or '—'} | {', '.join(req['bgs']) or '—'} | "
            f"{', '.join(req['props']) or '—'} | {', '.join(req['actions']) or '—'} | "
            f"{'; '.join(missing_bits) or '—'} |"
        )

    payload = {
        "date": "2026-12-21",
        "cut_count": len(bundles),
        "status_counts": {
            "pass": sum(1 for b in bundles if b["status"] == "pass"),
            "review": sum(1 for b in bundles if b["status"] == "review"),
        },
        "usage": "atmosphere_reference",
        "usage_note": "Cut reference assets are for atmosphere, character, and composition guidance; they are NOT mandatory first frames. Film generation defaults to P2 prompt-only. Image conditioning, if used, should be R2V/ControlNet reference use; I2V/FL2VA first/last-frame use is limited to S1-C1 and S12-C1 (test only).",
        "note": "Multiple references per cut are allowed. Refs include style, cut ref_01/ref_02, common characters/backgrounds/props, and cross-cut action/group refs. SHA256 is recorded for reproducibility checks.",
        "bundles": bundles,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    L = []
    L.append("# カット別参照バンドル（複数参照）")
    L.append("")
    L.append("- 最終更新: 2026-12-21")
    L.append(f"- 対象: {len(bundles)}カット / pass {payload['status_counts']['pass']}・review {payload['status_counts']['review']}")
    L.append("- 方針: 1カットに複数枚の参照画像を使用可。`ref_01`（カット主参照）＋`ref_02`（追加）＋共通キャラ/背景/小物＋カット間参照（動作・集合・ドラゴン等）を束ねる。")
    L.append("- **用途**: **雰囲気・キャラクター・構図の参照用**。動画の開始画像として固定しない。基本は `P2`（prompt-only）、画像条件付け時も R2V / ControlNet 等の参照。I2V/FL2VA の開始・終了フレーム用途は S1-C1 / S12-C1 のみ必要時検討（要テスト）。")
    L.append("- 定義: `scripts/build_cut_ref_bundles.py`、要件は `storyboard/SHOT_LIST.md` 由来")
    L.append("- 出力: `results/cut_ref_bundles.json`（SHA256・seed・ロール・不足検査を含む）")
    L.append("- 再現性: 各カット参照の seed / prompt / negative は `results/cut_assets_manifest.json`、共通素材は `prompts/assets.json`、生成スクリプトは `scripts/make_cut_assets.py` / `scripts/make_assets.py`。")
    L.append("- 再現性検証（2026-12-21）: S8-C2/ref_02 を seed=44013・同一プロンプトで再生成。SHA256は一致しないが画素差分は MAE 0.82/255（RMS 1.7/255）で知覚上同一（`results/reproducibility_check.json`）。XPU推論はビット完全一致を保証しないため、SHA256は同一性確認、再現は seed/prompt/スクリプトで担保する。")
    L.append("- 年齢チェック（2026-12-21）: Qwen3-VLで全48枚を確認。children 25・child 1・not applicable 22、teenagers/adults 0。S10-C1/ref_01 は boy 14-16 推定のため ref_02（boy 6-8）を併用（`results/age_check_qwen3vl.json` / `results/age_class_qwen3vl.json`）。")
    L.append("- 過去生成の再評価（2026-12-21）: `/tmp/cuts_before_*` を含む94候補をQwen3-VLで評価し、5件を再採用（S2-C1主参照、S3-C1追加、S4-C1追加、S9-C2主参照、S12-C1追加）。詳細 `qa/REF_CANDIDATE_RANKING.md` / `qa/HISTORY_SELECTION.md`。")
    L.append("")
    L.append("## カバレッジ一覧")
    L.append("")
    L.append("| Cut | Refs | 判定 | 必須キャラ | 必須背景 | 必須小物 | 必須アクション | 不足 |")
    L.append("|---|---:|---|---|---|---|---|---|")
    L.extend(md_rows)
    L.append("")
    L.append("## 共通素材監査（Qwen3-VL-4B-Instruct）")
    L.append("")
    for rel, aud in common_audit.items():
        bits = ", ".join(f"{k}={str(v).strip().rstrip('.')}" for k, v in aud.items())
        L.append(f"- `assets/{rel}`: {bits}")
    L.append("")
    L.append("## カット別参照リスト")
    L.append("")
    for b in bundles:
        L.append(f"### {b['cut']}（{b['status']}・{len(b['refs'])}枚）")
        L.append("")
        for e in b["refs"]:
            seed = f" seed={e['seed']}" if e.get("seed") is not None else ""
            sha = e["sha256"][:12] if e.get("sha256") else "missing"
            L.append(f"- `{e['path']}` — {e['role']}{seed} (sha256:{sha}…)")
        L.append("")
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT_JSON)
    print("wrote", OUT_MD)
    print(json.dumps(payload["status_counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()
