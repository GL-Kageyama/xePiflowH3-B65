#!/usr/bin/env python3
"""Generate per-cut R2V GUI/API workflows for probe or full stage.

Usage:
  python3 scripts/make_r2v_workflows.py --stage probe
  python3 scripts/make_r2v_workflows.py --stage full --manifest results/full_manifest.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
REPO = PROJECT.parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(HERE))
import make_expressiveness_workflows as mew  # noqa: E402
import generate_cuts as gen  # noqa: E402

HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
WF_ROOT = REPO / "workflows" / "07_3min_silent_film"
MIRROR = ROOT / "ComfyUI" / "user" / "default" / "workflows" / "07_3min_silent_film"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_node(wf: dict, ntype: str) -> dict:
    for n in wf.get("nodes", []):
        if n.get("type") == ntype:
            return n
    raise KeyError(ntype)


def make_note(cut: dict, prompt: str, manifest: dict, stage: str) -> str:
    refs = "\n".join(
        f"  Picture {p['picture']}: {p['kind']}"
        + (f" ({p['char']})" if p.get("char") else "")
        + f" — {p['rel']}"
        for p in cut.get("pictures", [])
    )
    return "\n".join([
        f"# 3min silent film — R2V {stage} cut {cut['id']}",
        "",
        "## Settings",
        f"- stage: {stage}",
        f"- {cut['width']}x{cut['height']} / {cut['frames']}f ({cut['frames']/cut['fps']:.3f}s @{cut['fps']}fps) / seed={cut['seed']}",
        f"- Ref2VA base: {manifest['model']}",
        f"- LoRA: {manifest['lora']} (strength {manifest.get('lora_strength', 1.0)})",
        f"- steps={manifest.get('steps', 4)} / sampler={manifest.get('sampler', 'res_multistep')} / scheduler={manifest.get('scheduler', 'simple')}",
        f"- cond name: {cut['cond_name']}",
        f"- cond cache: {cut['cond_cache']}",
        f"- output prefix: {cut['output_prefix']}",
        "",
        "## Dedicated references (encoded into the R2V cond cache)",
        refs or "  (none)",
        "",
        "## Files",
        f"- prompt: {cut['prompt_file']}",
        f"- spec: {cut['spec_file']}",
        f"- GUI: workflows/07_3min_silent_film/{stage}/cuts/{cut['id']}.json",
        f"- API: workflows/07_3min_silent_film/{stage}/api/{cut['id']}.json",
        f"- H3 GUI mirror: $XEPI_ROOT/ComfyUI/user/default/workflows/07_3min_silent_film/{stage}/cuts/{cut['id']}.json",
        "- H3 (:8189) only; do not run normal ComfyUI (:8188) simultaneously.",
        "- Cond cache must exist; rebuild with scripts/encode_r2v_cond.py --only " + cut["id"],
        "",
        "--- prompt ---",
        prompt,
    ])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["probe", "full"], default="probe")
    ap.add_argument("--manifest", default="")
    args = ap.parse_args()
    manifest_path = PROJECT / (args.manifest or (
        "results/probe_manifest.json" if args.stage == "probe" else "results/full_manifest.json"
    ))
    manifest = load_json(manifest_path)
    cuts = manifest["cuts"]
    gui_dir = WF_ROOT / args.stage / "cuts"
    api_dir = WF_ROOT / args.stage / "api"
    mirror_dir = MIRROR / args.stage / "cuts"
    errors = []
    written = 0
    for cut in cuts:
        cid = cut["id"]
        prompt_path = PROJECT / cut["prompt_file"]
        if not prompt_path.exists():
            errors.append(f"{cid}: prompt missing")
            continue
        prompt = prompt_path.read_text(encoding="utf-8").rstrip("\n")
        case = {
            "id": cid, "name": args.stage, "cond_type": "r2v",
            "cond_name": cut["cond_name"], "frames": cut["frames"],
            "width": cut["width"], "height": cut["height"], "seed": cut["seed"],
            "steps": manifest.get("steps", 4), "sampler": manifest.get("sampler", "res_multistep"),
            "scheduler": manifest.get("scheduler", "simple"),
            "lora": manifest["lora"], "lora_strength": manifest.get("lora_strength", 1.0),
            "prompt_file": cut["prompt_file"], "note": f"{args.stage} R2V film cut",
        }
        rec = {"status": "success", "wall": 0, "denoise_s": 0, "output": cut["output"]}
        try:
            _, wf = mew.build_standard_workflow(case, prompt, rec)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{cid}: build failed: {exc}")
            continue
        unet = find_node(wf, "UNETLoader")
        unet["widgets_values"] = [manifest["model"], "default"]
        unet["title"] = "UNET: Ref2VA base (R2V)"
        save = find_node(wf, "SaveVideo")
        save["widgets_values"] = [cut["output_prefix"], "auto", "auto", "auto"]
        save["title"] = f"SaveVideo: {args.stage} {cid}"
        note = find_node(wf, "MarkdownNote")
        note["widgets_values"] = [make_note(cut, prompt, manifest, args.stage)]
        wf["id"] = f"3min-silent-film-r2v-{args.stage}-{cid}"
        save_json(gui_dir / f"{cid}.json", wf)
        save_json(mirror_dir / f"{cid}.json", wf)
        api = gen.build_graph(cut)
        save_json(api_dir / f"{cid}.json", api)
        written += 1
    report = {
        "date": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
        "stage": args.stage, "cut_count": len(cuts), "written": written,
        "gui_dir": str(gui_dir), "api_dir": str(api_dir), "mirror_dir": str(mirror_dir),
        "errors": errors, "ok": not errors and written == len(cuts),
    }
    save_json(PROJECT / "results" / f"{args.stage}_workflow_report.json", report)
    print(f"WORKFLOW stage={args.stage} written={written}/{len(cuts)} errors={len(errors)}")
    for e in errors[:20]:
        print(" ERROR:", e)
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()

