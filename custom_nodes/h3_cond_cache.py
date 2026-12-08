"""Precomputed text conditioning for MiniMax H3 T2V (no text encoder on the diffusion server).
H3CondSave  : (clip, prompt) -> encodes exactly like MiniMaxH3ImageToVideo (t2v, no keyframes) and saves the CONDITIONING to disk (output node).
H3CondLoad  : (prompt, width, height, length) -> loads that CONDITIONING and builds the same empty AV latent; drop-in replacement for node MiniMaxH3ImageToVideo
              without clip/vae inputs, so the graph contains no CLIPLoader and the 24 GB text encoder is never loaded -> no text-encoder <-> diffusion-model swap.
Files: $XEPI_ROOT/cond/<sha1(prompt)>.pt. NOT YET RUN (needs the GPU for H3CondSave); H3CondLoad is GPU-free."""
import os, hashlib, torch
ROOT = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "cond")
def _path(prompt): return os.path.join(ROOT, hashlib.sha1(prompt.encode()).hexdigest() + ".pt")
def _cpu(o):
    if torch.is_tensor(o): return o.detach().cpu()
    if isinstance(o, dict): return {k: _cpu(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return type(o)(_cpu(v) for v in o)
    return o
class H3CondSave:
    @classmethod
    def INPUT_TYPES(s): return {"required": {"clip": ("CLIP",), "prompt": ("STRING", {"multiline": True})}}
    RETURN_TYPES = (); FUNCTION = "run"; OUTPUT_NODE = True; CATEGORY = "model/conditioning/minimax"
    def run(self, clip, prompt):
        tokens = clip.tokenize(prompt, images=[]); cond = clip.encode_from_tokens_scheduled(tokens)
        os.makedirs(ROOT, exist_ok=True); torch.save(_cpu(cond), _path(prompt)); return ()
class H3CondLoad:
    @classmethod
    def INPUT_TYPES(s): return {"required": {"prompt": ("STRING", {"multiline": True}), "width": ("INT", {"default": 864, "min": 32, "max": 16384, "step": 32}),
                                              "height": ("INT", {"default": 480, "min": 32, "max": 16384, "step": 32}), "length": ("INT", {"default": 124, "min": 5, "max": 3600})}}
    RETURN_TYPES = ("CONDITIONING", "LATENT"); FUNCTION = "run"; CATEGORY = "model/conditioning/minimax"
    def run(self, prompt, width, height, length):
        from comfy_extras.nodes_minimax_h3 import _empty_av_latent
        cond = torch.load(_path(prompt), map_location="cpu"); latent, _ = _empty_av_latent(width, height, length); return (cond, latent)
    @classmethod
    def IS_CHANGED(s, prompt, width, height, length): return os.path.getmtime(_path(prompt)) if os.path.exists(_path(prompt)) else 0
NODE_CLASS_MAPPINGS = {"H3CondSave": H3CondSave, "H3CondLoad": H3CondLoad}
