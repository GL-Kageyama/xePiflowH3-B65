"""Dedicated model format loader: 'Load Baked Weights' (MODEL -> MODEL). The baked file holds the FINAL post-adapter weights (LoRA merged + requantised INT8, adaln set-patches) of every patched tensor,
and the XG/DPAS-native layout for qkv/fc1 (manifest .json lists the packed layers). Loading assigns them into the diffusion model and drops the corresponding weight patches, so the load phase does
no LoRA merge / requant, and inference does no repacking. Everything not baked still comes from the base checkpoint (mmap, untouched pages are never read)."""
import os, json, logging, torch
import comfy.utils
class LoadBakedWeights:
    @classmethod
    def INPUT_TYPES(cls): return {"required": {"model": ("MODEL",), "path": ("STRING", {"default": "/data/xepiflow/baked/h3_pi2step_xg"})}}
    RETURN_TYPES = ("MODEL",); FUNCTION = "load"; CATEGORY = "xepi"
    def load(self, model, path):
        sd = comfy.utils.load_torch_file(path + ".safetensors"); man = json.load(open(path + ".json"))
        model = model.clone(); dm = model.model.diffusion_model
        for k in list(model.patches):
            if k.startswith("diffusion_model.") and k[len("diffusion_model."):] in sd: model.patches.pop(k)
        # per-layer assignment only: a whole-model load_state_dict would reset every mixed-precision Linear that is absent from the baked file (weight=None)
        layers = {}
        for k in sd: layers.setdefault(k.rpartition(".")[0], []).append(k)
        nq = npl = 0
        for lay, ks in layers.items():
            if lay.endswith("." + "weight") or lay.rpartition(".")[2] in ("weight", "bias"): pass
            leafs = {k.rpartition(".")[2] for k in ks}
            if "comfy_quant" in leafs:
                mod = dm.get_submodule(lay); sub = {k[len(lay) + 1:]: sd[k] for k in ks}
                missing, unexpected = mod.load_state_dict(sub, strict=False, assign=True)
                if unexpected or any(m in ("weight",) for m in missing): raise ValueError(f"baked layer {lay}: missing {missing} unexpected {unexpected}")
                nq += 1
            else:
                for k in ks:   # plain tensor (adaln weight/bias): assign the final value directly
                    mod = dm.get_submodule(k.rpartition(".")[0]); setattr(mod, k.rpartition(".")[2], torch.nn.Parameter(sd[k], requires_grad=False)); npl += 1
        dm._xepi_baked = man; logging.info(f"baked weights: {len(sd)} tensors assigned, {len(man['packed'])} XG-packed layers")
        return (model,)
NODE_CLASS_MAPPINGS = {"Load Baked Weights": LoadBakedWeights}
