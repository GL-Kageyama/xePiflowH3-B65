import os, torch
NODE_CLASS_MAPPINGS = {}
if os.environ.get("RMSROPE", "1") == "1":
    import sys; sys.path.insert(0, os.path.dirname(__file__))
    import comfy.quant_ops as qo
    from rms_rope_fused import rms_rope_split_half_
    _orig = qo.ck.rms_rope_split_half_
    def patched(q, k, freqs, qw, *a, **kw):
        if len(a) == 1 and torch.is_tensor(a[0]) and q.shape[-1] == 128 and q.dtype == torch.bfloat16 and not kw.get("rot_dim", 0) == 0:
            return rms_rope_split_half_(q, k, freqs, qw, a[0], **kw)
        return _orig(q, k, freqs, qw, *a, **kw)
    qo.ck.rms_rope_split_half_ = patched
    print("[rms_rope_patch] fused Triton RMSNorm+RoPE active")
