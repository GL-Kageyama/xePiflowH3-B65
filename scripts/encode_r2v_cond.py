#!/usr/bin/env python3
"""Encode MiniMax H3 R2V / AddGuide conditioning into $XEPI_ROOT/cond_r2v/<name>.pt.

usage: encode_r2v_cond.py NAME SPEC.json
SPEC JSON:
  {"name": "...", "prompt_file": "...", "width": 864, "height": 480, "length": 124,
   "ref_image_size": "match",
   "images": ["express/a.png", ...],
   "videos": [{"file": "express/v.mp4", "with_audio": true}, ...],
   "audios": ["express/a.wav", ...],
   "guides": [{"image": "express/g.png", "audio": "express/g.wav", "frame_idx": 0},
              {"video": "thirdparty/a0_guide_src.mp4", "audio_from_video": true, "frame_idx": 0},
              ...]}
"""
import json
import os
import sys
import time
import urllib.request

URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)

name = sys.argv[1]
spec = json.load(open(sys.argv[2], encoding="utf-8"))
prompt_path = spec["prompt_file"]
if not os.path.isabs(prompt_path):
    prompt_path = os.path.join(REPO_ROOT, prompt_path)
prompt = spec.get("prompt") or open(prompt_path, encoding="utf-8").read().strip("\n")
W, H, L = int(spec.get("width", 864)), int(spec.get("height", 480)), int(spec.get("length", 124))

g = {
    "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": os.environ.get("CLIP", "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"), "type": "minimax", "device": "default"}},
    "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_int8_convrot.safetensors"}},
    "avae": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
}
next_id = 1


def nid():
    global next_id
    k = f"n{next_id}"
    next_id += 1
    return k


rv_inputs = {
    "clip": ["clip", 0], "vae": ["vae", 0], "audio_vae": ["avae", 0],
    "prompt": prompt, "width": W, "height": H, "length": L,
    "ref_image_size": spec.get("ref_image_size", "match"),
}
for idx, fname in enumerate(spec.get("images", [])):
    k = nid()
    g[k] = {"class_type": "LoadImage", "inputs": {"image": fname}}
    rv_inputs[f"ref_images.ref_image_{idx}"] = [k, 0]
for idx, v in enumerate(spec.get("videos", [])):
    lv = nid()
    g[lv] = {"class_type": "LoadVideo", "inputs": {"file": v["file"]}}
    gv = nid()
    g[gv] = {"class_type": "GetVideoComponents", "inputs": {"video": [lv, 0]}}
    rv_inputs[f"ref_videos.ref_video_{idx}"] = [gv, 0]
    if v.get("with_audio"):
        rv_inputs[f"ref_video_audios.ref_video_audio_{idx}"] = [gv, 1]
for idx, fname in enumerate(spec.get("audios", [])):
    k = nid()
    g[k] = {"class_type": "LoadAudio", "inputs": {"audio": fname}}
    rv_inputs[f"ref_audios.ref_audio_{idx}"] = [k, 0]

rv = nid()
g[rv] = {"class_type": "MiniMaxH3ReferenceToVideo", "inputs": rv_inputs}
positive = [rv, 0]
for guide in spec.get("guides", []):
    if guide.get("video"):
        # aligned source-video guide: multi-frame batch is treated as a clip by MiniMaxH3AddGuide
        lv = nid()
        g[lv] = {"class_type": "LoadVideo", "inputs": {"file": guide["video"]}}
        gv = nid()
        g[gv] = {"class_type": "GetVideoComponents", "inputs": {"video": [lv, 0]}}
        image_ref, video_audio = [gv, 0], [gv, 1]
    else:
        ai = nid()
        g[ai] = {"class_type": "LoadImage", "inputs": {"image": guide["image"]}}
        image_ref, video_audio = [ai, 0], None
    gi = {"positive": positive, "vae": ["vae", 0], "audio_vae": ["avae", 0], "latent": [rv, 1],
          "image": image_ref, "frame_idx": int(guide.get("frame_idx", 0))}
    if guide.get("audio"):
        aa = nid()
        g[aa] = {"class_type": "LoadAudio", "inputs": {"audio": guide["audio"]}}
        gi["audio"] = [aa, 0]
    elif guide.get("audio_from_video") and video_audio is not None:
        gi["audio"] = video_audio
    gid = nid()
    g[gid] = {"class_type": "MiniMaxH3AddGuide", "inputs": gi}
    positive = [gid, 0]
save = nid()
g[save] = {"class_type": "H3R2VCondSave", "inputs": {"positive": positive, "name": spec.get("name", name)}}


def post(path, data=None):
    req = urllib.request.Request(URL + path, data=json.dumps(data).encode() if data else None, headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))


t0 = time.time()
pid = post("/prompt", {"prompt": g})["prompt_id"]
while True:
    h = json.load(urllib.request.urlopen(URL + "/history/" + pid))
    if pid in h:
        break
    time.sleep(1)
h = h[pid]
out = os.path.join(ROOT, "cond_r2v", spec.get("name", name) + ".pt")
print(json.dumps({"name": spec.get("name", name), "status": h["status"]["status_str"], "wall": round(time.time() - t0, 1),
                  "exists": os.path.exists(out), "bytes": os.path.getsize(out) if os.path.exists(out) else 0}))
if h["status"]["status_str"] != "success" or not os.path.exists(out):
    print(json.dumps(h["status"]["messages"][-3:], indent=1)[:3000])
    sys.exit(1)
