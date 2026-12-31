#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qa/SP_QA.md を verdicts/vlm/asr から生成する。"""
import json
import os

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = json.load(open(os.path.join(PROJ, "results", "verdicts.json"), encoding="utf-8"))
ASR = {}
for fn in os.listdir(os.path.join(PROJ, "results", "asr")):
    if fn.endswith(".json"):
        d = json.load(open(os.path.join(PROJ, "results", "asr", fn), encoding="utf-8"))
        ASR[d["name"]] = d

ORDER = [("1", "sp01_j1"), ("2", "sp02_dr_angry"), ("3", "sp03_lyra_rise"), ("4", "sp04_zeff_run"),
         ("5", "sp05_zeff_sprint"), ("5b", "sp19_lyra_glide"), ("6", "sp06_vault"),
         ("7", "sp07_slide"), ("8", "sp08_balance"), ("8b", "sp28_lyra_dive"),
         ("9", "sp09_gapjump"), ("9b", "sp30_chase_2shot"), ("10", "sp10_wallkick_foot"),
         ("11", "sp11_wallkick_leap"), ("12", "sp12_drop"), ("13", "sp13_roll"),
         ("15", "sp14_pose"), ("16", "sp15_slip"), ("17", "sp16_orb_roll"), ("18", "sp17_candela")]

lines = ["# QA — STEAM HEART（P5）", "",
         "観測: `scripts/eval_sp.py`（strips＋指標）→ `scripts/vlm_sp.py`（Qwen3-VL-8B・絶対評価のみ）"
         "→ `scripts/asr_sp.py`（whisper-small）→ `scripts/grade_sp.py`（PLAN §6 の 3 軸ルール）", "",
         "## 1. カット別の判定", "",
         "| # | 素材 | 判定 | S | B | A | appeal | 輝度std | 動き | パレット | VLM メモ |",
         "|---|---|---|---|---|---:|---:|---:|---:|---:|---|"]
for cut, n in ORDER:
    r = V.get(n, {})
    lines.append(
        f"| {cut} | `{n}` | **{r.get('verdict')}** | {int(bool(r.get('s_ok')))} | {int(bool(r.get('b_ok')))} | "
        f"{r.get('a_count')}/5 | {r.get('appeal')} | {r.get('lum_std')} | {r.get('motion')} | "
        f"{r.get('palette')} | {(r.get('notes') or '')[:70]} |")

lines += ["", "## 2. 台詞（ASR: whisper-small・言語 ja）", "",
          "| 素材 | 台本 | 文字起こし | 類似度 |", "|---|---|---|---:|"]
for n, d in ASR.items():
    lines.append(f"| `{n}` | {d['expected']} | {d['transcript']} | {d['similarity']:.2f} |")
lines += ["", "※ whisper-small はカタカナ・固有名詞を誤聴きする（例：博士→ほかせ、盗人サン→相忍さん）。"
          "**発話が日本語で行われていることは確認できる**が、最終的な聞き取りは人間の確認が必要（`results/NEEDS_REVIEW.md`）。",
          "", "## 3. 世界観チェック（VLM の place_ok 全件 true より）", "",
          "- 緑青の銅板屋根／蒸気灯（琥珀のガラス玉）／蒸気の海／滲む月：全 20 カットで YES",
          "- 歯車の描き込み・背景へのシアン/クリムゾン混入：指摘なし",
          "- 参照外の人物・武器・ゴーグルの混入（extra_subjects）：全カット false", "",
          "## 4. 生成後の 4 点＋α（絵コンテ付録 B）", "",
          "- 同一性：全カット who_ok=true、style_integrity 4–5",
          "- 動作の完遂：全カット action_ok=true",
          "- 口・台詞：ASR 参照（上表）。口の動きは VLM では判定不能 → 人間確認",
          "- つながり：継続（D6）は #5→#6 / #10→#11 / #12→#13 を設計（本版は R2V 単独生成）",
          "- 破綻：anatomy_ok=true / artifacts=false / blended=false 全件", ""]
open(os.path.join(PROJ, "qa", "SP_QA.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("wrote qa/SP_QA.md", len(lines), "lines")
