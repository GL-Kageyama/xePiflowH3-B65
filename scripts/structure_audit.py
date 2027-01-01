#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L8 構成検品（集計と合否）— `audit_config.json` 駆動・汎用。

usage:
    python3 scripts/structure_audit.py --project projects/<name> [--config <json>] \
        [--out results/audit/structure.json] [--md qa/audit/structure.md]

config の `characters` / `props` / `character_aliases` / `prop_aliases` / `acts` /
`targets` / `inputs` を使う。beat の VLM ラベルは別名を正規化してから集計する。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audit_common as ac  # noqa: E402


def _p(project, rel, fallback=None):
    p = ac.pjoin(project, rel) if rel else None
    if p and os.path.exists(p):
        return p
    if fallback:
        p2 = ac.pjoin(project, fallback)
        if os.path.exists(p2):
            return p2
    return None


def collect(project, cfg):
    inp = cfg.get("inputs") or {}
    edl_path = _p(project, inp.get("edl") or cfg.get("edl"))
    cuts, total_edl = ac.load_edl(edl_path)
    rhythm = ac.load_json(_p(project, inp.get("rhythm"), "results/rhythm_v2.json")) or {}
    rmap = {i: r for i, r in enumerate(rhythm.get("rows", []))}
    beat_raw = ac.load_json(_p(project, inp.get("beat"), "results/beat.json")) or {}
    emo = ac.load_json(_p(project, inp.get("emotion"), "results/emotion.json")) or {}
    bnd = ac.load_json(_p(project, inp.get("boundary"), "results/boundary_v2.json")) or {}
    asr = {}
    asr_dir = _p(project, inp.get("asr_dir"), "results/asr")
    if asr_dir and os.path.isdir(asr_dir):
        for f in sorted(os.listdir(asr_dir)):
            if f.endswith(".json"):
                d = json.load(open(os.path.join(asr_dir, f), encoding="utf-8"))
                asr[d.get("name", f[:-5])] = d
    rows = []
    for i, c in enumerate(cuts):
        r = rmap.get(i, {})
        b = beat_raw.get(c["clip"], {})
        e = emo.get(c["clip"], {})
        rows.append({
            "idx": c["idx"], "clip": c["clip"], "start": c.get("start"), "end": c.get("end"),
            "dur": c.get("dur"), "type": c.get("type"), "speed": c.get("speed"),
            "i2v": c.get("i2v"), "mute": c.get("mute"), "jl": c.get("jl"),
            "energy": r.get("energy"), "loudness": r.get("loudness_db"),
            "chars": ac.norm_characters(b.get("characters") or [], cfg),
            "chars_expected": ac.norm_characters(c.get("characters_expected") or [], cfg),
            "prop": b.get("prop_visible", b.get("orb_visible")),
            "camera": b.get("camera"), "urgency": b.get("urgency"), "action": b.get("action"),
            "emotion": e.get("emotion"),
            "emotion_character": ac.norm_character(e.get("character"), cfg),
            "intensity": e.get("intensity"), "readable": e.get("readable"),
            "dialogue": (asr.get(c["clip"]) or {}).get("transcript"),
        })
    return rows, total_edl, bnd, asr


