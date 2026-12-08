#!/usr/bin/env python3
"""Encode-only graph: CLIPLoader -> H3CondSave (writes $XEPI_ROOT/cond/<sha1(prompt)>.pt). Needs the GPU and the text encoder (run once per prompt on a server
that has not loaded the diffusion model, or on the other card). usage: encode_cond.py   (prompt from env H3_PROMPT, same default as run_pih3.py)"""
import json, os, re, sys, time, urllib.request
URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "run_pih3.py")).read()
m = re.search(r'prompt = os.environ.get\("H3_PROMPT", """(.*?)"""\)', src, re.S); prompt = os.environ.get("H3_PROMPT", m.group(1))
g = {"3": {"class_type": "CLIPLoader", "inputs": {"clip_name": os.environ.get("CLIP", "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"), "type": "minimax", "device": "default"}},
     "6": {"class_type": "H3CondSave", "inputs": {"clip": ["3", 0], "prompt": prompt}}}
post = lambda p, d=None: json.load(urllib.request.urlopen(urllib.request.Request(URL + p, data=json.dumps(d).encode() if d else None, headers={"Content-Type": "application/json"})))
pid = post("/prompt", {"prompt": g})["prompt_id"]
while pid not in (h := json.load(urllib.request.urlopen(URL + "/history/" + pid))): time.sleep(1)
print(h[pid]["status"]["status_str"])
