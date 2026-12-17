"""Precomputed first/last-frame conditioning cache for MiniMax H3 (FL2VA / L2VA).

H3FrameCondSave: (clip, vae(video), name, prompt, width, height, length,
                  first_image?, last_image?) -> encodes conditioning exactly like
MiniMaxH3ImageToVideo with optional keyframes and saves $XEPI_ROOT/cond_frame/<name>.pt.
H3FrameCondLoad: (name, width, height, length) -> loads conditioning + builds the empty
AV latent (no CLIPLoader / video VAE needed during DiT sampling).
"""
import os
import torch

ROOT = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "cond_frame")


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


class H3FrameCondSave:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "clip": ("CLIP",),
                "vae": ("VAE",),
                "name": ("STRING", {"default": "frame_cond"}),
                "prompt": ("STRING", {"multiline": True}),
                "width": ("INT", {"default": 864, "min": 32, "max": 16384, "step": 32}),
                "height": ("INT", {"default": 480, "min": 32, "max": 16384, "step": 32}),
                "length": ("INT", {"default": 124, "min": 5, "max": 3600}),
            },
            "optional": {
                "first_image": ("IMAGE",),
                "last_image": ("IMAGE",),
            },
        }

    RETURN_TYPES = ()
    FUNCTION = "run"
    OUTPUT_NODE = True
    CATEGORY = "model/conditioning/minimax"

    def run(self, clip, vae, name, prompt, width, height, length,
            first_image=None, last_image=None):
        import node_helpers
        from comfy_extras.nodes_minimax_h3 import _empty_av_latent, _resize
        _, frame_count = _empty_av_latent(width, height, length)
        images = []
        keyframes = []
        if first_image is not None:
            img = _resize(first_image[:1], width, height, "disabled")
            images.append(img)
            keyframes.append({"resolved_frame_index": 0, "image": img})
        if last_image is not None:
            img = _resize(last_image[:1], width, height, "center")
            images.append(img)
            keyframes.append({"resolved_frame_index": frame_count - 1, "image": img})
        if not keyframes:
            raise ValueError("H3FrameCondSave needs first_image and/or last_image")
        tokens = clip.tokenize(prompt, images=images)
        cond = clip.encode_from_tokens_scheduled(tokens)
        for kf in keyframes:
            kf["latent"] = vae.encode(kf.pop("image"))
        cond = node_helpers.conditioning_set_values(cond, {"minimax_keyframes": keyframes})
        os.makedirs(ROOT, exist_ok=True)
        torch.save(_cpu(cond), _path(name))
        return ()


class H3FrameCondLoad:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "name": ("STRING", {"default": "frame_cond"}),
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


NODE_CLASS_MAPPINGS = {"H3FrameCondSave": H3FrameCondSave, "H3FrameCondLoad": H3FrameCondLoad}
