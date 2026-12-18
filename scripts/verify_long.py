#!/usr/bin/env python3
"""Long-duration verification runner for MiniMax H3 / pi-H3 1.5 DWD (B65).

usage:
  verify_long.py sweep --prompt-file prompts/default_prompt.txt --lengths 124,209,277,362 --seed 42 [--tag balloon] [--width 864 --height 480] [--keep-going]
  verify_long.py eval --video <path>
  verify_long.py status

Results are appended to $XEPI_ROOT/verify_long/results.jsonl.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
VERIFY_DIR = os.path.join(ROOT, "verify_long")
RUN_PIH3 = os.path.join(HERE, "run_pih3.py")
COMFY_LOG = os.path.join(ROOT, "comfy.log")
RESULTS = os.path.join(VERIFY_DIR, "results.jsonl")


def log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    os.makedirs(VERIFY_DIR, exist_ok=True)
    with open(os.path.join(VERIFY_DIR, "batch.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def prompt_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read().strip("\n")


def cond_path(prompt):
    return os.path.join(ROOT, "cond", hashlib.sha1(prompt.encode()).hexdigest() + ".pt")


def find_scope():
    try:
        out = subprocess.check_output(
            ["systemctl", "--user", "list-units", "--type=scope", "--no-legend"],
            text=True, timeout=10)
        for line in out.splitlines():
            parts = line.split()
            if parts and parts[0].startswith("xepi-comfy"):
                return parts[0]
    except Exception:
        pass
    return None


def cgroup_mem(reset_peak=False):
    scope = find_scope()
    out = {}
    if not scope:
        return out
    d = f"/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice/{scope}"
    if not os.path.isdir(d):
        return out
    if reset_peak:
        try:
            with open(os.path.join(d, "memory.peak"), "w") as f:
                f.write("0")
            out["peak_reset"] = True
        except Exception:
            out["peak_reset"] = False
    for key in ("memory.peak", "memory.swap.peak", "memory.max", "memory.current", "memory.swap.current"):
        try:
            out[key] = int(open(os.path.join(d, key)).read().strip())
        except Exception:
            out[key] = None
    return out


def parse_log_since(offset):
    try:
        with open(COMFY_LOG, "rb") as f:
            f.seek(offset)
            data = f.read().decode("utf-8", "ignore")
    except Exception:
        return {}
    txt = data.replace("\r", "\n")
    res = {}
    m = re.findall(r"\[denoise\][^\n]*?:\s*([0-9.]+)\s*s", txt)
    if m:
        res["denoise_s"] = float(m[-1])
    m = re.findall(r"Prompt executed in ([0-9.]+) seconds", txt)
    if m:
        res["prompt_executed_s"] = float(m[-1])
    m = re.findall(r"loaded completely; ([0-9.]+) MB usable, ([0-9.]+) MB loaded", txt)
    if m:
        res["vram_usable_mb"] = float(m[-1][0])
        res["vram_loaded_mb"] = float(m[-1][1])
    m = re.findall(r"loaded partially; ([0-9.]+) MB usable, ([0-9.]+) MB loaded, ([0-9.]+) MB offloaded.*?lowvram patches:\s*(\d+)", txt)
    if m:
        res["vram_usable_mb"] = float(m[-1][0])
        res["vram_loaded_mb"] = float(m[-1][1])
        res["vram_offloaded_mb"] = float(m[-1][2])
        res["lowvram_patches"] = int(m[-1][3])
    m = re.findall(r"lowvram patches:\s*(\d+)", txt)
    if m and "lowvram_patches" not in res:
        res["lowvram_patches"] = int(m[-1])
    return res


def probe_video(path):
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
            text=True, timeout=60)
        d = json.loads(out)
        v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
        a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), {})
        return {
            "video_frames": int(v["nb_frames"]) if v.get("nb_frames") else None,
            "video_duration": float(v.get("duration", 0) or 0),
            "video_fps": v.get("avg_frame_rate") or v.get("r_frame_rate"),
            "video_dim": f"{v.get('width')}x{v.get('height')}",
            "video_codec": v.get("codec_name"),
            "audio_duration": float(a.get("duration", 0) or 0),
            "audio_channels": a.get("channels"),
            "audio_sample_rate": a.get("sample_rate"),
            "audio_codec": a.get("codec_name"),
            "format_duration": float(d.get("format", {}).get("duration", 0) or 0),
        }
    except Exception as e:
        return {"probe_error": str(e)}


def append_result(rec):
    os.makedirs(VERIFY_DIR, exist_ok=True)
    with open(RESULTS, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def run_single(name, frames, width, height, seed, prompt, salt=0, phase="sweep"):
    cp = cond_path(prompt)
    out = os.path.join(ROOT, "ComfyUI", "output", "pih3", name + "_00001_.mp4")
    if not os.path.exists(cp):
        rec = {"phase": phase, "name": name, "frames": frames, "seed": seed, "ok": False,
               "status": "cond_missing", "cond": cp, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        append_result(rec)
        log(f"FAIL {name}: cond missing {cp}")
        return rec
    offset = os.path.getsize(COMFY_LOG) if os.path.exists(COMFY_LOG) else 0
    cgroup_mem(reset_peak=True)
    env = os.environ.copy()
    env.update({"H3_PROMPT": prompt, "COND_CACHE": "1", "XEPI_ROOT": ROOT, "COMFY": URL})
    if salt:
        env["SALT"] = str(salt)
    t0 = time.time()
    rec = {"phase": phase, "name": name, "frames": frames, "width": width, "height": height,
           "seed": seed, "cond": cp, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        r = subprocess.run(
            [sys.executable, RUN_PIH3, name, str(width), str(height), str(frames), str(seed)],
            cwd=HERE, env=env, capture_output=True, text=True, timeout=7200)
        info = None
        for line in reversed((r.stdout or "").strip().splitlines()):
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    info = obj
                    break
            except Exception:
                pass
        rec["wall"] = round(time.time() - t0, 1)
        rec["status"] = (info or {}).get("status", "error")
        rec["ok"] = bool(r.returncode == 0 and info and info.get("status") == "success" and os.path.exists(out))
        rec["size"] = os.path.getsize(out) if os.path.exists(out) else 0
        rec["output"] = out
        if not rec["ok"]:
            rec["stderr"] = (r.stderr or "")[-800:]
    except Exception as e:
        rec["wall"] = round(time.time() - t0, 1)
        rec["status"] = "exception"
        rec["ok"] = False
        rec["error"] = str(e)
    rec.update(parse_log_since(offset))
    rec.update({k: v for k, v in cgroup_mem().items() if k in ("memory.peak", "memory.swap.peak")})
    if os.path.exists(out):
        rec.update(probe_video(out))
    append_result(rec)
    log(f"{'OK' if rec.get('ok') else 'FAIL'} {name} frames={frames} wall={rec.get('wall')}s denoise={rec.get('denoise_s')}s size={rec.get('size')} status={rec.get('status')}")
    return rec


def cmd_sweep(args):
    prompt = prompt_text(args.prompt_file)
    lengths = [int(x) for x in args.lengths.split(",") if x.strip()]
    log(f"SWEEP start tag={args.tag} lengths={lengths} seed={args.seed} {args.width}x{args.height} cond={os.path.basename(cond_path(prompt))}")
    for frames in lengths:
        name = f"long_{args.tag}_{frames}f_s{args.seed}" + (f"_salt{args.salt}" if args.salt else "")
        rec = run_single(name, frames, args.width, args.height, args.seed, prompt, salt=args.salt)
        if not rec.get("ok") and not args.keep_going:
            log(f"stopping sweep after failure at {frames}f (use --keep-going to continue)")
            break
    log("SWEEP_DONE")


def cmd_motifs(args):
    manifest = json.load(open(os.path.join(REPO_ROOT, "prompts", "verify", "manifest.json"), encoding="utf-8"))
    ids = [int(x) for x in args.cases.split(",") if x.strip()]
    log(f"MOTIFS start length={args.length} cases={ids} {args.width}x{args.height}")
    for e in manifest:
        if e["id"] not in ids:
            continue
        prompt = prompt_text(os.path.join(REPO_ROOT, e["file"]))
        name = f"long_m_{e['name']}_{args.length}f_s{e['seed']}_w{args.width}"
        run_single(name, args.length, args.width, args.height, e["seed"], prompt, phase="motifs")
    log("MOTIFS_DONE")


def cmd_status():
    if not os.path.exists(RESULTS):
        print("no results yet")
        return
    rows = [json.loads(l) for l in open(RESULTS, encoding="utf-8") if l.strip()]
    print(f"{'name':32} {'frames':>6} {'ok':>5} {'wall':>7} {'denoise':>8} {'size':>9} {'vframes':>8}")
    for r in rows:
        if r.get("phase") != "sweep":
            continue
        print(f"{r.get('name',''):32} {r.get('frames',''):>6} {str(r.get('ok')):>5} {str(r.get('wall','')):>7} {str(r.get('denoise_s','')):>8} {str(r.get('size','')):>9} {str(r.get('video_frames','')):>8}")


def cmd_eval(args):
    video = args.video
    info = probe_video(video)
    print(json.dumps(info, indent=1))
    outdir = args.out_dir or os.path.join(VERIFY_DIR, "eval")
    os.makedirs(outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(video))[0]
    try:
        import av
        import numpy as np
        from PIL import Image, ImageDraw
    except Exception as e:
        print("PIL/av unavailable (use xepiflow venv python):", e)
        return
    dur = info.get("format_duration") or info.get("video_duration") or 0
    imgs = []
    for pct in (0.0, 0.25, 0.5, 0.75, 0.98):
        t = max(0.0, dur * pct - (0.05 if pct > 0 else 0))
        png = os.path.join(outdir, f"{base}_p{int(pct*100):02d}.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", png], timeout=60)
        if os.path.exists(png):
            im = Image.open(png).convert("RGB").resize((320, 180))
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, 70, 16], fill=(0, 0, 0))
            d.text((3, 2), f"{int(pct*100)}%", fill=(255, 255, 255))
            imgs.append(im)
    if imgs:
        sheet = Image.new("RGB", (320 * len(imgs), 180), (0, 0, 0))
        for i, im in enumerate(imgs):
            sheet.paste(im, (320 * i, 0))
        sp = os.path.join(outdir, f"contact_{base}.png")
        sheet.save(sp)
        print("contact_sheet", sp)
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
            stats = {
                "frames_diff_n": len(diffs),
                "diff_mean": round(sum(diffs) / len(diffs), 2),
                "diff_min": round(min(diffs), 2),
                "diff_max": round(max(diffs), 2),
                "diff_last10_mean": round(sum(diffs[-10:]) / len(diffs[-10:]), 2),
            }
            print("frame_diff", json.dumps(stats))
            with open(os.path.join(outdir, f"frame_diff_{base}.json"), "w", encoding="utf-8") as f:
                json.dump(stats, f, indent=1)
    except Exception as e:
        print("diff ERR", e)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("sweep")
    sp.add_argument("--prompt-file", required=True)
    sp.add_argument("--lengths", required=True)
    sp.add_argument("--seed", type=int, default=42)
    sp.add_argument("--tag", default="balloon")
    sp.add_argument("--width", type=int, default=864)
    sp.add_argument("--height", type=int, default=480)
    sp.add_argument("--keep-going", action="store_true")
    sp.add_argument("--salt", type=int, default=0)
    ep = sub.add_parser("eval")
    ep.add_argument("--video", required=True)
    ep.add_argument("--out-dir", default=None)
    mp = sub.add_parser("motifs")
    mp.add_argument("--length", type=int, default=362)
    mp.add_argument("--cases", default="1,5,9,13")
    mp.add_argument("--width", type=int, default=768)
    mp.add_argument("--height", type=int, default=448)
    sub.add_parser("status")
    args = ap.parse_args()
    if args.cmd == "sweep":
        cmd_sweep(args)
    elif args.cmd == "motifs":
        cmd_motifs(args)
    elif args.cmd == "eval":
        cmd_eval(args)
    else:
        cmd_status()


if __name__ == "__main__":
    main()


