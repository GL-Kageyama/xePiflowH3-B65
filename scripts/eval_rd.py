#!/usr/bin/env python3
"""10 shot-direction eval: metrics + strips + chain continuity PSNR (run with $XEPI_ROOT/.venv/bin/python)."""
import json
import os
import sys
from pathlib import Path
import numpy as np
import av

HERE = Path(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, str(HERE))
import eval_a2  # noqa: E402

REPO = Path(os.path.dirname(HERE))
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
R = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
EV = Path(R) / "verify_thirdparty" / "eval"
P = Path(R) / "ComfyUI" / "output" / "pih3"
MAN = REPO / "prompts" / "shot_direction" / "rd_manifest.json"


def frames_rgb(path):
    c = av.open(str(path))
    return np.stack([f.to_ndarray(format="rgb24") for f in c.decode(video=0)])


def gray(a):
    a = a.astype(np.float32)
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def psnr_frame(a, b):
    d = gray(a) - gray(b)
    return round(10 * np.log10(255 ** 2 / max(float((d * d).mean()), 1e-9)), 2)


def main():
    man = json.load(open(MAN, encoding="utf-8"))
    res = {}
    for c in man:
        cid = c["id"]
        cands = sorted(P.glob(f"rd_{cid}_*.mp4"))
        if not cands:
            print("MISSING", cid)
            continue
        fr, m = eval_a2.analyze(cands[-1])
        eval_a2.strip(fr, m["peak_frame"], EV / f"rd_strip_{cid}.png")
        m["file"] = cands[-1].name
        for k in ("group", "world", "bg", "chars", "elements", "mode", "action", "camera"):
            m[k] = c.get(k)
        res[cid] = m
    json.dump(res, open(EV / "rd_metrics.json", "w"), ensure_ascii=False, indent=1)

    pairs = []
    for c in man:
        if c["mode"] != "i2va":
            continue
        pa = sorted(P.glob(f"{c['prev']}_*.mp4"))
        pb = sorted(P.glob(f"rd_{c['id']}_*.mp4"))
        if not (pa and pb):
            continue
        fa, fb = frames_rgb(pa[-1]), frames_rgb(pb[-1])
        pairs.append({"type": "i2v_chain", "from": c["prev"], "to": f"rd_{c['id']}",
                      "psnr_last_to_first": psnr_frame(fa[-1], fb[0])})
    # unrelated-cut baseline (different cut, same world/char family)
    for a, b in (("rd_c1a_run", "rd_c2a_reach"), ("rd_c2a_reach", "rd_c3a_gate"), ("rd_c3a_gate", "rd_c1a_run")):
        pa = sorted(P.glob(f"{a}_*.mp4"))
        pb = sorted(P.glob(f"{b}_*.mp4"))
        if not (pa and pb):
            continue
        fa, fb = frames_rgb(pa[-1]), frames_rgb(pb[-1])
        pairs.append({"type": "hard_cut_baseline", "from": a, "to": b,
                      "psnr_last_to_first": psnr_frame(fa[-1], fb[0])})
    json.dump(pairs, open(EV / "rd_continuity.json", "w"), ensure_ascii=False, indent=1)
    print("evaluated", len(res), "pairs", len(pairs))


if __name__ == "__main__":
    main()
