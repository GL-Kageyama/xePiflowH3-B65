#!/usr/bin/env python3
"""Score and rank historical/current cut reference candidates from ref_candidate_eval.json.

Outputs:
  results/ref_ranking.json
  qa/REF_CANDIDATE_RANKING.md
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from build_cut_ref_bundles import CUT_REQUIRED  # noqa: E402

EVAL = os.path.join(PROJECT, "results", "ref_candidate_eval.json")
MANIFEST = os.path.join(PROJECT, "results", "cut_assets_manifest.json")
BACKUP_MANIFEST = {
    "/tmp/cuts_before_pass8": "/tmp/manifest_before_pass8.json",
    "/tmp/cuts_before_pass9": "/tmp/manifest_before_pass9.json",
    "/tmp/cuts_before_pass10": "/tmp/manifest_before_pass10.json",
    "/tmp/cuts_before_pass11": "/tmp/manifest_before_pass11.json",
    "/tmp/cuts_before_pass12": "/tmp/manifest_before_pass12.json",
    "/tmp/cuts_before_pass13": "/tmp/manifest_before_pass13.json",
    "/tmp/cuts_before_pass14": "/tmp/manifest_before_pass14.json",
    "/tmp/cuts_before_pass15": "/tmp/manifest_before_pass15.json",
    "/tmp/cuts_before_pass16": "/tmp/manifest_before_pass16.json",
    "/tmp/cuts_before_pass17": "/tmp/manifest_before_pass17.json",
    "/tmp/cuts_before_qwen_fix": "/tmp/manifest_before_qwen_fix.json",
}
OUT_JSON = os.path.join(PROJECT, "results", "ref_ranking.json")
OUT_MD = os.path.join(PROJECT, "qa", "REF_CANDIDATE_RANKING.md")


def pos(v):
    s = str(v).strip().lower()
    return s.startswith("yes") or s.startswith("crouching")


def provenance(cand):
    files = cand.get("files", [])
    sources = cand.get("sources", [])
    for src, rel in zip(sources, files):
        mpath = BACKUP_MANIFEST.get(src)
        if not mpath or not os.path.exists(mpath):
            continue
        try:
            m = json.load(open(mpath, encoding="utf-8"))
        except Exception:
            continue
        cid = cand["cut"]
        fname = os.path.basename(rel)
        if fname == "ref_01.png":
            for r in m.get("cuts", []):
                if r.get("id") == cid:
                    return {"source_backup": src, "manifest": mpath, "seed": r.get("seed"), "prompt": r.get("prompt"), "negative": r.get("negative")}
        else:
            for r in m.get("extra_assets", []):
                if r.get("id") == cid and r.get("filename") == fname:
                    return {"source_backup": src, "manifest": mpath, "seed": r.get("seed"), "prompt": r.get("prompt"), "negative": r.get("negative")}
    return {"source_backup": sources[0] if sources else None, "manifest": None, "seed": None, "prompt": None, "negative": None}


def score_candidate(cand, req):
    a = cand.get("audit", {})
    score = 0
    chars = {"girl": pos(a.get("girl")), "boy": pos(a.get("boy")), "dragon": pos(a.get("dragon")), "whale": pos(a.get("whale"))}
    found_chars, missing_chars = [], []
    for c in req["chars"]:
        if chars.get(c):
            score += 15
            found_chars.append(c)
        else:
            score -= 25
            missing_chars.append(c)
    acts = {k: pos(v) for k, v in a.items() if k not in ("ages",)}
    found_actions, missing_actions = [], []
    for act in req["actions"]:
        if acts.get(act):
            score += 10
            found_actions.append(act)
        else:
            score -= 6
            missing_actions.append(act)
    flags = {}
    for key, pen in [
        ("extra_people", 10), ("bad_accessory", 8), ("girl_long_hair", 6),
        ("girl_wings", 8), ("boy_adult", 8), ("girl_adult", 10), ("any_teen_adult", 8),
    ]:
        if pos(a.get(key)):
            score -= pen
            flags[key] = a.get(key)
    if chars["boy"] and "boy_shorts" in a and not pos(a.get("boy_shorts")):
        score -= 5
        flags["boy_shorts"] = a.get("boy_shorts")
    if chars["dragon"]:
        for key, pen in [("dragon_teal", 7), ("dragon_young", 4), ("dragon_single", 8), ("dragon_fullbody", 4)]:
            if key in a and not pos(a.get(key)):
                score -= pen
                flags[key] = a.get(key)
    if chars["whale"]:
        if "rainbow_body" in a and not pos(a.get("rainbow_body")):
            score -= 6
            flags["rainbow_body"] = a.get("rainbow_body")
        if pos(a.get("multiple_whales")):
            score -= 8
            flags["multiple_whales"] = a.get("multiple_whales")
    cap = cand.get("caption", "").lower()
    if "watercolor" in cap:
        score += 2
    if re.search(r"\b(adult|teenager|young adult|woman|women|man|men)\b", cap):
        score -= 3
        flags["caption_age_words"] = True
    return {
        "score": score,
        "found_chars": found_chars,
        "missing_chars": missing_chars,
        "found_actions": found_actions,
        "missing_actions": missing_actions,
        "flags": flags,
    }

def main():
    ev = json.load(open(EVAL, encoding="utf-8"))
    m = json.load(open(MANIFEST, encoding="utf-8"))
    current = {}
    for r in m["cuts"]:
        h = hashlib.sha256(open(r["path"], "rb").read()).hexdigest()
        current[h] = "main"
    for r in m["extra_assets"]:
        h = hashlib.sha256(open(r["path"], "rb").read()).hexdigest()
        current[h] = "extra"

    by_cut = {}
    for key, cand in ev.items():
        cid = cand["cut"]
        req = CUT_REQUIRED.get(cid, {"chars": [], "actions": []})
        s = score_candidate(cand, req)
        h = cand["sha256"]
        entry = {
            "key": key,
            "sha256": h,
            "cut": cid,
            "current_role": current.get(h, "none"),
            "is_current": current.get(h) is not None,
            "sources": cand.get("sources", []),
            "files": cand.get("files", []),
            "caption": cand.get("caption", ""),
            "audit": cand.get("audit", {}),
            "provenance": provenance(cand),
            **s,
        }
        by_cut.setdefault(cid, []).append(entry)

    ranking = {}
    L = []
    L.append("# 過去・現行 参照候補ランキング")
    L.append("")
    L.append("- 対象: 28カット・重複除去94枚（`/tmp/cuts_before_*` の過去生成＋現行 `assets/cuts`）")
    L.append("- 評価: Qwen3-VL-4B-Instruct（`results/ref_candidate_eval.json`、`scripts/evaluate_ref_candidates.py`）")
    L.append("- スコア: 必須キャラ +15/欠落 -25、必須アクション +10/欠落 -6、整合性ペナルティ（extra_people, 年齢, 髪, 色, 単数等）、caption補正")
    L.append("- 現行採用は current_role=main/extra で表示。過去候補は provenance（バックアップ元・manifest・seed）を記録")
    L.append("")
    for cid in sorted(CUT_REQUIRED):
        rows = sorted(by_cut.get(cid, []), key=lambda x: (-x["score"], x["provenance"].get("seed") or 0))
        ranking[cid] = rows
        cur_main = next((r for r in rows if r["current_role"] == "main"), None)
        cur_extra = next((r for r in rows if r["current_role"] == "extra"), None)
        top = rows[0] if rows else None
        L.append(f"## {cid}（候補{len(rows)}枚）")
        L.append("")
        L.append(f"- 現行 main: {cur_main['score'] if cur_main else '—'} / 現行 extra: {cur_extra['score'] if cur_extra else '—'} / 最高: {top['score'] if top else '—'}（{top['provenance'].get('source_backup') if top else '—'}）")
        L.append("")
        L.append("| 順位 | Score | 現行 | SHA | 元 | seed | 必須キャラ | 必須アクション | フラグ | caption抜粋 |")
        L.append("|---:|---:|---|---|---|---:|---|---|---|---|")
        for i, r in enumerate(rows[:6], 1):
            src = os.path.basename(r["provenance"].get("source_backup") or "") or "current"
            flags = ", ".join(f"{k}={v}" for k, v in r["flags"].items()) or "—"
            cap = " ".join(r["caption"].split())[:90]
            L.append(
                f"| {i} | {r['score']} | {r['current_role'] if r['is_current'] else '—'} | {r['sha256'][:10]} | {src} | {r['provenance'].get('seed') or '—'} | "
                f"{','.join(r['found_chars']) or '—'} (欠:{','.join(r['missing_chars']) or '—'}) | {','.join(r['found_actions']) or '—'} (欠:{','.join(r['missing_actions']) or '—'}) | {flags} | {cap} |"
            )
        L.append("")
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(ranking, f, ensure_ascii=False, indent=2)
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT_JSON)
    print("wrote", OUT_MD)


if __name__ == "__main__":
    main()
