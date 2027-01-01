#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全体検品の共通部品（汎用・作品非依存）。

- audit_config.json の読み込みと既定値
- パス解決（project ルート相対）
- キャラ/小物ラベルの別名正規化（cat→candela 等）
- EDL / カット名のユーティリティ
- VLM ローダ（sdnq パス自動）＋ ask / parse_json
"""
import json
import os
import re

DEFAULTS = {
    "characters": [],
    "character_aliases": {},
    "props": [],
    "prop_aliases": {},
    "emotion_labels": ["cocky", "panic", "sheepish", "defeated_acceptance", "pride_affection",
                       "anger", "curiosity", "puzzled", "contentment", "determination", "neutral"],
    "acts": [],
    "targets": [],
    "sdnq_path": "/home/kage/models/sdnq_pkg",
    "models": {"vlm_fast": "/home/kage/models/Qwen3-VL-8B-Instruct",
               "vlm_final": "/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32",
               "clip": "/home/kage/models/clip-vit-base-patch32",
               "dino": "facebook/dinov2-small"},
    "strips_dir": "qa/strips",
    "refs_dir": "assets",
    "out_dir": "qa/audit",
    "raw_dir": "results/audit",
}


def load_config(project, config_path=None):
    """audit_config.json を読み、既定値で埋めて返す。"""
    path = config_path or os.path.join(project, "audit_config.json")
    cfg = dict(DEFAULTS)
    if os.path.exists(path):
        user = json.load(open(path, encoding="utf-8"))
        cfg.update(user)
        m = dict(DEFAULTS["models"])
        m.update(user.get("models") or {})
        cfg["models"] = m
    cfg["_config_path"] = path
    cfg["_project"] = project
    return cfg


def pjoin(project, rel):
    """project 相対パスを解決（絶対パスはそのまま）。"""
    if not rel:
        return None
    return rel if os.path.isabs(rel) else os.path.join(project, rel)


def _norm(s):
    if s is None:
        return ""
    return re.sub(r"[\s_\-]+", " ", str(s).strip().lower())


def norm_character(label, cfg):
    """VLM のキャララベルを正規名へ（別名・大文字小文字・空白を吸収）。"""
    n = _norm(label)
    if not n or n in ("none", "nobody", "no one", "-"):
        return None
    chars = {_norm(c): c for c in cfg.get("characters", [])}
    aliases = {_norm(k): v for k, v in (cfg.get("character_aliases") or {}).items()}
    if n in chars:
        return chars[n]
    if n in aliases:
        return aliases[n]
    # 部分一致（"the thief" → "thief" → zeff など）
    for k, v in aliases.items():
        if k and k in n:
            return v
    for k, v in chars.items():
        if k and (k in n or n in k):
            return v
    return None


def norm_characters(labels, cfg):
    out = []
    for lb in labels or []:
        c = norm_character(lb, cfg)
        if c and c not in out:
            out.append(c)
    return out


def norm_prop(label, cfg):
    n = _norm(label)
    if not n:
        return None
    props = {_norm(p): p for p in cfg.get("props", [])}
    aliases = {_norm(k): v for k, v in (cfg.get("prop_aliases") or {}).items()}
    if n in props:
        return props[n]
    if n in aliases:
        return aliases[n]
    for k, v in aliases.items():
        if k and k in n:
            return v
    for k, v in props.items():
        if k and (k in n or n in k):
            return v
    return None


def clean_clip_name(path_or_name):
    """ファイル名/パスからクリップ名（_00001_ 等を落とす）。"""
    n = os.path.splitext(os.path.basename(str(path_or_name)))[0]
    n = re.sub(r"^c\d+_", "", n)
    n = re.sub(r"(_\d{5}_)$", "", n)
    return n


def load_edl(path):
    d = json.load(open(path, encoding="utf-8"))
    return d.get("cuts", []), d.get("total")


def load_json(path, default=None):
    if path and os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    return default


def longest_run(flags):
    best = cur = 0
    at = 0
    for i, f in enumerate(flags):
        if f:
            if cur == 0:
                at = i
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 0
    return best, at


def vlm_load(model_id, cfg=None):
    """Qwen3-VL 系ローダ（sdnq パスを自動登録）。"""
    import sys
    import torch
    if "sdnq" in str(model_id).lower():
        try:
            import sdnq  # noqa: F401
        except ImportError:
            sp = (cfg or {}).get("sdnq_path") or DEFAULTS["sdnq_path"]
            if os.path.isdir(sp):
                sys.path.insert(0, sp)
            import sdnq  # noqa: F401
    from transformers import AutoModelForImageTextToText, AutoProcessor
    dev = "xpu" if torch.xpu.is_available() else "cpu"
    proc = AutoProcessor.from_pretrained(model_id)
    model = AutoModelForImageTextToText.from_pretrained(model_id, dtype=torch.bfloat16,
                                                        low_cpu_mem_usage=True).to(dev)
    model.eval()
    return proc, model, dev


def vlm_ask(proc, model, dev, images, text, max_new_tokens=400):
    import torch
    content = [{"type": "image"} for _ in images] + [{"type": "text", "text": text}]
    msgs = [{"role": "user", "content": content}]
    prompt = proc.apply_chat_template(msgs, add_generation_prompt=True)
    inputs = proc(text=prompt, images=images, return_tensors="pt").to(dev)
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    return proc.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()


def parse_json(raw):
    s = (raw or "").strip()
    if s.startswith("```"):
        s = s.replace("```json", "").replace("```", "")
    try:
        return json.loads(s)
    except Exception:
        a, b = s.find("{"), s.rfind("}")
        if a >= 0 and b > a:
            try:
                return json.loads(s[a:b + 1])
            except Exception:
                return None
    return None


if __name__ == "__main__":
    import sys
    proj = sys.argv[1] if len(sys.argv) > 1 else "."
    c = load_config(proj, sys.argv[2] if len(sys.argv) > 2 else None)
    print(json.dumps({k: v for k, v in c.items() if not k.startswith("_")}, ensure_ascii=False, indent=1))
