"""BF16TRACE=1: find out which modules run the bf16 F.linear path (dequantised weight) for big token counts, and why. Writes /data/xepiflow/bf16_trace.json after each sample."""
import os
if os.environ.get("BF16TRACE") == "1":
    import sys, json, collections, torch
    import torch.nn.functional as F
    _orig = F.linear; _seen = collections.OrderedDict(); _name = {}
    def _names():
        import comfy.model_management as mm
        for lm in mm.current_loaded_models:
            m = getattr(getattr(lm, "model", None), "model", None)
            if m is not None:
                for n, mod in m.named_modules(): _name[id(mod)] = n
    def linear(x, w, b=None):
        if x.shape[0] >= 8000 and x.ndim == 2:
            mod = sys._getframe(1).f_locals.get("self")
            if mod is not None and id(mod) not in _seen:
                if not _name: _names()
                _seen[id(mod)] = dict(name=_name.get(id(mod), "?"), x=list(x.shape), w=list(w.shape), wdtype=str(w.dtype), calls=0,
                    force=bool(getattr(mod, "comfy_force_forward", False)), fullprec=bool(getattr(mod, "_full_precision_mm", False)), fullprec_cfg=bool(getattr(mod, "_full_precision_mm_config", False)),
                    wfn=len(getattr(mod, "weight_function", []) or []), bfn=len(getattr(mod, "bias_function", []) or []), fmt=str(getattr(mod, "quant_format", None)), cls=type(mod).__name__)
            if mod is not None: _seen[id(mod)]["calls"] += 1
        return _orig(x, w, b)
    F.linear = linear
    import comfy.samplers as S
    _s = S.CFGGuider.sample
    def sample(self, *a, **k):
        r = _s(self, *a, **k)
        open("/data/xepiflow/bf16_trace.json", "w").write(json.dumps(list(_seen.values()), indent=0)); return r
    S.CFGGuider.sample = sample
NODE_CLASS_MAPPINGS = {}
