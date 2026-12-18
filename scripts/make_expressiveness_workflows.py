#!/usr/bin/env python3
"""Generate validated ComfyUI workflow JSONs for expressiveness verification (Stage 0+).

Each successful verification case is converted immediately into a workflow cloned from
piH3_1_5_DWD_B65_cached.json (pi-H3 1.5 DWD, H3CondLoad). Frame-conditioned cases use
H3FrameCondLoad instead. Installed to categorized folders under repo workflows/
and the mirrored ComfyUI user default workflows/ tree (see workflows/README.md).
"""
import copy
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
BASE_DIR = os.path.join(REPO_ROOT, "workflows", "00_base")
BASE_WF = os.path.join(BASE_DIR, "piH3_1_5_DWD_B65_cached.json")
FULL_WF = os.path.join(BASE_DIR, "piH3_1_5_DWD_B65_full.json")
OUT_ROOTS = [os.path.join(REPO_ROOT, "workflows"),
             os.path.join(ROOT, "ComfyUI", "user", "default", "workflows")]
RESULTS = os.path.join(ROOT, "verify_express", "results.jsonl")


def workflow_subdir(case):
    """Map an expressiveness case to its categorized workflow folder."""
    cid = case.get("id", "")
    if cid.startswith("s0_"):
        return "02_express_s0_prompt_matrix"
    if cid.startswith("s1_"):
        if cid.startswith("s1_e"):
            return "03_express_s1/embeddings"
        if cid.startswith("s1_std_"):
            return "03_express_s1/standard"
        return "03_express_s1/loras"
    if cid.startswith("s2_"):
        group = case.get("group")
        if group == "CN":
            return "04_express_s2/controlnet"
        if group == "RL":
            return "04_express_s2/r2v_loras"
        return "04_express_s2/r2v_core"
    raise ValueError(f"unknown expressiveness case id/group: {cid!r}/{case.get('group')!r}")


def find_node(wf, ntype):
    for n in wf.get("nodes", []):
        if n.get("type") == ntype:
            return n
    return None


def cond_path_for_prompt(prompt):
    return os.path.join(ROOT, "cond", hashlib.sha1(prompt.encode()).hexdigest() + ".pt")


def frame_cond_path(name):
    return os.path.join(ROOT, "cond_frame", name + ".pt")


def i2v_cond_path(name):
    return os.path.join(ROOT, "cond_i2v", name + ".pt")


def r2v_cond_path(name):
    return os.path.join(ROOT, "cond_r2v", name + ".pt")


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
    ct = case.get("cond_type", "t2v")
    ntype = {"frame": "H3FrameCondLoad", "i2v": "H3I2VCondLoad", "r2v": "H3R2VCondLoad"}.get(ct, "H3CondLoad")
    node = find_node(wf, ntype)
    if not node:
        errs.append(f"{ntype} node missing")
    else:
        wv = node.get("widgets_values") or []
        if ct in ("frame", "i2v", "r2v"):
            if len(wv) < 4 or wv[0] != case["cond_name"]:
                errs.append("cond name mismatch")
            if len(wv) < 4 or wv[3] != int(case["frames"]):
                errs.append("cond length mismatch")
            cp = {"frame": frame_cond_path, "i2v": i2v_cond_path, "r2v": r2v_cond_path}[ct](case["cond_name"])
            if not os.path.exists(cp):
                errs.append("cond cache missing: " + cp)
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
    if case.get("lora"):
        lnode = find_node(wf, "LoraLoaderModelOnly")
        if not lnode:
            errs.append("LoRA node missing")
        else:
            wv = lnode.get("widgets_values") or []
            if not wv or wv[0] != case["lora"]:
                errs.append("LoRA name mismatch")
            if len(wv) < 2 or abs(float(wv[1]) - float(case.get("lora_strength", 1.0))) > 1e-4:
                errs.append("LoRA strength mismatch")
            lp = os.path.join(ROOT, "ComfyUI", "models", "loras", case["lora"])
            if not os.path.exists(lp):
                errs.append("LoRA file missing: " + lp)
    return errs


