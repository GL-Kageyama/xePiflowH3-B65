#!/usr/bin/env python3
"""Rank Stage-2 (full-length) candidates per cut and propose a selection.

Inputs (produced by the standard inspection layers):
  results/<stage>_metrics.json        Tier 0 (ffprobe / motion / style)
  results/<stage>_mech_checks.json    L2 mechanical checks
  results/<stage>_frame_vlm_8b.json   L1 Qwen3-VL-8B per-frame 1Q
  results/<stage>_artimuse.json       L3 ArtiMuse (optional, reference only)

Outputs:
  results/<stage>_selection.json      proposal (human approval required)
  results/<stage>_summary.json        compact per-candidate ranking
  qa/<STAGE>_PILOT_REVIEW.md          (only with --md)
  $XEPI_ROOT/verify_film/stages/<stage>/compare/<Cut>_candidates.jpg (--compare)

Ranking rule (efficiency-first, matches 6.4/6.5):
  1. Tier 0 must be OK (technical spec) -> otherwise ranked last.
  2. Hard/required 8B flags (script_fidelity, character_identity, outfit,
     hand_ownership, role_binding, duplicate_character, arm_connection,
     extra_character) sorted first; ref_composition is informational.
  3. Cross-question contradictions (hand_ownership=no / role_binding=yes etc.).
  4. mech flags count.
  5. ArtiMuse mean (tie-breaker only; never a gate).
Selection is a PROPOSAL: human approval is required before Stage 2 lock.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = HDD / "xepiflow"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"

STAGE = "stage2_pilot"
EXPECT_YES = {"script_fidelity", "ref_composition", "hand_ownership",
              "role_binding", "arm_connection"}
EXPECT_NO = {"extra_character", "duplicate_character"}


def load(path: Path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def expected_answer(qid: str) -> str:
    return "no" if qid.split(":", 1)[0] in EXPECT_NO else "yes"


def consistency(r: dict) -> list[str]:
    sm = (r or {}).get("summary") or {}
    out = []
    hand, rb = sm.get("hand_ownership"), sm.get("role_binding")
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


def evaluate(cid: str, vrec: dict, metric: dict, mech: dict, art: dict,
             replica_flags: list[str] | None = None) -> dict:
    flags, counts = set(), {}
    for fr in vrec.get("frames", []):
        for qid, it in fr["items"].items():
            ans = it.get("answer")
            counts.setdefault(qid, {"yes": 0, "no": 0, "total": 0})
            counts[qid]["total"] += 1
            if ans in ("yes", "no"):
                counts[qid][ans] += 1
            if ans != expected_answer(qid):
                flags.add(qid)
    nonref = sorted(set(f for f in flags if f != "ref_composition") | set(replica_flags or []))
    cons = consistency(vrec)
    af = (art or {}).get("frames") or []
    art_avg = round(sum(f.get("score", 0) for f in af) / len(af), 2) if af else None
    rank_key = (
        0 if metric.get("ok") else 1,
        len(nonref), len(cons), len(mech.get("flags") or []), -(art_avg or 0.0),
    )
    return {
        "id": cid, "tier0_ok": metric.get("ok"), "tier0_errors": metric.get("errors") or [],
        "flags": sorted(flags), "nonref_flags": nonref, "consistency": cons,
        "yes_counts": {k: f"{v['yes']}/{v['total']}" for k, v in sorted(counts.items())},
        "mech_flags": mech.get("flags") or [], "artimuse_avg": art_avg,
        "rank_key": list(rank_key),
    }


def make_compare_sheet(rows: list[dict], refs: list[Path], out: Path, action_ja: str) -> None:
    """Stack the 6-frame grids of a cut's candidates with labels + references."""
    frames_root = ROOT / "verify_film" / "stages" / STAGE / "frames"
    fw, fh = 426, 240
    try:
        font_b = ImageFont.truetype(FONT, 18, index=0)
        font_s = ImageFont.truetype(FONT, 13, index=0)
    except Exception:
        font_b = font_s = ImageFont.load_default()
    head = 30
    block_h = 26 + fh * 2 + 6
    top = head + block_h * len(rows) + (26 + fh if refs else 0)
    canvas = Image.new("RGB", (fw * 3, top), (248, 245, 238))
    d = ImageDraw.Draw(canvas)
    d.text((8, 5), f"{STAGE} | {rows[0]['id'].split('__')[0]} | {action_ja[:110]}",
           font=font_b, fill=(35, 38, 38))
    y = head
    for r in rows:
        cid = r["id"]
        label = (f"{cid} seed={r.get('seed')} nonref={','.join(r['nonref_flags']) or '-'} "
                 f"ref={','.join(f for f in r['flags'] if f == 'ref_composition') or '-'} "
                 f"cons={','.join(r['consistency']) or '-'} mech={','.join(r['mech_flags']) or '-'} "
                 f"art={r['artimuse_avg']}")
        color = (150, 30, 30) if (r["nonref_flags"] or r["consistency"]) else (35, 38, 38)
        d.text((8, y + 4), label[:150], font=font_s, fill=color)
        y += 26
        files = sorted((frames_root / cid).glob("f*.png"))[:6]
        for i, fp in enumerate(files):
            im = Image.open(fp).convert("RGB")
            im.thumbnail((fw - 4, fh - 4))
            cx, cy = (i % 3) * fw, y + (i // 3) * fh
            canvas.paste(im, (cx + (fw - im.width) // 2, cy + (fh - im.height) // 2))
            d.text((cx + 6, cy + 6), f"#{i + 1}", font=font_s, fill=(20, 20, 20))
        y += fh * 2 + 6
    if refs:
        d.text((8, y + 4), "REFERENCE ASSETS", font=font_s, fill=(35, 38, 38))
        y += 26
        for i, rp in enumerate(refs[:3]):
            if not rp.exists():
                continue
            im = Image.open(rp).convert("RGB")
            im.thumbnail((fw - 4, fh - 4))
            canvas.paste(im, (i * fw + (fw - im.width) // 2, y + (fh - im.height) // 2))
            d.text((i * fw + 6, y + 6), f"P{i + 1} {rp.name}", font=font_s, fill=(20, 20, 20))
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, quality=90)
    print(f"wrote {out}")


def main() -> None:
    global STAGE
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="stage2_pilot")
    ap.add_argument("--manifest", default="")
    ap.add_argument("--md", default="")
    ap.add_argument("--compare", action="store_true")
    args = ap.parse_args()
    STAGE = args.stage
    manifest = load(PROJECT / (args.manifest or f"results/{STAGE}_manifest.json"))
    by_id = {c["id"]: c for c in manifest["cuts"]}
    metrics = {c["id"]: c for c in (load(PROJECT / f"results/{STAGE}_metrics.json", {}) or {}).get("cuts", [])}
    mech = {c["id"]: c for c in (load(PROJECT / f"results/{STAGE}_mech_checks.json", {}) or {}).get("cuts", [])}
    vlm = {c["id"]: c for c in (load(PROJECT / f"results/{STAGE}_frame_vlm_8b.json", {}) or {}).get("cuts", [])}
    art = {c["id"]: c for c in (load(PROJECT / f"results/{STAGE}_artimuse.json", {}) or {}).get("cuts", [])}
    replica = {c["id"]: c for c in (load(PROJECT / f"results/{STAGE}_ref_replica.json", {}) or {}).get("cuts", [])}

    groups: dict[str, list[dict]] = {}
    for cid, cut in by_id.items():
        base = cut.get("base_cut") or cid
        rep_flags = (replica.get(cid) or {}).get("flags") or []
        ev = evaluate(cid, vlm.get(cid, {}), metrics.get(cid, {}), mech.get(cid, {}),
                      art.get(cid, {}), replica_flags=rep_flags)
        ev["seed"] = cut.get("seed")
        groups.setdefault(base, []).append(ev)

    sel, rows_all = [], []
    for base in sorted(groups, key=lambda s: (int(s.split("-")[0][1:]), int(s.split("-")[1][1:]))):
        arr = groups[base]
        arr.sort(key=lambda r: r["rank_key"])
        for i, r in enumerate(arr, start=1):
            r["rank"] = i
            rows_all.append({"base_cut": base, **r})
        best = arr[0]
        sel.append({
            "id": base, "selected_candidate": best["id"], "selected_seed": best["seed"],
            "rank_key": best["rank_key"], "nonref_flags": best["nonref_flags"],
            "consistency": best["consistency"], "mech_flags": best["mech_flags"],
            "ref_flags": [f for f in best["flags"] if f == "ref_composition"],
            "artimuse_avg": best["artimuse_avg"],
            "runners_up": [r["id"] for r in arr[1:]],
        })
        if args.compare:
            cl = load(PROJECT / "results/script_checklists" / f"{base}.json", {}) or {}
            refs = [PROJECT / "assets" / rel for rel in cl.get("refs", [])][:3]
            make_compare_sheet(arr, refs, ROOT / "verify_film" / "stages" / STAGE /
                               "compare" / f"{base}_candidates.jpg", cl.get("action_ja", ""))


    out = {
        "date": time.strftime("%Y-%m-%d %H:%M:%S"), "stage": STAGE,
        "proposal_only": True, "human_approval_required": True,
        "note": "Ranking from Tier0 + 8B 1Q flags + consistency + mech + ArtiMuse (tie-break). "
                "L4 (32B) arbitration and the human gate decide adoption.",
        "cut_count": len(sel), "cuts": sel,
    }
    (PROJECT / "results" / f"{STAGE}_selection.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (PROJECT / "results" / f"{STAGE}_summary.json").write_text(
        json.dumps({"stage": STAGE, "count": len(rows_all), "candidates": rows_all},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote results/{STAGE}_selection.json and results/{STAGE}_summary.json")
    md = [f"# {STAGE} 候補ランキング（提案）", "",
          "| Cut | rank | id | seed | nonref flags | consistency | mech | ref | ArtiMuse |",
          "|---|---:|---|---:|---|---|---|---|---:|"]
    for r in rows_all:
        reff = [f for f in r["flags"] if f == "ref_composition"]
        md.append(f"| {r['base_cut']} | {r['rank']} | {r['id']} | {r['seed']} | "
                  f"{', '.join(r['nonref_flags']) or '-'} | {', '.join(r['consistency']) or '-'} | "
                  f"{', '.join(r['mech_flags']) or '-'} | {', '.join(reff) or '-'} | "
                  f"{r['artimuse_avg'] if r['artimuse_avg'] is not None else '-'} |")
    md += ["", "## 選好提案（人間承認が必要）", ""]
    for s in sel:
        md.append(f"- `{s['id']}`: **{s['selected_candidate']}** (seed={s['selected_seed']}) — "
                  f"nonref={', '.join(s['nonref_flags']) or '-'}; "
                  f"consistency={', '.join(s['consistency']) or '-'}; "
                  f"mech={', '.join(s['mech_flags']) or '-'}; ArtiMuse={s['artimuse_avg']}")
    if args.md:
        (PROJECT / args.md).write_text("\n".join(md) + "\n", encoding="utf-8")
        print(f"wrote {args.md}")


if __name__ == "__main__":
    main()

