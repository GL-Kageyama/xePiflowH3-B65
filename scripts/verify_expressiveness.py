#!/usr/bin/env python3
"""Expressiveness verification runner for MiniMax H3 / pi-H3 1.5 DWD (B65).

Commands:
  verify_expressiveness.py encode --phase s0 [--only all|text|frame]
  verify_expressiveness.py run --phase s0 [--cases id1,id2] [--group A,B] [--keep-going]
  verify_expressiveness.py status --phase s0
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import verify_long as vl  # noqa: E402
import make_expressiveness_workflows as mw  # noqa: E402

HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
EXP_DIR = os.path.join(ROOT, "verify_express")
RESULTS = os.path.join(EXP_DIR, "results.jsonl")
COMFY_LOG = os.path.join(ROOT, "comfy.log")
RUN_T2V = os.path.join(HERE, "run_pih3.py")
RUN_FRAME = os.path.join(HERE, "run_pih3_framed_cached.py")
RUN_I2V = os.path.join(HERE, "run_pih3_i2v_cached.py")
RUN_STD = os.path.join(HERE, "run_h3_standard.py")
RUN_CN = os.path.join(HERE, "run_h3_controlnet.py")
FRAME_INPUTS = {
    "s0_g1_fl2va": {"first": "express/fl2_first.png", "last": "express/fl2_last.png"},
    "s0_g2_l2va": {"last": "express/fl2_last.png"},
}


def log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    os.makedirs(EXP_DIR, exist_ok=True)
    with open(os.path.join(EXP_DIR, "batch.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def post(path, data=None, timeout=60):
    req = urllib.request.Request(
        URL + path,
        data=json.dumps(data).encode() if data else None,
        headers={"Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def prompt_text(path):
    full = path if os.path.isabs(path) else os.path.join(REPO_ROOT, path)
    with open(full, encoding="utf-8") as f:
        return f.read().strip("\n")


def sha1_text(t):
    return hashlib.sha1(t.encode()).hexdigest()


def cond_path(prompt):
    return os.path.join(ROOT, "cond", sha1_text(prompt) + ".pt")


def frame_cond_path(name):
    return os.path.join(ROOT, "cond_frame", name + ".pt")


def i2v_cond_path(name):
    return os.path.join(ROOT, "cond_i2v", name + ".pt")


def r2v_cond_path(name):
    return os.path.join(ROOT, "cond_r2v", name + ".pt")


def case_cond_path(case, prompt):
    ct = case.get("cond_type", "t2v")
    if ct == "frame":
        return frame_cond_path(case["cond_name"])
    if ct == "i2v":
        return i2v_cond_path(case["cond_name"])
    if ct == "r2v":
        return r2v_cond_path(case["cond_name"])
    return cond_path(prompt)


def load_manifest(phase):
    with open(os.path.join(REPO_ROOT, "prompts", "express", f"{phase}_manifest.json"), encoding="utf-8") as f:
        return json.load(f)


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
    phase = args.phase
    cases = load_manifest(phase)
    t2v_prompts = {}
    for c in cases:
        if c.get("cond_type", "t2v") == "t2v":
            t2v_prompts[sha1_text(prompt_text(c["prompt_file"]))] = prompt_text(c["prompt_file"])
    missing_text = [(sha, p) for sha, p in t2v_prompts.items() if not os.path.exists(cond_path(p))]
    log(f"ENCODE {phase}: unique text prompts={len(t2v_prompts)} missing={len(missing_text)}")
    if missing_text and args.only in ("all", "text"):
        graph = {
            "1": {"class_type": "CLIPLoader", "inputs": {
                "clip_name": os.environ.get("CLIP", "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"),
                "type": "minimax", "device": "default"}},
        }
        for i, (sha, p) in enumerate(missing_text):
            graph[str(i + 2)] = {"class_type": "H3CondSave", "inputs": {"clip": ["1", 0], "prompt": p}}
        run_graph(graph, f"{phase}_text")
        missing_now = [sha for sha, p in missing_text if not os.path.exists(cond_path(p))]
        log(f"ENCODE text saved={len(missing_text) - len(missing_now)} missing_after={len(missing_now)}")
    frame_cases = [c for c in cases if c.get("cond_type") in ("frame", "i2v")]
    missing_frames = [c for c in frame_cases if not os.path.exists(case_cond_path(c, prompt_text(c["prompt_file"])))]
    log(f"ENCODE {phase}: frame/i2v cases={len(frame_cases)} missing={len(missing_frames)}")
    if missing_frames and args.only in ("all", "frame"):
        graph = {
            "1": {"class_type": "CLIPLoader", "inputs": {
                "clip_name": os.environ.get("CLIP", "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"),
                "type": "minimax", "device": "default"}},
            "2": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_int8_convrot.safetensors"}},
        }
        next_id = 3
        load_nodes = {}

        def get_image_node(fname):
            nonlocal next_id
            if fname not in load_nodes:
                key = f"img{next_id}"
                graph[key] = {"class_type": "LoadImage", "inputs": {"image": fname}}
                load_nodes[fname] = (key, next_id)
                next_id += 1
            return load_nodes[fname][0]

        for c in missing_frames:
            spec = c.get("frame_inputs") or FRAME_INPUTS.get(c["cond_name"], {})
            if not spec:
                log(f"FAIL inputs unknown for {c['cond_name']}")
                continue
            ct = c.get("cond_type", "frame")
            common = {"clip": ["1", 0], "vae": ["2", 0], "name": c["cond_name"],
                      "prompt": prompt_text(c["prompt_file"]),
                      "width": int(c["width"]), "height": int(c["height"])}
            if ct == "frame":
                node = {"class_type": "H3FrameCondSave", "inputs": dict(common, length=int(c["frames"]))}
                for slot, fname in spec.items():
                    node["inputs"][slot + "_image"] = [get_image_node(fname), 0]
            else:
                node = {"class_type": "H3I2VCondSave", "inputs": dict(common)}
                node["inputs"]["image"] = [get_image_node(spec.get("image") or spec.get("first")), 0]
            graph[str(next_id)] = node
            next_id += 1
        run_graph(graph, f"{phase}_frame")
        missing_now = [c["cond_name"] for c in missing_frames if not os.path.exists(case_cond_path(c, prompt_text(c["prompt_file"])))]
        log(f"ENCODE frame/i2v saved={len(missing_frames) - len(missing_now)} missing_after={len(missing_now)}")


def eval_video(video, outdir=None):
    stats = vl.probe_video(video)
    outdir = outdir or os.path.join(EXP_DIR, "eval")
    os.makedirs(outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(video))[0]
    try:
        import av
        import numpy as np
        from PIL import Image, ImageDraw
    except Exception as e:
        stats["eval_error"] = str(e)
        return stats
    dur = stats.get("format_duration") or stats.get("video_duration") or 0
    imgs = []
    for pct in (0.0, 0.25, 0.5, 0.75, 0.98):
        t = max(0.0, dur * pct - (0.05 if pct > 0 else 0))
        png = os.path.join(outdir, f"{base}_p{int(pct * 100):02d}.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", png], timeout=60)
        if os.path.exists(png):
            im = Image.open(png).convert("RGB").resize((320, 180))
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, 70, 16], fill=(0, 0, 0))
            d.text((3, 2), f"{int(pct * 100)}%", fill=(255, 255, 255))
            imgs.append(im)
    if imgs:
        sheet = Image.new("RGB", (320 * len(imgs), 180), (0, 0, 0))
        for i, im in enumerate(imgs):
            sheet.paste(im, (320 * i, 0))
        sp = os.path.join(outdir, f"contact_{base}.png")
        sheet.save(sp)
        stats["contact_sheet"] = sp
    try:
        c = av.open(video)
        stream = c.streams.video[0]
        prev = None
        diffs = []
        for frame in c.decode(stream):
            arr = frame.to_ndarray(format="rgb24")[::8, ::8].astype("float32").mean(axis=2)
            if prev is not None:
                diffs.append(float(abs(arr - prev).mean()))
            prev = arr
        if diffs:
            stats["diff_n"] = len(diffs)
            stats["diff_mean"] = round(sum(diffs) / len(diffs), 2)
            stats["diff_min"] = round(min(diffs), 2)
            stats["diff_max"] = round(max(diffs), 2)
            stats["diff_last10_mean"] = round(sum(diffs[-10:]) / len(diffs[-10:]), 2)
            with open(os.path.join(outdir, f"frame_diff_{base}.json"), "w", encoding="utf-8") as f:
                json.dump({k: stats[k] for k in ("diff_n", "diff_mean", "diff_min", "diff_max", "diff_last10_mean")}, f, indent=1)
    except Exception as e:
        stats["diff_error"] = str(e)
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", video, "-af", "volumedetect", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=90)
        m = re.findall(r"mean_volume:\s*(-?[0-9.]+) dB", r.stderr)
        if m:
            stats["audio_mean_db"] = float(m[-1])
        m = re.findall(r"max_volume:\s*(-?[0-9.]+) dB", r.stderr)
        if m:
            stats["audio_max_db"] = float(m[-1])
    except Exception as e:
        stats["audio_error"] = str(e)
    return stats


def append_result(rec):
    os.makedirs(EXP_DIR, exist_ok=True)
    with open(RESULTS, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def parse_runner_json(stdout):
    for line in reversed((stdout or "").strip().splitlines()):
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return {}


def cmd_run(args):
    phase = args.phase
    cases = load_manifest(phase)
    sel = None if args.cases in (None, "", "all") else set(x.strip() for x in args.cases.split(",") if x.strip())
    groups = None if not args.group else set(x.strip() for x in args.group.split(",") if x.strip())
    if sel:
        cases = [c for c in cases if c["id"] in sel]
    if groups:
        cases = [c for c in cases if c.get("group") in groups]
    done = set()
    if getattr(args, "skip_existing", False) and os.path.exists(RESULTS):
        for line in open(RESULTS, encoding="utf-8"):
            if line.strip():
                try:
                    rr = json.loads(line)
                    if rr.get("phase") == phase and rr.get("ok"):
                        done.add(rr.get("id"))
                except Exception:
                    pass
        cases = [c for c in cases if c["id"] not in done]
    log(f"RUN {phase}: {len(cases)} cases")
    for case in cases:
        cid = case["id"]
        prompt = prompt_text(case["prompt_file"])
        cond_type = case.get("cond_type", "t2v")
        mode = case.get("mode", "pih3")
        cp = case_cond_path(case, prompt)
        out_name = f"expr_{cid}_{case['name']}"
        out = os.path.join(ROOT, "ComfyUI", "output", "pih3", out_name + "_00001_.mp4")
        rec = {
            "phase": phase, "id": cid, "group": case.get("group"), "name": case.get("name"),
            "prompt_file": case["prompt_file"], "prompt_sha1": sha1_text(prompt), "prompt": prompt,
            "cond_type": cond_type, "cond_name": case.get("cond_name"), "cond": cp,
            "mode": mode, "lora": case.get("lora"), "lora_strength": case.get("lora_strength"),
            "lora2": case.get("lora2"), "lora2_strength": case.get("lora2_strength"),
            "width": int(case["width"]), "height": int(case["height"]), "frames": int(case["frames"]),
            "seed": int(case.get("seed", 42)), "steps": int(case.get("steps", 2)),
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "output": out,
        }
        if not os.path.exists(cp):
            rec.update({"ok": False, "status": "cond_missing"})
            append_result(rec)
            log(f"FAIL {cid}: cond missing {cp}")
            if not args.keep_going:
                break
            continue
        offset = os.path.getsize(COMFY_LOG) if os.path.exists(COMFY_LOG) else 0
        vl.cgroup_mem(reset_peak=True)
        env = os.environ.copy()
        env.update({"XEPI_ROOT": ROOT, "COMFY": URL, "STEPS": str(rec["steps"]), "PYTHONUNBUFFERED": "1"})
        if args.salt:
            env["SALT"] = str(args.salt)
        if case.get("lora"):
            env["LORA"] = case["lora"]
            env["LORA_STRENGTH"] = str(case.get("lora_strength", 1.0))
        if case.get("lora2"):
            env["LORA2"] = case["lora2"]
            env["LORA2_STRENGTH"] = str(case.get("lora2_strength", 1.0))
        if mode == "standard":
            env["COND_TYPE"] = cond_type
            env["COND_NAME"] = case.get("cond_name") or ""
            if cond_type == "r2v":
                env.setdefault("UNET", "minimax_h3_ref2va_pruned_int8_convrot.safetensors")
            if cond_type == "t2v":
                env.update({"H3_PROMPT": prompt, "COND_CACHE": "1"})
            cmd = [sys.executable, RUN_STD, out_name, str(rec["width"]), str(rec["height"]), str(rec["frames"]), str(rec["seed"])]
        elif mode == "controlnet":
            env["COND_NAME"] = case.get("cond_name") or ""
            env.setdefault("UNET", "minimax_h3_ref2va_pruned_int8_convrot.safetensors")
            env["CONTROL_FILE"] = case["control_file"]
            if case.get("mask_file"):
                env["MASK_FILE"] = case["mask_file"]
            if case.get("source_file"):
                env["SOURCE_FILE"] = case["source_file"]
            env["STRENGTH"] = str(case.get("strength", 1.0))
            cmd = [sys.executable, RUN_CN, out_name, str(rec["width"]), str(rec["height"]), str(rec["frames"]), str(rec["seed"])]
        elif cond_type == "frame":
            cmd = [sys.executable, RUN_FRAME, out_name, case["cond_name"], str(rec["width"]), str(rec["height"]), str(rec["frames"]), str(rec["seed"])]
        elif cond_type == "i2v":
            cmd = [sys.executable, RUN_I2V, out_name, case["cond_name"], str(rec["width"]), str(rec["height"]), str(rec["frames"]), str(rec["seed"])]
        else:
            env.update({"H3_PROMPT": prompt, "COND_CACHE": "1"})
            cmd = [sys.executable, RUN_T2V, out_name, str(rec["width"]), str(rec["height"]), str(rec["frames"]), str(rec["seed"])]
        t0 = time.time()
        try:
            r = subprocess.run(cmd, cwd=HERE, env=env, capture_output=True, text=True, timeout=7200)
            info = parse_runner_json(r.stdout)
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
            rec.update(eval_video(out))
        if rec.get("ok"):
            try:
                wfname = mw.build_and_install(case, prompt, rec)
                rec["workflow"] = wfname
            except Exception as e:
                rec["workflow_error"] = str(e)
                log(f"WARN {cid}: workflow generation failed: {e}")
        append_result(rec)
        log(f"{'OK' if rec.get('ok') else 'FAIL'} {cid} {case.get('name')} wall={rec.get('wall')}s denoise={rec.get('denoise_s')}s size={rec.get('size')} status={rec.get('status')} wf={rec.get('workflow')}")
        if not rec.get("ok") and not args.keep_going:
            log(f"stopping after failure at {cid}")
            break
    log("RUN_DONE")


def cmd_status(args):
    if not os.path.exists(RESULTS):
        print("no results yet")
        return
    rows = [json.loads(l) for l in open(RESULTS, encoding="utf-8") if l.strip()]
    rows = [r for r in rows if r.get("phase") == args.phase]
    print(f"{'id':8} {'name':20} {'ok':5} {'wall':>7} {'denoise':>8} {'size':>9} {'frames':>6} {'audio':>7} {'diff':>5} workflow")
    for r in rows:
        print(f"{r.get('id',''):8} {str(r.get('name',''))[:20]:20} {str(r.get('ok')):5} {str(r.get('wall','')):>7} {str(r.get('denoise_s','')):>8} {str(r.get('size','')):>9} {str(r.get('video_frames','')):>6} {str(r.get('audio_duration','')):>7} {str(r.get('diff_mean','')):>5} {r.get('workflow','')}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    ep = sub.add_parser("encode")
    ep.add_argument("--phase", default="s0")
    ep.add_argument("--only", choices=["all", "text", "frame"], default="all")
    rp = sub.add_parser("run")
    rp.add_argument("--phase", default="s0")
    rp.add_argument("--cases", default="all")
    rp.add_argument("--group", default="")
    rp.add_argument("--keep-going", action="store_true")
    rp.add_argument("--skip-existing", action="store_true")
    rp.add_argument("--salt", type=int, default=0)
    sp = sub.add_parser("status")
    sp.add_argument("--phase", default="s0")
    args = ap.parse_args()
    if args.cmd == "encode":
        cmd_encode(args)
    elif args.cmd == "run":
        cmd_run(args)
    else:
        cmd_status(args)


if __name__ == "__main__":
    main()