def _rewire_nodes(nodes, connections):
    for n in nodes:
        for inp in n.get("inputs", []):
            inp["link"] = None
        for out in n.get("outputs", []):
            out["links"] = []
    byid = {n["id"]: n for n in nodes}
    links = []
    for i, (o, oslot, t, tslot, typ) in enumerate(connections, start=1):
        links.append([i, o, oslot, t, tslot, typ])
        byid[o]["outputs"][oslot]["links"].append(i)
        byid[t]["inputs"][tslot]["link"] = i
    return links


def build_standard_workflow(case, prompt, rec):
    base = json.load(open(BASE_WF, encoding="utf-8"))
    full = json.load(open(FULL_WF, encoding="utf-8"))
    wf = copy.deepcopy(base)

    def clone(src_nodes, ntype, new_id, widgets=None):
        src = next(n for n in src_nodes if n.get("type") == ntype)
        n = copy.deepcopy(src)
        n["id"] = new_id
        n["mode"] = 0
        if widgets is not None:
            n["widgets_values"] = widgets
        return n

    frames = int(case.get("frames", 124))
    width = int(case.get("width", 864))
    height = int(case.get("height", 480))
    seed = int(case.get("seed", 42))
    steps = int(case.get("steps", 4))
    cond_type = case.get("cond_type", "t2v")
    nodes = []
    nodes.append(clone(base["nodes"], "UNETLoader", 1, ["minimax_h3_fl2va_pruned_int8_convrot.safetensors", "default"]))
    n2 = clone(base["nodes"], "H3CondLoad", 2)
    if cond_type in ("frame", "i2v", "r2v"):
        ntype = {"frame": "H3FrameCondLoad", "i2v": "H3I2VCondLoad", "r2v": "H3R2VCondLoad"}[cond_type]
        n2["type"] = ntype
        n2["properties"] = {"Node name for S&R": ntype}
        n2["title"] = f"Conditioning cache: {case['cond_name']} + W/H/frames"
        for inp, nm in zip(n2.get("inputs", []), ["name", "width", "height", "length"]):
            inp["name"] = inp["localized_name"] = nm
            inp["widget"] = {"name": nm}
        n2["widgets_values"] = [case["cond_name"], width, height, frames]
    else:
        n2["widgets_values"] = [prompt, width, height, frames]
    nodes.append(n2)
    lora_id = None
    if case.get("lora"):
        lora_id = 3
        nodes.append(clone(full["nodes"], "LoraLoaderModelOnly", lora_id, [case["lora"], float(case.get("lora_strength", 1.0))]))
    lora2_id = None
    if case.get("lora2"):
        lora2_id = 21
        nodes.append(clone(full["nodes"], "LoraLoaderModelOnly", lora2_id, [case["lora2"], float(case.get("lora2_strength", 1.0))]))
    nodes.append(clone(base["nodes"], "KSamplerSelect", 4, [case.get("sampler", "res_multistep")]))
    nodes.append({
        "id": 5, "type": "BasicScheduler", "pos": [420, 120], "size": [270, 106], "flags": {}, "order": 5, "mode": 0,
        "inputs": [
            {"localized_name": "model", "name": "model", "type": "MODEL", "link": None},
            {"localized_name": "steps", "name": "steps", "type": "INT", "widget": {"name": "steps"}, "link": None},
        ],
        "outputs": [{"localized_name": "SIGMAS", "name": "SIGMAS", "type": "SIGMAS", "links": []}],
        "properties": {"Node name for S&R": "BasicScheduler"},
        "widgets_values": [case.get("scheduler", "simple"), steps, 1],
    })
    nodes.append(clone(base["nodes"], "BasicGuider", 6))
    nodes.append(clone(base["nodes"], "RandomNoise", 7, [seed, "fixed"]))
    nodes.append(clone(base["nodes"], "SamplerCustomAdvanced", 8))
    nodes.append(clone(base["nodes"], "VAELoader", 9, ["minimax_h3_video_vae_int8_convrot.safetensors"]))
    nodes.append(clone(base["nodes"], "VAELoader", 10, ["minimax_h3_audio_vae_fp32.safetensors"]))
    nodes.append({
        "id": 11, "type": "VAEDecode", "pos": [900, 240], "size": [210, 46], "flags": {}, "order": 11, "mode": 0,
        "inputs": [
            {"localized_name": "samples", "name": "samples", "type": "LATENT", "link": None},
            {"localized_name": "vae", "name": "vae", "type": "VAE", "link": None},
        ],
        "outputs": [{"localized_name": "IMAGE", "name": "IMAGE", "type": "IMAGE", "links": []}],
        "properties": {"Node name for S&R": "VAEDecode"}, "widgets_values": None,
    })
    nodes.append(clone(base["nodes"], "VAEDecodeAudio", 12))
    nodes.append(clone(base["nodes"], "CreateVideo", 13))
    nodes.append(clone(base["nodes"], "SaveVideo", 14, [f"pih3/gui_expr_{case['id']}", "auto", "auto", "auto"]))
    note = clone(base["nodes"], "MarkdownNote", 15)
    orig = note["widgets_values"][0].splitlines() if note.get("widgets_values") else []
    extra = [
        "", "=== 表現検証 Stage 1 標準経路（LightX2V/Turbo, 検証済み） ===",
        f"- case: {case['id']} / {case.get('name', '')} / {cond_type} / steps={steps} / sampler={case.get('sampler', 'res_multistep')} / scheduler={case.get('scheduler', 'simple')}",
        f"- prompt file: {case.get('prompt_file', '')}",
        f"- LoRA: {case.get('lora') or 'none'} / strength={case.get('lora_strength')}",
        f"- settings: {width}x{height} / {frames}f ({frames / 24:.2f}s) / seed={seed}",
        f"- result: {rec.get('status')} / wall={rec.get('wall')}s / denoise={rec.get('denoise_s')}s / output={os.path.basename(rec.get('output', ''))}",
        "- 注意: 標準経路は VAE デコード込みのため pi-H3 DWD より遅い。cond はキャッシュ済みテキスト条件付けを使用。",
        "", "--- prompt ---", prompt,
    ]
    note["widgets_values"] = ["\n".join(orig + extra)]
    nodes.append(note)
    model_id = lora2_id or lora_id or 1
    conns = []
    if lora_id:
        conns.append((1, 0, lora_id, 0, "MODEL"))
    if lora2_id:
        conns.append((lora_id if lora_id else 1, 0, lora2_id, 0, "MODEL"))
    conns += [
        (model_id, 0, 5, 0, "MODEL"), (model_id, 0, 6, 0, "MODEL"),
        (2, 0, 6, 1, "CONDITIONING"), (2, 1, 8, 4, "LATENT"),
        (7, 0, 8, 0, "NOISE"), (6, 0, 8, 1, "GUIDER"), (4, 0, 8, 2, "SAMPLER"), (5, 0, 8, 3, "SIGMAS"),
        (8, 0, 11, 0, "LATENT"), (8, 0, 12, 0, "LATENT"),
        (9, 0, 11, 1, "VAE"), (10, 0, 12, 1, "VAE"),
        (11, 0, 13, 0, "IMAGE"), (12, 0, 13, 1, "AUDIO"), (13, 0, 14, 0, "VIDEO"),
    ]
    wf["nodes"] = nodes
    wf["links"] = _rewire_nodes(nodes, conns)
    wf["definitions"] = {"subgraphs": []}
    wf["groups"] = []
    wf["last_node_id"] = max(n["id"] for n in nodes)
    wf["last_link_id"] = len(wf["links"])
    wf["id"] = f"h3-express-standard-{case['id']}"
    name = f"h3_express_{case['id']}_{case.get('name', 'case')}.json"
    errs = validate_workflow(wf, case, rec)
    if errs:
        raise RuntimeError(f"invalid workflow {name}: {errs}")
    return name, wf


