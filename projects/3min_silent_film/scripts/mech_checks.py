#!/usr/bin/env python3
"""Layer-2 mechanical checks for cut frames (section 13.2).

Complements the VLM by measuring objective signals on full-resolution frames:
  - character identity similarity (CLIP / DINOv2 embeddings vs canonical assets)
  - composition similarity to the cut reference (layout / colour hist / edge / embed)
  - outfit colour fractions (yellow for the girl, blue for the boy) vs cut refs
  - detector counts (persons / faces / hands) using torchvision, YuNet, MediaPipe

Frames are extracted once to
  $XEPI_ROOT/verify_film/stages/<stage>/frames/<candidate_id>/
and embeddings are cached under results/embedding_cache/.

Usage:
  ~/ComfyUI/.venv/bin/python scripts/mech_checks.py \
      --manifest results/ref_variants_manifest.json --stage ref_variants \
      [--only S1-C1,S12-C3] [--frames 3|6] [--embed-models clip,dino|none] [--detectors on|off]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import warnings
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
ROOT = Path(os.environ.get("XEPI_ROOT", str(HDD / "xepiflow")))
sys.path.insert(0, str(HERE))

warnings.filterwarnings("ignore")
os.environ.setdefault("GLOG_minloglevel", "2")

CLIP_ID = os.environ.get("CLIP_ID", "openai/clip-vit-base-patch32")
DINO_ID = os.environ.get("DINO_ID", "facebook/dinov2-small")
EMBED_CACHE = PROJECT / "results" / "embedding_cache"
DETECTOR_DIR = Path(os.environ.get("DETECTOR_DIR", "/home/kage/models/detectors"))
CHECKLIST_DIR = PROJECT / "results" / "script_checklists"
FRAME_FRACTIONS = {6: [0.05, 0.20, 0.38, 0.55, 0.75, 0.93],
                   3: [0.05, 0.50, 0.95]}
CHAR_ASSETS = {
    "girl": "characters/c01_girl_watercolor.png",
    "boy": "characters/c02_boy_watercolor.png",
    "dragon": "characters/c10_dragon_watercolor.png",
    "whale": "characters/whale_main.png",
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_frames(video: Path, out_dir: Path, duration: float, n_frames: int) -> list[dict]:
    """Extract full-resolution frames at fixed relative times (cached)."""
    fractions = FRAME_FRACTIONS.get(n_frames) or FRAME_FRACTIONS[3]
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for i, frac in enumerate(fractions):
        t = min(max(0.03, duration * frac), max(0.03, duration - 0.03))
        fp = out_dir / f"f{i:02d}_{t:.2f}.png"
        if not fp.exists():
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video),
                 "-frames:v", "1", str(fp)],
                capture_output=True,
            )
        if fp.exists():
            frames.append({"idx": i, "t": round(t, 3), "file": str(fp)})
    return frames


def load_rgb(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0


def gray(rgb: np.ndarray) -> np.ndarray:
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def hsv(rgb: np.ndarray):
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    diff = mx - mn
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.zeros_like(mx)
    m = diff > 1e-6
    rc = np.where(m & (mx == r), ((g - b) / np.maximum(diff, 1e-6)) % 6, 0.0)
    gc = np.where(m & (mx == g), ((b - r) / np.maximum(diff, 1e-6)) + 2, 0.0)
    bc = np.where(m & (mx == b), ((r - g) / np.maximum(diff, 1e-6)) + 4, 0.0)
    h = np.where(mx == r, rc, np.where(mx == g, gc, bc)) * 60.0
    sat = np.where(mx > 1e-6, diff / np.maximum(mx, 1e-6), 0.0)
    return h, sat, mx


def corr(a: np.ndarray, b: np.ndarray) -> float:
    a = a.ravel().astype(np.float64)
    b = b.ravel().astype(np.float64)
    if a.size == 0 or a.std() < 1e-9 or b.std() < 1e-9:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])

# ---------------------------------------------------------------- composition
def layout_vector(rgb: np.ndarray, gw: int = 9, gh: int = 5) -> np.ndarray:
    g = Image.fromarray((np.clip(gray(rgb), 0, 1) * 255).astype(np.uint8)).resize((gw, gh), Image.BILINEAR)
    return np.asarray(g, dtype=np.float32).ravel()


def edge_vector(rgb: np.ndarray, ew: int = 96, eh: int = 54) -> np.ndarray:
    g = gray(rgb)
    gx = np.zeros_like(g)
    gy = np.zeros_like(g)
    gx[:, 1:-1] = g[:, 2:] - g[:, :-2]
    gy[1:-1, :] = g[2:, :] - g[:-2, :]
    mag = np.sqrt(gx * gx + gy * gy)
    im = Image.fromarray((np.clip(mag * 255, 0, 255)).astype(np.uint8)).resize((ew, eh), Image.BILINEAR)
    return np.asarray(im, dtype=np.float32).ravel()


def hsv_hist(rgb: np.ndarray, hue_bins: int = 12, sat_bins: int = 4) -> np.ndarray:
    h, s, _ = hsv(rgb)
    hb = np.clip((h / 360.0 * hue_bins).astype(int), 0, hue_bins - 1)
    sb = np.clip((s * sat_bins).astype(int), 0, sat_bins - 1)
    idx = hb * sat_bins + sb
    hist = np.bincount(idx.ravel(), minlength=hue_bins * sat_bins).astype(np.float64)
    total = hist.sum()
    return hist / total if total > 0 else hist


def hist_similarity(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.minimum(a, b).sum())


def color_fractions(rgb: np.ndarray) -> dict:
    h, s, v = hsv(rgb)
    yellow = (h >= 18) & (h <= 40) & (s >= 0.22) & (v >= 0.50)
    blue = (h >= 185) & (h <= 245) & (s >= 0.20) & (v >= 0.18)
    return {"yellow_frac": round(float(yellow.mean()), 5),
            "blue_frac": round(float(blue.mean()), 5)}


def color_fractions_in_boxes(rgb: np.ndarray, boxes: list) -> dict | None:
    """Yellow/blue fractions restricted to detected person boxes (if any)."""
    h, w = rgb.shape[:2]
    mask = np.zeros((h, w), dtype=bool)
    for b in boxes:
        x1, y1, x2, y2 = [int(round(v)) for v in b[:4]]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)
        if x2 > x1 and y2 > y1:
            mask[y1:y2, x1:x2] = True
    if not mask.any():
        return None
    sub = rgb[mask].reshape(1, -1, 3)
    return color_fractions(sub)


# ----------------------------------------------------------------- embeddings
class Embedder:
    """CLIP or DINOv2 image embedder with per-file .npy cache (sha256 keyed)."""

    def __init__(self, kind: str):
        self.kind = kind
        self.model_id = CLIP_ID if kind == "clip" else DINO_ID
        self.cache_dir = EMBED_CACHE / kind
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._loaded = False
        self.processor = None
        self.model = None
        self.device = None

    def _load(self) -> None:
        import torch
        from transformers import AutoImageProcessor, AutoModel, CLIPModel, CLIPProcessor
        self.device = "xpu" if torch.xpu.is_available() else "cpu"
        if self.kind == "clip":
            self.processor = CLIPProcessor.from_pretrained(self.model_id)
            self.model = CLIPModel.from_pretrained(self.model_id)
        else:
            self.processor = AutoImageProcessor.from_pretrained(self.model_id)
            self.model = AutoModel.from_pretrained(self.model_id)
        self.model = self.model.to(self.device).eval()
        self._loaded = True

    def embed(self, path: Path) -> np.ndarray:
        cp = self.cache_dir / f"{sha256(path)}.npy"
        if cp.exists():
            return np.load(cp)
        import torch
        if not self._loaded:
            self._load()
        img = Image.open(path).convert("RGB")
        inputs = self.processor(images=[img], return_tensors="pt").to(self.device)
        with torch.no_grad():
            if self.kind == "clip":
                out = self.model.get_image_features(**inputs)
            else:
                out = self.model(**inputs)
        if hasattr(out, "pooler_output") and out.pooler_output is not None:
            vec = out.pooler_output
        elif hasattr(out, "last_hidden_state"):
            vec = out.last_hidden_state[:, 0]
        else:
            vec = out
        vec = vec.detach().float().cpu().numpy().ravel()
        n = float(np.linalg.norm(vec))
        vec = (vec / n if n > 0 else vec).astype(np.float32)
        np.save(cp, vec)
        return vec


def cos(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b))

# ------------------------------------------------------------------ detectors
class Detectors:
    """Person (torchvision FasterRCNN), face (YuNet) and hand (MediaPipe) counts.

    Watercolor frames are stylised, so these counts are weak signals only.
    Failures are recorded per detector instead of aborting the run.
    """

    def __init__(self) -> None:
        self._person = None
        self._face = None
        self._face_model = str(DETECTOR_DIR / "face_detection_yunet_2023mar.onnx")
        self._cv2 = None
        self._hand = None
        self.status = {"person": "pending", "face": "pending", "hand": "pending"}
        self.errors: dict[str, str] = {}

    def _load_person(self) -> None:
        from torchvision.models.detection import (
            FasterRCNN_MobileNet_V3_Large_320_FPN_Weights,
            fasterrcnn_mobilenet_v3_large_320_fpn,
        )
        self._person = fasterrcnn_mobilenet_v3_large_320_fpn(
            weights=FasterRCNN_MobileNet_V3_Large_320_FPN_Weights.COCO_V1).eval()
        self.status["person"] = "ok"

    def person_detect(self, rgb: np.ndarray):
        """Return (count, boxes) with COCO person detections (boxes in pixels)."""
        import torch
        try:
            if self._person is None:
                self._load_person()
            x = torch.from_numpy(np.ascontiguousarray(rgb)).permute(2, 0, 1).float()
            with torch.no_grad():
                out = self._person([x])[0]
            keep = (out["labels"] == 1) & (out["scores"] > 0.5)
            boxes = out["boxes"][keep].cpu().numpy().tolist()
            return int(keep.sum()), boxes
        except Exception as exc:  # noqa: BLE001
            self.status["person"] = "unavailable"
            self.errors["person"] = str(exc)[:200]
            return None, []

    def person_count(self, rgb: np.ndarray):
        return self.person_detect(rgb)[0]

    def _load_face(self) -> None:
        import cv2
        if not Path(self._face_model).exists():
            raise RuntimeError(f"missing {self._face_model}")
        self._cv2 = cv2
        self._face = {}
        self.status["face"] = "ok"

    def face_count(self, rgb: np.ndarray):
        try:
            if self._face is None:
                self._load_face()
            h, w = rgb.shape[:2]
            det = self._face.get((w, h))
            if det is None:
                det = self._cv2.FaceDetectorYN.create(self._face_model, "", (w, h), 0.6)
                self._face[(w, h)] = det
            bgr = np.ascontiguousarray((rgb[..., ::-1] * 255.0)).astype(np.uint8)
            _, faces = det.detect(bgr)
            return 0 if faces is None else int(len(faces))
        except Exception as exc:  # noqa: BLE001
            self.status["face"] = "unavailable"
            self.errors["face"] = str(exc)[:200]
            return None

    def _load_hand(self) -> None:
        from mediapipe.tasks.python import BaseOptions, vision as mp_vision
        model = DETECTOR_DIR / "hand_landmarker.task"
        if not model.exists():
            raise RuntimeError(f"missing {model}")
        opts = mp_vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(model)),
            running_mode=mp_vision.RunningMode.IMAGE, num_hands=4)
        self._hand = mp_vision.HandLandmarker.create_from_options(opts)
        self.status["hand"] = "ok"

    def hand_count(self, rgb: np.ndarray):
        try:
            if self._hand is None:
                self._load_hand()
            from mediapipe import Image as MpImage, ImageFormat
            arr = np.ascontiguousarray((rgb * 255.0).astype(np.uint8))
            res = self._hand.detect(MpImage(image_format=ImageFormat.SRGB, data=arr))
            return len(res.hand_landmarks or [])
        except Exception as exc:  # noqa: BLE001
            self.status["hand"] = "unavailable"
            self.errors["hand"] = str(exc)[:200]
            return None

# Calibrated on ref_variants (2026-12-23) so flags stay rare and readable.
# - identity margins were negative for almost every candidate (all watercolor
#   character references look alike), so margin is kept as a metric only.
# - person_count == 0 happens often because the COCO detector misses stylised
#   watercolor children, so only an excess count is flagged.
THRESHOLDS = {
    "identity_low": {"clip": 0.56, "dino": 0.12},
    "yellow_low_person_region": 0.05,
    "yellow_low_whole_frame": 0.004,
    "blue_low_person_region": 0.03,
    "blue_low_whole_frame": 0.02,
    "person_extra_slack": 1,
    "composition_layout_low": 0.0,
    "composition_layout_soft": 0.10,
    "composition_hist_soft": 0.55,
}


def ensure_checklists() -> None:
    if not (CHECKLIST_DIR / "index.json").exists():
        import build_script_checklists as bsc
        bsc.main()


def frame_features(frames: list[dict]) -> list[dict]:
    feats = []
    for fr in frames:
        rgb = load_rgb(Path(fr["file"]))
        feats.append({
            "file": fr["file"], "t": fr["t"],
            "rgb": rgb,
            "layout": layout_vector(rgb),
            "edge": edge_vector(rgb),
            "hist": hsv_hist(rgb),
            "colors": color_fractions(rgb),
        })
    return feats


def composition_metrics(feats: list[dict], ref_feats: list[dict]):
    out = {"layout_corr_best": -1.0, "color_hist_sim_best": 0.0, "edge_corr_best": -1.0}
    per = []
    for fi, f in enumerate(feats):
        row = {"frame": fi, "layout_corr": -1.0, "color_hist_sim": 0.0, "edge_corr": -1.0}
        for rf in ref_feats:
            row["layout_corr"] = max(row["layout_corr"], round(corr(f["layout"], rf["layout"]), 4))
            row["color_hist_sim"] = max(row["color_hist_sim"], round(hist_similarity(f["hist"], rf["hist"]), 4))
            row["edge_corr"] = max(row["edge_corr"], round(corr(f["edge"], rf["edge"]), 4))
        per.append(row)
        out["layout_corr_best"] = max(out["layout_corr_best"], row["layout_corr"])
        out["color_hist_sim_best"] = max(out["color_hist_sim_best"], row["color_hist_sim"])
        out["edge_corr_best"] = max(out["edge_corr_best"], row["edge_corr"])
    return out, per


def embedding_metrics(frames: list[dict], cl: dict, embedders: dict, ref_paths: list[Path]):
    result = {}
    flags = []
    for kind, emb in embedders.items():
        try:
            fvecs = [emb.embed(Path(fr["file"])) for fr in frames]
            cvecs = {ch: emb.embed(PROJECT / "assets" / rel) for ch, rel in CHAR_ASSETS.items()}
            rvecs = [emb.embed(rp) for rp in ref_paths]
        except Exception as exc:  # noqa: BLE001
            print(f"  EMBED FAIL {kind}: {exc}", flush=True)
            continue
        identity = {}
        for ch in cl["expected_characters"]:
            sims = [cos(v, cvecs[ch]) for v in fvecs]
            bi = int(np.argmax(sims))
            others = {c: round(cos(fvecs[bi], cv), 4) for c, cv in cvecs.items() if c != ch}
            nearest = max(others, key=lambda c: others[c]) if others else None
            margin = round(sims[bi] - (others[nearest] if nearest else 0.0), 4)
            identity[ch] = {
                "cos_max": round(float(sims[bi]), 4),
                "cos_mean": round(float(np.mean(sims)), 4),
                "cos_best_frame": bi,
                "nearest_other": nearest,
                "margin_best_frame": margin,
            }
            low = THRESHOLDS["identity_low"].get(kind, 0.2)
            if identity[ch]["cos_max"] < low:
                flags.append(f"identity_low:{kind}:{ch}:{identity[ch]['cos_max']}")
        other = {}
        for ch, cv in cvecs.items():
            if ch in cl["expected_characters"]:
                continue
            other[ch] = round(max(cos(v, cv) for v in fvecs), 4)
        result[kind] = {
            "character_identity": identity,
            "other_character_cos_max": other,
            "cut_ref_cos_best": round(max(cos(v, rv) for v in fvecs for rv in rvecs), 4) if rvecs else None,
            "frame_nearest_char": [max(cvecs, key=lambda c: cos(v, cvecs[c])) for v in fvecs],
        }
    return result, flags

def max_or_none(vals: list):
    vals = [v for v in vals if v is not None]
    return max(vals) if vals else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="results/ref_variants_manifest.json")
    ap.add_argument("--stage", default="ref_variants")
    ap.add_argument("--only", default="")
    ap.add_argument("--frames", type=int, default=3, choices=[3, 6])
    ap.add_argument("--embed-models", default="clip,dino")
    ap.add_argument("--detectors", default="on", choices=["on", "off"])
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    ensure_checklists()
    manifest = load_json(PROJECT / args.manifest)
    wanted = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    embedders = {}
    for kind in [k.strip() for k in args.embed_models.split(",") if k.strip() not in ("", "none")]:
        embedders[kind] = Embedder(kind)
    detectors = Detectors() if args.detectors == "on" else None
    out_path = PROJECT / (args.out or f"results/{args.stage}_mech_checks.json")
    cuts_out = []
    t0 = time.time()
    for cut in manifest["cuts"]:
        cid = cut.get("base_cut") or cut["id"]
        if wanted and cut["id"] not in wanted and cid not in wanted:
            continue
        cl = load_json(CHECKLIST_DIR / f"{cid}.json")
        video = ROOT / cut["hdd_output_rel"]
        rec = {"id": cut["id"], "base_cut": cid, "seed": cut.get("seed"),
               "video": str(video), "ok": False, "errors": []}
        if not video.exists():
            rec["errors"].append("video missing")
            cuts_out.append(rec)
            continue
        duration = cut["frames"] / cut["fps"]
        frames_dir = ROOT / "verify_film" / "stages" / args.stage / "frames" / cut["id"]
        frames = extract_frames(video, frames_dir, duration, args.frames)
        if not frames:
            rec["errors"].append("frame extraction failed")
            cuts_out.append(rec)
            continue
        feats = frame_features(frames)
        ref_paths = [p for p in (PROJECT / "assets" / rel for rel in cl.get("refs", [])) if p.exists()]
        ref_feats = frame_features([{"file": str(p), "t": 0.0} for p in ref_paths]) if ref_paths else []
        comp, comp_per_frame = composition_metrics(feats, ref_feats)
        ref_y = max((rf["colors"]["yellow_frac"] for rf in ref_feats), default=0.0)
        ref_b = max((rf["colors"]["blue_frac"] for rf in ref_feats), default=0.0)
        y_vals = [f["colors"]["yellow_frac"] for f in feats]
        b_vals = [f["colors"]["blue_frac"] for f in feats]
        outfit = {
            "yellow_frac_max": round(max(y_vals), 5),
            "yellow_frac_mean": round(float(np.mean(y_vals)), 5),
            "blue_frac_max": round(max(b_vals), 5),
            "blue_frac_mean": round(float(np.mean(b_vals)), 5),
            "ref_yellow_frac_max": ref_y,
            "ref_blue_frac_max": ref_b,
        }
        emb_res, emb_flags = embedding_metrics(frames, cl, embedders, ref_paths) if embedders else ({}, [])
        det_res, det_flags = {}, []
        person_region = None
        if detectors is not None:
            pd = [detectors.person_detect(f["rgb"]) for f in feats]
            pc = [p[0] for p in pd]
            fc = [detectors.face_count(f["rgb"]) for f in feats]
            hc = [detectors.hand_count(f["rgb"]) for f in feats]
            pr_y, pr_b = [], []
            for f, (_, boxes) in zip(feats, pd):
                cf = color_fractions_in_boxes(f["rgb"], boxes)
                if cf is not None:
                    pr_y.append(cf["yellow_frac"])
                    pr_b.append(cf["blue_frac"])
            person_region = {
                "frames_with_person_boxes": len(pr_y),
                "yellow_frac_max": round(max(pr_y), 5) if pr_y else None,
                "blue_frac_max": round(max(pr_b), 5) if pr_b else None,
            }
            det_res = {
                "person": {"per_frame": pc, "max": max_or_none(pc)},
                "face": {"per_frame": fc, "max": max_or_none(fc)},
                "hand": {"per_frame": hc, "max": max_or_none(hc)},
            }
            exp_p = cl["mech_expectations"]["expected_person_count"]
            pmax = det_res["person"]["max"]
            if pmax is not None and pmax > exp_p + THRESHOLDS["person_extra_slack"]:
                det_flags.append(f"person_count_high:{pmax}>{exp_p}+{THRESHOLDS['person_extra_slack']}")
        flags = list(emb_flags) + det_flags
        me = cl["mech_expectations"]
        pr = person_region or {}
        has_boxes = bool(pr.get("frames_with_person_boxes"))
        if me.get("yellow_expected"):
            if has_boxes and pr.get("yellow_frac_max") is not None:
                if pr["yellow_frac_max"] < THRESHOLDS["yellow_low_person_region"]:
                    flags.append(f"yellow_low_person_region:{pr['yellow_frac_max']}")
            elif outfit["yellow_frac_max"] < THRESHOLDS["yellow_low_whole_frame"]:
                flags.append(f"yellow_low:{outfit['yellow_frac_max']}")
        if me.get("blue_expected"):
            if has_boxes and pr.get("blue_frac_max") is not None:
                if pr["blue_frac_max"] < THRESHOLDS["blue_low_person_region"]:
                    flags.append(f"blue_low_person_region:{pr['blue_frac_max']}")
            elif outfit["blue_frac_max"] < THRESHOLDS["blue_low_whole_frame"]:
                flags.append(f"blue_low:{outfit['blue_frac_max']}")
        if (comp["layout_corr_best"] < THRESHOLDS["composition_layout_low"]
                or (comp["layout_corr_best"] < THRESHOLDS["composition_layout_soft"]
                    and comp["color_hist_sim_best"] < THRESHOLDS["composition_hist_soft"])):
            flags.append("composition_low")
        rec.update({
            "ok": True,
            "frames": [{"idx": int(fr["idx"]), "t": fr["t"], "file": fr["file"]} for fr in frames],
            "composition": comp,
            "composition_per_frame": comp_per_frame,
            "embeddings": emb_res,
            "outfit_color": outfit,
            "outfit_color_person_region": person_region,
            "detectors": det_res,
            "flags": flags,
        })
        cuts_out.append(rec)
        print(f"MECH {cut['id']} flags={flags}", flush=True)
        save_json(out_path, {
            "stage": args.stage, "date": time.strftime("%Y-%m-%d %H:%M:%S"),
            "manifest": args.manifest, "frames_per_cut": args.frames,
            "models": {
                "clip": CLIP_ID if "clip" in embedders else None,
                "dino": DINO_ID if "dino" in embedders else None,
                "detectors": detectors.status if detectors else None,
            },
            "detector_errors": detectors.errors if detectors else {},
            "thresholds": THRESHOLDS,
            "note": "Heuristic mechanical signals for human review; not a pass/fail gate.",
            "count": len(cuts_out),
            "ok_count": sum(1 for r in cuts_out if r["ok"]),
            "cuts": cuts_out,
        })
    print(f"MECH_DONE ok={sum(1 for r in cuts_out if r['ok'])}/{len(cuts_out)} "
          f"wall={time.time() - t0:.1f}s -> {out_path}")


if __name__ == "__main__":
    main()




