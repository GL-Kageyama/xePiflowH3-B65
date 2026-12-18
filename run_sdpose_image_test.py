#!/usr/bin/env python3
"""SDPose single-image extraction + pose-map draw test."""
import json, os, sys, time, urllib.request
URL = os.environ.get("COMFY", "http://127.0.0.1:8189")
name = sys.argv[1] if len(sys.argv) > 1 else "sdpose_test"
image = sys.argv[2] if len(sys.argv) > 2 else "express/portrait_first.png"
g = {
    "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "sdpose_wholebody_fp16.safetensors"}},
    "2": {"class_type": "LoadImage", "inputs": {"image": image}},
    "3": {"class_type": "SDPoseKeypointExtractor", "inputs": {"model": ["1", 0], "vae": ["1", 2], "image": ["2", 0], "batch_size": 1}},
    "4": {"class_type": "SDPoseDrawKeypoints", "inputs": {"keypoints": ["3", 0], "draw_body": True, "draw_hands": True, "draw_face": True, "draw_feet": False, "stick_width": 4, "face_point_size": 3, "score_threshold": 0.3, "draw_head": True}},
    "5": {"class_type": "SaveImage", "inputs": {"images": ["4", 0], "filename_prefix": f"pih3/{name}"}},
}
def post(path, data=None):
    req = urllib.request.Request(URL + path, data=json.dumps(data).encode() if data else None, headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))
t0 = time.time(); pid = post("/prompt", {"prompt": g})["prompt_id"]
while True:
    h = json.load(urllib.request.urlopen(URL + "/history/" + pid))
    if pid in h: break
    time.sleep(1)
h = h[pid]
print(json.dumps({"name": name, "wall": round(time.time()-t0, 1), "status": h["status"]["status_str"]}))
if h["status"]["status_str"] != "success":
    print(json.dumps(h["status"]["messages"][-3:], indent=1)[:3000]); sys.exit(1)
