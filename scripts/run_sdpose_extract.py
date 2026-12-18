#!/usr/bin/env python3
"""SDPose pose-map extraction runner (native SDPose nodes).

usage: run_sdpose_extract.py NAME VIDEO_IN_INPUT [FPS]
Outputs ComfyUI output/pih3/<NAME>_00001_.mp4 (pose skeleton video, plus source audio).
"""
import json
import os
import sys
import time
import urllib.request

URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
name = sys.argv[1]
video = sys.argv[2]
fps = int(sys.argv[3]) if len(sys.argv) > 3 else 24
g = {
    "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": os.environ.get("SDPOSE_MODEL", "sdpose_wholebody_fp16.safetensors")}},
    "2": {"class_type": "LoadVideo", "inputs": {"file": video}},
    "3": {"class_type": "GetVideoComponents", "inputs": {"video": ["2", 0]}},
    "4": {"class_type": "SDPoseKeypointExtractor", "inputs": {"model": ["1", 0], "vae": ["1", 2], "image": ["3", 0], "batch_size": int(os.environ.get("BATCH", "8"))}},
    "5": {"class_type": "SDPoseDrawKeypoints", "inputs": {"keypoints": ["4", 0], "draw_body": True, "draw_hands": True, "draw_face": True, "draw_feet": False, "stick_width": 4, "face_point_size": 3, "score_threshold": 0.3, "draw_head": True}},
    "6": {"class_type": "CreateVideo", "inputs": {"images": ["5", 0], "audio": ["3", 1], "fps": fps}},
    "7": {"class_type": "SaveVideo", "inputs": {"video": ["6", 0], "filename_prefix": f"pih3/{name}", "format": "auto", "codec": "auto"}},
}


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
print(json.dumps({"name": name, "video": video, "wall": round(time.time() - t0, 1), "status": h["status"]["status_str"]}))
if h["status"]["status_str"] != "success":
    print(json.dumps(h["status"]["messages"][-3:], indent=1)[:3000])
    sys.exit(1)
