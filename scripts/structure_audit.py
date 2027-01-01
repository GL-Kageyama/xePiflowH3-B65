#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L8 構成検品（4/4）: タイムライン・キャラ・小物・切迫度・台詞・反復を集計し、構造問題を検出（汎用）。

usage:
    python3 scripts/structure_audit.py --project projects/steampunk_parkour \
        --edl results/edit_v2/edl_v2.json --out results/structure_v2.json --md qa/structure_v2.md \
        [--acts "0-7,8-18,19-28,29-32"]

入力（あれば使う）: results/edit_v2/edl_v2.json / rhythm_v2.json / beat.json / emotion.json /
  boundary_v2.json / asr/*.json
検出: 静・動の連続、人物不在区間、orb 不在区間、台詞の間隔、キャラの初登場が遅い、切迫度の平坦、
      カメラ種別の反復、ACT の秒数不均衡。
"""
import argparse
import glob
import json
import os

CHARS = ["zeff", "dr_puffington", "lyra", "candela"]


def load(p):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def longest_run(flags):
    best = cur = 0
    start = best_i = 0
    for i, f in enumerate(flags):
        if f:
            if cur == 0:
                start = i
            cur += 1
            if cur > best:
                best, best_i = cur, start
        else:
            cur = 0
    return best, best_i


def collect(P, edl_path):
    edl = load(edl_path)
    cuts = edl["cuts"]
    rhythm = load(os.path.join(P, "results", "rhythm_v2.json")) or {}
    rmap = {i: r for i, r in enumerate(rhythm.get("rows", []))}
    beat = load(os.path.join(P, "results", "beat.json")) or {}
    emo = load(os.path.join(P, "results", "emotion.json")) or {}
    asr = {}
    for f in glob.glob(os.path.join(P, "results", "asr", "*.json")):
        d = json.load(open(f, encoding="utf-8"))
        asr[d["name"]] = d
    rows = []
    for i, c in enumerate(cuts):
        r = rmap.get(i, {})
        b = beat.get(c["clip"], {})
        e = emo.get(c["clip"], {})
        rows.append({
            "idx": c["idx"], "clip": c["clip"], "start": c["start"], "end": c["end"],
            "dur": c["dur"], "type": c["type"], "speed": c["speed"], "i2v": c.get("i2v"),
            "mute": c.get("mute"), "jl": c.get("jl"),
            "energy": r.get("energy"), "loudness": r.get("loudness_db"),
            "chars": b.get("characters") or [], "orb": b.get("orb_visible"),
            "camera": b.get("camera"), "urgency": b.get("urgency"), "action": b.get("action"),
            "emotion": e.get("emotion"), "intensity": e.get("intensity"),
            "readable": e.get("readable"),
            "dialogue": (asr.get(c["clip"]) or {}).get("transcript"),
        })
    return rows, load(os.path.join(P, "results", "boundary_v2.json")) or {}


def aggregate(rows, bnd, acts_spec):
    n = len(rows)
    total = rows[-1]["end"] if rows else 0
    char_time = {ch: 0.0 for ch in CHARS}
    for r in rows:
        for ch in r["chars"]:
            if ch in char_time:
                char_time[ch] += r["dur"]
    acts = []
    for spec in acts_spec.split(","):
        a, b = (int(x) for x in spec.split("-"))
        seg = [r for r in rows if a <= r["idx"] <= b]
        if not seg:
            continue
        en = [r["energy"] for r in seg if r["energy"] is not None]
        lo = [r["loudness"] for r in seg if r["loudness"] is not None]
        ur = [r["urgency"] for r in seg if isinstance(r["urgency"], (int, float))]
        acts.append({"act": f"{a}-{b}", "shots": len(seg),
                     "seconds": round(sum(r["dur"] for r in seg), 1),
                     "calm": sum(1 for r in seg if r["type"] == "calm"),
                     "intense": sum(1 for r in seg if r["type"] == "intense"),
                     "energy_mean": round(sum(en) / len(en), 4) if en else None,
                     "loudness_mean": round(sum(lo) / len(lo), 1) if lo else None,
                     "urgency_mean": round(sum(ur) / len(ur), 1) if ur else None,
                     "dialogue_cuts": [r["idx"] for r in seg if r["dialogue"]],
                     "chars": sorted({c for r in seg for c in r["chars"] if c != "none"})})
    issues = []
    for kind, flag, lim, msg in (
            ("calm_run", [r["type"] == "calm" for r in rows], 3, "静の連続が長い"),
            ("intense_run", [r["type"] == "intense" for r in rows], 5, "動の連続が長い/単調"),
            ("no_character_run", [not any(c in CHARS for c in r["chars"]) for r in rows], 3, "人物が出ない区間"),
            ("orb_absent_run", [r["orb"] is False for r in rows], 4, "orb が画面にない区間")):
        run, at = longest_run(flag)
        if run >= lim:
            issues.append(f"{kind}={run}（#{rows[at]['idx']}〜）{msg}")
    d_idx = [i for i, r in enumerate(rows) if r["dialogue"]]
    if d_idx:
        head = round(rows[d_idx[0]]["start"], 1)
        tail = round(total - rows[d_idx[-1]]["start"], 1)
        gaps = [round(rows[b]["start"] - rows[a]["start"], 1) for a, b in zip(d_idx, d_idx[1:])]
        if head >= 15:
            issues.append(f"dialogue_head_gap={head}s（冒頭の台詞なし）")
        if tail >= 20:
            issues.append(f"dialogue_tail_gap={tail}s（終盤に台詞なし）")
        if gaps and max(gaps) >= 20:
            issues.append(f"dialogue_mid_gap={max(gaps)}s")
    for ch in CHARS:
        firsts = [i for i, r in enumerate(rows) if ch in r["chars"]]
        if firsts and firsts[0] / max(1, n - 1) > 0.6:
            issues.append(f"late_first_appearance:{ch}（#{rows[firsts[0]]['idx']}・{firsts[0]/max(1,n-1)*100:.0f}%地点）")
    urs = [r["urgency"] if isinstance(r["urgency"], (int, float)) else None for r in rows]
    run = best = 0
    for i in range(1, n):
        if urs[i] is not None and urs[i - 1] is not None and abs(urs[i] - urs[i - 1]) <= 1:
            run += 1
            best = max(best, run)
        else:
            run = 0
    if best >= 5:
        issues.append(f"urgency_flat_run={best + 1}（緊張の起伏が乏しい区間）")
    cams = [r["camera"] for r in rows]
    rep = sum(1 for i in range(1, n) if cams[i] and cams[i] == cams[i - 1])
    if n > 1 and rep / (n - 1) > 0.35:
        issues.append(f"camera_repeat_ratio={rep/(n-1):.2f}（同種カメラが続きやすい）")
    secs = [a["seconds"] for a in acts]
    if secs and max(secs) / max(1e-6, min(secs)) > 2.0:
        issues.append(f"act_imbalance seconds={secs}")
    b_rows = bnd.get("rows", [])
    i2v = [r["psnr"] for r in b_rows if r["psnr"] >= 22]
    hard = [r["psnr"] for r in b_rows if r["psnr"] < 22]
    return {"n_cuts": n, "total_seconds": total, "acts": acts,
            "character_seconds": {k: round(v, 1) for k, v in char_time.items()},
            "character_share": {k: round(v / max(1e-6, total), 3) for k, v in char_time.items()},
            "dialogue_cuts": [r["idx"] for r in rows if r["dialogue"]],
            "orb_visible_cuts": [r["idx"] for r in rows if r["orb"]],
            "boundaries": {"i2v_n": len(i2v), "i2v_mean": round(sum(i2v) / len(i2v), 1) if i2v else None,
                           "hard_n": len(hard), "hard_mean": round(sum(hard) / len(hard), 1) if hard else None},
            "issues": issues}


def write_md(path, agg, rows):
    L = ["# 構成検品（L8）— 全体集計", "",
         f"- カット {agg['n_cuts']} / 合計 {agg['total_seconds']} 秒", "",
         "## ACT 別", "", "| ACT | カット | 秒 | 静/動 | 平均energy | 平均音量 | 平均切迫度 | 台詞カット | 登場キャラ |",
         "|---|---:|---:|---|---:|---:|---:|---|---|"]
    for a in agg["acts"]:
        L.append(f"| {a['act']} | {a['shots']} | {a['seconds']} | {a['calm']}/{a['intense']} | "
                 f"{a['energy_mean']} | {a['loudness_mean']} | {a['urgency_mean']} | "
                 f"{a['dialogue_cuts'] or '-'} | {', '.join(a['chars'])} |")
    L += ["", "## キャラ画面時間", "", "| キャラ | 秒 | 占有率 |", "|---|---:|---:|"]
    for k, v in agg["character_seconds"].items():
        L.append(f"| {k} | {v} | {agg['character_share'][k] * 100:.1f}% |")
    L += ["", f"- 台詞カット: {agg['dialogue_cuts']}", f"- orb 可視カット: {agg['orb_visible_cuts']}",
          f"- 境界: I2V {agg['boundaries']['i2v_n']} 本（平均 {agg['boundaries']['i2v_mean']} dB）／"
          f"ハードカット {agg['boundaries']['hard_n']} 本（平均 {agg['boundaries']['hard_mean']} dB）",
          "", "## 自動検出した構造的問題", ""]
    for it in agg["issues"]:
        L.append(f"- {it}")
    L += ["", "## タイムライン", "",
          "| # | t | 秒 | 種別 | カット | キャラ | orb | カメラ | 切迫 | 感情 | energy | 台詞 |",
          "|---:|---:|---:|---|---|---|---|---|---:|---|---:|---|"]
    for r in rows:
        L.append(f"| {r['idx']} | {r['start']:.1f} | {r['dur']} | {r['type'][0].upper()} | `{r['clip']}` | "
                 f"{', '.join(c for c in r['chars'] if c != 'none') or '-'} | "
                 f"{'o' if r['orb'] else '-'} | {r['camera'] or '-'} | {r['urgency']} | "
                 f"{r['emotion'] or '-'} | {r['energy']} | {r['dialogue'] or '-'} |")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--edl", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", default=None)
    ap.add_argument("--acts", default="0-7,8-18,19-28,29-32")
    args = ap.parse_args()
    rows, bnd = collect(args.project, args.edl)
    agg = aggregate(rows, bnd, args.acts)
    res = dict(agg)
    res["rows"] = rows
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    json.dump(res, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(agg, ensure_ascii=False, indent=1))
    if args.md:
        write_md(args.md, agg, rows)


if __name__ == "__main__":
    main()

