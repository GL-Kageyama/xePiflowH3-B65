#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""STEAM HEART v2 編集（緩急設計版・約108秒）。

usage:
    python3 scripts/edit_sp_v2.py --check
    python3 scripts/edit_sp_v2.py            # -> results/steamheart_105s_v2.mp4

EDL_V2: (idx, clip, 画面秒, 速度, type, opts)
  type: calm / intense（rhythm_audit の設計と一致させる）
  opts: dict(ramp=True)  … 3 分割のスピードランプ
        dict(hold=0.6)   … 末尾フレームを 0.6 秒ホールド（「間」）
audio: 各クリップの音声を atempo で速度合わせ → ゲイン（calm -3dB / intense 0dB）
       → 区間ごとに J カット（次カットの音を先行）・L カット（前の音を残す）を offset で表現
       → numpy で 1 本のマスター WAV にミックスして映像に mux
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
OUT_PIH3 = os.path.join(ROOT, "ComfyUI", "output", "pih3")
EDIT = os.path.join(PROJ, "results", "edit_v2")
FINAL = os.path.join(PROJ, "results", "steamheart_105s_v2.mp4")
FONT = os.path.expanduser("~/.local/share/fonts/manga/DelaGothicOne-Regular.ttf")
SR = 48000
ADOPT = os.path.join(PROJ, "results", "motion", "adopted.json")

# (idx, clip, dur, speed, type, opts)
EDL_V2 = [
    (0, "sp32_city_establish", 6.0, 0.6, "calm", {}),
    (1, "sp01_j1", 2.5, 1.0, "intense", {}),
    (2, "sp18_heart_glow", 4.5, 0.6, "calm", {}),
    (3, "sp33_dr_pride", 5.5, 0.6, "calm", {}),
    (4, "sp34_steal", 2.5, 1.0, "intense", {}),
    (5, "sp02_dr_angry", 3.0, 1.0, "intense", {}),
    (6, "sp35_lyra_boot", 3.0, 0.6, "calm", {}),
    (7, "sp03_lyra_rise", 3.0, 1.0, "intense", {}),
    (8, "sp04_zeff_run", 3.0, 1.0, "intense", {}),
    (9, "sp05_zeff_sprint", 2.5, 1.3, "intense", {"i2v": True}),
    (10, "sp19_lyra_glide", 2.5, 1.3, "intense", {"i2v": True}),
    (11, "sp06_vault", 2.5, 1.3, "intense", {}),
    (12, "sp07_slide", 2.5, 1.3, "intense", {}),
    (13, "sp08_balance", 2.5, 1.3, "intense", {}),
    (14, "sp28_lyra_dive", 2.5, 1.3, "intense", {}),
    (15, "sp36_lyra_interest", 4.5, 0.6, "calm", {}),
    (16, "sp09_gapjump", 3.0, 1.0, "intense", {"ramp": True}),
    (17, "sp30_chase_2shot", 2.5, 1.3, "intense", {}),
    (18, "sp29_zeff_glance", 2.5, 1.0, "intense", {}),
    (19, "sp10_wallkick_foot", 2.0, 1.5, "intense", {}),
    (20, "sp11_wallkick_leap", 2.0, 1.5, "intense", {"i2v": True}),
    (21, "sp12_drop", 2.5, 1.0, "intense", {}),
    (22, "sp13_roll", 2.5, 1.3, "intense", {"i2v": True}),
    (23, "sp01_j1", 2.5, 1.0, "intense", {"ramp": True, "i2v": True, "hold": 0.6}),
    (24, "sp14_pose", 4.5, 0.6, "calm", {}),
    (25, "sp15_slip", 3.5, 1.0, "intense", {}),
    (26, "sp16_orb_roll", 4.5, 0.6, "calm", {"i2v": True}),
    (27, "sp37_lyra_hand", 3.5, 0.6, "calm", {}),
    (28, "sp17_candela", 2.5, 1.0, "intense", {}),
    (29, "sp38_zeff_look", 3.5, 0.6, "calm", {}),
    (30, "sp39_lyra_look", 4.5, 0.6, "calm", {"i2v": True}),
    (31, "sp22_lyra_cat", 5.5, 0.6, "calm", {"i2v": True}),
    (32, "sp41_endcard", 4.5, 0.6, "calm", {}),
]

