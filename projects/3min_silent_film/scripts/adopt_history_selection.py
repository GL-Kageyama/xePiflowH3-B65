#!/usr/bin/env python3
"""Adopt selected historical reference images, restoring PNG-embedded generation metadata.

Selections are based on results/ref_ranking.json (Qwen3-VL evaluation).
Before overwriting, current assets/results are backed up to /tmp/selection_before_adopt_*.
"""
import hashlib
import json
import os
import shutil
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
ASSETS = os.path.join(PROJECT, "assets", "cuts")
MANIFEST = os.path.join(PROJECT, "results", "cut_assets_manifest.json")
EVAL = os.path.join(PROJECT, "results", "ref_candidate_eval.json")
CAPTIONS = os.path.join(PROJECT, "results", "cut_assets_vlm_captions.json")
AUDIT = os.path.join(PROJECT, "results", "cut_assets_vlm_audit.json")
ECAPTIONS = os.path.join(PROJECT, "results", "cut_extra_assets_vlm_captions.json")
EAUDIT = os.path.join(PROJECT, "results", "cut_extra_assets_vlm_audit.json")
OUT_SELECTION = os.path.join(PROJECT, "results", "history_selection.json")
OUT_MD = os.path.join(PROJECT, "qa", "HISTORY_SELECTION.md")

SELECTIONS = [
    {
        "cid": "S2-C1", "filename": "ref_01.png", "sha_prefix": "22f4747c",
        "reason": "historical pass12 ref_02 (seed 33001): crouching/reaching water, yellow bow, no extra people; replaces main with extra_people=Yes",
    },
    {
        "cid": "S3-C1", "filename": "ref_02.png", "sha_prefix": "43597cf1",
        "reason": "historical pass12 ref_02 (seed 33003): both children running, short hair (girl_long_hair=No), no flags; replaces extra with girl_long_hair=Yes",
    },
    {
        "cid": "S4-C1", "filename": "ref_02.png", "sha_prefix": "f6627549",
        "reason": "historical pass12 ref_02 (seed 33005): two children running, ages 6-8, no flags; new per-cut running reference",
    },
    {
        "cid": "S9-C2", "filename": "ref_01.png", "sha_prefix": "cb3537c2",
        "reason": "historical charpass ref_01 (seed 9219): rainbow whale flying, whale=Yes/rainbow_body=Yes; replaces main whale=No",
    },
    {
        "cid": "S12-C1", "filename": "ref_02.png", "sha_prefix": "b00d9c56",
        "reason": "historical pass8 ref_02 (seed 21010): teardrop-shaped single rainbow drop in cupped child hands (all drop audits Yes); replaces soap-bubble extra",
    },
]


def extract_meta(path):
    im = Image.open(path)
    g = json.loads(im.info.get("prompt", "{}"))
    ks = next((n for n in g.values() if n.get("class_type") == "KSampler"), None)
    if not ks:
        return {}
    inp = ks.get("inputs", {})
    pos = g.get(str(inp["positive"][0]), {}).get("inputs", {}).get("text")
    neg = g.get(str(inp["negative"][0]), {}).get("inputs", {}).get("text")
    lat = g.get(str(inp["latent_image"][0]), {}).get("inputs", {}) if "latent_image" in inp else {}
    ckpt = next((n.get("inputs", {}).get("ckpt_name") for n in g.values() if n.get("class_type") == "CheckpointLoaderSimple"), None)
    return {
        "seed": inp.get("seed"), "prompt": pos, "negative": neg,
        "width": lat.get("width"), "height": lat.get("height"),
        "steps": inp.get("steps"), "cfg": inp.get("cfg"),
        "sampler_name": inp.get("sampler_name"), "scheduler": inp.get("scheduler"),
        "denoise": inp.get("denoise"), "ckpt": ckpt,
    }

def find_source(sha_prefix, cid, fname):
    roots = sorted([os.path.join("/tmp", d) for d in os.listdir("/tmp") if d.startswith("cuts_before_")])
    for root in roots + [os.path.join(PROJECT, "assets", "cuts")]:
        p = os.path.join(root, cid, fname)
        if os.path.exists(p):
            h = hashlib.sha256(open(p, "rb").read()).hexdigest()
            if h.startswith(sha_prefix):
                return p, h
        d = os.path.join(root, cid)
        if os.path.isdir(d):
            for name in sorted(os.listdir(d)):
                if not name.endswith(".png"):
                    continue
                fp = os.path.join(d, name)
                h = hashlib.sha256(open(fp, "rb").read()).hexdigest()
                if h.startswith(sha_prefix):
                    return fp, h
    raise FileNotFoundError(sha_prefix)


