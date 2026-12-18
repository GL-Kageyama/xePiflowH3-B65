#!/usr/bin/env python3
"""Anime expression/acting/movement verification runner.

Commands:
  verify_anime.py encode --phase p1 [--only all|text|r2v]
  verify_anime.py run --phase p1 [--group ...] [--cases ...] [--skip-existing]
  verify_anime.py status --phase p1
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import verify_long as vl  # noqa: E402
import verify_expressiveness as ve  # noqa: E402

HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
OUT_PREFIX = "anime_"
ANIME_DIR = os.path.join(ROOT, "verify_anime")
RESULTS = os.path.join(ANIME_DIR, "results.jsonl")
EVAL_DIR = os.path.join(ANIME_DIR, "eval")
COMFY_LOG = os.path.join(ROOT, "comfy.log")
MANIFEST = os.path.join(REPO_ROOT, "prompts", "anime", "manifest.json")
RUN_T2V = os.path.join(HERE, "run_pih3.py")
RUN_FRAME = os.path.join(HERE, "run_pih3_framed_cached.py")
RUN_I2V = os.path.join(HERE, "run_pih3_i2v_cached.py")
RUN_STD = os.path.join(HERE, "run_h3_standard.py")
RUN_CN = os.path.join(HERE, "run_h3_controlnet.py")
ENCODE_R2V = os.path.join(HERE, "encode_r2v_cond.py")


def log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    os.makedirs(ANIME_DIR, exist_ok=True)
    with open(os.path.join(ANIME_DIR, "batch.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def post(path, data=None, timeout=60):
    req = urllib.request.Request(URL + path, data=json.dumps(data).encode() if data else None,
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def prompt_text(path):
    full = path if os.path.isabs(path) else os.path.join(REPO_ROOT, path)
    return open(full, encoding="utf-8").read().strip("\n")


def sha1_text(t):
    return hashlib.sha1(t.encode()).hexdigest()


def cond_path(prompt):
    return os.path.join(ROOT, "cond", sha1_text(prompt) + ".pt")


def r2v_cond_path(name):
    return os.path.join(ROOT, "cond_r2v", name + ".pt")


def case_cond_path(case, prompt):
    ct = case.get("cond_type", "t2v")
    if ct == "r2v":
        return r2v_cond_path(case["cond_name"])
    if ct == "frame":
        return os.path.join(ROOT, "cond_frame", case["cond_name"] + ".pt")
    if ct == "i2v":
        return os.path.join(ROOT, "cond_i2v", case["cond_name"] + ".pt")
    return cond_path(prompt)


def load_manifest():
    return json.load(open(MANIFEST, encoding="utf-8"))


def select_cases(cases, phase=None, group=None, ids=None, style=None):
    if phase and phase != "all":
        cases = [c for c in cases if c.get("phase") == phase]
    if group:
        groups = {x.strip() for x in group.split(",") if x.strip()}
        cases = [c for c in cases if c.get("group") in groups]
    if style:
        styles = {x.strip() for x in style.split(",") if x.strip()}
        cases = [c for c in cases if c.get("style") in styles]
    if ids and ids != "all":
        sel = {x.strip() for x in ids.split(",") if x.strip()}
        cases = [c for c in cases if c["id"] in sel]
    return cases


def append_result(rec):
    os.makedirs(ANIME_DIR, exist_ok=True)
    with open(RESULTS, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def run_graph(graph, label):
    t0 = time.time()
    pid = post("/prompt", {"prompt": graph})["prompt_id"]
    while True:
        h = post("/history/" + pid)
        if pid in h:
            break
        time.sleep(1)
    h = h[pid]
    wall = round(time.time() - t0, 1)
    status = h.get("status", {}).get("status_str", "unknown")
    log(f"ENCODE {label}: status={status} wall={wall}s")
    if status != "success":
        print(json.dumps(h.get("status", {}).get("messages", [])[-5:], indent=1)[:4000])
        raise SystemExit(1)
    return wall


def cmd_encode(args):
    cases = select_cases(load_manifest(), phase=args.phase, ids=args.cases)
    t2v = {}
    r2v = []
    for c in cases:
        ct = c.get("cond_type", "t2v")
        if ct == "t2v":
            p = prompt_text(c["prompt_file"])
            t2v[sha1_text(p)] = p
        elif ct == "r2v":
            if not os.path.exists(case_cond_path(c, "")) and all(x.get("cond_name") != c.get("cond_name") for x in r2v):
                r2v.append(c)
    frame_cases = [c for c in cases if c.get("cond_type") == "frame" and not os.path.exists(case_cond_path(c, ""))]
    missing_text = [(sha, p) for sha, p in t2v.items() if not os.path.exists(cond_path(p))]
    log(f"ENCODE {args.phase}: unique_text={len(t2v)} missing_text={len(missing_text)} missing_r2v={len(r2v)} missing_frame={len(frame_cases)}")
    if missing_text and args.only in ("all", "text"):
        graph = {"1": {"class_type": "CLIPLoader", "inputs": {
            "clip_name": os.environ.get("CLIP", "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"),
            "type": "minimax", "device": "default"}}}
        for i, (sha, p) in enumerate(missing_text):
            graph[str(i + 2)] = {"class_type": "H3CondSave", "inputs": {"clip": ["1", 0], "prompt": p}}
        run_graph(graph, f"{args.phase}_text")
        left = [sha for sha, p in missing_text if not os.path.exists(cond_path(p))]
        log(f"ENCODE text saved={len(missing_text) - len(left)} missing_after={len(left)}")
    if r2v and args.only in ("all", "r2v"):
        for c in r2v:
            spec = os.path.join(REPO_ROOT, c["spec_file"])
            cp = case_cond_path(c, "")
            t0 = time.time()
            r = subprocess.run([sys.executable, ENCODE_R2V, c["cond_name"], spec], cwd=HERE,
                               capture_output=True, text=True, timeout=3600)
            ok = os.path.exists(cp)
            log(f"ENCODE r2v {c['id']}: rc={r.returncode} exists={ok} wall={round(time.time()-t0,1)}s")
            if r.returncode != 0 or not ok:
                print((r.stdout or "")[-1500:])
                print((r.stderr or "")[-1500:])
                raise SystemExit(1)
    if frame_cases and args.only in ("all", "frame"):
        graph = {
            "1": {"class_type": "CLIPLoader", "inputs": {"clip_name": os.environ.get("CLIP", "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"), "type": "minimax", "device": "default"}},
            "2": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_int8_convrot.safetensors"}},
        }
        nid = 3
        for c in frame_cases:
            spec = c.get("frame_inputs") or {}
            common = {"clip": ["1", 0], "vae": ["2", 0], "name": c["cond_name"], "prompt": prompt_text(c["prompt_file"]),
                      "width": int(c["width"]), "height": int(c["height"]), "length": int(c["frames"])}
            for slot in ("first", "last"):
                fname = spec.get(slot)
                if fname:
                    graph[str(nid)] = {"class_type": "LoadImage", "inputs": {"image": fname}}
                    common[slot + "_image"] = [str(nid), 0]
                    nid += 1
            graph[str(nid)] = {"class_type": "H3FrameCondSave", "inputs": common}
            nid += 1
        run_graph(graph, f"{args.phase}_frame")
        left = [c["cond_name"] for c in frame_cases if not os.path.exists(case_cond_path(c, ""))]
        log(f"ENCODE frame saved={len(frame_cases) - len(left)} missing_after={len(left)}")
    log("ENCODE_DONE")


def cmd_run(args):
    cases = select_cases(load_manifest(), phase=args.phase, group=args.group, ids=args.cases, style=getattr(args, "style", None))
    done = set()
    if args.skip_existing and os.path.exists(RESULTS):
        for line in open(RESULTS, encoding="utf-8"):
            if line.strip():
                try:
                    rr = json.loads(line)
                    if rr.get("phase") == args.phase and rr.get("ok"):
                        done.add(rr.get("id"))
                except Exception:
                    pass
    cases = [c for c in cases if c["id"] not in done]
    style_rank = {"st_cel": 0, "st_water": 1, "st_sketch": 2, "st_r2v": 3}
    cases = sorted(cases, key=lambda c: (0 if c.get("mode") == "pih3" else 1,
                                         style_rank.get(c.get("style"), 9), c["id"]))
    log(f"RUN {args.phase}: {len(cases)} cases")
    for case in cases:
        cid = case["id"]
        prompt = prompt_text(case["prompt_file"])
        ct = case.get("cond_type", "t2v")
        mode = case.get("mode", "pih3")
        cp = case_cond_path(case, prompt)
        out_name = f"{OUT_PREFIX}{cid}"
        out = os.path.join(ROOT, "ComfyUI", "output", "pih3", out_name + "_00001_.mp4")
        rec = {
            "phase": args.phase, "id": cid, "group": case.get("group"), "name": case.get("name"),
            "char": case.get("char"), "style": case.get("style"), "chars": case.get("chars"),
            "prompt_file": case["prompt_file"], "prompt_sha1": sha1_text(prompt), "prompt": prompt,
            "cond_type": ct, "cond_name": case.get("cond_name"), "cond": cp,
            "mode": mode, "lora": case.get("lora"), "lora_strength": case.get("lora_strength"),
            "lora2": case.get("lora2"), "lora2_strength": case.get("lora2_strength"),
            "width": int(case["width"]), "height": int(case["height"]), "frames": int(case["frames"]),
            "seed": int(case.get("seed", 42)), "steps": int(case.get("steps", 2)),
            "control_file": case.get("control_file"),
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "output": out,
        }
        if not os.path.exists(cp):
            rec.update({"ok": False, "status": "cond_missing"})
            append_result(rec)
            log(f"FAIL {cid}: cond missing {cp}")
            if not args.keep_going:
                break
            continue
        if os.path.exists(out) and not getattr(args, "skip_existing", False):
            archived = out.replace("_00001_.mp4", f"_prev_{int(time.time())}.mp4")
            try:
                os.rename(out, archived)
                log(f"ARCHIVED old output {cid} -> {os.path.basename(archived)}")
            except Exception as e:
                log(f"WARN archive failed {cid}: {e}")
        offset = os.path.getsize(COMFY_LOG) if os.path.exists(COMFY_LOG) else 0
        vl.cgroup_mem(reset_peak=True)
        env = os.environ.copy()
        env.update({"XEPI_ROOT": ROOT, "COMFY": URL, "STEPS": str(rec["steps"]), "PYTHONUNBUFFERED": "1"})
        if case.get("lora"):
            env["LORA"] = case["lora"]
            env["LORA_STRENGTH"] = str(case.get("lora_strength", 1.0))
        if case.get("lora2"):
            env["LORA2"] = case["lora2"]
            env["LORA2_STRENGTH"] = str(case.get("lora2_strength", 1.0))
        if mode == "standard":
            env["COND_TYPE"] = ct
            env["COND_NAME"] = case.get("cond_name") or ""
            if ct == "r2v":
                env.setdefault("UNET", "minimax_h3_ref2va_pruned_int8_convrot.safetensors")
            if ct == "t2v":
                env.update({"H3_PROMPT": prompt, "COND_CACHE": "1"})
            cmd = [sys.executable, RUN_STD, out_name, str(rec["width"]), str(rec["height"]), str(rec["frames"]), str(rec["seed"])]
        elif mode == "controlnet":
            env["COND_NAME"] = case.get("cond_name") or ""
            env.setdefault("UNET", "minimax_h3_ref2va_pruned_int8_convrot.safetensors")
            env["CONTROL_FILE"] = case["control_file"]
            env["STRENGTH"] = str(case.get("strength", 1.0))
            if case.get("mask_file"):
                env["MASK_FILE"] = case["mask_file"]
            if case.get("source_file"):
                env["SOURCE_FILE"] = case["source_file"]
            cmd = [sys.executable, RUN_CN, out_name, str(rec["width"]), str(rec["height"]), str(rec["frames"]), str(rec["seed"])]
        elif ct == "frame":
            cmd = [sys.executable, RUN_FRAME, out_name, case["cond_name"], str(rec["width"]), str(rec["height"]), str(rec["frames"]), str(rec["seed"])]
        elif ct == "i2v":
            cmd = [sys.executable, RUN_I2V, out_name, case["cond_name"], str(rec["width"]), str(rec["height"]), str(rec["frames"]), str(rec["seed"])]
        else:
            env.update({"H3_PROMPT": prompt, "COND_CACHE": "1"})
            cmd = [sys.executable, RUN_T2V, out_name, str(rec["width"]), str(rec["height"]), str(rec["frames"]), str(rec["seed"])]
        t0 = time.time()
        try:
            r = subprocess.run(cmd, cwd=HERE, env=env, capture_output=True, text=True, timeout=7200)
            info = ve.parse_runner_json(r.stdout)
            rec["wall"] = round(time.time() - t0, 1)
            rec["status"] = info.get("status", "error")
            rec["ok"] = bool(r.returncode == 0 and info.get("status") == "success" and os.path.exists(out))
            rec["size"] = os.path.getsize(out) if os.path.exists(out) else 0
            if not rec["ok"]:
                rec["runner_stdout"] = (r.stdout or "")[-1200:]
                rec["stderr"] = (r.stderr or "")[-1200:]
        except Exception as e:
            rec["wall"] = round(time.time() - t0, 1)
            rec["status"] = "exception"
            rec["ok"] = False
            rec["error"] = str(e)
        rec.update(vl.parse_log_since(offset))
        mem = vl.cgroup_mem()
        for k in ("memory.peak", "memory.swap.peak"):
            if k in mem:
                rec[k] = mem[k]
        if os.path.exists(out):
            rec.update(ve.eval_video(out, outdir=EVAL_DIR))
        append_result(rec)
        log(f"{'OK' if rec.get('ok') else 'FAIL'} {cid} {case.get('name')} wall={rec.get('wall')}s denoise={rec.get('denoise_s')}s size={rec.get('size')} status={rec.get('status')}")
        if not rec.get("ok") and not args.keep_going:
            log(f"stopping after failure at {cid}")
            break
    log("RUN_DONE")


def cmd_status(args):
    if not os.path.exists(RESULTS):
        print("no results yet")
        return
    rows = [json.loads(l) for l in open(RESULTS, encoding="utf-8") if l.strip()]
    rows = [r for r in rows if args.phase in (None, "all") or r.get("phase") == args.phase]
    for r in rows:
        print(f"{r.get('id',''):34} ok={str(r.get('ok')):5} wall={str(r.get('wall','')):>7} denoise={str(r.get('denoise_s','')):>7} size={str(r.get('size','')):>8} diff={str(r.get('diff_mean','')):>5} status={r.get('status')}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    ep = sub.add_parser("encode")
    ep.add_argument("--phase", default="p1")
    ep.add_argument("--only", choices=["all", "text", "r2v", "frame"], default="all")
    ep.add_argument("--cases", default="all")
    rp = sub.add_parser("run")
    rp.add_argument("--phase", default="p1")
    rp.add_argument("--group", default="")
    rp.add_argument("--style", default="")
    rp.add_argument("--cases", default="all")
    rp.add_argument("--keep-going", action="store_true")
    rp.add_argument("--skip-existing", action="store_true")
    sp = sub.add_parser("status")
    sp.add_argument("--phase", default="p1")
    args = ap.parse_args()
    if args.cmd == "encode":
        cmd_encode(args)
    elif args.cmd == "run":
        cmd_run(args)
    else:
        cmd_status(args)


if __name__ == "__main__":
    main()

