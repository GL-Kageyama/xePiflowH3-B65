"""Precomputed R2V/AddGuide conditioning cache for MiniMax H3 (Ref2VA).

H3R2VCondSave: (positive CONDITIONING, name) -> saves $XEPI_ROOT/cond_r2v/<name>.pt.
  Feed positive from MiniMaxH3ReferenceToVideo, optionally after chaining MiniMaxH3AddGuide.
H3R2VCondLoad: (name, width, height, length) -> loads conditioning + builds empty AV latent
  (no CLIPLoader / video VAE / audio VAE needed during DiT sampling).
"""
import os
import torch

ROOT = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "cond_r2v")


def _path(name):
    return os.path.join(ROOT, name + ".pt")


def _cpu(o):
    if torch.is_tensor(o):
        return o.detach().cpu()
    if isinstance(o, dict):
        return {k: _cpu(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return type(o)(_cpu(v) for v in o)
    return o


class H3R2VCondSave:
    @classmethod
    def INPUT_TYPES(s):
        return {"required": {"positive": ("CONDITIONING",), "name": ("STRING", {"default": "r2v_cond"})}}

    RETURN_TYPES = ()
    FUNCTION = "run"
    OUTPUT_NODE = True
    CATEGORY = "model/conditioning/minimax"

    def run(self, positive, name):
        os.makedirs(ROOT, exist_ok=True)
        torch.save(_cpu(positive), _path(name))
        return ()


class H3R2VCondLoad:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "name": ("STRING", {"default": "r2v_cond"}),
                "width": ("INT", {"default": 864, "min": 32, "max": 16384, "step": 32}),
                "height": ("INT", {"default": 480, "min": 32, "max": 16384, "step": 32}),
                "length": ("INT", {"default": 124, "min": 5, "max": 3600}),
            }
        }

    RETURN_TYPES = ("CONDITIONING", "LATENT")
    FUNCTION = "run"
    CATEGORY = "model/conditioning/minimax"

    def run(self, name, width, height, length):
        from comfy_extras.nodes_minimax_h3 import _empty_av_latent
        cond = torch.load(_path(name), map_location="cpu")
        latent, _ = _empty_av_latent(width, height, length)
        return (cond, latent)

    @classmethod
    def IS_CHANGED(s, name, width, height, length):
        return os.path.getmtime(_path(name)) if os.path.exists(_path(name)) else 0


NODE_CLASS_MAPPINGS = {"H3R2VCondSave": H3R2VCondSave, "H3R2VCondLoad": H3R2VCondLoad}
