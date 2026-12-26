#!/usr/bin/env python3
"""Upscale a video with a spandrel-compatible model (Real-ESRGAN / UltraSharp / etc.) on XPU.

Pipeline: ffmpeg decode (rgb24) -> tiled model inference on XPU -> ffmpeg encode with a
post filter chain (e.g. downscale 4x->2x and/or mild grid smoothing) -> h264 mp4.

Run with the ComfyUI venv (torch+xpu + spandrel):
  ~/ComfyUI/.venv/bin/python scripts/upscale_video.py \
      --video in.mp4 --model RealESRGAN_x4plus_anime_6B.safetensors \
      --out out.mp4 --target 1728x960 --post "gblur=sigma=0.3"

Notes
- --target WxH scales the model output to that size with lanczos (omit = native model scale).
- --post is appended after the target scale (grid smoothing).
- --frames N limits to the first N frames (quick trials); default all.
- --with-audio copies the source audio stream.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

import numpy as np
import torch

MODEL_DIR = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/ComfyUI/models/upscale_models")


def probe(video: Path) -> tuple[int, int, float, int]:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate,nb_frames", "-of", "json", str(video)],
                       capture_output=True, text=True)
    s = json.loads(r.stdout or "{}").get("streams", [{}])[0]
    num, den = (int(x) for x in s.get("r_frame_rate", "24/1").split("/"))
    return int(s["width"]), int(s["height"]), num / den, int(s.get("nb_frames") or 0)


def load_model(name: str, device: str):
    from spandrel import ModelLoader
    path = Path(name) if Path(name).is_absolute() else MODEL_DIR / name
    if not path.exists():
        raise SystemExit(f"model not found: {path}")
    desc = ModelLoader().load_from_file(str(path))
    return desc.model.eval().to(device), float(getattr(desc, "scale", 4))


def infer(model, img: torch.Tensor, tile: int, overlap: int, scale: int) -> torch.Tensor:
    b, c, h, w = img.shape
    if tile <= 0 or (h <= tile and w <= tile):
        with torch.no_grad():
            return model(img)
    out = torch.zeros(b, c, h * scale, w * scale, dtype=img.dtype, device=img.device)
    cnt = torch.zeros(1, 1, h * scale, w * scale, dtype=img.dtype, device=img.device)
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            y0, x0 = max(0, y - overlap), max(0, x - overlap)
            y1, x1 = min(h, y + tile + overlap), min(w, x + tile + overlap)
            patch = img[:, :, y0:y1, x0:x1]
            with torch.no_grad():
                o = model(patch)
            out[:, :, y0 * scale:y1 * scale, x0 * scale:x1 * scale] += o
            cnt[:, :, y0 * scale:y1 * scale, x0 * scale:x1 * scale] += 1
    return out / cnt.clamp(min=1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--target", default="", help="WxH after model (lanczos). Empty = native")
    ap.add_argument("--post", default="", help="extra ffmpeg video filter after target scale")
    ap.add_argument("--tile", type=int, default=0, help="tile size (0 = full frame)")
    ap.add_argument("--overlap", type=int, default=16)
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--with-audio", action="store_true")
    ap.add_argument("--device", default="xpu")
    ap.add_argument("--half", action="store_true", help="fp16 model + inputs (faster on XPU)")
    ap.add_argument("--batch", type=int, default=1, help="frames per inference call")
    ap.add_argument("--stats", default="")
    args = ap.parse_args()

    src, out = Path(args.video), Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    w, h, fps, nbf = probe(src)
    n = args.frames or nbf or 0
    device = args.device if (args.device != "xpu" or torch.xpu.is_available()) else "cpu"
    model, scale = load_model(args.model, device)
    dtype = torch.float16 if args.half else torch.float32
    if args.half:
        model = model.half()
    ow, oh = w * int(scale), h * int(scale)
    vf = []
    if args.target:
        tw, th = (int(v) for v in args.target.lower().split("x"))
        vf.append(f"scale={tw}:{th}:flags=lanczos")
    if args.post:
        vf.append(args.post)
    enc = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ow}x{oh}", "-r", f"{fps:.3f}", "-i", "-"]
    if args.with_audio:
        enc += ["-i", str(src)]
    if vf:
        enc += ["-vf", ",".join(vf)]
    enc += ["-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf), "-pix_fmt", "yuv420p"]
    if args.with_audio:
        enc += ["-map", "0:v:0", "-map", "1:a?", "-c:a", "copy"]
    else:
        enc += ["-an"]
    enc += ["-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(enc, stdin=subprocess.PIPE)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(src), "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    t0 = time.time()
    fsz = w * h * 3
    i = 0
    batch = max(1, args.batch)

    def run_batch(ts: list[torch.Tensor]) -> None:
        nonlocal i
        x = torch.cat(ts, 0).to(dtype)
        o = infer(model, x, args.tile, args.overlap, int(scale))
        o8 = o.float().clamp(0, 1).mul(255).round().byte().permute(0, 2, 3, 1).cpu().numpy()
        for k in range(o8.shape[0]):
            proc.stdin.write(o8[k].tobytes())
            i += 1
            if i % 12 == 0 or i == n:
                el = time.time() - t0
                print(f"  {i}/{n} frames {el:.1f}s ({el / i:.3f}s/f)", flush=True)

    pend: list[torch.Tensor] = []
    while i + len(pend) < n:
        buf = dec.stdout.read(fsz)
        if len(buf) < fsz:
            break
        arr = np.frombuffer(buf, dtype=np.uint8).reshape(h, w, 3).copy()
        t = torch.from_numpy(arr).to(device).permute(2, 0, 1).unsqueeze(0).float() / 255.0
        pend.append(t)
        if len(pend) >= batch:
            run_batch(pend)
            pend = []
    if pend:
        run_batch(pend)
    proc.stdin.close()
    rc = proc.wait()
    # if we stopped early (--frames), the decoder may still be blocked on its stdout pipe
    try:
        dec.kill()
    except Exception:
        pass
    dec.wait()
    el = time.time() - t0
    print(f"DONE {src.name} -> {out.name} frames={i}/{n} model={args.model} scale={scale:g} "
          f"wall={el:.1f}s ({el / max(1, i):.3f}s/f) enc_rc={rc}", flush=True)
    if args.stats and out.exists():
        Path(args.stats).write_text(json.dumps({
            "video": str(src), "out": str(out), "model": args.model, "model_scale": scale,
            "target": args.target, "post": args.post, "frames": i, "wall": round(el, 1),
            "half": args.half, "batch": batch,
            "sec_per_frame": round(el / max(1, i), 3), "crf": args.crf,
            "size_mb": round(out.stat().st_size / 1048576, 3),
        }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
