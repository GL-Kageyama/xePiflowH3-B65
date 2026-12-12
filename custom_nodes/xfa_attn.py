import os
"""PyTorch bridge to the hand-written Xe2 ESIMD INT8-QK / bf16-PV flash attention (xfa/libxfa.so).
Shares torch's current XPU SYCL queue so ordering with other torch kernels is automatic."""
import ctypes, os, math, torch, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xfa_guard import mk
_lib = None
def _L():
    global _lib
    if _lib is None:
        _lib = ctypes.CDLL(os.environ.get("XFA_LIB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "xfa", "libxfa.so")))
        _lib.xfa_pack.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_long, ctypes.c_int, ctypes.c_int, ctypes.c_int] + [ctypes.c_void_p] * 6 + [ctypes.c_float]
        _lib.xfa_attn.argtypes = [ctypes.c_void_p] * 7 + [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
        _lib.xfa_pack8.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_long, ctypes.c_int, ctypes.c_int, ctypes.c_int] + [ctypes.c_void_p] * 8 + [ctypes.c_float]
        _lib.xfa_attn8.argtypes = [ctypes.c_void_p] * 8 + [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    return _lib
_ws = {}
_fat = None
def _FAT():
    """transposed-score kernel (xfa/fat_lib.cpp), enabled only when env XFAT_LIB names the library; NB from XFAT_NB (default 12)."""
    global _fat
    if _fat is None:
        _fat = ctypes.CDLL(os.environ["XFAT_LIB"]); P = ctypes.c_void_p
        _fat.xfat_pack.argtypes = [P] * 4 + [ctypes.c_long, ctypes.c_int, ctypes.c_int, ctypes.c_int] + [P] * 6 + [ctypes.c_float]
        _fat.xfat_attn.argtypes = [P] * 8 + [ctypes.c_int] * 3
    return _fat
def xfa_attention_T(q, k, v):
    S, H, D = q.shape; assert D == 128 and q.stride(2) == 1 and q.stride(1) == 128 and q.stride(0) == k.stride(0) == v.stride(0)
    _A = int(os.environ.get("XFA_LP_ALIGN", 16)); Lp = (S + _A - 1) // _A * _A
    key = (q.device.index, H, Lp)    # same workspace layout sizes as the FAI2 path (QB/KA/VT use the Q8/K8/V buffers)
    if key not in _ws:
        dev = q.device; n = H * Lp * D
        _ws[key] = dict(Q8=mk((n // 4,), torch.int32, dev), K8=mk((n // 4,), torch.int32, dev),
                        V=mk((n // 2,), torch.int32, dev), sq=mk((H * Lp,), torch.float32, dev),
                        sk=mk((H * Lp,), torch.float32, dev), bk=mk((Lp,), torch.float32, dev),
                        O=mk((Lp, H * D,), torch.bfloat16, dev))
    w = _ws[key]; qp = torch.xpu.current_stream(q.device).sycl_queue; L = _FAT()
    L.xfat_pack(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, w["Q8"].data_ptr(), w["K8"].data_ptr(), w["V"].data_ptr(),
                w["sq"].data_ptr(), w["sk"].data_ptr(), w["bk"].data_ptr(), (1.0 / math.sqrt(D)) * 1.4426950408889634)
    L.xfat_attn(qp, w["Q8"].data_ptr(), w["K8"].data_ptr(), w["V"].data_ptr(), w["sq"].data_ptr(), w["sk"].data_ptr(), w["bk"].data_ptr(), w["O"].data_ptr(), H, Lp, int(os.environ.get("XFAT_NB", 12)))
    return w["O"][:S]
def xfa_attention(q, k, v, G=2, NB=4):
    """q,k,v: bf16 [S, H, 128] views (row stride may be larger than H*128, head dim contiguous). Returns bf16 [S, H*128]."""
    if os.environ.get("XFAT_LIB"): return xfa_attention_T(q, k, v)
    S, H, D = q.shape; assert D == 128 and q.stride(2) == 1 and q.stride(1) == 128 and q.stride(0) == k.stride(0) == v.stride(0)
    _A = int(os.environ.get("XFA_LP_ALIGN", 16)); Lp = (S + _A - 1) // _A * _A   # SB64 builds need 64
    key = (q.device.index, H, Lp)
    if key not in _ws:
        dev = q.device; n = H * Lp * D
        _ws[key] = dict(Q8=mk((n // 4,), torch.int32, dev), K8=mk((n // 4,), torch.int32, dev),
                        V=mk((n // 2,), torch.int32, dev), sq=mk((H * Lp,), torch.float32, dev),
                        sk=mk((H * Lp,), torch.float32, dev), bk=mk((Lp,), torch.float32, dev),
                        O=mk((Lp, H * D,), torch.bfloat16, dev))
    w = _ws[key]; qp = torch.xpu.current_stream(q.device).sycl_queue; L = _L()
    L.xfa_pack(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, w["Q8"].data_ptr(), w["K8"].data_ptr(), w["V"].data_ptr(),
               w["sq"].data_ptr(), w["sk"].data_ptr(), w["bk"].data_ptr(), (1.0 / math.sqrt(D)) * 1.4426950408889634)
    L.xfa_attn(qp, w["Q8"].data_ptr(), w["K8"].data_ptr(), w["V"].data_ptr(), w["sq"].data_ptr(), w["sk"].data_ptr(), w["bk"].data_ptr(), w["O"].data_ptr(), H, Lp, G, NB)
    return w["O"][:S]

def xfa_attention8(q, k, v, G=2, NB=4):
    """Fully INT8 (QK s8, PV u8xs8, V per-(head,dim) dynamic absmax scale). Same I/O as xfa_attention."""
    S, H, D = q.shape; assert D == 128 and q.stride(2) == 1 and q.stride(1) == 128 and q.stride(0) == k.stride(0) == v.stride(0)
    Lp = (S + 31) // 32 * 32
    key = ("j", q.device.index, H, Lp)
    if key not in _ws:
        dev = q.device; n = H * Lp * D
        _ws[key] = dict(Q8=mk((n // 4,), torch.int32, dev), K8=mk((n // 4,), torch.int32, dev),
                        V8=mk((n // 4,), torch.int32, dev), sq=mk((H * Lp,), torch.float32, dev),
                        sk=mk((H * Lp,), torch.float32, dev), bk=mk((Lp,), torch.float32, dev),
                        sv=mk((H * D,), torch.float32, dev), am=mk((H * D,), torch.float32, dev),
                        O=mk((Lp, H * D,), torch.bfloat16, dev))
    w = _ws[key]; qp = torch.xpu.current_stream(q.device).sycl_queue; L = _L(); P = lambda n: w[n].data_ptr()
    L.xfa_pack8(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, P("Q8"), P("K8"), P("V8"), P("sq"), P("sk"), P("sv"), P("bk"), P("am"), (1.0 / math.sqrt(D)) * 1.4426950408889634)
    L.xfa_attn8(qp, P("Q8"), P("K8"), P("V8"), P("sq"), P("sk"), P("sv"), P("bk"), P("O"), H, Lp, G, NB)
    return w["O"][:S]

def xfa_attentionv(q, k, v, G=2, NB=4):
    """QK int8 + V int8 (per-token scale, loaded int8, converted to fp16 in GRF) + fp16 PV. Needs XFA_LIB with xfa_packv/xfa_attnv."""
    S, H, D = q.shape; assert D == 128 and q.stride(2) == 1 and q.stride(1) == 128 and q.stride(0) == k.stride(0) == v.stride(0)
    Lp = (S + 15) // 16 * 16
    key = ("v", q.device.index, H, Lp)
    L = _L()
    if not getattr(L, "_vset", False):
        L.xfa_packv.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_long, ctypes.c_int, ctypes.c_int, ctypes.c_int] + [ctypes.c_void_p] * 7 + [ctypes.c_float]
        L.xfa_attnv.argtypes = [ctypes.c_void_p] * 9 + [ctypes.c_int] * 4; L._vset = True
    if key not in _ws:
        dev = q.device; n = H * Lp * D
        _ws[key] = dict(Q8=mk((n // 4,), torch.int32, dev), K8=mk((n // 4,), torch.int32, dev), V8=mk((n // 4,), torch.int32, dev),
                        sq=mk((H * Lp,), torch.float32, dev), sk=mk((H * Lp,), torch.float32, dev), sv=mk((H * Lp,), torch.float32, dev),
                        bk=mk((Lp,), torch.float32, dev), O=mk((Lp, H * D,), torch.bfloat16, dev))
    w = _ws[key]; qp = torch.xpu.current_stream(q.device).sycl_queue; P = lambda n: w[n].data_ptr()
    L.xfa_packv(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, P("Q8"), P("K8"), P("V8"), P("sq"), P("sk"), P("sv"), P("bk"), (1.0 / math.sqrt(D)) * 1.4426950408889634)
    L.xfa_attnv(qp, P("Q8"), P("K8"), P("V8"), P("sq"), P("sk"), P("sv"), P("bk"), P("O"), H, Lp, G, NB)
    return w["O"][:S]

def xfa_attentionv2(q, k, v, G=2, NB=4):
    """FAV2: 32-key blocks, V int8 (biased, per-token scale folded into P), int8->fp16 by AND/OR, fp16 PV."""
    S, H, D = q.shape; assert D == 128 and q.stride(2) == 1 and q.stride(1) == 128 and q.stride(0) == k.stride(0) == v.stride(0)
    Lp = (S + 31) // 32 * 32
    key = ("v2", q.device.index, H, Lp); L = _L()
    if not getattr(L, "_v2set", False):
        L.xfa_packv2.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_long, ctypes.c_int, ctypes.c_int, ctypes.c_int] + [ctypes.c_void_p] * 7 + [ctypes.c_float]
        L.xfa_attnv2.argtypes = [ctypes.c_void_p] * 9 + [ctypes.c_int] * 4; L._v2set = True
    if key not in _ws:
        dev = q.device; n = H * Lp * D
        _ws[key] = dict(Q8=mk((n // 4,), torch.int32, dev), K8=mk((n // 4,), torch.int32, dev), V8=mk((n // 4,), torch.int32, dev),
                        sq=mk((H * Lp,), torch.float32, dev), sk=mk((H * Lp,), torch.float32, dev), sv=mk((H * Lp,), torch.float32, dev),
                        bk=mk((Lp,), torch.float32, dev), O=mk((Lp, H * D,), torch.bfloat16, dev))
    w = _ws[key]; qp = torch.xpu.current_stream(q.device).sycl_queue; P = lambda n: w[n].data_ptr()
    L.xfa_packv2(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, P("Q8"), P("K8"), P("V8"), P("sq"), P("sk"), P("sv"), P("bk"), (1.0 / math.sqrt(D)) * 1.4426950408889634)
    L.xfa_attnv2(qp, P("Q8"), P("K8"), P("V8"), P("sq"), P("sk"), P("sv"), P("bk"), P("O"), H, Lp, G, NB)
    return w["O"][:S]

def xfa_attentionv3(q, k, v, G=2, NB=4):
    """FAV2 built with -DVCH: V int8 per-channel scale (epilogue), biased u8 -> fp16 via AND/OR, fp16 PV, correction 1152*l."""
    S, H, D = q.shape; assert D == 128 and q.stride(2) == 1 and q.stride(1) == 128 and q.stride(0) == k.stride(0) == v.stride(0)
    Lp = (S + 31) // 32 * 32
    key = ("v3", q.device.index, H, Lp); L = _L()
    if not getattr(L, "_v3set", False):
        L.xfa_packv3.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_long, ctypes.c_int, ctypes.c_int, ctypes.c_int] + [ctypes.c_void_p] * 8 + [ctypes.c_float]
        L.xfa_attnv2.argtypes = [ctypes.c_void_p] * 9 + [ctypes.c_int] * 4; L._v3set = True
    if key not in _ws:
        dev = q.device; n = H * Lp * D
        _ws[key] = dict(Q8=mk((n // 4,), torch.int32, dev), K8=mk((n // 4,), torch.int32, dev), V8=mk((n // 4,), torch.int32, dev),
                        sq=mk((H * Lp,), torch.float32, dev), sk=mk((H * Lp,), torch.float32, dev), sv=mk((H * D,), torch.float32, dev), am=mk((H * D,), torch.float32, dev),
                        bk=mk((Lp,), torch.float32, dev), O=mk((Lp, H * D,), torch.bfloat16, dev))
    w = _ws[key]; qp = torch.xpu.current_stream(q.device).sycl_queue; P = lambda n: w[n].data_ptr()
    L.xfa_packv3(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, P("Q8"), P("K8"), P("V8"), P("sq"), P("sk"), P("sv"), P("bk"), P("am"), (1.0 / math.sqrt(D)) * 1.4426950408889634)
    L.xfa_attnv2(qp, P("Q8"), P("K8"), P("V8"), P("sq"), P("sk"), P("sv"), P("bk"), P("O"), H, Lp, G, NB)
    return w["O"][:S]
