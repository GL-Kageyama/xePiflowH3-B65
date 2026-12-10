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
def xfa_attention(q, k, v, G=2, NB=4):
    """q,k,v: bf16 [S, H, 128] views (row stride may be larger than H*128, head dim contiguous). Returns bf16 [S, H*128]."""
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
