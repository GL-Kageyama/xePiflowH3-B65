"""RELEASE_WS=1: after every sampling run free the module-level device workspaces (xfa attention buffers, int8fast pool/scratch, sparse buffers) and the torch cache,
so the next model load sees the full VRAM (otherwise ~0.6 GB stays reserved and ComfyUI loads the 20 GB diffusion model partially -> offload path)."""
import os
if os.environ.get("RELEASE_WS", "1") == "1":
    import sys, torch, comfy.samplers as S
    _s = S.CFGGuider.sample
    def _release():
        n = 0
        for mn, names in (("xfa_attn", ("_ws",)), ("int8fast", ("_POOL", "_SCR", "_SGC")), ("xfa_sparse2", ("_ws", "_WS", "_BUF", "_cache"))):
            for k, m in list(sys.modules.items()):
                if k.split(".")[-1] == mn:
                    for a in names:
                        d = getattr(m, a, None)
                        if isinstance(d, dict): n += len(d); d.clear()
        torch.xpu.synchronize(); torch.xpu.empty_cache(); return n
    import time as _tm
    _tt = {"t0": None}
    _pn = S.CFGGuider.predict_noise
    def predict_noise(self, *a, **k):
        if _tt["t0"] is None:
            if os.path.exists(os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "prepack.on")):
                for h in getattr(S, "_pre_sample_hooks", []): h(self.model_patcher)
            torch.xpu.synchronize(); _tt["t0"] = _tm.perf_counter()
        return _pn(self, *a, **k)
    S.CFGGuider.predict_noise = predict_noise
    def sample(self, *a, **k):
        _tt["t0"] = None
        try:
            r = _s(self, *a, **k)
            if _tt["t0"] is not None: torch.xpu.synchronize(); print(f"[denoise] first predict_noise -> end of sample (weights already on device): {_tm.perf_counter() - _tt['t0']:.2f} s", flush=True)
            return r
        finally:
            fu = sys.modules.get("int8fast"); 
            if fu is not None and hasattr(fu, "FIRSTUSE"): print(f"[firstuse] {fu.FIRSTUSE['n']} layers repacked+self-checked inside this sample: {fu.FIRSTUSE['s']:.2f} s", flush=True); fu.FIRSTUSE.update(s=0.0, n=0)
            print(f"[release_ws] released {_release()} workspace buffers; reserved {torch.xpu.memory_reserved() / 2**30:.2f} GB", flush=True)
    S.CFGGuider.sample = sample
NODE_CLASS_MAPPINGS = {}
