"""RELEASE_WS=1: after every sampling run free the module-level device workspaces (xfa attention buffers, int8fast pool/scratch, sparse buffers) and the torch cache,
so the next model load sees the full VRAM (otherwise ~0.6 GB stays reserved and ComfyUI loads the 20 GB diffusion model partially -> offload path)."""
import os
if os.environ.get("RELEASE_WS", "1") == "1":
    import sys, torch, comfy.samplers as S
    _s = S.CFGGuider.sample
    def _release():
        n = 0
        for mn, names in (("xfa_attn", ("_ws",)), ("int8fast", ("_POOL", "_SCR")), ("xfa_sparse2", ("_ws", "_WS", "_BUF", "_cache"))):
            for k, m in list(sys.modules.items()):
                if k.split(".")[-1] == mn:
                    for a in names:
                        d = getattr(m, a, None)
                        if isinstance(d, dict): n += len(d); d.clear()
        torch.xpu.synchronize(); torch.xpu.empty_cache(); return n
    def sample(self, *a, **k):
        try: return _s(self, *a, **k)
        finally: print(f"[release_ws] released {_release()} workspace buffers; reserved {torch.xpu.memory_reserved() / 2**30:.2f} GB", flush=True)
    S.CFGGuider.sample = sample
NODE_CLASS_MAPPINGS = {}