# J/L カット：clip 名 -> (audio_offset_sec)  負なら先行(J)、正なら遅れ(L)
JL = {
    "sp05_zeff_sprint": -0.4,
    "sp03_lyra_rise": -0.3,
    "sp09_gapjump": -0.5,
    "sp15_slip": -0.4,
    "sp38_zeff_look": 0.3,
}


def adopted():
    if os.path.exists(ADOPT):
        try:
            return json.load(open(ADOPT, encoding="utf-8"))
        except Exception:
            pass
    return {}


def find_clip(name, i2v=False):
    """{name}_i2v → name+adopted suffix → name → name_t2.. の順で探す。"""
    cands = []
    if i2v:
        cands.append(f"{name}_i2v")
    suf = adopted().get(name) or ""
    if suf:
        cands.append(f"{name}{suf}")
    cands.append(name)
    cands += [f"{name}_t2", f"{name}_t3", f"{name}_t4"]
    for c in cands:
        p = os.path.join(OUT_PIH3, f"{c}_00001_.mp4")
        if os.path.exists(p):
            return p
    return None


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("cmd failed: " + " ".join(cmd[:6]) + "\n" + r.stderr[-800:])
    return r


def video_part(idx, clip, dur, speed, opts):
    p = find_clip(clip, opts.get("i2v"))
    if not p:
        raise SystemExit(f"missing clip: {clip}")
    out = os.path.join(EDIT, f"c{idx:02d}_{clip}.mp4")
    hold = opts.get("hold", 0.0)
    if opts.get("ramp"):
        # 3 分割ランプ: 助走 1.2x → 頂点 0.55x → 着地 1.0x
        segs = [(0.0, 1.0, 1.2), (1.0, 2.0, 0.55), (2.0, 4.0, 1.0)]
        inputs, filters, labels = [], [], []
        for k, (a, b, s) in enumerate(segs):
            inputs += ["-ss", str(a), "-t", str(b - a), "-i", p]
            filters.append(f"[{k}:v]setpts=PTS/{s},fps=24,scale=864:480,setsar=1[v{k}]")
            labels.append(f"[v{k}]")
        fc = ";".join(filters) + f";{''.join(labels)}concat=n={len(segs)}:v=1:a=0[vout]"
        cmd = ["ffmpeg", "-y", "-loglevel", "error"] + inputs + [
            "-filter_complex", fc, "-map", "[vout]", "-t", f"{dur}", "-an",
            "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", out]
    else:
        vf = f"setpts=PTS/{speed},fps=24,scale=864:480,setsar=1"
        if hold:
            vf += f",tpad=stop_mode=clone:stop_duration={hold}"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-vf", vf,
               "-t", f"{dur + hold}", "-an", "-c:v", "libx264", "-crf", "18",
               "-preset", "veryfast", "-pix_fmt", "yuv420p", out]
    run(cmd)
    return out, p


MUTE = {"sp14_pose", "sp32_city_establish", "sp41_endcard"}
GAIN = {"calm": 0.708, "intense": 1.0}   # calm = -3 dB


