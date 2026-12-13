import os, sys, json
if os.environ.get("SPARSE_ATTN", "0") == "1":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import logging, comfy.ops
    from sparse_attn import sparse_sdpa
    from spark_attn import spark_sdpa
    from int8_attn_emu import int8_attn
    import comfy.ldm.minimax.model as mm
    CFG = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "sparse.cfg")   # json, re-read on change: {"B":1024,"kk":3,"dense_blocks":[0,1],"sparse_steps":[0,1],"nblk":50,"nsteps":2,"off":false}
    st = {"mtime": 0, "cfg": {}, "blk": -1, "calls": 0, "v0": None}
    def cfg():
        try:
            m = os.path.getmtime(CFG)
            if m != st["mtime"]:
                st["cfg"] = json.load(open(CFG)); st["mtime"] = m; logging.info(f"sparse_xpu cfg: {st['cfg']}")
        except FileNotFoundError:
            st["cfg"] = {"off": True}
        return st["cfg"]
    _orig_fwd = mm.Attention.forward
    def note_block(transformer_options):
        st["blk"] = transformer_options.get("block_index", -1)
        lay = transformer_options.get("minimax_h3_layout")
        if lay is not None:
            st["v0"] = next((a for a, b, kind in lay.segments_ranges() if kind == "video"), None) if hasattr(lay, "segments_ranges") else None
    mm._note_block_hooks = getattr(mm, "_note_block_hooks", []) + [note_block]   # callers that bypass Attention.forward (engine block) must run these
    def fwd(self, x, rope_freqs=None, transformer_options={}):
        note_block(transformer_options)
        return _orig_fwd(self, x, rope_freqs=rope_freqs, transformer_options=transformer_options)
    mm.Attention.forward = fwd
    _orig_sdpa = comfy.ops.scaled_dot_product_attention
    import time, torch
    TT = {}
    def _xfa_call(q, k, v, c):
        from xfa_attn import xfa_attention
        S = q.shape[2]; o = xfa_attention(q[0].transpose(0, 1), k[0].transpose(0, 1), v[0].transpose(0, 1), c.get("G", 2), c.get("NB", 3))
        return o.view(S, q.shape[1], q.shape[3]).transpose(0, 1).unsqueeze(0)
    def timed(name, f, *a, **k):
        import membreak
        if membreak.ON: return membreak.track("attn " + name, f, *a, **k)
        if os.environ.get("SDPA_TIME") != "1": return f(*a, **k)
        torch.xpu.synchronize(); t0 = time.time(); r = f(*a, **k); torch.xpu.synchronize(); d = time.time() - t0
        n, tot = TT.get(name, (0, 0.0)); TT[name] = (n + 1, tot + d)
        if (n + 1) % 100 == 0: logging.info("SDPA_TIME " + " ".join(f"{k}: n={v[0]} avg {v[1]/v[0]*1e3:.1f} ms" for k, v in TT.items()))
        return r
    def sdpa(q, k, v, *a, **kw):
        if (q.device.type == "xpu" and q.dim() == 4 and q.shape[0] == 1 and q.shape[-2] >= 12288
                and q.shape == k.shape == v.shape and kw.get("attn_mask") is None and not a):
            c = dict(cfg()); n = st["calls"]; st["calls"] += 1
            step = (n // c.get("nblk", 50)) % c.get("nsteps", 2)
            c.update(c.get("step_cfg", {}).get(str(step), {}))
            if (not c.get("off") and st["blk"] not in c.get("dense_blocks", [0, 1]) and step in c.get("sparse_steps", [0, 1])):
                if c.get("mode") in ("xfa_sparse", "xfa8"):
                    from xfa_attn import xfa_attention8
                    from xfa_sparse2 import xfa_sparse2
                    S = q.shape[2]
                    if c["mode"] == "xfa8":
                        o = timed("xfa8", lambda: xfa_attention8(q[0].transpose(0, 1), k[0].transpose(0, 1), v[0].transpose(0, 1), c.get("G", 2), c.get("NB", 4)))
                        return o.view(S, q.shape[1], q.shape[3]).transpose(0, 1).unsqueeze(0)
                    v0_ = st["v0"] if st["v0"] is not None else c.get("v0", 506)
                    return timed("xfa_sparse", xfa_sparse2, q, k, v, v0_, c.get("rho", 0.2))
                if c.get("mode") == "xsel_calib":   # calibration seed only: accumulate q/k second moments, then run the normal dense FAT path
                    import xsel_attn; xsel_attn.calibrate(q, k, step, st["blk"]); return timed("xfa", _xfa_call, q, k, v, c)
                if c.get("mode") == "xsel":   # fused INT8-DPAS selector + FAT-native sparse attention (xfa/libsel_*.so, libfat_sp.so); per-(step,block) keep via keep_map
                    import xsel_attn; kp = c.get("keep_map", {}).get(f"{step}_{st['blk']}", c.get("keep", 0.5))
                    return timed("xsel", xsel_attn.attention, q, k, v, step, st["blk"], kp, c.get("m", 16))
                if c.get("mode") == "xfa":
                    from xfa_attn import xfa_attention
                    if st["blk"] in c.get("int8_blocks", ()):   # mixed precision: INT8 P.V (xfa8) on the listed blocks, bf16 PV elsewhere
                        from xfa_attn import xfa_attention8
                        S = q.shape[2]; o = timed("xfa8", lambda: xfa_attention8(q[0].transpose(0, 1), k[0].transpose(0, 1), v[0].transpose(0, 1), c.get("G", 2), c.get("NB", 4)))
                        return o.view(S, q.shape[1], q.shape[3]).transpose(0, 1).unsqueeze(0)
                    return timed("xfa", _xfa_call, q, k, v, c)
                if False:
                    S = q.shape[2]; o = xfa_attention(q[0].transpose(0, 1), k[0].transpose(0, 1), v[0].transpose(0, 1), c.get("G", 2), c.get("NB", 3))
                    return o.view(S, q.shape[1], q.shape[3]).transpose(0, 1).unsqueeze(0)
                if c.get("mode") == "int8emu":
                    return int8_attn(q, k, v, pv8=c.get("pv8", True))
                if c.get("mode") == "spark":
                    v0 = st["v0"] if st["v0"] is not None else c.get("v0", 506)
                    return spark_sdpa(q, k, v, v0, c.get("rho", 0.2), dense_sdpa=_orig_sdpa, use_reblock=c.get("reblock", True))
                return sparse_sdpa(q, k, v, c.get("B", 1024), c.get("kk", 3), dense_sdpa=_orig_sdpa, pooled=c.get("pooled", False))
        if q.dim() == 4 and q.shape[-2] >= 12288: return timed("dense", _orig_sdpa, q, k, v, *a, **kw)
        return _orig_sdpa(q, k, v, *a, **kw)
    comfy.ops.scaled_dot_product_attention = sdpa
    logging.info("sparse_xpu installed (cfg file driven)")
NODE_CLASS_MAPPINGS = {}
