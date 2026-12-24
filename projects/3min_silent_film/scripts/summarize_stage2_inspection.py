#!/usr/bin/env python3
"""Summarize Stage-2 pilot inspection layers (Tier0 / mech / 8B frame VLM / ArtiMuse).

Prints a compact per-candidate table to stdout (and optionally a file) so the
Stage-2 gate review can compare candidates without opening the big JSON files.

Usage:
  python3 scripts/summarize_stage2_inspection.py [--stage stage2_pilot] [--out /tmp/s2_summary.txt]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]


def load(name: str):
    p = PROJECT / "results" / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="stage2_pilot")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    st = args.stage

    met = load(f"{st}_metrics.json") or {"cuts": []}
    mech = load(f"{st}_mech_checks.json") or {"cuts": []}
    vlm8 = load(f"{st}_frame_vlm_8b.json") or {"cuts": []}
    art = load(f"{st}_artimuse.json") or {"cuts": []}

    m_by = {c["id"]: c for c in met.get("cuts", [])}
    me_by = {c["id"]: c for c in mech.get("cuts", [])}
    v_by = {c["id"]: c for c in vlm8.get("cuts", [])}
    a_by = {c["id"]: c for c in art.get("cuts", [])}

    ids = sorted(set(m_by) | set(me_by) | set(v_by) | set(a_by))
    lines = [f"# {st} inspection summary"]
    lines.append(f"layers: metrics={bool(met.get('cuts'))} mech={bool(mech.get('cuts'))} "
                 f"vlm8b={bool(vlm8.get('cuts'))} artimuse={bool(art.get('cuts'))}")
    for cid in ids:
        m = m_by.get(cid, {})
        me = me_by.get(cid, {})
        v = v_by.get(cid, {})
        a = a_by.get(cid, {})
        sm = v.get("summary") or {}
        item = " ".join(
            f"{k}={(x.get('yes', 0) if k != 'extra_character' else x.get('no', 0))}/{x.get('total', 0)}"
            for k, x in sm.items()
        )
        flags = ",".join(v.get("flags") or [])
        lines.append(
            f"{cid:20s} tier0={'OK' if m.get('ok') else 'NG'} "
            f"diff={((m.get('motion') or {}).get('diff_mean'))} "
            f"mech={','.join(me.get('flags') or []) or '-'} "
            f"8B=[{item}] flags={flags or '-'} "
            f"art={a.get('score_mean')}/{a.get('score_max')}"
        )
    text = "\n".join(lines) + "\n"
    print(text)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