def _cn_video_pair(nodes, nid, file, y):
    nodes.append({
        "id": nid, "type": "LoadVideo", "pos": [30, y], "size": [300, 82], "flags": {}, "order": nid, "mode": 0,
        "inputs": [{"localized_name": "file", "name": "file", "type": "COMBO", "widget": {"name": "file"}, "link": None}],
        "outputs": [{"localized_name": "VIDEO", "name": "VIDEO", "type": "VIDEO", "links": []}],
        "properties": {"Node name for S&R": "LoadVideo"}, "widgets_values": [file, "image"],
    })
    nodes.append({
        "id": nid + 1, "type": "GetVideoComponents", "pos": [360, y], "size": [210, 126], "flags": {}, "order": nid + 1, "mode": 0,
        "inputs": [{"localized_name": "video", "name": "video", "type": "VIDEO", "link": None}],
        "outputs": [
            {"localized_name": "images", "name": "images", "type": "IMAGE", "links": []},
            {"localized_name": "audio", "name": "audio", "type": "AUDIO", "links": []},
            {"localized_name": "fps", "name": "fps", "type": "FLOAT", "links": []},
            {"localized_name": "bit_depth", "name": "bit_depth", "type": "COMBO", "links": []},
            {"localized_name": "color_space", "name": "color_space", "type": "COMBO", "links": []},
        ],
        "properties": {"Node name for S&R": "GetVideoComponents"}, "widgets_values": None,
    })
    return nid, nid + 1


