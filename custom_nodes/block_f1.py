"""F1_BLOCK=1: DiTBlock forward with the fused F1 prologue (RMSNorm -> modulate -> Hadamard256 -> row int8 quant, one kernel) feeding qkv_proj / fc1 directly.
Runtime switch file /data/xepiflow/f1.cfg: 'on' | 'off' | 'check' (compare fused vs original block output for the first 3 blocks of each sample, print rel err). Default off."""
import os
if os.environ.get("F1_BLOCK") == "1":
    import torch, comfy.model_management as mm_
    from comfy.ldm.minimax import model as mm
    import int8fast as f
    CFG = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "f1.cfg"); _st = {"m": None, "v": "on", "n": 0, "midx": None, "dbg": 6}
    def mode():
        try: m = os.stat(CFG).st_mtime_ns
        except FileNotFoundError: m = 0
        if m != _st["m"]: _st["m"] = m; _st["v"] = open(CFG).read().strip() if m else "on"
        return _st["v"]
    _orig = mm.DiTBlock.forward
    def _midx(segs, M, dev):
        c = _st["midx"]
        if c is not None and c[0] is segs and c[2] == M: return c[1]
        mi = torch.empty(M, dtype=torch.int32, device=dev)
        for a, b, row in segs: mi[a:b] = row if isinstance(row, int) else row.to(torch.int32)
        _st["midx"] = (segs, mi, M); return mi
    def _w(n, dev): return mm_.cast_to(n.weight, device=dev, dtype=torch.bfloat16).contiguous()
    def fwd(self, x, t_emb, mod_segments, rope_freqs, transformer_options={}, attention=None):
        md = mode()
        if md == "off" or attention is not None or x.dim() != 2 or x.dtype != torch.bfloat16 or not x.is_contiguous() or self.attn.to_gate_compress is not None or not os.environ.get("XF1_LIB"):
            return _orig(self, x, t_emb, mod_segments, rope_freqs, transformer_options, attention)
        if md == "check" and _st["n"] < 3:
            _st["n"] += 1; _st["stage"] = 2; xr = x.clone(); ref = _orig(self, xr, t_emb, mod_segments, rope_freqs, transformer_options, attention); xr = None
            out = fwd_fast(self, x, t_emb, mod_segments, rope_freqs, transformer_options); d = (out.float() - ref.float())
            fin = lambda t: int((~torch.isfinite(t.float())).sum().item())
            print(f"[block_f1] check: nonfinite fused={fin(out)} ref={fin(ref)} of {ref.numel()}; fused absmax {out.float().nan_to_num(0,0,0).abs().max().item():.3g} ref absmax {ref.float().nan_to_num(0,0,0).abs().max().item():.3g}", flush=True)
            print(f"[block_f1] check: rel err {(d.norm() / ref.float().norm()).item():.3e} max|diff| {d.abs().max().item():.3g}", flush=True); return out
        return fwd_fast(self, x, t_emb, mod_segments, rope_freqs, transformer_options)
    def fwd_fast(self, x, t_emb, segs, rope_freqs, topts):
        dev = x.device; M, K = x.shape; shift_a, scale_a, gate_a, shift_m, scale_m, gate_m = self.adaln_proj(t_emb); mi = _midx(segs, M, dev)
        def run(norm, shift, scale, call):
            sc1 = (1.0 + scale.to(torch.bfloat16)).contiguous(); sh = shift.to(torch.bfloat16).contiguous()
            nw = _w(norm, dev); eps = norm.eps if hasattr(norm, "eps") else 1e-6
            f.f1_quant(x, nw, sc1, sh, mi, eps, dev)
            if _st["dbg"] > 0:
                _st["dbg"] -= 1; fin = lambda t: int((~torch.isfinite(t.float())).sum().item()); sa = f._buf("F1sa", 1, dev).view(torch.float32)[:M]
                print(f"[block_f1] dbg M={M} K={K} eps={eps} x{tuple(x.shape)}{x.dtype} nan/inf x={fin(x)} nw{tuple(nw.shape)} nan={fin(nw)} sc1{tuple(sc1.shape)} nan={fin(sc1)} sh{tuple(sh.shape)} nan={fin(sh)} "
                      f"shift {tuple(shift.shape)}{shift.dtype} stride{shift.stride()} midx[{int(mi.min())},{int(mi.max())}] rows={sc1.shape[0]} sa nan={fin(sa)} sa min={float(sa.min()):.3g} max={float(sa.max()):.3g}", flush=True)
            def mat(r0, r1): return mm._mod_scale_shift(norm(x), shift, scale, segs)[r0:r1]
            f._PRE["on"] = True; f._PRE["mat"] = mat; f._PRE["K"] = K; f._PRE["cur"] = 0
            try: o1 = call(f.pre_marker(M, K, dev))
            finally: f._PRE["on"] = False; f._PRE["mat"] = None   # the closure holds x (166 MB): do not keep it alive after the call
            if _st.get("stage", 0) > 0:
                _st["stage"] -= 1; o2 = call(mat(0, M)); fin = lambda t: int((~torch.isfinite(t.float())).sum().item())
                print(f"[block_f1] stage {type(norm).__name__} N={o1.shape[-1]}: nonfinite fused={fin(o1)} ref={fin(o2)} absmax {o1.float().nan_to_num(0,0,0).abs().max().item():.3g}/{o2.float().nan_to_num(0,0,0).abs().max().item():.3g}; qa absmax(x)={x.float().abs().max().item():.3g}", flush=True)
            return o1
        o = run(self.norm1, shift_a, scale_a, lambda h: self.attn(h, rope_freqs=rope_freqs, transformer_options=topts)); x = mm._mod_gate(x, gate_a, o, segs); o = None
        o = run(self.norm2, shift_m, scale_m, lambda h: self.mlp(h)); return mm._mod_gate(x, gate_m, o, segs)
    mm.DiTBlock.forward = fwd
NODE_CLASS_MAPPINGS = {}
