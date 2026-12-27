#!/usr/bin/env python3
"""Generate B65-specific ComfyUI GUI workflows for MiniMax H3 / pi-H3 1.5 DWD.

Outputs to <repo>/workflows/00_base/ and installs them into
<XEPI_ROOT>/ComfyUI/user/default/workflows/00_base/.

Workflows:
  1. piH3_1_5_DWD_B65_cached.json  - fast path using precomputed conditioning (H3CondLoad, no TE)
  2. piH3_1_5_DWD_B65_full.json    - full path using CLIPLoader (any prompt, TE loaded)
  3. piH3_encode_cond_B65.json     - CLIPLoader + H3CondSave (precompute conditioning for a prompt)
"""
import copy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
SRC_WF = os.path.join(ROOT, "ComfyUI", "custom_nodes", "ComfyUI-piFlow", "workflows", "pi-H3-1_5-DWD.json")
OUT_SUBDIR = "00_base"
OUT_DIRS = [os.path.join(REPO_ROOT, "workflows", OUT_SUBDIR),
            os.path.join(ROOT, "ComfyUI", "user", "default", "workflows", OUT_SUBDIR)]

PROMPT = open(os.path.join(REPO_ROOT, "prompts", "default_prompt.txt"), encoding="utf-8").read().strip("\n")
TE_FILE = "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"


def load_base():
    with open(SRC_WF, encoding="utf-8") as f:
        return json.load(f)


def note_node(base, node_id, pos, size, title, text):
    n = copy.deepcopy(next(x for x in base["nodes"] if x["id"] == 33))
    n["id"] = node_id
    n["pos"] = pos
    n["size"] = size
    n["title"] = title
    n["widgets_values"] = [text]
    return n


def rewire(nodes, connections):
    """connections: list of (origin_id, origin_slot, target_id, target_slot, type)."""
    by_id = {n["id"]: n for n in nodes}
    for n in nodes:
        for i in n.get("inputs", []):
            i["link"] = None
        for o in n.get("outputs", []):
            o["links"] = []
    links = []
    for i, (o, oslot, t, tslot, typ) in enumerate(connections, start=1):
        links.append([i, o, oslot, t, tslot, typ])
        by_id[o]["outputs"][oslot]["links"].append(i)
        by_id[t]["inputs"][tslot]["link"] = i
    return links


def make_cached(base):
    d = copy.deepcopy(base)
    removed = {3, 4, 17, 20, 21, 22, 23, 24, 30, 40}
    nodes = [n for n in d["nodes"] if n["id"] not in removed]
    n6 = next(n for n in nodes if n["id"] == 6)
    n6["type"] = "H3CondLoad"
    n6["title"] = "Prompt (must match cond cache) + W/H/frames"
    n6["pos"] = [470, 420]
    n6["size"] = [420, 380]
    n6["inputs"] = [
        {"localized_name": "prompt", "name": "prompt", "type": "STRING", "widget": {"name": "prompt"}, "link": None},
        {"localized_name": "width", "name": "width", "type": "INT", "widget": {"name": "width"}, "link": None},
        {"localized_name": "height", "name": "height", "type": "INT", "widget": {"name": "height"}, "link": None},
        {"localized_name": "length", "name": "length", "type": "INT", "widget": {"name": "length"}, "link": None},
    ]
    n6["outputs"] = [
        {"localized_name": "CONDITIONING", "name": "CONDITIONING", "type": "CONDITIONING", "links": []},
        {"localized_name": "LATENT", "name": "LATENT", "type": "LATENT", "links": []},
    ]
    n6["properties"] = {"Node name for S&R": "H3CondLoad"}
    n6["widgets_values"] = [PROMPT, 864, 480, 124]
    n15 = next(n for n in nodes if n["id"] == 15)
    n15["widgets_values"] = ["pih3/gui_cached", "auto", "auto", "auto"]
    note = (
        "## MiniMax H3 / pi-H3 1.5 (Arc B65 XPU) - cached fast path\n\n"
        "- Uses a precomputed text conditioning (H3CondLoad). Text encoder (Qwen3-VL-32B) is NOT loaded.\n"
        "- **The Prompt box must exactly match the cached prompt** (default: server room prompt).\n"
        "- New prompt:\n"
        "  1) Open `piH3_encode_cond_B65.json`, paste the prompt, Queue (loads TE once, ~3.5 min).\n"
        "  2) Paste the SAME prompt here and Queue (DiT only; warm ~42s @ 864x480).\n"
        "- Default: 864x480, 124 frames (5s @24fps). 1344x768 takes ~149s.\n"
        "- Output: ComfyUI/output/pih3/gui_cached_*.mp4 (video + stereo audio).\n"
        "- Server env (start_h3.sh): --fast-disk, XF_MEM_MAX=56G (64GB RAM, 2026-12-27; was 26G on 32GB), XF_SWAP_MAX=8G, XPU_INT8=1, XPU_INT8_FUSED=0, RMSROPE=0"
    )
    note_n = note_node(base, 33, [920, 460], [460, 420], "B65 Notes", note)
    nodes = [n for n in nodes if n["id"] != 33] + [note_n]
    conns = [
        (1, 0, 39, 0, "MODEL"), (39, 1, 19, 0, "MODEL"), (39, 0, 8, 1, "INT"),
        (19, 0, 8, 0, "MODEL"), (19, 0, 9, 0, "MODEL"), (6, 0, 9, 1, "CONDITIONING"),
        (10, 0, 11, 0, "NOISE"), (9, 0, 11, 1, "GUIDER"), (7, 0, 11, 2, "SAMPLER"),
        (8, 0, 11, 3, "SIGMAS"), (6, 1, 11, 4, "LATENT"), (11, 0, 12, 0, "LATENT"),
        (11, 0, 13, 0, "LATENT"), (5, 0, 13, 1, "VAE"), (12, 0, 14, 0, "IMAGE"),
        (13, 0, 14, 1, "AUDIO"), (14, 0, 15, 0, "VIDEO"),
    ]
    d["nodes"] = nodes
    d["links"] = rewire(nodes, conns)
    d["last_node_id"] = max(n["id"] for n in nodes)
    d["last_link_id"] = len(d["links"])
    d["groups"] = []
    d["id"] = "piH3-1.5-DWD-B65-cached"
    return d

