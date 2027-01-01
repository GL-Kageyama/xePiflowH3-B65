#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3 の検品入力（rhythm design / intensity tiers）を edl_v3.json から作る。

usage: python3 scripts/make_v3_audit_inputs.py
出力: qa/rhythm_design_v3.json, qa/intensity_tiers_v3.json
"""
import json
import os

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDL = os.path.join(PROJ, "results", "edit_v3", "edl_v3.json")

S_TIER = ["sp09_gapjump", "sp01_j1", "sp10_wallkick_foot", "sp11_wallkick_leap",
          "sp30_chase_2shot", "sp13_roll", "sp50_lyra_close"]
A_TIER = ["sp04_zeff_run", "sp19_lyra_glide", "sp06_vault", "sp07_slide", "sp12_drop",
          "sp34_steal", "sp02_dr_angry", "sp03_lyra_rise", "sp15_slip", "sp17_candela",
          "sp20_candela_away", "sp29_zeff_glance"]


def main():
    edl = json.load(open(EDL, encoding="utf-8"))
    cuts = edl["cuts"]
    design = {
        "title": "STEAM HEART v3 rhythm design",
        "targets": {"energy_ratio": 2.0, "loudness_gap_db": 4.0, "length_ratio": 0.7,
                    "silence_count": 2, "max_calm_run": 5, "alternations": 10},
        "cuts": [{"idx": c["idx"], "clip": c["clip"], "dur": c["dur"],
                  "speed": c["speed"], "type": c["type"]} for c in cuts],
    }
    json.dump(design, open(os.path.join(PROJ, "qa", "rhythm_design_v3.json"), "w",
                           encoding="utf-8"), ensure_ascii=False, indent=1)
    seen, S, A, B = set(), [], [], []
    for c in cuts:
        n = c["clip"]
        if n in seen:
            continue
        seen.add(n)
        if n in S_TIER:
            S.append(n)
        elif n in A_TIER:
            A.append(n)
        else:
            B.append(n)
    tiers = {"S": S, "A": A, "B": B,
             "_note": "v3 の強度ティア。S=クライマックス(急寄り/1.3-1.5x) / A=動 / B=静（谷）"}
    json.dump(tiers, open(os.path.join(PROJ, "qa", "intensity_tiers_v3.json"), "w",
                          encoding="utf-8"), ensure_ascii=False, indent=1)
    total = sum(c["dur"] + c.get("hold", 0) for c in cuts)
    calm = sum(1 for c in cuts if c["type"] == "calm")
    print(f"cuts={len(cuts)} total={total:.1f}s calm={calm} intense={len(cuts) - calm} "
          f"S={len(S)} A={len(A)} B={len(B)}")


if __name__ == "__main__":
    main()