def main():
    ts = time.strftime("%Y%m%d_%H%M%S")
    backup_dir = f"/tmp/selection_before_adopt_{ts}"
    os.makedirs(backup_dir, exist_ok=True)
    shutil.copytree(ASSETS, os.path.join(backup_dir, "cuts"))
    for p in [MANIFEST, CAPTIONS, AUDIT, ECAPTIONS, EAUDIT]:
        shutil.copy2(p, backup_dir)
    print("backup", backup_dir, flush=True)

    m = json.load(open(MANIFEST, encoding="utf-8"))
    ev = json.load(open(EVAL, encoding="utf-8"))
    caps = json.load(open(CAPTIONS, encoding="utf-8"))
    auds = json.load(open(AUDIT, encoding="utf-8"))
    ecaps = json.load(open(ECAPTIONS, encoding="utf-8"))
    eauds = json.load(open(EAUDIT, encoding="utf-8"))

    records = []
    for sel in SELECTIONS:
        cid, fname, pref = sel["cid"], sel["filename"], sel["sha_prefix"]
        cand = next(v for v in ev.values() if v["cut"] == cid and v["sha256"].startswith(pref))
        src, sha = find_source(pref, cid, fname)
        meta = extract_meta(src)
        target = os.path.join(ASSETS, cid, fname)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(src, target)
        ehash = hashlib.sha256(open(target, "rb").read()).hexdigest()
        assert ehash == cand["sha256"], (ehash, cand["sha256"])
        cap = cand.get("caption", "")
        audit = {k: v for k, v in cand.get("audit", {}).items() if k != "ages"}
        ages = cand.get("audit", {}).get("ages")
        seed = meta.get("seed") if meta.get("seed") is not None else cand.get("provenance", {}).get("seed")
        prompt = meta.get("prompt") or cand.get("provenance", {}).get("prompt")
        negative = meta.get("negative") or cand.get("provenance", {}).get("negative")
        width = meta.get("width") or 1344
        height = meta.get("height") or 768
        if fname == "ref_01.png":
            for r in m["cuts"]:
                if r["id"] == cid:
                    r.update({
                        "path": os.path.abspath(target), "seed": seed, "prompt": prompt, "negative": negative,
                        "width": width, "height": height, "bytes": os.path.getsize(target),
                        "history_source": src, "provenance_note": sel["reason"],
                    })
                    break
            caps[cid] = cap
            auds[cid] = audit
        else:
            entry = next((r for r in m.get("extra_assets", []) if r["id"] == cid and r["filename"] == fname), None)
            if entry is None:
                entry = {"id": cid, "filename": fname, "status": "success"}
                m.setdefault("extra_assets", []).append(entry)
            entry.update({
                "path": os.path.abspath(target), "seed": seed, "prompt": prompt, "negative": negative,
                "width": width, "height": height, "bytes": os.path.getsize(target),
                "history_source": src, "provenance_note": sel["reason"],
            })
            key = f"{cid}/{fname}"
            ecaps[key] = cap
            eauds[key] = audit
        records.append({
            "cid": cid, "filename": fname, "sha256": ehash, "source": src, "seed": seed,
            "prompt": prompt, "negative": negative, "ages": ages, "reason": sel["reason"],
            "caption": cap, "audit": audit,
        })
        print("adopted", cid, fname, "seed", seed, "from", src, flush=True)

    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    with open(CAPTIONS, "w", encoding="utf-8") as f:
        json.dump(caps, f, ensure_ascii=False, indent=2)
    with open(AUDIT, "w", encoding="utf-8") as f:
        json.dump(auds, f, ensure_ascii=False, indent=2)
    with open(ECAPTIONS, "w", encoding="utf-8") as f:
        json.dump(ecaps, f, ensure_ascii=False, indent=2)
    with open(EAUDIT, "w", encoding="utf-8") as f:
        json.dump(eauds, f, ensure_ascii=False, indent=2)
    with open(OUT_SELECTION, "w", encoding="utf-8") as f:
        json.dump({"date": "2026-12-21", "selection": records}, f, ensure_ascii=False, indent=2)

    L = ["# 過去生成画像からの採用選定（2026-12-21）", ""]
    L.append("- 対象: `/tmp/cuts_before_*` の過去生成＋現行 assets をQwen3-VLで共通監査し、`results/ref_ranking.json` で順位付け")
    L.append("- 評価スクリプト: `scripts/evaluate_ref_candidates.py` / `scripts/rank_ref_candidates.py`")
    L.append("- 詳細ランキング: `qa/REF_CANDIDATE_RANKING.md`")
    L.append("- 採用画像はPNG埋め込みメタデータからseed/prompt/negativeを復元してマニフェストへ反映")
    L.append("")
    L.append("| Cut | File | From | Seed | Reason |")
    L.append("|---|---|---|---:|---|")
    for r in records:
        L.append(f"| {r['cid']} | {r['filename']} | `{r['source']}` | {r['seed']} | {r['reason']} |")
    L.append("")
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT_SELECTION, OUT_MD, flush=True)


if __name__ == "__main__":
    main()