def aggregate(rows, bnd, cfg):
    chars = cfg.get("characters", [])
    n = len(rows)
    total = (rows[-1]["end"] if rows and rows[-1].get("end") else
             sum((r["dur"] or 0) for r in rows))
    char_time = {ch: 0.0 for ch in chars}
    for r in rows:
        for ch in r["chars"]:
            if ch in char_time:
                char_time[ch] += (r["dur"] or 0)
    acts = []
    for a in (cfg.get("acts") or []):
        seg = [r for r in rows if a["from"] <= r["idx"] <= a["to"]]
        if not seg:
            continue
        en = [r["energy"] for r in seg if r["energy"] is not None]
        lo = [r["loudness"] for r in seg if r["loudness"] is not None]
        ur = [r["urgency"] for r in seg if isinstance(r["urgency"], (int, float))]
        acts.append({"act": a.get("name", f"{a['from']}-{a['to']}"), "shots": len(seg),
                     "seconds": round(sum((r["dur"] or 0) for r in seg), 1),
                     "calm": sum(1 for r in seg if r["type"] == "calm"),
                     "intense": sum(1 for r in seg if r["type"] == "intense"),
                     "energy_mean": round(sum(en) / len(en), 4) if en else None,
                     "loudness_mean": round(sum(lo) / len(lo), 1) if lo else None,
                     "urgency_mean": round(sum(ur) / len(ur), 1) if ur else None,
                     "dialogue_cuts": [r["idx"] for r in seg if r["dialogue"]],
                     "chars": sorted({c for r in seg for c in r["chars"]})})
    M = {"n_cuts": n, "total_seconds": round(total, 1)}
    M["prop_absent_run_max"], _ = ac.longest_run([r["prop"] is False for r in rows])
    M["prop_visible_cuts"] = sum(1 for r in rows if r["prop"])
    M["last_cut_has_prop"] = bool(rows and rows[-1]["prop"])
    for ch in chars:
        firsts = [i for i, r in enumerate(rows) if ch in r["chars"]]
        M[f"first_appearance_pct::{ch}"] = round(firsts[0] / max(1, n - 1), 3) if firsts else None
        M[f"screen_share::{ch}"] = round(char_time.get(ch, 0) / max(1e-6, total), 3)
        M[f"screen_seconds::{ch}"] = round(char_time.get(ch, 0), 1)
    d_idx = [i for i, r in enumerate(rows) if r["dialogue"]]
    if d_idx:
        M["dialogue_cuts"] = [rows[i]["idx"] for i in d_idx]
        M["dialogue_count"] = len(d_idx)
        M["dialogue_head_gap_s"] = round(rows[d_idx[0]]["start"] or 0, 1)
        M["dialogue_tail_gap_s"] = round(total - (rows[d_idx[-1]]["start"] or 0), 1)
        gaps = [round((rows[b]["start"] or 0) - (rows[a]["start"] or 0), 1)
                for a, b in zip(d_idx, d_idx[1:])]
        M["dialogue_max_gap_s"] = max(gaps) if gaps else 0.0
    else:
        M.update({"dialogue_cuts": [], "dialogue_count": 0, "dialogue_head_gap_s": None,
                  "dialogue_tail_gap_s": None, "dialogue_max_gap_s": None})
    M["dialogue_text"] = " ".join((r["dialogue"] or "") for r in rows)
    urs = [r["urgency"] for r in rows if isinstance(r["urgency"], (int, float))]
    M["urgency_range"] = (max(urs) - min(urs)) if urs else None
    run = best = 0
    prev = None
    for u in [r["urgency"] if isinstance(r["urgency"], (int, float)) else None for r in rows]:
        if prev is not None and u is not None and abs(u - prev) <= 1:
            run += 1
            best = max(best, run)
        else:
            run = 0
        prev = u
    M["urgency_flat_run_max"] = best + 1 if best else None
    arc = {}
    for r in rows:
        ch = r.get("emotion_character") or (r["chars"][0] if r["chars"] else None)
        em = r.get("emotion")
        if ch and em and em != "neutral":
            arc.setdefault(ch, set()).add(em)
    for ch in chars:
        M[f"character_arc_steps::{ch}"] = len(arc.get(ch, set()))
    M["calm_run_max"], _ = ac.longest_run([r["type"] == "calm" for r in rows])
    M["intense_run_max"], _ = ac.longest_run([r["type"] == "intense" for r in rows])
    cams = [r["camera"] for r in rows]
    rep = sum(1 for i in range(1, n) if cams[i] and cams[i] == cams[i - 1])
    M["camera_repeat_ratio"] = round(rep / max(1, n - 1), 3)
    b_rows = bnd.get("rows", [])
    i2v = [r["psnr"] for r in b_rows if r["psnr"] >= 22]
    hard = [r["psnr"] for r in b_rows if r["psnr"] < 22]
    M["boundary_i2v_n"] = len(i2v)
    M["boundary_i2v_mean"] = round(sum(i2v) / len(i2v), 1) if i2v else None
    M["boundary_hard_mean"] = round(sum(hard) / len(hard), 1) if hard else None
    M["boundary_mean"] = round(sum(r["psnr"] for r in b_rows) / len(b_rows), 1) if b_rows else None
    M["character_label_mismatch_cuts"] = [
        r["idx"] for r in rows if r["chars_expected"] and set(r["chars_expected"]) != set(r["chars"])]
    # 幕の秒・台詞・カメラ連続・平均ショット長
    if acts:
        M["act_seconds_min"] = min(a["seconds"] for a in acts)
        M["act_seconds_max"] = max(a["seconds"] for a in acts)
        M["acts_missing_dialogue"] = sum(1 for a in acts if not a["dialogue_cuts"])
    M["avg_shot_len"] = round(total / max(1, n), 2)
    cam_runs = []
    cur = 1
    for i in range(1, n):
        if cams[i] and cams[i] == cams[i - 1]:
            cur += 1
        else:
            cam_runs.append(cur)
            cur = 1
    cam_runs.append(cur)
    M["camera_repeat_run_max"] = max(cam_runs) if cam_runs else 0
    return M, acts, char_time


