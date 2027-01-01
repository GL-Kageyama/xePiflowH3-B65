#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6 P4: セリフをローカル TTS（Kokoro-82M / 日本語）で合成する。

usage: python3 scripts/a6_vo.py --out audio/v6/gen_loop [--voice-map ...]
出力: <out>/vo_<clip>.wav（48kHz/24bit/stereo）＋ audio/v6/vo_lines.json
※ audio6_venv（Python 3.12 / kokoro / fugashi / unidic-lite）で実行
"""
import argparse
import json
import os
import subprocess

LINES = [
    ("sp33_dr_pride", "jm_kumo", "見たか！これが世界にたったひとつの最新作、ステームハートじゃ！", 0.95),
    ("sp02_dr_angry", "jm_kumo", "泥棒め！わしの子を返せーっ！", 1.05),
    ("sp03_lyra_rise", "jf_alpha", "発見。盗人サン、追跡します。", 1.0),
    ("sp04_zeff_run", "jf_tebukuro", "悪いな、博士。借りるだけさ！", 1.05),
    ("sp15_slip", "jf_tebukuro", "……見なかったことにしてくれ。", 0.95),
    ("sp51_lyra_line", "jf_alpha", "……速い。", 0.95),
    ("sp22_lyra_cat", "jf_alpha", "……猫です。かわいい。", 0.95),
    ("sp21_zeff_feed", "jf_tebukuro", "ほら、食えよ。……誰にも言うなよ。", 0.95),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--repo", default="hexgrad/Kokoro-82M")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    from kokoro import KPipeline
    import numpy as np
    import soundfile as sf
    pipe = KPipeline(lang_code="j", repo_id=a.repo)
    meta = {}
    for clip, voice, text, speed in LINES:
        chunks = []
        for gs, ps, audio in pipe(text, voice=voice, speed=speed):
            chunks.append(np.asarray(audio, dtype=np.float32))
        x = np.concatenate(chunks) if chunks else np.zeros(1, dtype=np.float32)
        tmp = f"/tmp/vo_{clip}.wav"
        sf.write(tmp, x, 24000)
        dst = os.path.join(a.out, f"vo_{clip}.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-ar", "48000", "-ac", "2",
                        "-c:a", "pcm_s24le", dst], check=True)
        dur = len(x) / 24000.0
        meta[clip] = {"file": dst, "text": text, "voice": voice, "dur": round(dur, 2),
                      "engine": "kokoro-82M(v1.0)", "license": "Apache-2.0"}
        print(f"{clip:16s} {voice:12s} {dur:5.2f}s  {text}")
    json.dump(meta, open(os.path.join(os.path.dirname(a.out.rstrip('/')), "vo_lines.json"), "w",
                         encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
