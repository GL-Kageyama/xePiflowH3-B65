#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""STEAM HEART の編集（75 秒版 EDL → 1 本の mp4）。

usage:
    python3 scripts/edit_sp.py                 # 75 秒版を書き出す
    python3 scripts/edit_sp.py --check         # 素材の有無と尺だけ確認
    python3 scripts/edit_sp.py --no-title      # タイトル重ねなし
出力: results/steamheart_75s_v1.mp4 ／ results/edit/cuts.md

EDL: (cut, 素材名, 画面秒, 速度)
"""
import argparse
import json
import os
import subprocess
import sys

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
OUT_PIH3 = os.path.join(ROOT, "ComfyUI", "output", "pih3")
EDIT = os.path.join(PROJ, "results", "edit")
FINAL = os.path.join(PROJ, "results", "steamheart_75s_v1.mp4")
FONT = os.path.expanduser("~/.local/share/fonts/manga/DelaGothicOne-Regular.ttf")

# 75 秒版（台本 §12 タイムライン）
EDL = [
    ("1", "sp01_j1", 4.0, 1.0),
    ("2", "sp02_dr_angry", 5.0, 1.0),
    ("3", "sp03_lyra_rise", 5.0, 1.0),
    ("4", "sp04_zeff_run", 5.0, 1.0),
    ("5", "sp05_zeff_sprint", 3.0, 1.3),
    ("5b", "sp19_lyra_glide", 3.0, 1.3),
    ("6", "sp06_vault", 3.0, 1.3),
    ("7", "sp07_slide", 3.0, 1.3),
    ("8", "sp08_balance", 3.0, 1.3),
    ("8b", "sp28_lyra_dive", 3.0, 1.3),
    ("9", "sp09_gapjump", 4.0, 1.0),
    ("9b", "sp30_chase_2shot", 3.0, 1.3),
    ("10", "sp10_wallkick_foot", 2.0, 1.5),
    ("11", "sp11_wallkick_leap", 2.0, 1.5),
    ("12", "sp12_drop", 4.0, 1.0),
    ("13", "sp13_roll", 3.0, 1.3),
    ("14", "sp01_j1", 4.0, 1.0),
    ("15", "sp14_pose", 4.0, 1.0),
    ("16", "sp15_slip", 5.0, 1.0),
    ("17", "sp16_orb_roll", 3.0, 1.3),
    ("18", "sp17_candela", 4.0, 1.0),
]


ADOPT = os.path.join(PROJ, "results", "motion", "adopted.json")


def _adopted():
    """高速モーション検品の結果、T2 等を採用したクリップの対応表 {name: '_t2'}。"""
    if os.path.exists(ADOPT):
        try:
            return json.load(open(ADOPT, encoding="utf-8"))
        except Exception:
            return {}
    return {}


def src(name):
    p = os.path.join(OUT_PIH3, f"{name}_00001_.mp4")
    suf = _adopted().get(name)
    if suf:
        q = os.path.join(OUT_PIH3, f"{name}{suf}_00001_.mp4")
        if os.path.exists(q):
            return q
    if not os.path.exists(p):
        # リトライ版 (_t2 など) を探す
        for suf in ("_t2", "_t3", "_t4", "_t5"):
            q = os.path.join(OUT_PIH3, f"{name}{suf}_00001_.mp4")
            if os.path.exists(q):
                return q
        return None
    return p


def check():
    tot = 0.0
    ok = True
    for cut, name, dur, speed in EDL:
        p = src(name)
        tot += dur
        if not p:
            print(f"MISSING {cut} {name}")
            ok = False
    print(f"cuts={len(EDL)} total={tot:.1f}s all_present={ok}")
    return ok


def make_cut(cut, name, dur, speed, idx):
    p = src(name)
    out = os.path.join(EDIT, f"c{idx:02d}_{name}.mp4")
    vf = f"setpts=PTS/{speed},fps=24,scale=864:480,setsar=1"
    af = f"atempo={speed},aresample=48000"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", p,
           "-vf", vf, "-af", af, "-t", f"{dur}",
           "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", out]
    subprocess.run(cmd, check=True, capture_output=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--no-title", action="store_true")
    ap.add_argument("--out", default=FINAL)
    args = ap.parse_args()
    if args.check:
        check()
        return
    os.makedirs(EDIT, exist_ok=True)
    parts = []
    for i, (cut, name, dur, speed) in enumerate(EDL):
        parts.append(make_cut(cut, name, dur, speed, i))
    lst = os.path.join(EDIT, "concat.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    tmp = os.path.join(EDIT, "concat_raw.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", lst, "-c", "copy", tmp], check=True, capture_output=True)
    if args.no_title or not os.path.exists(FONT):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp,
                        "-c", "copy", args.out], check=True)
    else:
        dt = (f"drawtext=fontfile='{FONT}':text='STEAM HEART':fontcolor=0xFFD68C:"
              f"fontsize=62:borderw=3:bordercolor=0x101B2E:"
              f"x=(w-text_w)/2:y=h-92:enable='between(t,0.5,3.8)'")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp,
                        "-vf", dt, "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                        "-pix_fmt", "yuv420p", "-c:a", "copy", args.out],
                       check=True, capture_output=True)
    with open(os.path.join(EDIT, "cuts.md"), "w", encoding="utf-8") as f:
        f.write("# EDL — STEAM HEART 75s v1\n\n| # | 素材 | 採用テイク | 画面秒 | 速度 |\n|---|---|---|---:|---:|\n")
        adopted = _adopted()
        for cut, name, dur, speed in EDL:
            suf = adopted.get(name) or ""
            f.write(f"| {cut} | {name} | {'T1' if not suf else suf.lstrip('_')} | {dur} | {speed} |\n")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
