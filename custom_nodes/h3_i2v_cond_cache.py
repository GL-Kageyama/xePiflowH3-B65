"""Precomputed I2V conditioning cache for MiniMax H3 (first_frame + prompt).

H3I2VCondSave: (clip, vae(video), image, name, prompt, width, height) -> encodes the
conditioning exactly like MiniMaxH3ImageToVideo with first_frame, and saves it to
$XEPI_ROOT/cond_i2v/<name>.pt.
H3I2VCondLoad: (name, width, height, length) -> loads conditioning + builds the
empty AV latent (no CLIPLoader / video VAE needed during DiT sampling).
"""
import os
import torch

ROOT = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "cond_i2v")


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


class H3I2VCondSave:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "clip": ("CLIP",),
                "vae": ("VAE",),
                "image": ("IMAGE",),
                "name": ("STRING", {"default": "i2v_cond"}),
                "prompt": ("STRING", {"multiline": True}),
                "width": ("INT", {"default": 768, "min": 32, "max": 16384, "step": 32}),
                "height": ("INT", {"default": 448, "min": 32, "max": 16384, "step": 32}),
            }
        }

    RETURN_TYPES = ()
    FUNCTION = "run"
    OUTPUT_NODE = True
    CATEGORY = "model/conditioning/minimax"

    def run(self, clip, vae, image, name, prompt, width, height):
        import node_helpers
        from comfy_extras.nodes_minimax_h3 import _resize
        img = _resize(image[:1], width, height, "disabled")
        tokens = clip.tokenize(prompt, images=[img])
        cond = clip.encode_from_tokens_scheduled(tokens)
        kf = [{"resolved_frame_index": 0, "latent": vae.encode(img)}]
        cond = node_helpers.conditioning_set_values(cond, {"minimax_keyframes": kf})
        os.makedirs(ROOT, exist_ok=True)
        torch.save(_cpu(cond), _path(name))
        return ()


class H3I2VCondLoad:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "name": ("STRING", {"default": "i2v_cond"}),
                "width": ("INT", {"default": 768, "min": 32, "max": 16384, "step": 32}),
                "height": ("INT", {"default": 448, "min": 32, "max": 16384, "step": 32}),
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


NODE_CLASS_MAPPINGS = {"H3I2VCondSave": H3I2VCondSave, "H3I2VCondLoad": H3I2VCondLoad}
