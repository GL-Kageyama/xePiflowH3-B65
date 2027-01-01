#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全体検品（L1–L8）のオーケストレータ — `audit_config.json` 1 枚で作品を検品する。

usage:
    python3 scripts/film_audit.py --project projects/<name> [--config <json>] \
        [--layers L4,L5,L6,L7,L8] [--skip-vlm] [--deep] [--stop-comfy] [--validate]

動作:
  1) config / EDL の検証（--validate）
  2) （--layers 指定時）各層のスクリプトを順に実行
  3) すべての層の出力 JSON を集めて targets を評価し、
     results/audit/summary.json と qa/audit/summary.md（PASS/FAIL 表）を出す

targets の metric は config の targets[].metric。structure_audit の指標名に加えて
`rhythm_*` / `tier_pass_pct` / `review_fast::*` / `review_final::*` が使える。
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audit_common as ac  # noqa: E402

PY = sys.executable


def run(cmd, log):
    with open(log, "a", encoding="utf-8") as f:
        f.write("\n$ " + " ".join(str(c) for c in cmd) + "\n")
        f.flush()
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT)
    return r.returncode


def validate(project, cfg):
    errs = []
    for key in ("film", "edl"):
        p = ac.pjoin(project, cfg.get(key))
        if not p or not os.path.exists(p):
            errs.append(f"missing {key}: {cfg.get(key)}")
    edl = ac.pjoin(project, cfg.get("edl"))
    if edl and os.path.exists(edl):
        cuts, total = ac.load_edl(edl)
        if [c.get("idx") for c in cuts] != list(range(len(cuts))):
            errs.append("edl idx not contiguous from 0")
        for c in cuts:
            miss = [k for k in ("clip", "idx", "start", "dur") if k not in c]
            if miss:
                errs.append(f"edl cut {c.get('idx')} missing {miss}")
    return errs


def gather(project, cfg):
    """層ごとの出力を集めてメトリクス辞書を作る。"""
    inp = cfg.get("inputs") or {}
    M = {}

    def p(rel, fallback=None):
        q = ac.pjoin(project, rel) if rel else None
        if q and os.path.exists(q):
            return q
        if fallback:
            q2 = ac.pjoin(project, fallback)
            if os.path.exists(q2):
                return q2
        return None

    st = ac.load_json(p(inp.get("structure"), "results/audit/structure.json")) or {}
    M.update(st.get("metrics") or {})
    M["_structure_checks"] = st.get("checks", [])
    rh = ac.load_json(p(inp.get("rhythm"), "results/rhythm_v2.json")) or {}
    for k, v in (rh.get("design_metrics") or {}).items():
        M[f"rhythm_{k}"] = v
    M["_rhythm_checks"] = rh.get("checks", {})
    it = ac.load_json(p(inp.get("intensity"), "results/intensity_v2.json")) or {}
    if it:
        vals = list(it.values()) if isinstance(it, dict) else []
        ok = sum(1 for v in vals if isinstance(v, dict) and v.get("verdict") == "PASS")
        M["tier_pass_pct"] = round(ok / len(vals), 3) if vals else None
        M["tier_n"] = len(vals)
    for key in ("review", "review_fast", "review_final"):
        rv = ac.load_json(p(inp.get(key))) or {}
        for mid, r in (rv.items() if isinstance(rv, dict) else []):
            rj = (r or {}).get("review") or {}
            tag = "fast" if ("8B" in str(mid) or "8b" in str(mid)) else "final"
            for k in ("score", "setup_payoff", "ending", "clarity_who_what_why", "pacing"):
                if k in rj:
                    M[f"review_{tag}::{k}"] = rj[k]
    return M


def eval_targets(cfg, M):
    out = []
    st_checks = {c.get("id"): c for c in (M.pop("_structure_checks", None) or [])}
    for t in (cfg.get("targets") or []):
        metric = t["metric"]
        flt = t.get("filter") or {}
        layer = str(t.get("layer", "")).upper()
        if t.get("id") in st_checks:
            c = st_checks[t["id"]]
            out.append({"id": t.get("id"), "layer": t.get("layer", "L8"), "metric": c["metric"],
                        "filter": c.get("filter") or {}, "op": c["op"], "value": c["value"],
                        "got": c["got"], "pass": c["pass"]})
            continue
        if metric in ("character_arc_steps", "first_appearance_pct", "screen_share") and flt.get("character"):
            got = M.get(f"{metric}::{flt['character']}")
        elif metric.startswith("final_"):
            got = M.get(f"review_final::{metric[6:]}")
        elif metric.startswith("fast_"):
            got = M.get(f"review_fast::{metric[5:]}")
        elif metric in ("review_score", "setup_payoff", "ending", "pacing", "clarity_who_what_why"):
            tag = "final" if layer in ("L8VLM_FINAL", "L8VF") else "fast"
            got = M.get(f"review_{tag}::{metric}") or M.get(f"review_fast::{metric}")
        else:
            got = M.get(metric)
        op, val = t.get("op", ">="), t.get("value")
        ok = None
        if got is not None and val is not None:
            ok = {"<=": got <= val, ">=": got >= val, "==": got == val,
                  "<": got < val, ">": got > val}.get(op)
        out.append({"id": t.get("id"), "layer": layer, "metric": metric, "filter": flt,
                    "op": op, "value": val, "got": got, "pass": ok})
    return out


