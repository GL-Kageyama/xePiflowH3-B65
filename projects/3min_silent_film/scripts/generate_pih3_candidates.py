#!/usr/bin/env python3
"""Generate pi-H3 1.5 DWD 2-step prompt-only Stage-1 candidates."""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
URL = os.environ.get("COMFY", "http://127.0.0.1:8189").rstrip("/")
UNET = "minimax_h3_fl2va_pruned_int8_convrot.safetensors"
ADAPTER = "pi_h3_1_5_2step_dwd_adapter_int8_convrot.safetensors"


def log(msg: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


def api_get(path: str, timeout: int = 30):
    with urllib.request.urlopen(URL + path, timeout=timeout) as r:
        return json.load(r)


def api_post(path: str, data, timeout: int = 3600):
    req = urllib.request.Request(URL + path, data=json.dumps(data).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def poll(pid: str, timeout: int = 3600):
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


def build_graph(cut: dict, prompt: str) -> dict:
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": UNET, "weight_dtype": "default"}},
        "2": {"class_type": "Load LakonLab Adapter", "inputs": {
            "model": ["1", 0], "adapter_name": ADAPTER, "adapter_strength": 1.0}},
        "6": {"class_type": "H3CondLoad", "inputs": {
            "prompt": prompt, "width": cut["width"], "height": cut["height"], "length": cut["frames"]}},
        "19": {"class_type": "MiniMaxH3SigmaShift", "inputs": {
            "model": ["2", 0], "shift_video": 12.0, "shift_audio": 3.0}},
        "7": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "8": {"class_type": "pi-Flow Scheduler", "inputs": {
            "model": ["19", 0], "steps": 2, "min_raw_t": 0.0, "max_raw_t": 1.0,
            "final_step_size_scale": 0.5}},
        "9": {"class_type": "BasicGuider", "inputs": {"model": ["19", 0], "conditioning": ["6", 0]}},
        "10": {"class_type": "RandomNoise", "inputs": {"noise_seed": cut["seed"]}},
        "11": {"class_type": "SamplerCustomAdvanced", "inputs": {
            "noise": ["10", 0], "guider": ["9", 0], "sampler": ["7", 0],
            "sigmas": ["8", 0], "latent_image": ["6", 1]}},
        "12": {"class_type": "DWD Decode", "inputs": {"samples": ["11", 0]}},
        "13": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["11", 0], "vae": ["5", 0]}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_int8_convrot.safetensors"}},
        "5": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
        "14": {"class_type": "CreateVideo", "inputs": {
            "images": ["12", 0], "audio": ["13", 0], "fps": cut["fps"]}},
        "15": {"class_type": "SaveVideo", "inputs": {
            "video": ["14", 0], "filename_prefix": cut["output_prefix"],
            "format": "auto", "codec": "auto"}},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="results/probe_pih3_candidates_manifest.json")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    manifest = json.loads((PROJECT / args.manifest).read_text(encoding="utf-8"))
    stage = manifest.get("stage", "probe_pih3_candidates")
    wanted = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    cuts = [c for c in manifest["cuts"] if not wanted or c["id"] in wanted or c.get("base_cut") in wanted]
    try:
        api_get("/object_info/H3CondLoad", timeout=5)
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(f"H3 API not ready at {URL}: {exc}")
    log_path = PROJECT / "results" / f"{stage}_generate_results.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    archive_root = ROOT / "verify_film" / "superseded" / stage
    ok_n = fail_n = skip_n = 0
    for cut in cuts:
        cid = cut["id"]
        out = ROOT / cut["hdd_output_rel"]
        if out.exists() and not args.force:
            log(f"generate SKIP {cid} (exists {out.name})")
            skip_n += 1
            continue
        if args.force and out.exists():
            archive_root.mkdir(parents=True, exist_ok=True)
            out.rename(archive_root / f"{cid}_prev_{int(time.time())}{out.suffix}")
        prompt = (PROJECT / cut["prompt_file"]).read_text(encoding="utf-8").rstrip("\n")
        graph = build_graph(cut, prompt)
        t0 = time.time()
        try:
            pid = api_post("/prompt", {"prompt": graph})["prompt_id"]
        except Exception as exc:  # noqa: BLE001
            log(f"generate FAIL {cid}: {exc}")
            fail_n += 1
            continue
        hist, wall = poll(pid)
        status = (hist or {}).get("status", {})
        ok = bool(hist) and status.get("status_str") == "success" and out.exists()
        rec = {"stage": stage, "id": cid, "base_cut": cut.get("base_cut"),
               "status": status.get("status_str") if hist else "timeout",
               "wall": wall, "ok": ok, "output": str(out), "output_exists": out.exists(),
               "seed": cut["seed"], "frames": cut["frames"],
               "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if ok:
            ok_n += 1
            log(f"generate OK {cid} {wall}s {out.name}")
        else:
            fail_n += 1
            log(f"generate FAIL {cid} {wall}s status={rec['status']}")
    log(f"GENERATE_DONE ok={ok_n} fail={fail_n} skip={skip_n}")
    raise SystemExit(0 if fail_n == 0 else 1)


if __name__ == "__main__":
    main()
