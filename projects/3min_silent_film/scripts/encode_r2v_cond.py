#!/usr/bin/env python3
"""Encode R2V condition caches for the film probe/full cuts.

Usage:
  python3 scripts/encode_r2v_cond.py [--manifest results/probe_manifest.json]
                                     [--force] [--only S1-C1,S2-C1]

Requires the H3 ComfyUI API (:8189) and real files under
$XEPI_ROOT/ComfyUI/input/film_r2v/ (build_video_prompts.py syncs them).
TE is loaded once and reused for all cuts; restart H3 cleanly before generation.
"""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
URL = os.environ.get("COMFY", "http://127.0.0.1:8189").rstrip("/")
TE_FILE = "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"


def log(msg: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


def api_get(path: str, timeout: int = 30):
    with urllib.request.urlopen(URL + path, timeout=timeout) as r:
        return json.load(r)


def api_post(path: str, data, timeout: int = 3600):
    req = urllib.request.Request(
        URL + path, data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def poll(pid: str, timeout: int = 1800):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            h = api_get("/history/" + pid, timeout=30)
        except Exception as exc:  # noqa: BLE001
            log(f"poll error: {exc}")
            time.sleep(2)
            continue
        if pid in h:
            return h[pid], round(time.time() - t0, 1)
        time.sleep(2)
    return None, round(time.time() - t0, 1)


def build_graph(cut: dict) -> dict:
    spec = json.loads((PROJECT / cut["spec_file"]).read_text(encoding="utf-8"))
    prompt = (PROJECT / cut["prompt_file"]).read_text(encoding="utf-8").rstrip("\n")
    g = {
        "clip": {"class_type": "CLIPLoader", "inputs": {
            "clip_name": TE_FILE, "type": "minimax", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {
            "vae_name": "minimax_h3_video_vae_int8_convrot.safetensors"}},
        "avae": {"class_type": "VAELoader", "inputs": {
            "vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
    }
    rv = {
        "clip": ["clip", 0], "vae": ["vae", 0], "audio_vae": ["avae", 0],
        "prompt": prompt, "width": int(spec["width"]), "height": int(spec["height"]),
        "length": int(spec["length"]),
        "ref_image_size": spec.get("ref_image_size", "match"),
    }
    for i, img in enumerate(spec.get("images", [])):
        k = f"img{i}"
        g[k] = {"class_type": "LoadImage", "inputs": {"image": img}}
        rv[f"ref_images.ref_image_{i}"] = [k, 0]
    g["rv"] = {"class_type": "MiniMaxH3ReferenceToVideo", "inputs": rv}
    g["save"] = {"class_type": "H3R2VCondSave", "inputs": {
        "positive": ["rv", 0], "name": cut["cond_name"]}}
    return g


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="results/probe_manifest.json")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    manifest = json.loads((PROJECT / args.manifest).read_text(encoding="utf-8"))
    stage = manifest.get("stage", "probe")
    cuts = manifest["cuts"]
    wanted = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    if wanted:
        cuts = [c for c in cuts if c["id"] in wanted]
    try:
        api_get("/object_info/H3R2VCondSave", timeout=5)
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(f"H3 API not ready at {URL}: {exc}")
    log_path = PROJECT / "results" / f"{stage}_encode_results.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    ok_n = fail_n = skip_n = 0
    for cut in cuts:
        cid = cut["id"]
        cp = ROOT / "cond_r2v" / (cut["cond_name"] + ".pt")
        if cp.exists() and not args.force:
            log(f"encode SKIP {cid} ({cp.name} exists)")
            skip_n += 1
            continue
        if args.force and cp.exists():
            cp.unlink()
        graph = build_graph(cut)
        t0 = time.time()
        try:
            pid = api_post("/prompt", {"prompt": graph})["prompt_id"]
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "ignore")
            log(f"encode FAIL {cid} HTTP {exc.code}: {body[:400]}")
            fail_n += 1
            continue
        except Exception as exc:  # noqa: BLE001
            log(f"encode FAIL {cid}: {exc}")
            fail_n += 1
            continue
        hist, wall = poll(pid)
        status = (hist or {}).get("status", {})
        ok = bool(hist) and status.get("status_str") == "success" and cp.exists()
        rec = {
            "stage": stage, "id": cid, "cond_name": cut["cond_name"],
            "status": status.get("status_str") if hist else "timeout",
            "wall": wall, "ok": ok, "cond": str(cp),
            "images": len(json.loads((PROJECT / cut["spec_file"]).read_text())["images"]),
            "frames": cut["frames"],
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if ok:
            ok_n += 1
            log(f"encode OK {cid} {wall}s {cp.name} ({rec['images']} refs, {cut['frames']}f)")
        else:
            fail_n += 1
            log(f"encode FAIL {cid} {wall}s status={rec['status']}")
            if hist:
                log("  messages: " + str(status.get("messages", [])[-3:])[:600])
    log(f"ENCODE_DONE ok={ok_n} fail={fail_n} skip={skip_n}")
    raise SystemExit(0 if fail_n == 0 else 1)


if __name__ == "__main__":
    main()

