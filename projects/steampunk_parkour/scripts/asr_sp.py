#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""STEAM HEART の台詞チェック（ASR）: whisper で文字起こしして台本の台詞と比較する。

usage:
    python3 scripts/asr_sp.py <name> [<name> ...]
    python3 scripts/asr_sp.py --all-dialogue

出力: results/asr/<name>.json（transcript / 期待台詞 / 類似度）
※ H3 を止めてから実行（VRAM 競合回避）。初回は whisper モデルを DL する。
"""
import argparse
import difflib
import json
import os
import subprocess
import tempfile

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
OUT_PIH3 = os.path.join(ROOT, "ComfyUI", "output", "pih3")
ASR_DIR = os.path.join(PROJ, "results", "asr")
MAN = os.path.join(PROJ, "prompts", "steampunk_parkour", "sp_manifest.json")

EXPECT = {
    "sp02_dr_angry": "泥棒め！わしの子を返せーっ！",
    "sp02_dr_angry_static": "泥棒め！わしの子を返せーっ！",
    "sp03_lyra_rise": "発見。盗人サン、追跡します。",
    "sp04_zeff_run": "悪いな、博士。借りるだけさ！",
    "sp15_slip": "……見なかったことにしてくれ。",
    "sp17_candela": "ニャッ",
    # --- v3 で追加・改訂した台詞 ---
    "sp33_dr_pride": "見たか！これが世界にたったひとつの最新作、ステームハートじゃ！",
    "sp33_dr_pride_v3": "見たか！これが世界にたったひとつの最新作、ステームハートじゃ！",
    "sp51_lyra_line": "……速い。",
    "sp21_zeff_feed": "ほら、食えよ。……誰にも言うなよ。",
    "sp22_lyra_cat": "……猫です。かわいい。",
}
MODEL = os.environ.get("ASR_MODEL", "openai/whisper-small")


def norm(s):
    import unicodedata
    s = unicodedata.normalize("NFKC", s)
    for ch in "　 、。！？!?…「」『』,. ・\n":
        s = s.replace(ch, "")
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--all-dialogue", action="store_true")
    args = ap.parse_args()
    names = list(args.names)
    if args.all_dialogue:
        names = list(EXPECT.keys())
    from transformers import pipeline
    import torch
    asr = pipeline("automatic-speech-recognition", model=MODEL,
                   torch_dtype=torch.float32, device=-1)
    os.makedirs(ASR_DIR, exist_ok=True)
    for n in names:
        mp4 = os.path.join(OUT_PIH3, f"{n}_00001_.mp4")
        if not os.path.exists(mp4):
            print("MISSING", n)
            continue
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
            wav = tf.name
        subprocess.run(["ffmpeg", "-y", "-i", mp4, "-vn", "-ac", "1", "-ar", "16000", wav],
                       capture_output=True)
        out = asr(wav, generate_kwargs={"language": "ja"})
        text = out.get("text", "").strip()
        exp = EXPECT.get(n, "")
        sim = difflib.SequenceMatcher(None, norm(text), norm(exp)).ratio() if exp else None
        res = {"name": n, "transcript": text, "expected": exp, "similarity": sim,
               "model": MODEL}
        with open(os.path.join(ASR_DIR, f"{n}.json"), "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
        print(n, "|", text, "|", "sim=%.2f" % sim if sim is not None else "", flush=True)
        os.unlink(wav)


if __name__ == "__main__":
    main()
