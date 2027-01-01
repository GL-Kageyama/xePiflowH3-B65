#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3 の emotion / beat を「v2 の既存値 + 新規 10 カットの再観測」で合成する。

usage: python3 scripts/merge_v3_beat.py
入力: results/emotion.json (v2) / results/emotion_v3_new.json
      results/beat.json   (v2) / results/beat_v3_new.json
出力: results/emotion_v3.json / results/beat_v3.json
"""
import json
import os

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(PROJ, "results")
ALIAS = {"sp33_dr_pride_v3": "sp33_dr_pride"}


def merge(base_name, new_name, out_name):
    base = json.load(open(os.path.join(R, base_name), encoding="utf-8"))
    new = json.load(open(os.path.join(R, new_name), encoding="utf-8"))
    if isinstance(base, list):
        base = {d.get("name", d.get("clip")): d for d in base}
    if isinstance(new, list):
        new = {d.get("name", d.get("clip")): d for d in new}
    out = dict(base)
    n_new = 0
    for k, v in new.items():
        kk = ALIAS.get(k, k)
        out[kk] = v
        n_new += 1
    json.dump(out, open(os.path.join(R, out_name), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"{out_name}: {len(out)} entries (updated {n_new})")


if __name__ == "__main__":
    merge("emotion.json", "emotion_v3_new.json", "emotion_v3.json")
    merge("beat.json", "beat_v3_new.json", "beat_v3.json")
