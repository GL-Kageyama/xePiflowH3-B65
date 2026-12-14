import os, torch
NODE_CLASS_MAPPINGS = {}
if os.environ.get("RMSROPE", "1") == "1":
    import sys; sys.path.insert(0, os.path.dirname(__file__))
    import comfy.quant_ops as qo
    from rms_rope_fused import rms_rope_split_half_
    _orig = qo.ck.rms_rope_split_half_
    def patched(q, k, freqs, qw, *a, **kw):
        if len(a) == 1 and torch.is_tensor(a[0]) and q.shape[-1] in (64, 128) and q.dtype == torch.bfloat16 and not kw.get("rot_dim", 0) == 0 and not (q.shape[-1] == 64 and os.path.exists(os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "rr1.off"))):
            return rms_rope_split_half_(q, k, freqs, qw, a[0], **kw)
        return _orig(q, k, freqs, qw, *a, **kw)
    qo.ck.rms_rope_split_half_ = patched
    print("[rms_rope_patch] fused Triton RMSNorm+RoPE active")
    if os.environ.get("RMSROPE1", "1") == "1":
        from rms_rope_fused import rms_rope1 as _rr1
        _orig1 = qo.ck.rms_rope1
        _st1 = {"n": 0}
        def patched1(x, freqs, scale, epsilon=1e-6):
            try:
                if x.dim() == 4 and x.shape[0] == 1 and x.dtype == torch.bfloat16 and x.shape[-1] % 2 == 0 and x.shape[2] % 8 == 0 and x.stride(3) == 1 and scale.dtype in (torch.bfloat16, torch.float32) \
                   and (x.shape[-1] & (x.shape[-1] - 1)) == 0 and not os.path.exists(os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "rr1.off")):
                    y = _rr1(x, freqs, scale, epsilon)
                    if os.environ.get("RR1_CHECK") == "1" and _st1.get("c", 0) < 6:
                        _st1["c"] = _st1.get("c", 0) + 1; ref = _orig1(x, freqs, scale, epsilon)
                        print(f"[rms_rope_patch] rr1 check x{tuple(x.shape)} freqs{tuple(freqs.shape)}: relL2 {((y.float()-ref.float()).norm()/ref.float().norm()).item():.2e} mismatch {(y != ref).float().mean().item():.2e}", flush=True)
                    return y
            except Exception as e:
                if _st1["n"] < 3: _st1["n"] += 1; print("[rms_rope_patch] rms_rope1 fused path failed, eager fallback:", repr(e)[:200], flush=True)
            return _orig1(x, freqs, scale, epsilon)
        qo.ck.rms_rope1 = patched1
        print("[rms_rope_patch] fused Triton RMSNorm+interleaved RoPE (rms_rope1) active")

if os.environ.get("RR1_TRACE") == "1":
    import traceback, collections, comfy_kitchen.backends.eager.rope as _R
    _seen = collections.Counter(); _o = _R._rms_rope1
    def _tr(x, freqs, scale, eps, *, split_half, rot_dim=0):
        fr = [f for f in traceback.extract_stack()[:-1] if "site-packages/comfy_kitchen" not in f.filename][-1]
        key = (f"{fr.filename.split('/')[-1]}:{fr.lineno}", tuple(x.shape), x.dtype, split_half, rot_dim, tuple(freqs.shape)); _seen[key] += 1
        if _seen[key] == 1: print("[rr1 trace]", key, flush=True)
        return _o(x, freqs, scale, eps, split_half=split_half, rot_dim=rot_dim)
    _R._rms_rope1 = _tr