def make_full(base):
    d = copy.deepcopy(base)
    by_id = {n["id"]: n for n in d["nodes"]}
    by_id[3]["widgets_values"][0] = TE_FILE
    by_id[30]["widgets_values"][1] = 0.42
    by_id[6]["widgets_values"] = [PROMPT, 864, 480, 124]
    by_id[15]["widgets_values"] = ["pih3/gui_full", "auto", "auto", "auto"]
    d["nodes"] = [n for n in d["nodes"] if n["id"] != 20]
    kept_links = []
    for l in d["links"]:
        if l[0] == 25:
            continue
        if l[0] in (9, 10):
            l[1], l[2] = 19, 0
        kept_links.append(l)
    d["links"] = kept_links
    by_id[19]["outputs"][0]["links"] = [9, 10]
    note = (
        "## MiniMax H3 / pi-H3 1.5 (Arc B65 XPU) - full workflow (any prompt)\n\n"
        "- Text encoder: qwen3vl_32b_minimax_h3_int8_convrot.safetensors (this machine's file).\n"
        "- BlockSparseAttention (CUDA-only) removed; dense attention is used.\n"
        "- Triton fused kernels disabled (no C compiler): start with RMSROPE=0 XPU_INT8_FUSED=0.\n"
        "- Cold run loads TE + DiT (~10 min on 30GB RAM; 64GB since 2026-12-27). For fast repeated runs use the cached workflow.\n"
        "- Resolution: change ResolutionSelector megapixels (0.42 ~= 864x480, 0.97 ~= 1344x768).\n"
        "- Output: ComfyUI/output/pih3/gui_full_*.mp4"
    )
    d["nodes"] = [n for n in d["nodes"] if n["id"] != 33] + [note_node(base, 33, [920, 460], [460, 420], "B65 Notes", note)]
    d["id"] = "piH3-1.5-DWD-B65-full"
    return d


def make_encode(base):
    d = copy.deepcopy(base)
    n1 = copy.deepcopy(next(n for n in base["nodes"] if n["id"] == 3))
    n1["id"] = 1
    n1["pos"] = [30, 30]
    n1["size"] = [360, 106]
    n1["widgets_values"] = [TE_FILE, "minimax", "default"]
    n1["outputs"] = [{"localized_name": "CLIP", "name": "CLIP", "type": "CLIP", "links": [1]}]
    n2 = {
        "id": 2, "type": "H3CondSave", "pos": [430, 30], "size": [520, 260],
        "flags": {}, "order": 1, "mode": 0, "title": "H3CondSave (writes $XEPI_ROOT/cond/<sha1>.pt)",
        "inputs": [
            {"localized_name": "clip", "name": "clip", "type": "CLIP", "link": 1},
            {"localized_name": "prompt", "name": "prompt", "type": "STRING", "widget": {"name": "prompt"}, "link": None},
        ],
        "outputs": [],
        "properties": {"Node name for S&R": "H3CondSave"},
        "widgets_values": [PROMPT],
    }
    note = (
        "## Precompute text conditioning (H3CondSave)\n\n"
        "- Paste the prompt, then Queue. Loads Qwen3-VL-32B int8 once (~3.5 min) and saves\n"
        "  $XEPI_ROOT/cond/<sha1(prompt)>.pt.\n"
        "- After it finishes, open `piH3_1_5_DWD_B65_cached.json`, paste the SAME prompt, and Queue.\n"
        "- Stop the normal ComfyUI (port 8188) while using this H3 server (port 8189).\n"
        "- Output video is written only by the cached/full workflows, not by this encode workflow."
    )
    note_n = note_node(base, 3, [30, 330], [920, 230], "B65 Notes", note)
    nodes = [n1, n2, note_n]
    d["nodes"] = nodes
    d["links"] = rewire(nodes, [(1, 0, 2, 0, "CLIP")])
    d["last_node_id"] = 3
    d["last_link_id"] = 1
    d["groups"] = []
    d["definitions"] = {}
    d["id"] = "piH3-encode-cond-B65"
    return d


def main():
    base = load_base()
    outputs = {
        "piH3_1_5_DWD_B65_cached.json": make_cached(base),
        "piH3_1_5_DWD_B65_full.json": make_full(base),
        "piH3_encode_cond_B65.json": make_encode(base),
    }
    for outdir in OUT_DIRS:
        os.makedirs(outdir, exist_ok=True)
        for name, wf in outputs.items():
            with open(os.path.join(outdir, name), "w", encoding="utf-8") as f:
                json.dump(wf, f, ensure_ascii=False, indent=1)
            print("wrote", os.path.join(outdir, name))


if __name__ == "__main__":
    main()

