"""DETPROBE=1 (v2): runtime-switchable determinism instrumentation, config file /data/xepiflow/detprobe.cfg (JSON, re-read at every sample start):
  {"record": bool,            # float64 checksums (forces syncs) of every DiTBlock/attn/mlp/linear output -> /data/xepiflow/detprobe_<k>.json, plus sampler-output latent and DWD pixels
   "sync": ["blocks.", ...],  # torch.xpu.synchronize() after modules whose name matches one of these patterns: "block" (blocks.N), "attn", "mlp", "linear" (qkv/out/fc1/fc2), "norm", "adaln"
   "fill_nan": bool}          # torch.use_deterministic_algorithms(True, warn_only=True) + fill_uninitialized_memory: torch.empty() is filled with NaN -> any read of uninitialised memory becomes visible
Hypotheses: H_race = a missing synchronisation between consecutive kernels/streams; H_uninit = a kernel/op reads torch.empty() memory. The config selects which one a run tests."""
import os
if os.environ.get("DETPROBE") == "1":
    import json, sys, torch, comfy.samplers as S
    CFG = "/data/xepiflow/detprobe.cfg"; st = {"k": 0, "hooked": False, "cfg": {}}; _rec = []
    def kind(n):
        p = n.split(".")
        if len(p) == 2: return "block"
        if len(p) == 3: return {"attn": "attn", "mlp": "mlp", "norm1": "norm", "norm2": "norm", "adaln_proj": "adaln"}.get(p[2])
        if len(p) == 4: return "linear"
    def mkhook(n, kd):
        def hook(mod, args, out):
            c = st["cfg"]
            if kd in c.get("sync", ()): torch.xpu.synchronize()
            if c.get("record"):
                o = out[0] if isinstance(out, (tuple, list)) else out
                if torch.is_tensor(o) and o.numel() > 0: f = o.detach().double(); _rec.append((n, f.sum().item(), f.abs().sum().item()))
        return hook
    def dwd_sum():
        for k, m in list(sys.modules.items()):
            if k.endswith("dwd_head") and hasattr(m, "DWD_PIXELS") and len(m.DWD_PIXELS):
                p = list(m.DWD_PIXELS.values())[-1].double(); return [p.sum().item(), p.abs().sum().item()]
    _s = S.CFGGuider.sample
    def sample(self, *a, **k):
        st["k"] += 1; _rec.clear()
        try: st["cfg"] = json.load(open(CFG))
        except Exception: st["cfg"] = {}
        c = st["cfg"]; fn = bool(c.get("fill_nan"))
        torch.use_deterministic_algorithms(fn, warn_only=True); torch.utils.deterministic.fill_uninitialized_memory = fn
        dm = self.model_patcher.model.diffusion_model
        if not st["hooked"]:
            for n, m in dm.named_modules():
                if n.startswith("blocks.") and kind(n) and (len(n.split(".")) < 4 or n.split(".")[3] in ("qkv_proj", "out_proj", "fc1", "fc2")): m.register_forward_hook(mkhook(n, kind(n)))
            st["hooked"] = True
        r = _s(self, *a, **k)
        if c.get("record"):
            lat = r.unbind()[0] if getattr(r, "is_nested", False) else r; ld = lat.detach().double()
            _rec.append(("LATENT_OUT", ld.sum().item(), ld.abs().sum().item())); dw = dwd_sum()
            if dw: _rec.append(("DWD_PIXELS", dw[0], dw[1]))
            json.dump(_rec, open(f"/data/xepiflow/detprobe_{st['k']}.json", "w"))
        return r
    S.CFGGuider.sample = sample
NODE_CLASS_MAPPINGS = {}