def build_controlnet_workflow(case, prompt, rec):
    base = json.load(open(BASE_WF, encoding="utf-8"))
    full = json.load(open(FULL_WF, encoding="utf-8"))
    wf = copy.deepcopy(base)

    def clone(src_nodes, ntype, new_id, widgets=None):
        src = next(n for n in src_nodes if n.get("type") == ntype)
        n = copy.deepcopy(src)
        n["id"] = new_id
        n["mode"] = 0
        if widgets is not None:
            n["widgets_values"] = widgets
        return n

    frames = int(case.get("frames", 124))
    width = int(case.get("width", 864))
    height = int(case.get("height", 480))
    seed = int(case.get("seed", 42))
    steps = int(case.get("steps", 4))
    nodes = [clone(base["nodes"], "UNETLoader", 1, ["minimax_h3_ref2va_pruned_int8_convrot.safetensors", "default"])]
    n2 = clone(base["nodes"], "H3CondLoad", 2)
    n2["type"] = "H3R2VCondLoad"
    n2["properties"] = {"Node name for S&R": "H3R2VCondLoad"}
    n2["title"] = f"R2V/ControlNet conditioning cache: {case['cond_name']} + W/H/frames"
    for inp, nm in zip(n2.get("inputs", []), ["name", "width", "height", "length"]):
        inp["name"] = inp["localized_name"] = nm
        inp["widget"] = {"name": nm}
    n2["widgets_values"] = [case["cond_name"], width, height, frames]
    nodes.append(n2)
    lora_id = None
    if case.get("lora"):
        lora_id = 3
        nodes.append(clone(full["nodes"], "LoraLoaderModelOnly", 3, [case["lora"], float(case.get("lora_strength", 1.0))]))
    nodes.append(clone(base["nodes"], "KSamplerSelect", 4, ["res_multistep"]))
    nodes.append({
        "id": 5, "type": "BasicScheduler", "pos": [420, 120], "size": [270, 106], "flags": {}, "order": 5, "mode": 0,
        "inputs": [
            {"localized_name": "model", "name": "model", "type": "MODEL", "link": None},
            {"localized_name": "steps", "name": "steps", "type": "INT", "widget": {"name": "steps"}, "link": None},
        ],
        "outputs": [{"localized_name": "SIGMAS", "name": "SIGMAS", "type": "SIGMAS", "links": []}],
        "properties": {"Node name for S&R": "BasicScheduler"}, "widgets_values": ["simple", steps, 1],
    })
    nodes.append(clone(base["nodes"], "BasicGuider", 6))
    nodes.append(clone(base["nodes"], "RandomNoise", 7, [seed, "fixed"]))
    nodes.append({
        "id": 8, "type": "MiniMaxH3FunControlNetApply", "pos": [700, 120], "size": [320, 180], "flags": {}, "order": 8, "mode": 0,
        "inputs": [
            {"localized_name": "model", "name": "model", "type": "MODEL", "link": None},
            {"localized_name": "model_patch", "name": "model_patch", "type": "MODEL_PATCH", "link": None},
            {"localized_name": "vae", "name": "vae", "type": "VAE", "link": None},
            {"localized_name": "strength", "name": "strength", "type": "FLOAT", "widget": {"name": "strength"}, "link": None},
            {"localized_name": "start_percent", "name": "start_percent", "type": "FLOAT", "widget": {"name": "start_percent"}, "link": None},
            {"localized_name": "end_percent", "name": "end_percent", "type": "FLOAT", "widget": {"name": "end_percent"}, "link": None},
            {"localized_name": "control_video", "name": "control_video", "type": "IMAGE", "link": None},
            {"localized_name": "mask", "name": "mask", "type": "MASK", "link": None},
            {"localized_name": "source_video", "name": "source_video", "type": "IMAGE", "link": None},
        ],
        "outputs": [{"localized_name": "MODEL", "name": "MODEL", "type": "MODEL", "links": []}],
        "properties": {"Node name for S&R": "MiniMaxH3FunControlNetApply"},
        "widgets_values": [float(case.get("strength", 1.0)), 0.0, 1.0],
    })
    nodes.append(clone(base["nodes"], "VAELoader", 9, ["minimax_h3_video_vae_int8_convrot.safetensors"]))
    nodes.append(clone(base["nodes"], "VAELoader", 10, ["minimax_h3_audio_vae_fp32.safetensors"]))
    nodes.append(clone(base["nodes"], "SamplerCustomAdvanced", 11))
    nodes.append({
        "id": 12, "type": "VAEDecode", "pos": [900, 240], "size": [210, 46], "flags": {}, "order": 12, "mode": 0,
        "inputs": [
            {"localized_name": "samples", "name": "samples", "type": "LATENT", "link": None},
            {"localized_name": "vae", "name": "vae", "type": "VAE", "link": None},
        ],
        "outputs": [{"localized_name": "IMAGE", "name": "IMAGE", "type": "IMAGE", "links": []}],
        "properties": {"Node name for S&R": "VAEDecode"}, "widgets_values": None,
    })
    nodes.append(clone(base["nodes"], "VAEDecodeAudio", 13))
    nodes.append(clone(base["nodes"], "CreateVideo", 14))
    nodes.append(clone(base["nodes"], "SaveVideo", 15, [f"pih3/gui_expr_{case['id']}", "auto", "auto", "auto"]))
    nodes.append({
        "id": 16, "type": "ModelPatchLoader", "pos": [420, 20], "size": [360, 58], "flags": {}, "order": 16, "mode": 0,
        "inputs": [{"localized_name": "name", "name": "name", "type": "COMBO", "widget": {"name": "name"}, "link": None}],
        "outputs": [{"localized_name": "MODEL_PATCH", "name": "MODEL_PATCH", "type": "MODEL_PATCH", "links": []}],
        "properties": {"Node name for S&R": "ModelPatchLoader"},
        "widgets_values": ["minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors"],
    })
    cv_ld, cv_gv = _cn_video_pair(nodes, 17, case["control_file"], 320)
    conns = []
    if lora_id:
        conns += [(1, 0, lora_id, 0, "MODEL"), (lora_id, 0, 8, 0, "MODEL")]
    else:
        conns += [(1, 0, 8, 0, "MODEL")]
    conns += [
        (16, 0, 8, 1, "MODEL_PATCH"), (9, 0, 8, 2, "VAE"), (cv_gv, 0, 8, 6, "IMAGE"), (cv_ld, 0, cv_gv, 0, "VIDEO"),
        (8, 0, 5, 0, "MODEL"), (8, 0, 6, 0, "MODEL"),
        (2, 0, 6, 1, "CONDITIONING"), (2, 1, 11, 4, "LATENT"),
        (7, 0, 11, 0, "NOISE"), (6, 0, 11, 1, "GUIDER"), (4, 0, 11, 2, "SAMPLER"), (5, 0, 11, 3, "SIGMAS"),
        (11, 0, 12, 0, "LATENT"), (11, 0, 13, 0, "LATENT"),
        (9, 0, 12, 1, "VAE"), (10, 0, 13, 1, "VAE"),
        (12, 0, 14, 0, "IMAGE"), (13, 0, 14, 1, "AUDIO"), (14, 0, 15, 0, "VIDEO"),
    ]
    next_id = 19
    if case.get("mask_file"):
        m_ld, m_gv = _cn_video_pair(nodes, next_id, case["mask_file"], 450)
        next_id = m_gv + 1
        nodes.append({
            "id": next_id, "type": "ImageToMask", "pos": [600, 450], "size": [210, 58], "flags": {}, "order": next_id, "mode": 0,
            "inputs": [
                {"localized_name": "image", "name": "image", "type": "IMAGE", "link": None},
                {"localized_name": "channel", "name": "channel", "type": "COMBO", "widget": {"name": "channel"}, "link": None},
            ],
            "outputs": [{"localized_name": "MASK", "name": "MASK", "type": "MASK", "links": []}],
            "properties": {"Node name for S&R": "ImageToMask"}, "widgets_values": ["red"],
        })
        imask = next_id
        next_id += 1
        conns += [(m_ld, 0, m_gv, 0, "VIDEO"), (m_gv, 0, imask, 0, "IMAGE"), (imask, 0, 8, 7, "MASK")]
    if case.get("source_file"):
        s_ld, s_gv = _cn_video_pair(nodes, next_id, case["source_file"], 580)
        next_id = s_gv + 1
        conns += [(s_ld, 0, s_gv, 0, "VIDEO"), (s_gv, 0, 8, 8, "IMAGE")]
    note = clone(base["nodes"], "MarkdownNote", next_id)
    orig = note["widgets_values"][0].splitlines() if note.get("widgets_values") else []
    extra = [
        "", "=== 表現検証 Stage 2 Fun ControlNet Union 2.0（検証済み） ===",
        f"- case: {case['id']} / {case.get('name', '')} / steps={steps} / seed={seed}",
        f"- control: {case['control_file']} / mask={case.get('mask_file')} / source={case.get('source_file')}",
        f"- LoRA: {case.get('lora') or 'none'} / strength={case.get('lora_strength')}",
        f"- cond: cond_r2v/{case['cond_name']}.pt / {width}x{height} / {frames}f",
        f"- result: {rec.get('status')} / wall={rec.get('wall')}s / denoise={rec.get('denoise_s')}s / output={os.path.basename(rec.get('output', ''))}",
        "- 注意: control/mask/source 動画は ComfyUI/input 配下に配置が必要。Fun ControlNet Union 2.0 patch 使用。",
        "", "--- prompt ---", prompt,
    ]
    note["widgets_values"] = ["\n".join(orig + extra)]
    nodes.append(note)
    wf["nodes"] = nodes
    wf["links"] = _rewire_nodes(nodes, conns)
    wf["definitions"] = {"subgraphs": []}
    wf["groups"] = []
    wf["last_node_id"] = max(n["id"] for n in nodes)
    wf["last_link_id"] = len(wf["links"])
    wf["id"] = f"h3-express-controlnet-{case['id']}"
    name = f"h3_express_{case['id']}_{case.get('name', 'case')}.json"
    errs = validate_workflow(wf, case, rec)
    if errs:
        raise RuntimeError(f"invalid workflow {name}: {errs}")
    return name, wf


