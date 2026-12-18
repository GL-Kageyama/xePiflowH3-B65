#!/usr/bin/env python3
"""Batch verification runner for MiniMax H3 / pi-H3 1.5 DWD.

usage:
  python3 verify_batch.py encode [--force]
  python3 verify_batch.py generate [--force]
  python3 verify_batch.py status

encode:   for each manifest prompt, call CLIPLoader + H3CondSave via ComfyUI API (TE stays loaded).
generate: for each manifest prompt, run run_pih3.py with COND_CACHE=1 (DiT only; warm runs).
Results are appended to $VERIFY_DIR/{encode_results,generate_results}.jsonl.
"""
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
VERIFY_DIR = os.path.join(ROOT, "verify")
MANIFEST = os.path.join(REPO_ROOT, "prompts", "verify", "manifest.json")
TE_FILE = "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"
RUN_PIH3 = os.path.join(HERE, "run_pih3.py")


def load_manifest():
    with open(MANIFEST, encoding="utf-8") as f:
        return json.load(f)


def prompt_text(entry):
    with open(os.path.join(REPO_ROOT, entry["file"]), encoding="utf-8") as f:
        return f.read().rstrip("\n")


def cond_path(entry):
    p = prompt_text(entry)
    return os.path.join(ROOT, "cond", hashlib.sha1(p.encode()).hexdigest() + ".pt")


def output_path(entry):
    return os.path.join(ROOT, "ComfyUI", "output", "pih3", entry["name"] + "_00001_.mp4")


def post(path, data=None, timeout=3600):
    req = urllib.request.Request(
        URL + path,
        data=json.dumps(data).encode() if data else None,
        headers={"Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    os.makedirs(VERIFY_DIR, exist_ok=True)
    with open(os.path.join(VERIFY_DIR, "batch.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def do_encode(force=False):
    manifest = load_manifest()
    os.makedirs(VERIFY_DIR, exist_ok=True)
    resfile = os.path.join(VERIFY_DIR, "encode_results.jsonl")
    for e in manifest:
        cp = cond_path(e)
        if os.path.exists(cp) and not force:
            log(f"encode SKIP {e['name']} (cond exists)")
            continue
        if force and os.path.exists(cp):
            os.remove(cp)
        p = prompt_text(e)
        g = {
            "1": {"class_type": "CLIPLoader", "inputs": {"clip_name": TE_FILE, "type": "minimax", "device": "default"}},
            "2": {"class_type": "H3CondSave", "inputs": {"clip": ["1", 0], "prompt": p}},
        }
        t0 = time.time()
        try:
            pid = post("/prompt", {"prompt": g})["prompt_id"]
        except urllib.error.HTTPError as ex:
            body = ex.read().decode("utf-8", "ignore")
            log(f"encode FAIL {e['name']} HTTP {ex.code}: {body[:400]}")
            continue
        status = {"status_str": "timeout", "messages": []}
        while time.time() - t0 < 1200:
            try:
                h = post("/history/" + pid)
            except Exception as ex:
                log(f"encode poll error {e['name']}: {ex}")
                time.sleep(2)
                continue
            if pid in h:
                status = h[pid].get("status", status)
                break
            time.sleep(2)
        wall = round(time.time() - t0, 1)
        ok = status.get("status_str") == "success" and os.path.exists(cp)
        rec = {"phase": "encode", "name": e["name"], "status": status.get("status_str"),
               "wall": wall, "ok": ok, "cond": cp, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        with open(resfile, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        log(f"encode {'OK' if ok else 'FAIL'} {e['name']} {wall}s")
        if not ok:
            log("  messages: " + str(status.get("messages", [])[-3:])[:500])
    log("ENCODE_DONE")


def do_generate(force=False):
    manifest = load_manifest()
    os.makedirs(VERIFY_DIR, exist_ok=True)
    resfile = os.path.join(VERIFY_DIR, "generate_results.jsonl")
    for e in manifest:
        out = output_path(e)
        cp = cond_path(e)
        if os.path.exists(out) and not force:
            log(f"generate SKIP {e['name']} (output exists)")
            continue
        if not os.path.exists(cp):
            log(f"generate FAIL {e['name']} (cond missing: {cp})")
            continue
        p = prompt_text(e)
        env = os.environ.copy()
        env.update({
            "H3_PROMPT": p,
            "COND_CACHE": "1",
            "XEPI_ROOT": ROOT,
            "COMFY": URL,
        })
        t0 = time.time()
        try:
            r = subprocess.run(
                [sys.executable, RUN_PIH3, e["name"], str(e["width"]), str(e["height"]), str(e["frames"]), str(e["seed"])],
                cwd=HERE, env=env, capture_output=True, text=True, timeout=1800,
            )
            out_txt = (r.stdout or "").strip().splitlines()
            info = None
            for line in reversed(out_txt):
                try:
                    info = json.loads(line)
                    break
                except Exception:
                    pass
            ok = (r.returncode == 0 and info and info.get("status") == "success" and os.path.exists(out))
            rec = {"phase": "generate", "name": e["name"], "motif": e["motif"], "style": e["style"],
                   "seed": e["seed"], "wall": round(time.time() - t0, 1),
                   "status": (info or {}).get("status", "error"), "ok": ok,
                   "output": out, "size": os.path.getsize(out) if os.path.exists(out) else 0,
                   "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
            if not ok:
                rec["stderr"] = (r.stderr or "")[-500:]
        except Exception as ex:
            rec = {"phase": "generate", "name": e["name"], "motif": e["motif"], "style": e["style"],
                   "seed": e["seed"], "wall": round(time.time() - t0, 1), "status": "exception",
                   "ok": False, "error": str(ex), "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        with open(resfile, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        log(f"generate {'OK' if rec.get('ok') else 'FAIL'} {e['name']} {rec.get('wall')}s")
    log("GENERATE_DONE")


def do_status():
    manifest = load_manifest()
    print(f"{'id':>2} {'name':28} {'cond':>4} {'out':>4} {'size':>8}")
    for e in manifest:
        cp = os.path.exists(cond_path(e))
        out = output_path(e)
        oe = os.path.exists(out)
        print(f"{e['id']:>2} {e['name']:28} {'yes' if cp else 'no':>4} {'yes' if oe else 'no':>4} {os.path.getsize(out) if oe else 0:>8}")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("encode", "generate", "status"):
        print("usage: verify_batch.py {encode|generate|status} [--force]")
        sys.exit(2)
    cmd = sys.argv[1]
    force = "--force" in sys.argv[2:]
    if cmd == "encode":
        do_encode(force)
    elif cmd == "generate":
        do_generate(force)
    else:
        do_status()


if __name__ == "__main__":
    main()

