#!/usr/bin/env python3
"""Generate validated ComfyUI workflow JSONs for expressiveness verification (Stage 0+).

Each successful verification case is converted immediately into a workflow cloned from
piH3_1_5_DWD_B65_cached.json (pi-H3 1.5 DWD, H3CondLoad). Frame-conditioned cases use
H3FrameCondLoad instead. Installed to repo workflows/ and ComfyUI user default workflows/.
"""
import copy
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
BASE_WF = os.path.join(HERE, "workflows", "piH3_1_5_DWD_B65_cached.json")
OUT_DIRS = [os.path.join(HERE, "workflows"),
            os.path.join(ROOT, "ComfyUI", "user", "default", "workflows")]
RESULTS = os.path.join(ROOT, "verify_express", "results.jsonl")


def find_node(wf, ntype):
    for n in wf.get("nodes", []):
        if n.get("type") == ntype:
            return n
    return None


def cond_path_for_prompt(prompt):
    return os.path.join(ROOT, "cond", hashlib.sha1(prompt.encode()).hexdigest() + ".pt")


def frame_cond_path(name):
    return os.path.join(ROOT, "cond_frame", name + ".pt")


def validate_workflow(wf, case, rec):
    errs = []
    nodes = wf["nodes"]
    ids = [n["id"] for n in nodes]
    if len(ids) != len(set(ids)):
        errs.append("duplicate node ids")
    byid = {n["id"]: n for n in nodes}
    for l in wf.get("links", []):
        lid, o, oslot, t, tslot, typ = l
        if o not in byid:
            errs.append(f"link {lid}: origin node {o} missing")
        elif oslot >= len(byid[o].get("outputs", [])):
            errs.append(f"link {lid}: origin slot invalid")
        elif lid not in (byid[o]["outputs"][oslot].get("links") or []):
            errs.append(f"link {lid}: not in origin outputs")
        if t not in byid:
            errs.append(f"link {lid}: target node {t} missing")
        elif tslot >= len(byid[t].get("inputs", [])):
            errs.append(f"link {lid}: target slot invalid")
        elif byid[t]["inputs"][tslot].get("link") != lid:
            errs.append(f"link {lid}: target input mismatch")
    ntype = "H3FrameCondLoad" if case.get("cond_type") == "frame" else "H3CondLoad"
    node = find_node(wf, ntype)
    if not node:
        errs.append(f"{ntype} node missing")
    else:
        wv = node.get("widgets_values") or []
        if case.get("cond_type") == "frame":
            if len(wv) < 4 or wv[0] != case["cond_name"]:
                errs.append("frame cond name mismatch")
            if len(wv) < 4 or wv[3] != int(case["frames"]):
                errs.append("frame cond length mismatch")
            if not os.path.exists(frame_cond_path(case["cond_name"])):
                errs.append("cond_frame cache missing: " + frame_cond_path(case["cond_name"]))
        else:
            if len(wv) < 4 or wv[3] != int(case["frames"]):
                errs.append("H3CondLoad length mismatch")
            prompt = wv[0] if wv else ""
            if not os.path.exists(cond_path_for_prompt(str(prompt))):
                errs.append("cond cache missing for prompt")
    adapter = next((n for n in nodes if str(n.get("type", "")).startswith("cf50eabe-")), None)
    if adapter:
        wv = adapter.get("widgets_values") or []
        steps = int(case.get("steps", 2))
        if wv and wv[0] != steps:
            errs.append(f"adapter steps {wv[0]} != {steps}")
    return errs