def build_case_workflow(case, prompt, rec):
    if case.get("mode") == "standard":
        return build_standard_workflow(case, prompt, rec)
    if case.get("mode") == "controlnet":
        return build_controlnet_workflow(case, prompt, rec)
    base = json.load(open(BASE_WF, encoding="utf-8"))
    wf = copy.deepcopy(base)
    frames = int(case.get("frames", 124))
    width = int(case.get("width", 864))
    height = int(case.get("height", 480))
    seed = int(case.get("seed", 42))
    steps = int(case.get("steps", 2))
    cond_type = case.get("cond_type", "t2v")
    n6 = find_node(wf, "H3CondLoad")
    if cond_type in ("frame", "i2v"):
        cname = case["cond_name"]
        ntype = "H3FrameCondLoad" if cond_type == "frame" else "H3I2VCondLoad"
        n6["type"] = ntype
        n6["title"] = f"Conditioning cache: {cname} + W/H/frames"
        n6["properties"] = {"Node name for S&R": ntype}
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
    if case.get("lora") and n39 is not None:
        unet = find_node(wf, "UNETLoader")
        new_id = max(n["id"] for n in wf["nodes"]) + 1
        new_lid = max(l[0] for l in wf["links"]) + 1
        old_lid = unet["outputs"][0]["links"][0]
        lnode = {
            "id": new_id, "type": "LoraLoaderModelOnly", "pos": [30, 182], "size": [270, 82],
            "flags": {}, "order": 11, "mode": 0, "title": f"LoRA: {case['lora']} ({case.get('lora_strength', 1.0)})",
            "inputs": [
                {"localized_name": "model", "name": "model", "type": "MODEL", "link": old_lid},
                {"localized_name": "lora_name", "name": "lora_name", "type": "COMBO", "widget": {"name": "lora_name"}, "link": None},
                {"localized_name": "strength_model", "name": "strength_model", "type": "FLOAT", "widget": {"name": "strength_model"}, "link": None},
            ],
            "outputs": [{"localized_name": "MODEL", "name": "MODEL", "type": "MODEL", "links": [new_lid]}],
            "properties": {"Node name for S&R": "LoraLoaderModelOnly"},
            "widgets_values": [case["lora"], float(case.get("lora_strength", 1.0))],
        }
        for i, l in enumerate(wf["links"]):
            if l[0] == old_lid:
                wf["links"][i] = [old_lid, unet["id"], 0, new_id, 0, "MODEL"]
                break
        wf["links"].append([new_lid, new_id, 0, n39["id"], 0, "MODEL"])
        unet["outputs"][0]["links"] = [old_lid]
        n39["inputs"][0]["link"] = new_lid
        wf["nodes"].append(lnode)
        wf["last_node_id"] = max(wf.get("last_node_id", 0), new_id)
        wf["last_link_id"] = max(wf.get("last_link_id", 0), new_lid)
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
            f"- LoRA: {case.get('lora') or 'none'} / strength={case.get('lora_strength')}",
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
    subdir = workflow_subdir(case)
    for root in OUT_ROOTS:
        d = os.path.join(root, subdir)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            json.dump(wf, f, ensure_ascii=False, indent=1)
    return name


def load_manifest(phase):
    return json.load(open(os.path.join(REPO_ROOT, "prompts", "express", f"{phase}_manifest.json"), encoding="utf-8"))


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
        prompt = rec.get("prompt") or open(os.path.join(REPO_ROOT, case["prompt_file"]), encoding="utf-8").read().strip("\n")
        name = build_and_install(case, prompt, rec)
        print("OK", name)


if __name__ == "__main__":
    phase = "s0"
    if len(sys.argv) > 1 and sys.argv[1].startswith("--phase="):
        phase = sys.argv[1].split("=", 1)[1]
    elif len(sys.argv) > 2 and sys.argv[1] == "--phase":
        phase = sys.argv[2]
    cmd_phase(phase)

