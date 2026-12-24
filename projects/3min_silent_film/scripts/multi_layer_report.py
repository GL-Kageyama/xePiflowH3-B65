#!/usr/bin/env python3
"""Aggregate the multi-layer inspection results into one JSON and a Markdown report.

Layers:
  Tier 0  : results/<stage>_metrics.json            (ffprobe / motion / style)
  Tier 1  : results/<stage>_vlm_audit.json          (4B frame-sheet audit)
  Layer 2 : results/<stage>_mech_checks.json        (CLIP/DINO, colour, composition, detectors)
  Layer 2 : results/<stage>_frame_vlm.json          (per-frame single-question VLM)

No layer is a final pass/fail gate: 'attention' lists items for human review.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]


def load(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def by_id(doc, key="cuts"):
    if not doc:
        return {}
    return {r.get("id"): r for r in doc.get(key, []) if r.get("id")}


def summarize_frame_vlm(rec) -> dict:
    if not rec or not rec.get("ok"):
        return {}
    out = {"flags": [], "items": {}}
    groups = {"script_fidelity": [], "ref_composition": [], "character_identity": [],
              "outfit": [], "hand_ownership": [], "extra_character": []}
    for qid, sm in (rec.get("summary") or {}).items():
        groups.setdefault(qid.split(":", 1)[0], []).append(sm)
        if not sm.get("ok"):
            out["flags"].append(f"{qid}({sm.get('yes', 0)}/{sm.get('total', 0)})")
    for base, items in groups.items():
        if not items:
            continue
        total = sum(i["total"] for i in items)
        if base == "extra_character":
            out["items"][base] = f"{sum(i.get('no', 0) for i in items)}/{total} clean"
        else:
            out["items"][base] = f"{sum(i.get('yes', 0) for i in items)}/{total}"
    return out


def consistency_flags(rec) -> list[str]:
    """Cross-question contradictions in the item (8B) layer."""
    sm = (rec or {}).get("summary") or {}
    out = []
    hand = sm.get("hand_ownership")
    rb = sm.get("role_binding")
    if hand and rb:
        if rb.get("ok") and not hand.get("ok"):
            out.append("hand_ownership=no/role_binding=yes")
        if not rb.get("ok"):
            out.append("role_binding=no")
    dup = sm.get("duplicate_character")
    if dup and not dup.get("ok"):
        out.append("duplicate_character=yes")
    arm = sm.get("arm_connection")
    if arm and not arm.get("ok"):
        out.append("arm_connection=no")
    if rb and arm and rb.get("ok") and not arm.get("ok"):
        out.append("arm_connection=no/role_binding=yes")
    return out


def mech_summary(rec) -> dict:
    if not rec or not rec.get("ok"):
        return {}
    ident = {}
    for kind, data in (rec.get("embeddings") or {}).items():
        for ch, m in (data.get("character_identity") or {}).items():
            ident.setdefault(ch, {})[kind] = m.get("cos_max")
    det = rec.get("detectors") or {}
    return {
        "flags": list(rec.get("flags") or []),
        "composition": rec.get("composition") or {},
        "outfit_color": rec.get("outfit_color") or {},
        "identity_cos_max": ident,
        "detector_max": {k: (v or {}).get("max") for k, v in det.items()},
    }

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="ref_variants")
    ap.add_argument("--manifest", default="results/ref_variants_manifest.json")
    ap.add_argument("--metrics", default="")
    ap.add_argument("--mech", default="")
    ap.add_argument("--frame-vlm", default="")
    ap.add_argument("--item-vlm-8b", default="")
    ap.add_argument("--sheet-vlm", default="")
    ap.add_argument("--artimuse", default="")
    ap.add_argument("--selection", default="results/ref_variants_selection.json")
    ap.add_argument("--out", default="")
    ap.add_argument("--md", default="qa/MULTILAYER_REVIEW.md")
    args = ap.parse_args()

    manifest = load(PROJECT / args.manifest, {"cuts": []})
    metrics = by_id(load(PROJECT / (args.metrics or f"results/{args.stage}_metrics.json")))
    mech = by_id(load(PROJECT / (args.mech or f"results/{args.stage}_mech_checks.json")))
    fvlm_doc = load(PROJECT / (args.frame_vlm or f"results/{args.stage}_frame_vlm.json"), {})
    fvlm = by_id(fvlm_doc)
    item_doc = load(PROJECT / (args.item_vlm_8b or f"results/{args.stage}_frame_vlm_8b.json"), {})
    item = by_id(item_doc)
    item_fallback = False
    if not item:
        # 8B item layer not run yet -> fall back to the 4B frame results (screen only).
        item_doc, item, item_fallback = fvlm_doc, fvlm, True
    sheet = by_id(load(PROJECT / (args.sheet_vlm or f"results/{args.stage}_vlm_audit.json")))
    art_doc = load(PROJECT / (args.artimuse or f"results/{args.stage}_artimuse.json"), {})
    art = by_id(art_doc)
    selection = load(PROJECT / args.selection, {"cuts": []})
    selected = {c["id"]: c for c in selection.get("cuts", [])}

    rows = []
    for cut in manifest.get("cuts", []):
        cid = cut["id"]
        base = cut.get("base_cut") or cid
        m = metrics.get(cid) or {}
        me = mech.get(cid) or {}
        fv = summarize_frame_vlm(fvlm.get(cid))
        iv = summarize_frame_vlm(item.get(cid))
        sv = (sheet.get(cid) or {}).get("vlm") or {}
        attention = []
        if m and not m.get("ok"):
            attention.append("tier0:" + ",".join(m.get("errors") or ["fail"]))
        if sv:
            v = sv.get("verdict")
            scores = [sv.get(k) for k in ("style_match", "asset_vibe_match", "watercolor_consistency",
                                          "character_consistency", "character_presence", "composition_match",
                                          "script_alignment", "motion_appeal", "within_shot_consistency",
                                          "content_validity") if isinstance(sv.get(k), int)]
            if v and v != "pass":
                attention.append(f"sheet_vlm:{v}")
            if scores and min(scores) < 4:
                attention.append(f"sheet_vlm:min{min(scores)}")
        # Layer 1 (品物の検品): Qwen3-VL-8B per-frame items drive attention.
        attention += [f"item_vlm:{q}" for q in iv.get("flags", [])]
        cons = consistency_flags(item.get(cid))
        attention += [f"vlm_consistency:{q}" for q in cons]
        attention += [f"mech:{q}" for q in (me.get("flags") or [])]
        ar = art.get(cid) or {}
        rows.append({
            "id": cid, "base_cut": base, "seed": cut.get("seed"),
            "selected": bool(selected.get(base, {}).get("selected_candidate") == cid),
            "tier0_ok": m.get("ok") if m else None,
            "sheet_vlm": {"verdict": sv.get("verdict"), "issues": sv.get("issues")} if sv else None,
            "item_vlm": iv, "screen_vlm": fv, "mech": mech_summary(me),
            "vlm_consistency": cons, "attention": attention,
            "artimuse": ({"score_mean": ar.get("score_mean"), "score_max": ar.get("score_max"),
                          "frames": [f.get("score") for f in ar.get("frames", [])]}
                         if ar.get("ok") else None),
        })

    report = {
        "stage": args.stage, "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "layers": {"metrics": bool(metrics), "mech": bool(mech), "screen_vlm_4b": bool(fvlm),
                   "item_vlm_8b": (not item_fallback) and bool(item),
                   "sheet_vlm": bool(sheet), "artimuse": bool(art)},
        "two_layers": {
            "item_inspection": "Qwen3-VL-8B-Instruct (per-frame 1Q) + mechanical checks",
            "aesthetic_inspection": "ArtiMuse-8B (0-100 score + 8 attributes)",
            "screening_only": "Qwen3-VL-4B-Instruct (sheet + per-frame screening)",
        },
        "frame_vlm_model": fvlm_doc.get("model_id"),
        "item_vlm_model": item_doc.get("model_id"),
        "item_vlm_fallback_to_4b": item_fallback,
        "artimuse_model": art_doc.get("model_id"),
        "note": "'attention' lists signals for human review; it is not an automatic fail.",
        "count": len(rows),
        "attention_count": sum(1 for r in rows if r["attention"]),
        "candidates": rows,
    }
    out_path = PROJECT / (args.out or f"results/{args.stage}_multilayer.json")
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    sel_rows = [r for r in rows if r["selected"]] or rows
    lines = [
        f"# 多層検品レポート（{args.stage}）", "",
        f"- 生成日: {report['date']}",
        f"- 対象: {report['count']}候補 / attentionあり {report['attention_count']}候補",
        "## 2層の検品層", "",
        f"- ① **品物の検品層**: `{report.get('item_vlm_model')}`（原寸1問1答: script_fidelity / ref_composition / "
        "character_identity / outfit / hand_ownership / extra_character）＋機械検証（CLIP/DINOv2・構図・衣装色・検出器）",
        f"- ② **美的感覚の検品層**: `{report.get('artimuse_model')}`（美学スコア0–100＋8属性講評）",
        f"- 補助スクリーニング（合否に使わない）: シートVLM(4B)={report['layers']['sheet_vlm']} / "
        f"フレームVLM(4B)={report['layers']['screen_vlm_4b']} / Tier0={report['layers']['metrics']}",
        f"- 品物8Bが未実行のため4Bで代替: {report['item_vlm_fallback_to_4b']}",
        "- 注意: 4Bはスクリーニングのみ。品物検品のattentionは8Bフレーム検品＋機械検証＋シート/ Tier0 の信号。"
        "美的感覚スコアは相対比較・人間ゲートの補助で、自動合否には使わない。",
        "", "## 選好候補一覧" if any(r["selected"] for r in rows) else "## 候補一覧", "",
        "| Cut | 候補 | Tier0 | シートVLM(4B) | 品物:script | refcomp | identity | outfit | hand | extra "
        "| 美的ArtiMuse | 機械検証flags | 4Bscreen | attention(品物+機械) |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in sel_rows:
        ivi = (r["item_vlm"] or {}).get("items", {})
        fvi = (r["screen_vlm"] or {}).get("items", {})
        mf = r["mech"].get("flags", []) if r["mech"] else []
        ar = r.get("artimuse") or {}
        ar_txt = (f"{ar.get('score_mean')} (max {ar.get('score_max')})" if ar else "-")
        sflags = (r["screen_vlm"] or {}).get("flags") or []
        lines.append("| " + " | ".join([
            r["base_cut"], r["id"], "OK" if r["tier0_ok"] else str(r["tier0_ok"]),
            (r["sheet_vlm"] or {}).get("verdict") or "-",
            ivi.get("script_fidelity", "-"), ivi.get("ref_composition", "-"),
            ivi.get("character_identity", "-"), ivi.get("outfit", "-"),
            ivi.get("hand_ownership", "-"), ivi.get("extra_character", "-"),
            ar_txt,
            ", ".join(mf) if mf else "-",
            str(len(sflags)) if sflags else "-",
            ", ".join(r["attention"]) if r["attention"] else "-",
        ]) + " |")
    att = [r for r in rows if r["attention"]]
    if att:
        lines += ["", "## attention の詳細", ""]
        for r in att:
            lines.append(f"- `{r['id']}`: " + "; ".join(r["attention"]))
    md_path = PROJECT / args.md
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out_path}")
    print(f"wrote {md_path}")
    print(f"attention={report['attention_count']}/{report['count']}")


if __name__ == "__main__":
    main()

