#!/usr/bin/env python3
"""Wrapper around verify_anime.py for the multi-character verification."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import verify_anime as va  # noqa: E402

HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
va.OUT_PREFIX = "mc_"
va.MANIFEST = os.path.join(REPO_ROOT, "prompts", "multi_character", "manifest.json")
va.ANIME_DIR = os.path.join(ROOT, "verify_multi_character")
va.RESULTS = os.path.join(va.ANIME_DIR, "results.jsonl")
va.EVAL_DIR = os.path.join(va.ANIME_DIR, "eval")

if __name__ == "__main__":
    va.main()
