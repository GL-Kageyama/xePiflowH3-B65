#!/usr/bin/env python3
"""09 fast-motion-short eval: metrics + strips + continuity PSNR (run with $XEPI_ROOT/.venv/bin/python)."""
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
MAN = REPO / "prompts" / "film_steam" / "pk_manifest.json"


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
        cands = sorted(P.glob(f"pk_{cid}_*.mp4"))
        if not cands:
            print("MISSING", cid); continue
        fr, m = eval_a2.analyze(cands[-1])
        eval_a2.strip(fr, m["peak_frame"], EV / f"pk_strip_{cid}.png")
        m["file"] = cands[-1].name
        for k in ("group", "world", "bg", "char", "method", "action", "camera"):
            m[k] = c.get(k)
        res[cid] = m
    # continuation clips (cont_sb1_*)
    for cid in ("cont_sb1_c2", "cont_sb1_c3", "cont_sb1_c4"):
        cands = sorted(P.glob(f"pk_{cid}_*.mp4"))
        if not cands:
            continue
        fr, m = eval_a2.analyze(cands[-1])
        eval_a2.strip(fr, m["peak_frame"], EV / f"pk_strip_{cid}.png")
        m["file"] = cands[-1].name
        m["group"] = "continuity"
        res[cid] = m
    json.dump(res, open(EV / "pk_metrics.json", "w"), ensure_ascii=False, indent=1)

    pairs = []
    hard = [("pk_sb1_c1", "pk_sb1_c2"), ("pk_sb1_c2", "pk_sb1_c3"), ("pk_sb1_c3", "pk_sb1_c4")]
    cont = [("pk_sb1_c1", "pk_cont_sb1_c2"), ("pk_cont_sb1_c2", "pk_cont_sb1_c3"), ("pk_cont_sb1_c3", "pk_cont_sb1_c4")]
    for label, group in (("hard_cut", hard), ("i2v_continuation", cont)):
        for a, b in group:
            pa = sorted(P.glob(f"{a}_*.mp4")); pb = sorted(P.glob(f"{b}_*.mp4"))
            if not (pa and pb):
                continue
            fa, fb = frames_rgb(pa[-1]), frames_rgb(pb[-1])
            pairs.append({"type": label, "from": a, "to": b,
                          "psnr_last_to_first": psnr_frame(fa[-1], fb[0])})
    # hard-cut baseline also includes same-style consecutive beats of sb2/sb3
    json.dump(pairs, open(EV / "pk_continuity.json", "w"), ensure_ascii=False, indent=1)
    print("evaluated", len(res), "continuity pairs", len(pairs))


if __name__ == "__main__":
    main()
