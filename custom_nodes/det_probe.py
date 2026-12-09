"""DETPROBE=1: record a float64 checksum (sum, abs-sum) of the output of every DiTBlock / attn / mlp / linear call of one sample into /data/xepiflow/detprobe_<k>.json (k = sample counter).
Compare two runs with bench/det_compare.py: the first differing entry is where run-to-run non-determinism starts (inputs identical, same SALT; use FSS to bust the ComfyUI cache)."""
import os
if os.environ.get("DETPROBE") == "1":
    import json, torch, comfy.samplers as S
    _n = {"k": 0}; _rec = []; _hooked = {"done": False}
    def chk(name):
        def hook(mod, args, out):
            o = out[0] if isinstance(out, (tuple, list)) else out
            if torch.is_tensor(o) and o.numel() > 0:
                f = o.detach().double(); _rec.append((name, f.sum().item(), f.abs().sum().item()))
        return hook
    _s = S.CFGGuider.sample
    def sample(self, *a, **k):
        _n["k"] += 1; _rec.clear()
        dm = self.model_patcher.model.diffusion_model
        if not _hooked["done"]:
            for n, m in dm.named_modules():
                parts = n.split(".")
                if (len(parts) == 2 and parts[0] == "blocks") or (len(parts) == 3 and parts[0] == "blocks" and parts[2] in ("attn", "mlp", "norm1", "norm2", "adaln_proj")) or (len(parts) == 4 and parts[0] == "blocks" and parts[2] in ("attn", "mlp") and parts[3] in ("qkv_proj", "out_proj", "fc1", "fc2")):
                    m.register_forward_hook(chk(n))
            _hooked["done"] = True
        r = _s(self, *a, **k)
        json.dump(_rec, open(f"/data/xepiflow/detprobe_{_n['k']}.json", "w")); return r
    S.CFGGuider.sample = sample
NODE_CLASS_MAPPINGS = {}
