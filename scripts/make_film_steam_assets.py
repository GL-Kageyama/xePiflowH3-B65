#!/usr/bin/env python3
"""Generate 09 design assets (bg plates, character sheets, rgba/watercolor) via main ComfyUI (port 8188).

Uses ~/ComfyUI/model_download/run_comic.py + API workflows 30 (Z-Image-Turbo) and 32 (Qwen-Image 2.1).
Outputs: $XEPI_ROOT/ComfyUI/input/film_steam/cand/<name>_c1.png,_c2.png and final <name>.png (=c1).
"""
import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

REPO = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
R = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
MAIN = Path("/home/kage/ComfyUI")
RUN_COMIC = MAIN / "model_download" / "run_comic.py"
WF_Z = MAIN / "model_download" / "comic_workflows_api" / "30_ZImageTurbo_T2I.json"
WF_Q = MAIN / "model_download" / "comic_workflows_api" / "32_QwenImage21_Turbo_T2I_1024.json"
PY = MAIN / ".venv" / "bin" / "python"
DEST = Path(R) / "ComfyUI" / "input" / "film_steam"
CAND = DEST / "cand"


def run_one(wf, prompt, seed, prefix, size=None):
    args = [str(PY), str(RUN_COMIC), str(wf), "--seed", str(seed), "--prompt", prompt, "--prefix", prefix]
    if size:
        args += ["--size", size]
    out = subprocess.run(args, capture_output=True, text=True, timeout=1800)
    txt = out.stdout + out.stderr
    fn = None
    for tok in txt.split():
        if tok.startswith("outputs="):
            fn = tok[len("outputs="):].strip("[]").replace("'", "")
            fn = fn.split(",")[0].strip()
    return fn, txt[-400:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    CAND.mkdir(parents=True, exist_ok=True)
    dm = json.load(open(REPO / "prompts" / "film_steam" / "design_manifest.json", encoding="utf-8"))
    log = []
    for item in dm:
        name = item["out_name"]
        if a.only and a.only not in name:
            continue
        prompt = open(REPO / item["prompt_file"], encoding="utf-8").read().strip()
        kind = item["kind"]
        wf = WF_Q if kind == "rgba" else WF_Z
        size = "1024x576" if kind == "bg" else ("1024x1024" if kind != "rgba" else "1024x1024")
        for ci, seed in enumerate((1001, 2002), start=1):
            t0 = time.time()
            try:
                fn, tail = run_one(wf, prompt, seed, f"steam/{name}_c{ci}", size)
            except Exception as ex:
                print("ERR", name, ci, ex, flush=True); continue
            if not fn:
                print("NOOUT", name, ci, tail, flush=True); continue
            src = MAIN / "output" / fn
            if not src.exists():
                src = MAIN / "output" / "steam" / Path(fn).name
            dst = CAND / f"{name}_c{ci}.png"
            if src.exists():
                shutil.copy2(src, dst)
                print("OK", name, f"c{ci}", f"{time.time()-t0:.1f}s", dst.name, flush=True)
            else:
                print("MISSING_FILE", src, flush=True)
        # final = c1 if exists
        if (CAND / f"{name}_c1.png").exists():
            shutil.copy2(CAND / f"{name}_c1.png", DEST / f"{name}.png")
        log.append({"name": name, "kind": kind})
    print("DONE", len(log))


if __name__ == "__main__":
    main()
