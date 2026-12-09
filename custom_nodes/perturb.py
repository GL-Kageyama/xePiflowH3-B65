"""PERTURB: dose-response of the output to a controlled relative error in every attention output (file /data/xepiflow/perturb.cfg = eps, read per call; absent/0 = off).
out *= (1 + eps * N(0,1)) with a fixed per-call seed (call counter reset at each sample), so a given eps is exactly reproducible. For mapping attention error -> LPIPS."""
import os
if os.environ.get("PERTURB") == "1":
    import torch, comfy.samplers as S
    from comfy.ldm.minimax import model as mm
    _o = mm.Attention.forward; st = {"n": 0}; CFG = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "perturb.cfg")
    def eps():
        try: return float(open(CFG).read().strip())
        except Exception: return 0.0
    def forward(self, x, *a, **k):
        out = _o(self, x, *a, **k); e = eps()
        if e > 0:
            g = torch.Generator(device=out.device).manual_seed(1000 + st["n"]); st["n"] += 1
            out = out * (1 + e * torch.randn(out.shape, generator=g, device=out.device, dtype=torch.float32)).to(out.dtype)
        return out
    mm.Attention.forward = forward
    _s = S.CFGGuider.sample
    def sample(self, *a, **k): st["n"] = 0; return _s(self, *a, **k)
    S.CFGGuider.sample = sample
NODE_CLASS_MAPPINGS = {}