def build_case_workflow(case, prompt, rec):
    base = json.load(open(BASE_WF, encoding="utf-8"))
    wf = copy.deepcopy(base)
    frames = int(case.get("frames", 124))
    width = int(case.get("width", 864))
    height = int(case.get("height", 480))
    seed = int(case.get("seed", 42))
    steps = int(case.get("steps", 2))
    cond_type = case.get("cond_type", "t2v")
    n6 = find_node(wf, "H3CondLoad")
    if cond_type == "frame":
        cname = case["cond_name"]
        n6["type"] = "H3FrameCondLoad"
        n6["title"] = f"Frame conditioning cache: {cname} + W/H/frames"
        n6["properties"] = {"Node name for S&R": "H3FrameCondLoad"}
        for inp, nm in zip(n6.get("inputs", []), ["name", "width", "height", "length"]):
            inp["name"] = nm
            inp["localized_name"] = nm
            inp["widget"] = {"name": nm}
            inp["link"] = None
        n6["widgets_values"] = [cname, width, height, frames]
    else:
        n6["widgets_values"] = [prompt, width, height, frames]
    n39 = next((n for n in wf["nodes"] if str(n.get("type", "")).startswith("cf50eabe-")), None)
    if n39:
        wv = list(n39.get("widgets_values") or [2, "pi_h3_1_5_2step_dwd_adapter_int8_convrot.safetensors", "pi_h3_1_5_4step_dwd_adapter_int8_convrot.safetensors"])
        wv[0] = steps
        n39["widgets_values"] = wv
    n8 = find_node(wf, "pi-Flow Scheduler")
    if n8 and n8.get("widgets_values"):
        n8["widgets_values"][0] = steps
    n10 = find_node(wf, "RandomNoise")
    if n10 and n10.get("widgets_values"):
        n10["widgets_values"] = [seed, "fixed"]
    n15 = find_node(wf, "SaveVideo")
    if n15 and n15.get("widgets_values"):
        n15["widgets_values"][0] = f"pih3/gui_expr_{case['id']}"
    note = find_node(wf, "MarkdownNote")
    if note and note.get("widgets_values"):
        lines = note["widgets_values"][0].splitlines()
        extra = [
            "",
            f"=== 表現検証 Stage 0 検証済み設定（{rec.get('ts', '')}） ===",
            f"- case: {case['id']} / {case.get('name', '')} / group {case.get('group', '')}",
            f"- prompt file: {case.get('prompt_file', '')}",
            f"- cond: {('cond_frame/' + case.get('cond_name', '') + '.pt') if cond_type == 'frame' else ('cond/' + hashlib.sha1(prompt.encode()).hexdigest() + '.pt')}",
            f"- settings: {width}x{height} / {frames}f ({frames / 24:.2f}s) / seed={seed} / steps={steps} / pi-H3 1.5 DWD",
            f"- result: {rec.get('status')} / wall={rec.get('wall')}s / denoise={rec.get('denoise_s')}s / size={rec.get('size')} bytes",
            f"- output: {os.path.basename(rec.get('output', ''))} / video_frames={rec.get('video_frames')} / audio_dur={rec.get('audio_duration')}s",
            f"- frame diff mean={rec.get('diff_mean')} last10={rec.get('diff_last10_mean')} / contact={rec.get('contact_sheet', '')}",
            f"- 注意: {case.get('note', '') or 'cached prompt must match exactly for reproduction'}",
            "",
            "--- prompt ---",
            prompt,
        ]
        note["widgets_values"] = ["\n".join(lines + extra)]
    wf["id"] = f"piH3-express-{case['id']}"
    name = f"piH3_1_5_DWD_B65_express_{case['id']}_{case.get('name', 'case')}.json"
    errs = validate_workflow(wf, case, rec)
    if errs:
        raise RuntimeError(f"invalid workflow {name}: {errs}")
    return name, wf


def build_and_install(case, prompt, rec):
    name, wf = build_case_workflow(case, prompt, rec)
    for d in OUT_DIRS:
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            json.dump(wf, f, ensure_ascii=False, indent=1)
    return name


def load_manifest(phase):
    return json.load(open(os.path.join(HERE, "prompts", "express", f"{phase}_manifest.json"), encoding="utf-8"))


def cmd_phase(phase):
    cases = {c["id"]: c for c in load_manifest(phase)}
    if not os.path.exists(RESULTS):
        print("no results:", RESULTS)
        return
    rows = [json.loads(l) for l in open(RESULTS, encoding="utf-8") if l.strip()]
    for rec in rows:
        if rec.get("phase") != phase or not rec.get("ok"):
            continue
        case = cases.get(rec.get("id"))
        if not case:
            continue
        prompt = rec.get("prompt") or open(os.path.join(HERE, case["prompt_file"]), encoding="utf-8").read().strip("\n")
        name = build_and_install(case, prompt, rec)
        print("OK", name)


if __name__ == "__main__":
    phase = "s0"
    if len(sys.argv) > 1 and sys.argv[1].startswith("--phase="):
        phase = sys.argv[1].split("=", 1)[1]
    elif len(sys.argv) > 2 and sys.argv[1] == "--phase":
        phase = sys.argv[2]
    cmd_phase(phase)

