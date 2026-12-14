"""Fused INT8 ConvRot linear for Intel XPU (torch._int_mm + Triton fused quant / epilogue)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ctypes, torch, triton, triton.language as tl

@triton.jit
def _quant_rows(x_ptr, q_ptr, s_ptr, K, BLOCK: tl.constexpr):
    r = tl.program_id(0).to(tl.int64)
    offs = tl.arange(0, BLOCK)
    amax = tl.zeros([BLOCK], dtype=tl.float32)
    for k in range(0, K, BLOCK):
        m = (k + offs) < K
        v = tl.load(x_ptr + r * K + k + offs, mask=m, other=0.0).to(tl.float32)
        amax = tl.maximum(amax, tl.abs(v))
    s = tl.maximum(tl.max(amax, axis=0) / 127.0, 1e-30)
    inv = 1.0 / s
    for k in range(0, K, BLOCK):
        m = (k + offs) < K
        v = tl.load(x_ptr + r * K + k + offs, mask=m, other=0.0).to(tl.float32)
        q = tl.extra.intel.libdevice.rint(v * inv) if False else tl.math.floor(v * inv + 0.5)
        q = tl.minimum(tl.maximum(q, -128.0), 127.0)
        tl.store(q_ptr + r * K + k + offs, q.to(tl.int8), mask=m)
    tl.store(s_ptr + r, s)

@triton.jit
def _epilogue(acc_ptr, xs_ptr, ws_ptr, b_ptr, o_ptr, N, HAS_B: tl.constexpr, W_PER_CH: tl.constexpr, BLOCK: tl.constexpr):
    r = tl.program_id(0).to(tl.int64)
    xs = tl.load(xs_ptr + r)
    offs = tl.arange(0, BLOCK)
    for n in range(0, N, BLOCK):
        m = (n + offs) < N
        a = tl.load(acc_ptr + r * N + n + offs, mask=m, other=0).to(tl.float32)
        if W_PER_CH:
            ws = tl.load(ws_ptr + n + offs, mask=m, other=0.0)
        else:
            ws = tl.load(ws_ptr)
        o = a * (xs * ws)
        if HAS_B:
            o = o + tl.load(b_ptr + n + offs, mask=m, other=0.0).to(tl.float32)
        tl.store(o_ptr + r * N + n + offs, o.to(o_ptr.dtype.element_ty), mask=m)

from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
import os
CHUNK_BYTES = int(os.environ.get("INT8_CHUNK_MB", 768)) * 2**20
_H = {}
def hadamard(g, device, dtype):
    k = (g, device, dtype)
    if k not in _H:
        _H[k] = _build_hadamard(g, device=device, dtype=dtype)
    return _H[k]

_WT = {}
def weight_t(w):
    k = (w.data_ptr(), tuple(w.shape))
    t = _WT.get(k)
    if t is None:
        t = w.t().contiguous(); _WT[k] = t
    return t

import time as _t, json as _j
_T = os.environ.get("INT8_TIME") == "1"; _acc = {"had": 0., "quant": 0., "mm": 0., "epi": 0., "ops": 0., "n": 0}
def _tk(k, t0):
    torch.xpu.synchronize(); t = _t.perf_counter(); _acc[k] += t - t0; return t

# ---------------- fused ESIMD GEMM path (XG_LIB=/path/libxg.so; layers with N >= XG_MIN_N) ----------------
_XG = None; FUSE_MIN_N = int(os.environ.get("XG_MIN_N", 16384)); XG_VERIFY = os.environ.get("XG_VERIFY", "1") == "1"
FIRSTUSE = {"s": 0.0, "n": 0}
_PACKED = set(); _NOFUSE = set(); _IDX = {}; _SCR = {}; _POOL = {}
XG_CFG = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "xg.cfg"); _cfg = {"m": None, "on": True}
def _xg_on():
    """runtime switch (file xg.cfg containing 'off' disables the fused path; packed layers are unpacked in place on their next use)"""
    try: m = os.stat(XG_CFG).st_mtime_ns
    except FileNotFoundError: m = 0
    if m != _cfg["m"]:
        _cfg["m"] = m; _cfg["on"] = (open(XG_CFG).read().strip() != "off") if m else True
    return _cfg["on"]
def _xg():
    global _XG
    if _XG is None:
        p = os.environ.get("XG_LIB")
        if not p: _XG = False
        else:
            import ctypes
            L = ctypes.CDLL(p); L.xg_gemm.argtypes = [ctypes.c_void_p] * 7 + [ctypes.c_int] * 3; L.xg_quant.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_int] * 3
            if hasattr(L, "xg_quant4"): L.xg_quant4.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_int] * 3   # NEW kernel: without argtypes ctypes passes device pointers as 32-bit int (2026-12-11 card1 CAT errors)
            if hasattr(L, "xg_gemm_g64"): L.xg_gemm_g64.argtypes = [ctypes.c_void_p] * 7 + [ctypes.c_int] * 3
            if hasattr(L, "xg_quant4g"): L.xg_quant4g.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_int] * 3 + [ctypes.c_float]
            _XG = L
    return _XG
_SGC = {}; _SGCF = {"m": None, "on": True}
def _sgc_on():
    cfg = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "sgc.cfg")
    try: m = os.stat(cfg).st_mtime_ns
    except FileNotFoundError: m = 0
    if m != _SGCF["m"]: _SGCF["m"] = m; _SGCF["on"] = (open(cfg).read().strip() != "off") if m else True
    return _SGCF["on"]
def _sig(w):
    """content signature from 4096 fixed sampled bytes (same positions for same numel): identifies a layer's packed / unpacked content independent of address.
    Cached per (data_ptr, numel) for the lifetime of a sampling run (the GPU->CPU read below is a full pipeline sync); invalidated by _slabs and cleared by release_ws after each run."""
    if _sgc_on():
        s = _SGC.get((w.data_ptr(), w.numel()))
        if s is not None: return s
        s = _sig_raw(w); _SGC[(w.data_ptr(), w.numel())] = s; return s
    return _sig_raw(w)
def _sig_raw(w):
    n = w.numel(); idx = _IDX.get((n, w.device))
    if idx is None:
        g = torch.Generator().manual_seed(n); idx = torch.randint(0, n, (4096,), generator=g).to(w.device); _IDX[(n, w.device)] = idx
    return hash((n, w.view(-1)[idx].cpu().numpy().tobytes()))
def _slabs(w, pack):
    """in-place relayout of w[N,K] int8 <-> [N/16][K/32][dw=8][n=16][4] in slabs of 256 rows through a small shared scratch (no big alloc churn)."""
    N, K = w.shape; KS = K // 32; R = 256; _SGC.pop((w.data_ptr(), w.numel()), None)
    scr = _SCR.get(w.device)
    if scr is None: scr = _SCR[w.device] = torch.empty(R * 14336, dtype=torch.int8, device=w.device)
    for r0 in range(0, N, R):
        r1 = min(N, r0 + R); nb = (r1 - r0) // 16; n = nb * 16 * K; sl = w[r0:r1].view(-1); d = scr[:n]
        if pack: d.view(nb, KS, 8, 16, 4).copy_(sl.view(nb, 16, KS, 8, 4).permute(0, 2, 3, 1, 4))
        else: d.view(nb, 16, KS, 8, 4).copy_(sl.view(nb, KS, 8, 16, 4).permute(0, 3, 1, 2, 4))
        sl.copy_(d)
def _buf(name, nbytes, dev):
    b = _POOL.get(name)
    if b is None or b.numel() < nbytes: b = _POOL[name] = torch.empty(nbytes, dtype=torch.int8, device=dev)
    return b
def _gemm(L, qp, Ap, Wp, sa, sw, bias, out, M, N, K):
    assert L.xg_gemm(qp, Ap.data_ptr(), Wp.data_ptr(), sa.data_ptr(), sw.data_ptr(), bias.data_ptr(), out.data_ptr(), M, N, K) == 0
_ROWS0 = int(os.environ.get("INT8_ROWS", 4096)) // 32 * 32   # row chunk for ConvRot Hadamard + quant (bounds the transient copy)
_ROWS_CFG = os.environ.get("INT8_ROWS_CFG", "/data/xepiflow/int8_rows.cfg")   # optional runtime override (file with one integer), read per call -> A/B without restart
def _rows():
    try: return max(256, int(open(_ROWS_CFG).read().strip()) // 32 * 32)
    except Exception: return _ROWS0
ROWS = _ROWS0
_F1 = None; _F1D = {"m": None, "on": True}
def _f1dpas():
    cfg = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "f1dpas.cfg")
    try: m = os.stat(cfg).st_mtime_ns
    except FileNotFoundError: m = 0
    if m != _F1D["m"]: _F1D["m"] = m; _F1D["on"] = (open(cfg).read().strip() != "off") if m else True
    return _F1D["on"]
def f1_quant(x, nw, sc1, sh, midx, eps, dev):
    """F1 (XF1_LIB=/path/libf1.so): fused RMSNorm(weight nw) -> modulate (bf16 tables sc1/sh [R,K], int32 per-row index midx) -> Hadamard256 -> row int8 quant+pack, written into the shared
    A/sa pool buffers; returns (M, K). Follow with fused_linear(None, ..., preq=(M, K))."""
    global _F1
    if _F1 is None:
        import ctypes
        L = ctypes.CDLL(os.environ["XF1_LIB"]); L.f1_prep.argtypes = [ctypes.c_void_p] * 8 + [ctypes.c_int] * 3 + [ctypes.c_float]
        if hasattr(L, "f1_prep2"): L.f1_prep2.argtypes = [ctypes.c_void_p] * 9 + [ctypes.c_int] * 3 + [ctypes.c_float]
        _F1 = L
    M, K = x.shape; Mp = (M + 31) // 32 * 32; qp = torch.xpu.current_stream(dev).sycl_queue
    Ap = _buf("F1A", Mp * K, dev); sa = _buf("F1sa", Mp * 4, dev).view(torch.float32)
    if _f1dpas() and hasattr(_F1, "f1_prep2"):   # Hadamard on XMX (H16 x H16) inside F1
        assert _F1.f1_prep2(qp, x.data_ptr(), nw.data_ptr(), sc1.data_ptr(), sh.data_ptr(), midx.data_ptr(), Ap.data_ptr(), sa.data_ptr(), _get_hb(dev).data_ptr(), M, Mp, K, eps) == 0
    else: assert _F1.f1_prep(qp, x.data_ptr(), nw.data_ptr(), sc1.data_ptr(), sh.data_ptr(), midx.data_ptr(), Ap.data_ptr(), sa.data_ptr(), M, Mp, K, eps) == 0
    return M, K
def fused_linear(x2, weight, ws, bias, prep=lambda c: c, preq=None, row0=0):
    """returns bf16 [M,N] or None if this layer must use the reference path. preq=(M,K): activations already quantised+packed into the pool by f1_quant (x2 unused)."""
    L = _xg(); M, K = preq if preq is not None else x2.shape; N = weight.shape[0]; dev = weight.device
    sg = _sig(weight)
    if sg in _NOFUSE: return None
    Mp = (M + 31) // 32 * 32; qp = torch.xpu.current_stream(dev).sycl_queue
    sw = ws.expand(N).contiguous() if ws.numel() == 1 else ws.contiguous()
    b = bias.float().contiguous() if bias is not None else torch.zeros(N, dtype=torch.float32, device=dev)
    if preq is not None: Ap = _buf("F1A", 1, dev)[row0 * K:]; sa = _buf("F1sa", 1, dev).view(torch.float32)[row0:]   # rows [row0, row0+Mp) of the F1 pool (written by f1_quant)
    else: Ap = _buf("A", Mp * K, dev); sa = _buf("sa", Mp * 4, dev).view(torch.float32)
    ROWS = _rows()
    for r0 in (range(0, M, ROWS) if preq is None else ()):
        xc = prep(x2[r0:r0 + ROWS]).contiguous(); m = xc.shape[0]; mp = (m + 31) // 32 * 32
        assert L.xg_quant(qp, xc.data_ptr(), Ap.data_ptr() + r0 * K, sa.data_ptr() + r0 * 4, m, mp, K) == 0
    if sg not in _PACKED:   # first use of this (re)loaded layer: self-check around the in-place repack
        torch.xpu.synchronize(); _t1 = _t.perf_counter()
        R = 64 if Mp >= 64 else 32; KS = K // 32
        q = Ap[:R * K].view(R // 8, KS, 8, 8, 4).permute(0, 2, 1, 3, 4).reshape(R, K)
        ref = (torch._int_mm(q, weight.t()).float() * sa[:R, None] * sw[None, :] + b[None, :]).to(torch.bfloat16)
        _slabs(weight, True); sg2 = _sig(weight)
        o = torch.empty((R, N), dtype=torch.bfloat16, device=dev); _gemm(L, qp, Ap, weight, sa, sw, b, o, R, N, K)
        rf = ref.float(); of = o.float(); okr = torch.isfinite(rf).all(dim=1)   # rows whose reference is finite (non-finite input rows legitimately give NaN rows in both paths)
        nbad = int((~okr).sum().item())
        err = ((of[okr] - rf[okr]).norm() / rf[okr].norm()).item() if nbad < R else float("nan")
        if nbad: print(f"[xg] self-check N={N} K={K}: {nbad}/{R} reference rows non-finite (preq={preq is not None}); fused rows non-finite {int((~torch.isfinite(of).all(dim=1)).sum().item())}; finite-row err {err:.3g}", flush=True)
        if not err < 2e-3:
            _slabs(weight, False)
            if preq is None: _NOFUSE.add(sg)   # a failing F1-fed check says nothing about the layer itself (bad pre-quantised data) -> do not poison the layer
            print(f"[xg] WARNING layer N={N} K={K}: fused self-check failed (rel err {err:.3g}, preq={preq is not None}); reverted to reference path", flush=True); return None
        _PACKED.add(sg2); torch.xpu.synchronize(); FIRSTUSE["s"] += _t.perf_counter() - _t1; FIRSTUSE["n"] += 1
    out = torch.empty((Mp, N), dtype=torch.bfloat16, device=dev); _gemm(L, qp, Ap, weight, sa, sw, b, out, Mp, N, K)
    return out[:M] if Mp != M else out

W4_CFG = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "w4a4.cfg"); _w4 = {"m": None, "kinds": set()}
def _w4a4_kinds():
    """runtime file w4a4.cfg: comma list of layer kinds to run as EMULATED W4A4 (qkv,out,fc1,fc2); absent/empty = none"""
    try: m = os.stat(W4_CFG).st_mtime_ns
    except FileNotFoundError: m = 0
    if m != _w4["m"]: _w4["m"] = m; _w4["kinds"] = set(x for x in open(W4_CFG).read().replace(" ", "").split(",") if x) if m else set()
    return _w4["kinds"]
_KIND = {(21504, 5376): "qkv", (5376, 7168): "out", (28672, 5376): "fc1", (5376, 14336): "fc2"}
def w4a4_emulated(x, weight, weight_scale, bias, out_dtype, convrot, group, hmat=None):
    """QUALITY EMULATION of ConvRot W4A4 (upstream comfy_kitchen recipe: rotate, per-row signed int4 [-7,7] for activations and per-output-row for weights; weights are requantised
    from the int8 checkpoint). Fake-quant in bf16 matmul: correctness/quality test only, slow."""
    K = x.shape[-1]; x2 = x.reshape(-1, K); M = x2.shape[0]; N = weight.shape[0]
    h = hmat if hmat is not None else hadamard(group, x.device, x.dtype)
    xdq = torch.empty((M, K), dtype=torch.bfloat16, device=x.device)
    for r0 in range(0, M, 4096):
        xr = torch.matmul(x2[r0:r0 + 4096].reshape(-1, K // group, group), h).reshape(-1, K).float()
        sx = (xr.abs().amax(-1, keepdim=True) / 7).clamp_(min=1e-10); xdq[r0:r0 + 4096] = (torch.round(xr / sx).clamp_(-7, 7) * sx).to(torch.bfloat16)
    out = torch.empty((M, N), dtype=torch.bfloat16, device=x.device); ws = weight_scale.to(device=x.device, dtype=torch.float32).reshape(-1)
    for r0 in range(0, N, 1024):
        w = weight[r0:r0 + 1024].float() * (ws if ws.numel() == 1 else ws[r0:r0 + 1024, None]); sw = (w.abs().amax(-1, keepdim=True) / 7).clamp_(min=1e-10)
        out[:, r0:r0 + 1024] = xdq @ (torch.round(w / sw).clamp_(-7, 7) * sw).to(torch.bfloat16).t()
    if bias is not None: out = out + bias.to(out.dtype)
    return out.to(out_dtype).reshape(*x.shape[:-1], N)
_HQ = {"lib": None, "hb": None, "m": None, "on": True}
def _get_hb(dev):
    """H256 = A (x) A with A the 16x16 +-1/4 factor: [0,128) A as DPAS B operand (VNNI), [128,256) A row-major as A operand"""
    if _HQ["hb"] is None or _HQ["hb"].device != torch.device(dev):
        from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
        K = _build_hadamard(256, device="cpu", dtype=torch.float32); A = (K[:16, :16] / K[0, 0] * 0.25).to(torch.bfloat16)
        assert torch.allclose(torch.kron(A.float(), A.float()), K), "H256 is not H16 (x) H16"
        hb = torch.empty(256, dtype=torch.int32)
        hb[:128] = torch.stack([A[0::2], A[1::2]], dim=-1).contiguous().view(torch.int32).reshape(-1); hb[128:] = A.contiguous().view(torch.int32).reshape(-1)
        _HQ["hb"] = hb.to(dev)
    return _HQ["hb"]
def _hq_on(convrot, group, x2):
    """XHQ_LIB=/path/libf1.so: DPAS Hadamard+quant for the non-XG layers (out_proj, fc2); runtime switch file hq.cfg ('off' disables)"""
    lib = os.environ.get("XHQ_LIB")
    if not lib or not convrot or group != 256 or x2.dtype != torch.bfloat16 or not x2.is_contiguous() or x2.shape[1] % 256: return False
    cfg = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "hq.cfg")
    try: m = os.stat(cfg).st_mtime_ns
    except FileNotFoundError: m = 0
    if m != _HQ["m"]: _HQ["m"] = m; _HQ["on"] = (open(cfg).read().strip() != "off") if m else True
    if not _HQ["on"]: return False
    if _HQ["lib"] is None:
        import ctypes
        L = ctypes.CDLL(lib); L.hq2_prep.argtypes = [ctypes.c_void_p] * 5 + [ctypes.c_int] * 2; _HQ["lib"] = L
        _get_hb(x2.device)
    return True
def int8_swiglu_linear(g, weight, weight_scale, bias, out_dtype=torch.bfloat16):
    """fc2 with the swiglu fused into the HQ2 prologue (hq2s_prep: x = bf16(bf16(silu(gate)) * up) in registers, no K-wide swiglu tensor). g: [M, 2K] bf16 contiguous ([gate|up]).
    Returns None if this layer/shape/env cannot take the path (caller falls back to apply_input_act + linear). Runtime switch: file /data/xepiflow/hqs.off disables."""
    if os.path.exists(os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "hqs.off")) or g.dtype != torch.bfloat16 or not g.is_contiguous() or g.dim() != 2 or weight.dtype != torch.int8 or not weight.is_contiguous() or out_dtype != torch.bfloat16: return None
    K = g.shape[1] // 2
    if K % 256 or weight.shape[1] != K or not _hq_on(True, 256, g[:1, :K]): return None
    if not hasattr(_HQ["lib"], "hq2s_prep"): return None
    if _xg() and _sig(weight) in _PACKED: return None
    L = _HQ["lib"]
    if "s_ok" not in _HQ: L.hq2s_prep.argtypes = [ctypes.c_void_p] * 5 + [ctypes.c_int] * 2; _HQ["s_ok"] = True
    M = g.shape[0]; N = weight.shape[0]; dev = g.device; ws = weight_scale.to(device=dev, dtype=torch.float32).reshape(-1)
    out = torch.empty((M, N), dtype=out_dtype, device=dev); wt = weight.t(); b = bias if bias is not None else ws
    rows = min(max(256, (CHUNK_BYTES // (N * 4)) // 256 * 256), max(256, _rows()))
    for r0 in range(0, M, rows):
        gs = g[r0:r0 + rows]; m = gs.shape[0]
        q = torch.empty((m, K), dtype=torch.int8, device=dev); sc = torch.empty(m, dtype=torch.float32, device=dev)
        assert L.hq2s_prep(torch.xpu.current_stream(dev).sycl_queue, gs.data_ptr(), q.data_ptr(), sc.data_ptr(), _HQ["hb"].data_ptr(), m, K) == 0
        acc = torch._int_mm(q, wt)
        _epilogue[(m,)](acc, sc, ws, b, out[r0:r0 + rows], N, HAS_B=bias is not None, W_PER_CH=ws.numel() > 1, BLOCK=2048)
    return out
def _int8_linear_fast_impl(x, weight, weight_scale, bias, out_dtype, convrot, group, hmat=None, cache_wt=True):
    shp = x.shape; K = shp[-1]; x2 = x.reshape(-1, K)
    if convrot and _KIND.get((weight.shape[0], K)) in _w4a4_kinds(): return w4a4_emulated(x, weight, weight_scale, bias, out_dtype, convrot, group, hmat)
    if _T: torch.xpu.synchronize(); t0 = _t.perf_counter()
    if convrot:
        h = hmat if hmat is not None else hadamard(group, x.device, x.dtype)
        prep = lambda c: torch.matmul(c.reshape(-1, K // group, group), h).reshape(-1, K)
    else: prep = lambda c: c
    if _T: t0 = _tk('had', t0)
    if _xg() and weight.shape[0] >= FUSE_MIN_N and out_dtype == torch.bfloat16 and x.dtype == torch.bfloat16 and weight.dtype == torch.int8 and weight.is_contiguous() and K % 256 == 0 and weight.shape[0] % 64 == 0:
        r = None
        if _xg_on(): r = fused_linear(x2, weight, weight_scale.to(device=x.device, dtype=torch.float32).reshape(-1), bias, prep)
        else:
            sg = _sig(weight)
            if sg in _PACKED: _slabs(weight, False); _PACKED.discard(sg)
        if r is not None:
            if _T: _tk('mm', t0)
            return r.reshape(*shp[:-1], r.shape[-1])
    M = x2.shape[0]; N = weight.shape[0]
    ws = weight_scale.to(device=x.device, dtype=torch.float32).reshape(-1)
    out = torch.empty((M, N), dtype=out_dtype, device=x.device)
    wt = weight.t()  # transposed view: no copy, no extra VRAM
    rows = min(max(256, (CHUNK_BYTES // (N * 4)) // 256 * 256), max(256, _rows()))  # cap the int32 accumulator and the Hadamard copy
    b = bias if bias is not None else ws
    hq = _hq_on(convrot, group, x2)
    for r0 in range(0, M, rows):
        if hq:   # Hadamard(H16 x H16 on DPAS) + row quant in one kernel, row-major int8 for torch._int_mm
            xs = x2[r0:r0 + rows]; m = xs.shape[0]
            q = torch.empty((m, K), dtype=torch.int8, device=x.device); s = torch.empty(m, dtype=torch.float32, device=x.device)
            assert _HQ["lib"].hq2_prep(torch.xpu.current_stream(x.device).sycl_queue, xs.data_ptr(), q.data_ptr(), s.data_ptr(), _HQ["hb"].data_ptr(), m, K) == 0
        else:
            xc = prep(x2[r0:r0 + rows]).contiguous(); m = xc.shape[0]
            q = torch.empty((m, K), dtype=torch.int8, device=x.device); s = torch.empty(m, dtype=torch.float32, device=x.device)
            _quant_rows[(m,)](xc, q, s, K, BLOCK=2048)
        if _T: t0 = _tk('quant', t0)
        acc = torch._int_mm(q, wt)
        if _T: t0 = _tk('mm', t0); _acc['ops'] += 2. * m * N * K
        _epilogue[(m,)](acc, s, ws, b, out[r0:r0 + rows], N, HAS_B=bias is not None, W_PER_CH=ws.numel() > 1, BLOCK=2048)
        if _T: t0 = _tk('epi', t0)
    if _T:
        _acc['n'] += 1
        if _acc['n'] % 77 == 0: open('/data/xepiflow/int8_time.txt', 'a').write(_j.dumps(_acc) + '\n')
    return out.reshape(*shp[:-1], N)

import membreak as _mb
_ACT = os.environ.get("ACT_CAPTURE") == "1"; _ACT_CNT = {}; _ACT_DONE = set()
_ACT_BLK = (2, 25, 47); _ACT_NAME = {"qkv": "attn.qkv_proj", "out": "attn.out_proj", "fc1": "mlp.fc1", "fc2": "mlp.fc2"}
def _act_capture(x, weight):
    """ACT_CAPTURE=1: save 2048 random rows of the input of blocks {2,25,47} x {qkv,out,fc1,fc2} (first forward pass only) to /data/xepiflow/acts/blocks.<i>.<name>.pt"""
    kind = _KIND.get((weight.shape[0], x.shape[-1]))
    if kind is None or len(_ACT_DONE) >= 12: return
    c = _ACT_CNT.get(kind, 0); _ACT_CNT[kind] = c + 1
    M = x.numel() // x.shape[-1]; per = 1 if kind in ("qkv", "out") else -(-15491 // max(1, _rows() if kind == "fc2" else 4096))
    nch = 4 if kind in ("fc1", "fc2") else 1          # MLP row chunks of 4096 -> 4 calls per block; take the 2nd chunk (steady rows)
    blk, ch = divmod(c, nch)
    if blk in _ACT_BLK and ch == (1 if nch > 1 else 0) and (kind, blk) not in _ACT_DONE:
        g = torch.Generator().manual_seed(7); idx = torch.randperm(M, generator=g)[:2048].to(x.device)
        d = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "acts"); os.makedirs(d, exist_ok=True)
        torch.save(x.reshape(M, -1)[idx].detach().cpu(), f"{d}/blocks.{blk}.{_ACT_NAME[kind]}.pt"); _ACT_DONE.add((kind, blk))
def int8_linear_fast(x, weight, weight_scale, bias, out_dtype, convrot, group, hmat=None, cache_wt=True):
    if _ACT: _act_capture(x, weight)
    if not _mb.ON: return _int8_linear_fast_impl(x, weight, weight_scale, bias, out_dtype, convrot, group, hmat, cache_wt)
    return _mb.track(f"linear N={weight.shape[0]} K={x.shape[-1]} M={x.numel() // x.shape[-1]}", _int8_linear_fast_impl, x, weight, weight_scale, bias, out_dtype, convrot, group, hmat, cache_wt)