def write_summary(cfg, results, path_md, path_json):
    n_pass = sum(1 for r in results if r["pass"])
    n_fail = sum(1 for r in results if r["pass"] is False)
    L = [f"# 全体検品サマリ — {cfg.get('title', '')}", "",
         f"- 作品: `{cfg.get('film')}`",
         f"- 判定: **PASS {n_pass} / FAIL {n_fail} / n/a {len(results) - n_pass - n_fail}**", "",
         "| ID | 層 | 指標 | 条件 | 実測 | 判定 |", "|---|---|---|---|---:|---|"]
    for r in results:
        fl = ",".join(f"{k}={v}" for k, v in (r["filter"] or {}).items())
        L.append(f"| {r['id']} | {r['layer']} | `{r['metric']}`{(' (' + fl + ')') if fl else ''} | "
                 f"{r['op']} {r['value']} | {r['got']} | "
                 f"**{'PASS' if r['pass'] else ('FAIL' if r['pass'] is False else 'n/a')}** |")
    os.makedirs(os.path.dirname(path_md) or ".", exist_ok=True)
    open(path_md, "w", encoding="utf-8").write("\n".join(L) + "\n")
    json.dump({"results": results, "pass": n_pass, "fail": n_fail},
              open(path_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return n_pass, n_fail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--config", default=None)
    ap.add_argument("--layers", default="", help="実行する層（例 L4,L6,L8）")
    ap.add_argument("--skip-vlm", action="store_true")
    ap.add_argument("--deep", action="store_true")
    ap.add_argument("--stop-comfy", action="store_true")
    ap.add_argument("--validate", action="store_true")
    args = ap.parse_args()
    project = os.path.abspath(args.project)
    cfg = ac.load_config(project, args.config)
    raw_dir = ac.pjoin(project, cfg.get("raw_dir", "results/audit"))
    out_dir = ac.pjoin(project, cfg.get("out_dir", "qa/audit"))
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    log = os.path.join(raw_dir, "film_audit.log")

    if args.validate:
        errs = validate(project, cfg)
        print("VALIDATE:", "OK" if not errs else errs)
        if errs:
            return 1
    if args.stop_comfy:
        subprocess.run(["pkill", "-f", "main.py --listen 127.0.0.1 --port 8189"],
                       capture_output=True)
    layers = [x.strip().upper() for x in args.layers.split(",") if x.strip()]
    inp = cfg.get("inputs") or {}
    if layers:
        if "L8" in layers:
            cmd = [PY, os.path.join(HERE, "structure_audit.py"), "--project", project]
            if args.config:
                cmd += ["--config", args.config]
            print("L8 structure ->", run(cmd, log))
        if "L4" in layers and inp.get("boundary"):
            cmd = [PY, os.path.join(HERE, "boundary_audit.py"),
                   "--edl", ac.pjoin(project, inp.get("edl") or cfg.get("edl")),
                   "--auto-i2v", "--out", ac.pjoin(project, inp["boundary"])]
            print("L4 boundary ->", run(cmd, log))
        if "L6" in layers and inp.get("rhythm"):
            cmd = [PY, os.path.join(HERE, "rhythm_audit.py"),
                   "--edl", ac.pjoin(project, inp.get("edl") or cfg.get("edl")),
                   "--metrics", ac.pjoin(project, "results/motion"),
                   "--out", ac.pjoin(project, inp["rhythm"]), "--config", args.config or ""]
            print("L6 rhythm ->", run(cmd, log))

    M = gather(project, cfg)
    results = eval_targets(cfg, M)
    md = os.path.join(out_dir, "summary.md")
    js = os.path.join(raw_dir, "summary.json")
    n_pass, n_fail = write_summary(cfg, results, md, js)
    print(f"SUMMARY: PASS {n_pass} / FAIL {n_fail} -> {md}")
    for r in results:
        if r["pass"] is False:
            print(f"  FAIL {r['id']} {r['metric']} got={r['got']} need {r['op']} {r['value']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())