def eval_targets(rows, M, cfg):
    """config.targets のうち L8 の指標を評価して PASS/FAIL を返す。"""
    acts_map = {a.get("name"): a["from"] for a in (cfg.get("acts") or [])}
    out = []
    for t in (cfg.get("targets") or []):
        if str(t.get("layer", "")).upper() not in ("L8", "L6"):
            continue
        metric = t["metric"]
        flt = t.get("filter") or {}
        got = None
        if metric == "n_cuts_with_character":
            ch = flt.get("character")
            lim = acts_map.get(flt.get("before_act"))
            got = sum(1 for r in rows if ch in r["chars"] and (lim is None or r["idx"] < lim))
        elif metric == "dialogue_keyword_present":
            got = M.get("dialogue_text", "").count(flt.get("keyword", ""))
        elif metric in ("character_arc_steps", "first_appearance_pct", "screen_share"):
            got = M.get(f"{metric}::{flt.get('character')}")
        else:
            got = M.get(metric)
        op, val = t.get("op", ">="), t.get("value")
        ok = None
        if got is not None and val is not None:
            if op == ">=":
                ok = got >= val
            elif op == "<=":
                ok = got <= val
            elif op == "==":
                ok = got == val
            elif op == ">":
                ok = got > val
            elif op == "<":
                ok = got < val
        out.append({"id": t.get("id"), "metric": metric, "filter": flt, "op": op, "value": val,
                    "got": got, "pass": ok})
    return out


def write_md(path, agg, rows, checks):
    L = ["# 構成検品（L8）", "",
         f"- カット {agg['n_cuts']} / 合計 {agg['total_seconds']} 秒", "",
         "## 目標チェック", "", "| ID | 指標 | 条件 | 実測 | 判定 |", "|---|---|---|---:|---|"]
    for c in checks:
        fl = ",".join(f"{k}={v}" for k, v in (c["filter"] or {}).items())
        L.append(f"| {c['id']} | `{c['metric']}`{(' (' + fl + ')') if fl else ''} | "
                 f"{c['op']} {c['value']} | {c['got']} | **{'PASS' if c['pass'] else ('FAIL' if c['pass'] is False else 'n/a')}** |")
    L += ["", "## ACT 別", "", "| ACT | カット | 秒 | 静/動 | 平均energy | 平均音量 | 平均切迫度 | 台詞カット | 登場キャラ |",
          "|---|---:|---:|---|---:|---:|---:|---|---|"]
    for a in agg.get("acts", []):
        L.append(f"| {a['act']} | {a['shots']} | {a['seconds']} | {a['calm']}/{a['intense']} | "
                 f"{a['energy_mean']} | {a['loudness_mean']} | {a['urgency_mean']} | "
                 f"{a['dialogue_cuts'] or '-'} | {', '.join(a['chars'])} |")
    L += ["", "## 指標（抜粋）", "", "```json",
          json.dumps({k: v for k, v in agg.items() if k not in ("acts", "dialogue_text")},
                     ensure_ascii=False, indent=1), "```",
          "", "## タイムライン", "",
          "| # | t | 秒 | 種別 | カット | キャラ | 小物 | カメラ | 切迫 | 感情 | 台詞 |",
          "|---:|---:|---:|---|---|---|---|---|---:|---|---|"]
    for r in rows:
        L.append(f"| {r['idx']} | {(r['start'] or 0):.1f} | {r['dur']} | {(r['type'] or '-')[0].upper()} | "
                 f"`{r['clip']}` | {', '.join(r['chars']) or '-'} | "
                 f"{'o' if r['prop'] else '-'} | {r['camera'] or '-'} | {r['urgency']} | "
                 f"{r['emotion'] or '-'} | {r['dialogue'] or '-'} |")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--config", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--md", default=None)
    args = ap.parse_args()
    cfg = ac.load_config(args.project, args.config)
    rows, total_edl, bnd, asr = collect(args.project, cfg)
    M, acts, char_time = aggregate(rows, bnd, cfg)
    checks = eval_targets(rows, M, cfg)
    res = {"n_cuts": M["n_cuts"], "total_seconds": M["total_seconds"], "acts": acts,
           "metrics": M, "checks": checks,
           "pass": all(c["pass"] for c in checks if c["pass"] is not None) if checks else None,
           "rows": rows}
    out = args.out or os.path.join(args.project, cfg.get("raw_dir", "results/audit"), "structure.json")
    md = args.md or os.path.join(args.project, cfg.get("out_dir", "qa/audit"), "structure.md")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_md(md, {**M, "acts": acts}, rows, checks)
    print(json.dumps({"pass": res["pass"], "checks": [
        {"id": c["id"], "got": c["got"], "pass": c["pass"]} for c in checks]},
        ensure_ascii=False, indent=1))
    print("wrote", out)


if __name__ == "__main__":
    main()
