#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6 P5: カット尺に合わせた音声パッケージを作る（別 PC で並べ替えて貼れる形）。

usage:
    python3 scripts/a6_build.py --edl results/edit_v3/edl_v3.json \
        --gen audio/v6/gen_loop --out audio/v6 [--manifest-extra results/v6_audit.json]

出力:
    audio/v6/per_cut/<clip>_{sfx,bgm,amb}.wav   （48k/24bit/stereo・カット尺と一致）
    audio/v6/manifest.json                      （尺・ステム・推奨ゲイン・engine・license・score）
"""
import argparse
import json
import os
import subprocess

SR = 48000

# --- 割り当て表（clip → sfx / 使うなら上書き） ---
SFX_MAP = {
    "sp32_city_establish": "sfx_wind", "sp43_zeff_sneak": "sfx_steam_hiss",
    "sp44_cat_watch": "sfx_bell", "sp18_heart_glow": "sfx_orb_hum",
    "sp33_dr_pride": "sfx_orb_hum", "sp34_steal": "sfx_metal_creak",
    "sp02_dr_angry": "sfx_steam_jet", "sp35_lyra_boot": "sfx_metal_creak",
    "sp03_lyra_rise": "sfx_steam_jet", "sp21_zeff_feed": "sfx_bell",
    "sp04_zeff_run": "sfx_footsteps", "sp01_j1": "sfx_whoosh",
    "sp19_lyra_glide": "sfx_whoosh", "sp06_vault": "sfx_footsteps",
    "sp07_slide": "sfx_metal_impact", "sp50_lyra_close": "sfx_whoosh",
    "sp51_lyra_line": "sfx_orb_hum", "sp09_gapjump": "sfx_whoosh",
    "sp30_chase_2shot": "sfx_whoosh", "sp29_zeff_glance": "sfx_footsteps",
    "sp10_wallkick_foot": "sfx_boot_slam", "sp11_wallkick_leap": "sfx_steam_jet",
    "sp12_drop": "sfx_whoosh", "sp13_roll": "sfx_boot_slam",
    "sp14_pose": "sfx_orb_hum", "sp15_slip": "sfx_boot_slam",
    "sp16_orb_roll": "sfx_orb_hum", "sp45_cat_snatch": "sfx_bell",
    "sp37_lyra_hand": "sfx_steam_hiss", "sp17_candela": "sfx_bell",
    "sp38_zeff_look": "sfx_wind", "sp47_zeff_shrug": "sfx_wind",
    "sp39_lyra_look": "sfx_orb_hum", "sp22_lyra_cat": "sfx_bell",
    "sp20_candela_away": "sfx_bell", "sp46_dr_relief": "sfx_steam_hiss",
    "sp48_endcard_cat": "sfx_orb_hum",
}
# 幕ごとの BGM ムード（EDL の idx 範囲）
ACT_BGM = [(0, 9, "bgm_calm"), (10, 23, "bgm_chase"), (24, 30, "bgm_climax"), (31, 99, "bgm_end")]
AMB_DEFAULT = "amb_city_steam_hum"
AMB_OVERRIDE = {"sp48_endcard_cat": "amb_night_air", "sp32_city_establish": "amb_night_air"}
GAIN = {"sfx": 0.0, "bgm": -8.0, "amb": -12.0}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("cmd failed: " + " ".join(cmd[:6]) + "\n" + r.stderr[-400:])


def fit(src, dst, dur, fade_in=0.04, fade_out=0.08):
    """src を dur 秒に合わせて（足りなければループ）フェードつきで書き出す。"""
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    fin = int(fade_in * 1000)
    fout = int(fade_out * 1000)
    af = (f"afade=t=in:st=0:d={fade_in:.2f},"
          f"afade=t=out:st={max(0.0, dur - fade_out):.3f}:d={fade_out:.2f}")
    cmd = ["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", src, "-t", f"{dur:.3f}",
           "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", dst]
    run(cmd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edl", required=True)
    ap.add_argument("--gen", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest-extra", default=None)
    ap.add_argument("--vo-dir", default=None, help="VO のディレクトリ（vo_<clip>.wav があれば含める）")
    a = ap.parse_args()
    edl = json.load(open(a.edl, encoding="utf-8"))
    cuts = edl["cuts"]
    extra = {}
    if a.manifest_extra and os.path.exists(a.manifest_extra):
        extra = json.load(open(a.manifest_extra, encoding="utf-8"))
    os.makedirs(os.path.join(a.out, "per_cut"), exist_ok=True)
    man = {"version": 6, "sr": SR, "bit": 24, "channels": 2,
           "gain_db": GAIN, "engines": {}, "cuts": []}
    for c in cuts:
        clip = c["clip"]
        dur = float(c.get("dur", 2.5)) + float(c.get("hold", 0.0) or 0.0)
        sfx = SFX_MAP.get(clip, "sfx_wind")
        amb = AMB_OVERRIDE.get(clip, AMB_DEFAULT)
        bgm = next(m for lo, hi, m in ACT_BGM if lo <= c["idx"] <= hi)
        stems = {}
        for kind, src_name in (("sfx", sfx), ("bgm", bgm), ("amb", amb)):
            src = os.path.join(a.gen, src_name + ".wav")
            if not os.path.exists(src):
                continue
            dst = os.path.join(a.out, "per_cut", f"{clip}_{kind}.wav")
            fit(src, dst, dur)
            stems[kind] = {"file": os.path.join("per_cut", f"{clip}_{kind}.wav"), "source": src_name}
        if a.vo_dir:
            vsrc = os.path.join(a.vo_dir, f"vo_{clip}.wav")
            if os.path.exists(vsrc):
                vdst = os.path.join(a.out, "per_cut", f"{clip}_vo.wav")
                # VO はカット尺に合わせるが、音が切れないよう最大 2x までなら延長しない（短ければ無音で埋める）
                run(["ffmpeg", "-y", "-v", "error", "-i", vsrc, "-af",
                     f"apad,atrim=0:{dur:.3f},afade=t=in:st=0:d=0.01", "-ar", str(SR), "-ac", "2",
                     "-c:a", "pcm_s24le", vdst])
                stems["vo"] = {"file": os.path.join("per_cut", f"{clip}_vo.wav"), "source": f"vo_{clip}"}
        man["cuts"].append({"idx": c["idx"], "clip": clip, "dur": round(dur, 3),
                            "type": c.get("type"), "stems": stems,
                            "score": {k: (extra.get(v["source"], {}) or {}) for k, v in stems.items()}})
    json.dump(man, open(os.path.join(a.out, "manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    n = sum(len(x["stems"]) for x in man["cuts"])
    print(f"built {len(man['cuts'])} cuts / {n} stems -> {a.out}")


if __name__ == "__main__":
    main()
