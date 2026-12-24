#!/usr/bin/env python3
"""ArtiMuse-8B aesthetic scoring + expert attribute evaluation (plan 13.4).

Loads Thunderbolt215215/ArtiMuse (InternVL3-8B based, bf16 15.9GB) with the HF
repository's custom code (trust_remote_code) under the current transformers
version and reproduces the official 0-100 aesthetic score: softmax over the
101 aesthetic tokens (aa..ey) of the last-position logits, weighted by 0..100.

Usage:
  # single image
  ~/ComfyUI/.venv/bin/python scripts/artimuse_eval.py \
      --model /home/kage/models/ArtiMuse-8B --image /path/frame.png
  # manifest candidates (score extracted frames; cached per frame sha)
  ~/ComfyUI/.venv/bin/python scripts/artimuse_eval.py \
      --model /home/kage/models/ArtiMuse-8B \
      --manifest results/ref_variants_manifest.json --stage ref_variants \
      --selected-from results/ref_variants_selection.json --frames 3 \
      --out results/ref_variants_artimuse.json
  # optional attribute critiques (slow; limit aspects / tokens)
  ... --aspects "Composition & Design,Overall Gestalt" --max-new-tokens 256

Run with H3 ComfyUI stopped (bf16 15.9GB + activations on a 34.2GB XPU).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import torch
from PIL import Image
from torchvision import transforms as T
from torchvision.transforms.functional import InterpolationMode

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import mech_checks as mc  # noqa: E402

RUBRIC = "artimuse_score_v1"
CACHE_DIR = PROJECT / "results" / "artimuse_cache"
AESTHETIC_ATTRIBUTES = [
    "Composition & Design",
    "Visual Elements & Structure",
    "Technical Execution",
    "Originality & Creativity",
    "Theme & Communication",
    "Emotion & Viewer Response",
    "Overall Gestalt",
    "Comprehensive Evaluation",
]
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)
IMG_START_TOKEN = "<img>"
IMG_END_TOKEN = "</img>"
IMG_CONTEXT_TOKEN = "<IMG_CONTEXT>"
SCORE_PROMPT = """
        Rate the aesthetics score of the image in 0-100.
        In the output format, numbers are replaced by 2 corresponding letters,
        and the mapping relationship is:
        score 0 to 25: 0-aa, 1-ab, 2-ac, 3-ad, ... , 25-az,
        score 26 to 50: 26-ca, 27-cb, 28-cc, 29-cd, ..., 50-cy,
        score 51 to 75: 51-da, 52-db, 53-dc, 54-dd, ..., 75-dy,
        score 76 to 100: 76-ea, 77-eb, 78-ec, 79-ed, ..., 100-ey.

        The answer only outputs 2 corresponding letters.
        """


def score_to_token(n: int) -> str:
    if 0 <= n <= 25:
        first, offset = "a", n
    elif 26 <= n <= 50:
        first, offset = "c", n - 26
    elif 51 <= n <= 75:
        first, offset = "d", n - 51
    else:
        first, offset = "e", n - 76
    return first + chr(ord("a") + offset)


AESTHETIC_TOKENS = [score_to_token(i) for i in range(101)]


def build_transform(input_size: int = 448):
    # Same single-tile preprocessing as the official src/eval/eval_image.py.
    return T.Compose([
        T.Lambda(lambda img: img.convert("RGB") if img.mode != "RGB" else img),
        T.Resize((input_size, input_size), interpolation=InterpolationMode.BICUBIC),
        T.ToTensor(),
        T.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])


def load_image(image_path: Path, input_size: int = 448, preprocess: str = "resize") -> torch.Tensor:
    img = Image.open(image_path).convert("RGB")
    if preprocess == "pad":
        # Aspect-preserving letterbox on white paper (avoids the 864x480 -> 448x448 squish).
        w, h = img.size
        s = max(w, h)
        canvas = Image.new("RGB", (s, s), (255, 255, 255))
        canvas.paste(img, ((s - w) // 2, (s - h) // 2))
        img = canvas
    return build_transform(input_size)(img).unsqueeze(0)


def _patch_internvl_class(cls) -> None:
    """Bridge InternVL custom code (transformers 4.x API) to transformers 5."""
    if hasattr(cls, "all_tied_weights_keys"):
        return

    def _get(self):
        store = self.__dict__.get("_atwk_store")
        if store is not None:
            return store
        tw = getattr(self, "_tied_weights_keys", None) or []
        return tw if isinstance(tw, dict) else {k: k for k in tw}

    def _set(self, value):
        self.__dict__["_atwk_store"] = value

    cls.all_tied_weights_keys = property(_get, _set)


def load_model(model_path: str, device: str):
    from transformers import AutoTokenizer
    from transformers.dynamic_module_utils import get_class_from_dynamic_module
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True, use_fast=False)
    except Exception:  # noqa: BLE001
        tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
    cls = get_class_from_dynamic_module("modeling_internvl_chat.InternVLChatModel", model_path)
    _patch_internvl_class(cls)
    model = cls.from_pretrained(
        model_path, dtype=torch.bfloat16, low_cpu_mem_usage=True, use_flash_attn=False,
    )
    model = model.to(device).eval()
    return tokenizer, model


@torch.no_grad()
def aesthetic_score(model, tokenizer, pixel_values: torch.Tensor, device: str) -> float:
    """Official ArtiMuse score: 101 aesthetic tokens (aa..ey) softmax -> 0..100."""
    question = SCORE_PROMPT
    if "<image>" not in question:
        question = "<image>\n" + question
    template = model.conv_template.copy()
    template.messages = []
    template.system_message = model.system_message
    template.append_message(template.roles[0], question)
    template.append_message(template.roles[1], None)
    query = template.get_prompt()
    n_patches = int(pixel_values.shape[0])
    image_tokens = IMG_START_TOKEN + IMG_CONTEXT_TOKEN * model.num_image_token * n_patches + IMG_END_TOKEN
    query = query.replace("<image>", image_tokens, 1)
    enc = tokenizer(query, return_tensors="pt")
    input_ids = enc["input_ids"].to(device)
    attention_mask = enc["attention_mask"].to(device)
    model.img_context_token_id = tokenizer.convert_tokens_to_ids(IMG_CONTEXT_TOKEN)
    image_flags = torch.ones(n_patches, 1, dtype=torch.long, device=device)
    out = model(pixel_values=pixel_values.to(device=device, dtype=torch.bfloat16),
                input_ids=input_ids, attention_mask=attention_mask, image_flags=image_flags)
    logits = out.logits[:, -1, :].float()
    ids = [tokenizer.convert_tokens_to_ids(w) for w in AESTHETIC_TOKENS]
    probs = torch.softmax(logits[0, ids], dim=-1)
    weights = torch.arange(101, dtype=probs.dtype, device=probs.device)
    return float((probs * weights).sum().item())


@torch.no_grad()
def evaluate_attributes(model, tokenizer, pixel_values: torch.Tensor, device: str,
                        aspects: list[str], max_new_tokens: int = 256) -> dict:
    gen = {"max_new_tokens": int(max_new_tokens), "do_sample": False,
           "pad_token_id": tokenizer.eos_token_id}
    res = {}
    for aspect in aspects:
        prompt = f"Please evaluate the aesthetic quality of this image from the aspect of {aspect}."
        t0 = time.time()
        try:
            text = model.chat(tokenizer, pixel_values.to(device=device, dtype=torch.bfloat16),
                              prompt, gen, verbose=False)
        except Exception as exc:  # noqa: BLE001
            text = f"ERROR: {str(exc)[:200]}"
        res[aspect] = {"text": str(text)[:4000], "wall": round(time.time() - t0, 1)}
        print(f"  ATTR {aspect}: {res[aspect]['wall']}s | {res[aspect]['text'][:100]}", flush=True)
    return res


def score_cached(model, tokenizer, frame_path: Path, device: str, model_key: str,
                 preprocess: str = "resize") -> dict:
    digest = mc.sha256(frame_path)
    cp = CACHE_DIR / f"{digest}__{model_key}__{preprocess}__{RUBRIC}.json"
    if cp.exists():
        rec = json.loads(cp.read_text(encoding="utf-8"))
        rec["cached"] = True
        return rec
    t0 = time.time()
    score = aesthetic_score(model, tokenizer, load_image(frame_path, preprocess=preprocess), device)
    rec = {"frame_sha256": digest, "score": round(score, 3),
           "wall": round(time.time() - t0, 1)}
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cp.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rec["cached"] = False
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/home/kage/models/ArtiMuse-8B")
    ap.add_argument("--device", default="")
    ap.add_argument("--image", default="")
    ap.add_argument("--manifest", default="results/ref_variants_manifest.json")
    ap.add_argument("--stage", default="ref_variants")
    ap.add_argument("--only", default="")
    ap.add_argument("--selected-from", default="")
    ap.add_argument("--frames", type=int, default=3, choices=[3, 6])
    ap.add_argument("--aspects", default="")
    ap.add_argument("--preprocess", default="resize", choices=["resize", "pad"])
    ap.add_argument("--attributes-on", default="first", choices=["first", "all", "none"])
    ap.add_argument("--max-new-tokens", type=int, default=256)
    ap.add_argument("--max-images", type=int, default=0)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    device = args.device or ("xpu" if torch.xpu.is_available() else "cpu")
    model_key = Path(args.model.rstrip("/")).name
    aspects = [a.strip() for a in args.aspects.split(",") if a.strip()]
    if args.attributes_on == "none":
        aspects = []
    t0 = time.time()
    tokenizer, model = load_model(args.model, device)
    load_wall = round(time.time() - t0, 1)
    print(f"ARTIMUSE loaded model={args.model} device={device} wall={load_wall}s", flush=True)

    if args.image:
        p = Path(args.image)
        t1 = time.time()
        pv = load_image(p, preprocess=args.preprocess)
        score = aesthetic_score(model, tokenizer, pv, device)
        wall = round(time.time() - t1, 1)
        attrs = evaluate_attributes(model, tokenizer, pv, device, aspects, args.max_new_tokens) \
            if aspects else {}
        print(json.dumps({"model": args.model, "device": device, "image": str(p),
                          "score": round(score, 3), "score_wall": wall, "attributes": attrs},
                         ensure_ascii=False, indent=2))
        return

    mc.ensure_checklists()
    manifest = mc.load_json(PROJECT / args.manifest)
    wanted = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    selected_ids = None
    if args.selected_from:
        sel = mc.load_json(PROJECT / args.selected_from)
        selected_ids = {c["selected_candidate"] for c in sel.get("cuts", [])}
    out_path = PROJECT / (args.out or f"results/{args.stage}_artimuse.json")
    cuts_out = []
    n_images = 0
    for cut in manifest["cuts"]:
        cid = cut["id"]
        base = cut.get("base_cut") or cid
        if wanted and cid not in wanted and base not in wanted:
            continue
        if selected_ids is not None and cid not in selected_ids:
            continue
        if args.max_images and n_images >= args.max_images:
            break
        video = mc.ROOT / cut["hdd_output_rel"]
        rec = {"id": cid, "base_cut": base, "seed": cut.get("seed"), "ok": False,
               "errors": [], "frames": []}
        if not video.exists():
            rec["errors"].append("video missing")
            cuts_out.append(rec)
            continue
        duration = cut["frames"] / cut["fps"]
        frames = mc.extract_frames(video, mc.ROOT / "verify_film" / "stages" / args.stage /
                                   "frames" / cid, duration, args.frames)
        if not frames:
            rec["errors"].append("frame extraction failed")
            cuts_out.append(rec)
            continue
        tc = time.time()
        scores = []
        for fi, fr in enumerate(frames):
            if args.max_images and n_images >= args.max_images:
                break
            rf = score_cached(model, tokenizer, Path(fr["file"]), device, model_key,
                              preprocess=args.preprocess)
            rf.update({"idx": fr["idx"], "t": fr["t"], "file": fr["file"]})
            if aspects and (args.attributes_on == "all" or
                            (args.attributes_on == "first" and fi == 0)):
                pv = load_image(Path(fr["file"]), preprocess=args.preprocess)
                rf["attributes"] = evaluate_attributes(model, tokenizer, pv, device, aspects,
                                                       args.max_new_tokens)
            rec["frames"].append(rf)
            scores.append(rf["score"])
            n_images += 1
            print(f"ARTIMUSE {cid} frame{fi} score={rf['score']} wall={rf['wall']}s "
                  f"cached={rf['cached']}", flush=True)
        rec["score_mean"] = round(sum(scores) / len(scores), 3) if scores else None
        rec["score_max"] = round(max(scores), 3) if scores else None
        rec["wall"] = round(time.time() - tc, 1)
        rec["ok"] = bool(scores)
        cuts_out.append(rec)
        mc.save_json(out_path, {
            "stage": args.stage, "date": time.strftime("%Y-%m-%d %H:%M:%S"),
            "rubric": RUBRIC, "model_id": args.model, "model_key": model_key,
            "device": device,
            "score_scale": "0-100 (101 aesthetic tokens aa..ey softmax expectation)",
            "preprocess": args.preprocess,
            "aspects": aspects, "attributes_on": args.attributes_on,
            "load_wall": load_wall, "count": len(cuts_out),
            "ok_count": sum(1 for r in cuts_out if r["ok"]), "cuts": cuts_out,
        })
    print(f"ARTIMUSE_DONE ok={sum(1 for r in cuts_out if r['ok'])}/{len(cuts_out)} "
          f"images={n_images} wall={time.time() - t0:.1f}s -> {out_path}")


if __name__ == "__main__":
    main()