def audio_pcm(path, speed, dur):
    af = "anull" if abs(speed - 1.0) < 1e-3 else f"atempo={speed}"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vn",
                        "-af", f"{af},aresample={SR}", "-ac", "2", "-f", "f32le", "-"],
                       capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.float32)
    a = a[: (len(a) // 2) * 2].reshape(-1, 2)
    n = int(dur * SR)
    if len(a) < n:
        a = np.vstack([a, np.zeros((n - len(a), 2), dtype=np.float32)])
    return a[:n].copy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default=FINAL)
    args = ap.parse_args()
    missing = [c for _, c, *_ in EDL_V2 if not find_clip(c, {}) and not find_clip(c, {"i2v": True})]
    total = sum(d + o.get("hold", 0.0) for _, _, d, _, _, o in EDL_V2)
    print(f"cuts={len(EDL_V2)} total={total:.1f}s missing={len(set(missing))} {sorted(set(missing))[:8]}")
    if args.check:
        return
    if missing:
        raise SystemExit("missing clips (generate them first)")
    os.makedirs(EDIT, exist_ok=True)
    parts, srcs, offs = [], [], []
    t = 0.0
    for idx, clip, dur, speed, typ, opts in EDL_V2:
        part, src = video_part(idx, clip, dur, speed, opts)
        parts.append(part)
        srcs.append(src)
        offs.append(t)
        t += dur + opts.get("hold", 0.0)
    total = t
    # 音声マスター
    master = np.zeros((int(total * SR) + SR, 2), dtype=np.float32)
    n = len(EDL_V2)
    for i, (idx, clip, dur, speed, typ, opts) in enumerate(EDL_V2):
        if clip in MUTE:
            continue
        jl = JL.get(clip, 0.0)
        tail = 0.0
        if i + 1 < n:
            nxt = JL.get(EDL_V2[i + 1][1], 0.0)
            if nxt > 0:
                tail = nxt
        a = audio_pcm(srcs[i], 1.0 if opts.get("ramp") else speed, dur + tail) * GAIN[typ]
        s = int(max(0.0, offs[i] + jl) * SR)
        e = min(len(master), s + len(a))
        master[s:e] += a[: e - s]
    master = master[: int(total * SR)]
    wav = os.path.join(EDIT, "master_v2.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR),
                    "-ac", "2", "-i", "-", wav], input=master.astype(np.float32).tobytes(),
                   check=True)
    # 連結（映像）
    lst = os.path.join(EDIT, "concat_v2.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    raw = os.path.join(EDIT, "concat_raw_v2.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
         "-c", "copy", raw])
    # タイトル＋エンドカード文字
    dt = (f"drawtext=fontfile='{FONT}':text='STEAM HEART':fontcolor=0xFFD68C:fontsize=64:"
          f"borderw=3:bordercolor=0x101B2E:x=(w-text_w)/2:y=h-96:enable='between(t,0.8,4.8)'")
    t2 = total - 3.6
    dt2 = (f"drawtext=fontfile='{FONT}':text='STEAM HEART':fontcolor=0xFFD68C:fontsize=44:"
           f"borderw=2:bordercolor=0x101B2E:x=(w-text_w)/2:y=(h-text_h)/2:enable='between(t,{t2:.2f},{total-0.4:.2f})'")
    title_mp4 = os.path.join(EDIT, "titled_v2.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-vf", f"{dt},{dt2}",
         "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-an", title_mp4])
    # mux
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", title_mp4, "-i", wav,
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", args.out])
    # EDL 記録
    with open(os.path.join(EDIT, "cuts_v2.md"), "w", encoding="utf-8") as f:
        f.write("# EDL v2 — STEAM HEART (108s)\n\n| # | 素材 | 実ファイル | 種別 | 秒 | 速度 | hold | ramp | J/L(s) |\n|---:|---|---|---|---:|---:|---:|---|---:|\n")
        for i, (idx, clip, dur, speed, typ, opts) in enumerate(EDL_V2):
            f.write(f"| {idx} | {clip} | {os.path.basename(srcs[i])} | {typ} | {dur} | {speed} | "
                    f"{opts.get('hold', 0.0)} | {int(bool(opts.get('ramp')))} | {JL.get(clip, 0.0)} |\n")
    print(f"wrote {args.out} total={total:.2f}s")


if __name__ == "__main__":
    main()
