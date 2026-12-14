"""LatentDump: output node saving a (possibly nested) latent as a list of bf16/fp32 tensors with torch.save -> /data/xepiflow/depth/<prefix>.pt (depth-redundancy sweeps)."""
import os, torch
class LatentDump:
    @classmethod
    def INPUT_TYPES(s): return {"required": {"samples": ("LATENT",), "prefix": ("STRING", {"default": "x"})}}
    RETURN_TYPES = (); FUNCTION = "go"; OUTPUT_NODE = True; CATEGORY = "xepi"
    def go(self, samples, prefix):
        x = samples["samples"]; ts = list(x.tensors) if hasattr(x, "tensors") else [x]
        os.makedirs("/data/xepiflow/depth", exist_ok=True)
        torch.save([t.detach().float().cpu() for t in ts], f"/data/xepiflow/depth/{prefix}.pt"); return {}
NODE_CLASS_MAPPINGS = {"LatentDump": LatentDump}
