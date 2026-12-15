"""F1_BLOCK=1: dedicated DiTBlock engine (explicit buffers/row offsets, no cursor): DiTBlock forward with the fused F1 prologue (RMSNorm -> modulate -> Hadamard256 -> row int8 quant, one kernel) feeding qkv_proj / fc1 directly.
Runtime switch file /data/xepiflow/f1.cfg: 'on' | 'off' | 'check' (compare fused vs original block output for the first 3 blocks of each sample, print rel err). Default off."""
import os
if os.environ.get("F1_BLOCK") == "1":
    import sys, torch, comfy.model_management as mm_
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
    # ---------------- depth-redundancy analysis (Phase 1): /data/xepiflow/depth.cfg {"tag":..,"skip":[[pass,block,"all|attn|mlp"],..],"stats":true,"dump_out":true}; absent file = off (zero overhead beyond one stat)
    import json as _json
    DCFG = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "depth.cfg"); _D = {"mt": None, "cfg": None, "pass": -1, "rows": [], "prev": None, "n": 0}
    def dcfg():
        try: m = os.stat(DCFG).st_mtime_ns
        except FileNotFoundError: m = 0
        if m != _D["mt"]:
            _D["mt"] = m; _D["cfg"] = _json.load(open(DCFG)) if m else None; _D.update({"pass": -1, "rows": [], "prev": None, "n": 0})
            if _D["cfg"]: _D["skip"] = {(int(a), int(b)): c for a, b, c in _D["cfg"].get("skip", [])}
        return _D["cfg"]
    def _dstat(x0, x1, x2, blk):
        """chunked (2048 rows) float32 sums, no host sync: [blk, |x|, |dattn|, |dmlp|, |dblock|, cos(dblock, dblock_prev), cos(dattn, dmlp), |x_out|]"""
        acc = torch.zeros(8, dtype=torch.float32, device=x0.device); M = x0.shape[0]; pv = _D["prev"]; new_prev = torch.empty_like(x0)
        for r in range(0, M, 2048):
            a0 = x0[r:r + 2048].float(); a1 = x1[r:r + 2048].float(); a2 = x2[r:r + 2048].float(); d1 = a1 - a0; d2 = a2 - a1; d = a2 - a0
            new_prev[r:r + 2048] = d.to(x0.dtype); p_ = pv[r:r + 2048].float() if pv is not None else None
            acc[0] += (a0 * a0).sum(); acc[1] += (d1 * d1).sum(); acc[2] += (d2 * d2).sum(); acc[3] += (d * d).sum(); acc[4] += (a2 * a2).sum(); acc[5] += (d1 * d2).sum()
            if p_ is not None: acc[6] += (d * p_).sum(); acc[7] += (p_ * p_).sum()
        n = acc.sqrt(); cs = acc[6] / (n[3] * n[7] + 1e-30) if pv is not None else torch.zeros((), device=acc.device); ca = acc[5] / (n[1] * n[2] + 1e-30)
        _D["rows"].append(torch.stack([torch.tensor(float(blk), device=acc.device), n[0], n[1], n[2], n[3], cs, ca, n[4]])); _D["prev"] = new_prev
    def fwd(self, x, t_emb, mod_segments, rope_freqs, transformer_options={}, attention=None):
        md = mode()
        if md == "off" or attention is not None or x.dim() != 2 or x.dtype != torch.bfloat16 or not x.is_contiguous() or self.attn.to_gate_compress is not None or not os.environ.get("XF1_LIB"):
            return _orig(self, x, t_emb, mod_segments, rope_freqs, transformer_options, attention)
        if md == "check" and _st["n"] < 3:
            _st["n"] += 1; _st["stage"] = 2; xr = x.clone(); ref = _orig(self, xr, t_emb, mod_segments, rope_freqs, transformer_options, attention); xr = None
            out = fwd_engine(self, x, t_emb, mod_segments, rope_freqs, transformer_options); d = (out.float() - ref.float())
            fin = lambda t: int((~torch.isfinite(t.float())).sum().item())
            print(f"[block_f1] check: nonfinite fused={fin(out)} ref={fin(ref)} of {ref.numel()}; fused absmax {out.float().nan_to_num(0,0,0).abs().max().item():.3g} ref absmax {ref.float().nan_to_num(0,0,0).abs().max().item():.3g}", flush=True)
            print(f"[block_f1] check: rel err {(d.norm() / ref.float().norm()).item():.3e} max|diff| {d.abs().max().item():.3g}", flush=True); return out
        dc = dcfg(); _D["cur"] = None
        if dc is not None:
            blk = int(transformer_options.get("block_index", 0))
            if blk == 0: _D["pass"] += 1
            sk = _D["skip"].get((_D["pass"], blk)); _D["cur"] = {"blk": blk, "skip": sk, "stats": bool(dc.get("stats"))}
        return fwd_engine(self, x, t_emb, mod_segments, rope_freqs, transformer_options)
    # ---------------- explicit engine path (no cursor / no stride marker): kernels are called directly with explicit buffers and row offsets ----------------
    import comfy.ops as cops
    from comfy.quant_ops import QuantizedTensor
    from comfy.ldm.modules.attention import AttentionTensorContainer, optimized_attention
    import comfy_kitchen.backends.eager.quantization as eq
    def _ctx(linear, xref):
        return cops.CastBiasWeightContext(linear, xref, offloadable=True, compute_dtype=xref.dtype if isinstance(linear.weight, QuantizedTensor) else None, want_requant=isinstance(linear.weight, QuantizedTensor))
    def xg_pre(linear, xref, M, K, row0):
        """fused GEMM on rows [row0, row0+M) of the F1 pool; None if this layer cannot take the fused path"""
        if not (f._xg() and f._xg_on()) or not isinstance(linear.weight, QuantizedTensor): return None
        with _ctx(linear, xref) as (w, b):
            q = w._qdata
            if b is not None or q.dtype != torch.int8 or not q.is_contiguous() or q.shape[0] < f.FUSE_MIN_N or q.shape[1] != K or K % 256 or q.shape[0] % 64: return None
            return f.fused_linear(None, q, w._params.scale.to(device=xref.device, dtype=torch.float32).reshape(-1), None, preq=(M, K), row0=row0)
    def lin(linear, x2):
        """generic INT8 ConvRot linear on a materialised [M,K] bf16 (HQ2 + _int_mm path), without the ComfyUI Linear wrapper"""
        if not isinstance(linear.weight, QuantizedTensor): return linear(x2)
        with _ctx(linear, x2) as (w, b):
            return f._int8_linear_fast_impl(x2, w._qdata, w._params.scale, b, torch.bfloat16, True, 256)
    def attn_core(at, x_ref, M, K, rope_freqs, topts, mat):
        for h_ in getattr(mm, "_note_block_hooks", []): h_(topts)   # side effects of patched Attention.forward (sparse_xpu block index / layout)
        qkv = xg_pre(at.qkv_proj, x_ref, M, K, 0)
        if qkv is None: qkv = at.qkv_proj(mat(0, M))
        q, k, v = qkv.split(at.heads * at.head_dim, dim=-1); s = M
        v = v.view(s, at.heads, at.head_dim)
        if rope_freqs is not None:
            q = q.view(1, s, at.heads, at.head_dim); k = k.view(1, s, at.heads, at.head_dim)
            qw = mm_.cast_to(at.q_norm.weight, device=x_ref.device); kw = mm_.cast_to(at.k_norm.weight, device=x_ref.device); rot = rope_freqs.shape[-3] * 2
            mm.comfy.quant_ops.ck.rms_rope_split_half_(q, k, rope_freqs, qw, kw, epsilon=at.q_norm.eps, rot_dim=rot); q = q[0]; k = k[0]
        else:
            q = at.q_norm(q.view(s, at.heads, at.head_dim)); k = at.k_norm(k.view(s, at.heads, at.head_dim))
        q = AttentionTensorContainer(q.transpose(0, 1).unsqueeze(0)); k = AttentionTensorContainer(k.transpose(0, 1).unsqueeze(0)); v = AttentionTensorContainer(v.transpose(0, 1).unsqueeze(0))
        out = optimized_attention(q, k, v, at.heads, preferred_attention=at.comfy_attention, mask=None, skip_reshape=True, transformer_options=topts)
        return lin(at.out_proj, out.squeeze(0))
    def mlp_core(ml, x_ref, M, K, mat):
        ch = 0
        mc = next((m for k, m in list(sys.modules.items()) if k.split(".")[-1] == "mlp_chunk" and hasattr(m, "_cur")), None)
        if mc is not None: ch = mc._cur()
        ch = M if ch <= 0 or M <= ch else ch; out = None
        for r0 in range(0, M, ch):
            m = min(ch, M - r0)
            g = xg_pre(ml.fc1, x_ref, m, K, r0)
            if g is None: g = ml.fc1(mat(r0, r0 + m))
            y = None
            if g.dim() == 2 and isinstance(ml.fc2.weight, QuantizedTensor):
                with _ctx(ml.fc2, g) as (w2, b2): y = f.int8_swiglu_linear(g, w2._qdata, w2._params.scale, b2)
            if y is None: y = lin(ml.fc2, eq._apply_input_act(g, "swiglu", None, 0.0))
            g = None
            if ch == M: return y
            if out is None: out = torch.empty((M, y.shape[-1]), dtype=y.dtype, device=y.device)
            out[r0:r0 + m] = y
        return out
    def fwd_engine(self, x, t_emb, segs, rope_freqs, topts):
        dev = x.device; M, K = x.shape; cur = _D.get("cur") if "_D" in globals() else None; sk = cur["skip"] if cur else None
        if sk == "all": return x
        shift_a, scale_a, gate_a, shift_m, scale_m, gate_m = self.adaln_proj(t_emb); mi = _midx(segs, M, dev)
        def prep(norm, shift, scale):
            sc1 = (1.0 + scale.to(torch.bfloat16)).contiguous(); sh = shift.to(torch.bfloat16).contiguous()
            f.f1_quant(x, _w(norm, dev), sc1, sh, mi, norm.eps if hasattr(norm, "eps") else 1e-6, dev)
            return lambda r0, r1: mm._mod_scale_shift(norm(x), shift, scale, segs)[r0:r1]   # fallback only (layer not fusable)
        st = bool(cur and cur["stats"]); x0 = x.clone() if st else None
        vm = sk in ("vmlp", "vattn", "vall")   # modality-asymmetric EMULATION (exact: video rows keep their value, text/audio rows run fully, K/V of video rows are still produced)
        if vm:
            va = next(a_ for a_, b_, k_ in topts["minimax_h3_layout"].segments if k_ == "video"); xv0 = x[va:].clone()
        if sk != "attn":
            mat = prep(self.norm1, shift_a, scale_a); o = attn_core(self.attn, x, M, K, rope_freqs, topts, mat); mat = None
            x = mm._mod_gate(x, gate_a, o, segs); o = None
            if vm and sk in ("vattn", "vall"): x[va:] = xv0
        x1 = x.clone() if st else None
        if vm: xm0 = x[va:].clone()
        if sk != "mlp":
            mat = prep(self.norm2, shift_m, scale_m); o = mlp_core(self.mlp, x, M, K, mat); mat = None
            x = mm._mod_gate(x, gate_m, o, segs)
            if vm and sk in ("vmlp", "vall"): x[va:] = xv0 if sk == "vall" else xm0
        if st:
            _dstat(x0, x1, x, cur["blk"])
            if cur["blk"] == int(_D["cfg"].get("nblk", 50)) - 1:   # end of a pass: one sync, append the rows
                rows = torch.stack(_D["rows"]).cpu().tolist(); _D["rows"] = []; _D["prev"] = None
                open(_D["cfg"]["stats_out"], "a").write(_json.dumps({"pass": _D["pass"], "rows": rows}) + "\n")
        return x


    BAKE_PATH = os.environ.get("BAKED_PATH", "/data/xepiflow/baked/h3_pi2step_xg")
    def baked_manifest(dm):
        return getattr(dm, "_xepi_baked", None)   # set by Load Baked Weights on THIS model object only (no process-global state)
    def bake_dump(mp, dm):
        """offline bake: final post-adapter weights of every tensor touched by a patch (LoRA / set) plus the XG-packed qkv/fc1, exactly as resident on the device (INT8 qdata, scale, comfy_quant bytes)."""
        import json
        from safetensors.torch import save_file
        from safetensors import safe_open
        base = safe_open(os.path.join("/data/xepiflow/ComfyUI/models/diffusion_models", os.environ.get("UNET", "minimax_h3_fl2va_pruned_int8_convrot.safetensors")), "pt")
        keys = {k[len("diffusion_model."):] for k in mp.patches if k.startswith("diffusion_model.")}
        for i in range(len(dm.blocks)): keys |= {"blocks.%d.attn.qkv_proj.weight" % i, "blocks.%d.mlp.fc1.weight" % i}
        out = {}; packed = []
        for k in sorted(keys):
            mod = dm.get_submodule(k.rpartition(".")[0]); leaf = k.rpartition(".")[2]; w = getattr(mod, leaf)
            if leaf == "weight" and isinstance(w, QuantizedTensor):
                q = w._qdata; N = q.shape[0]; lay = k[:-len(".weight")]
                out[k] = q.detach().cpu().contiguous(); out[lay + ".weight_scale"] = w._params.scale.detach().to(torch.float32).reshape(N, 1).cpu().contiguous()
                out[lay + ".comfy_quant"] = base.get_tensor(lay + ".comfy_quant")
                if q.shape[0] >= f.FUSE_MIN_N and (lay.endswith("qkv_proj") or lay.endswith("mlp.fc1")) and f._sig(q) in f._PACKED: packed.append(lay)
            else: out[k] = w.detach().cpu().contiguous()
        os.makedirs(os.path.dirname(BAKE_PATH), exist_ok=True)
        save_file(out, BAKE_PATH + ".safetensors"); json.dump({"packed": packed, "n_tensors": len(out)}, open(BAKE_PATH + ".json", "w"))
        print(f"[bake] wrote {len(out)} tensors, {len(packed)} XG-packed layers -> {BAKE_PATH}.safetensors", flush=True)
    def prepack_all(model_patcher):
        """load-phase packing: relayout every fused-eligible layer (qkv, fc1) to the XG layout once the weights are resident and before the first denoise step, with a synthetic-activation
        self-check against torch._int_mm (same 2e-3 criterion as the first-use path). Layers not yet resident are left to the first-use path."""
        import time as _t
        dm = getattr(model_patcher.model, "diffusion_model", None); L = f._xg()
        if dm is None or L is None or not f._xg_on() or not hasattr(dm, "blocks"): return
        t0 = _t.perf_counter(); n = 0; skipped = 0; dev = None
        man = baked_manifest(dm)
        for bi, blk in enumerate(dm.blocks):
            for lin in (blk.attn.qkv_proj, blk.mlp.fc1):
                w = lin.weight
                if not isinstance(w, QuantizedTensor) or w._qdata.device.type != "xpu" or w._qdata.dtype != torch.int8: skipped += 1; continue
                q = w._qdata; dev = q.device; N, K = q.shape
                if lin.bias is not None or not q.is_contiguous() or N < f.FUSE_MIN_N or K % 256 or N % 64: continue
                sg = f._sig(q)
                if sg in f._NOFUSE or sg in f._PACKED: continue
                if man is not None and ("blocks.%d.%s" % (bi, "attn.qkv_proj" if lin is blk.attn.qkv_proj else "mlp.fc1")) in man["packed"]:
                    f._PACKED.add(sg); n += 1; continue   # baked file already holds the XG layout (verified at bake time); no relayout / no self-check here
                sw = w._params.scale.to(device=dev, dtype=torch.float32).reshape(-1); sw = sw.expand(N).contiguous() if sw.numel() == 1 else sw.contiguous()
                R = 64; g = torch.Generator(device="cpu").manual_seed(N + K)
                a = torch.randint(-127, 128, (R, K), generator=g, dtype=torch.int8).to(dev); sa = (torch.rand(R, generator=g) + 0.5).to(dev); b = torch.zeros(N, dtype=torch.float32, device=dev)
                ref = (torch._int_mm(a, q.t()).float() * sa[:, None] * sw[None, :]).to(torch.bfloat16)
                KS = K // 32; Ap = a.view(R // 8, 8, KS, 8, 4).permute(0, 2, 1, 3, 4).contiguous()   # row-major -> DPAS A packing used by f1_quant
                f._slabs(q, True); o = torch.empty((R, N), dtype=torch.bfloat16, device=dev)
                f._gemm(L, torch.xpu.current_stream(dev).sycl_queue, Ap, q, sa, sw, b, o, R, N, K)
                err = ((o.float() - ref.float()).norm() / ref.float().norm()).item()
                if not err < 2e-3: f._slabs(q, False); print(f"[prepack] WARNING N={N} K={K} self-check failed ({err:.3g}); reverted", flush=True); continue
                f._PACKED.add(f._sig(q)); n += 1
        if os.path.exists(os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "bake.on")): bake_dump(model_patcher, dm)
        torch.xpu.synchronize(); print(f"[prepack] {n} layers packed in the load phase (not resident/skipped: {skipped}): {_t.perf_counter() - t0:.2f} s", flush=True)
    import comfy.samplers as _S
    _S._pre_sample_hooks = getattr(_S, "_pre_sample_hooks", []) + [prepack_all]
    mm.DiTBlock.forward = fwd
NODE_CLASS_MAPPINGS = {}
