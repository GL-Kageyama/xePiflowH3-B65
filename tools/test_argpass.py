"""CPU-only: does the Python binding hand the C function exactly the values Python sent? Uses the PRODUCTION `_xg()` of int8fast.py (before-fix = git c0acebc~1, after-fix = working tree) against a recording stub.
Each call is checked on its own (sent tuple vs received tuple, same call, same run). usage: python3 tools/test_argpass.py"""
import os, sys, ctypes, importlib.util
here = os.path.dirname(os.path.abspath(__file__)); STUB = f"{here}/stub/libxg_stub.so"; os.environ["XG_LIB"] = STUB
def load(path, name):
    """take the production `_xg()` function text verbatim from the file (importing the whole module needs torch/triton and would touch the XPU stack; this test must not)"""
    src = open(path).read(); a = src.index("def _xg():"); b = src.index("    return _XG", a) + len("    return _XG")
    ns = {"os": os, "_XG": None}; exec(src[a:b], ns); return type("M", (), {"_xg": staticmethod(ns["_xg"]), "ns": ns})
S = ctypes.CDLL(STUB); S.stub_get.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32)]
def recv(fn):
    p = (ctypes.c_uint64 * 7)(); i = (ctypes.c_int32 * 3)(); n = ctypes.c_int32(); S.stub_get(fn, p, i, n); return list(p), list(i), n.value
PTRS = {"low (<2^31)": 0x00001000, "bit31 set": 0x80001230, "52-bit host-like": 0x7177FA93E7A0, "xpu-like 0xff00..": 0xFF00_0000_0123_4560, "all high bits": 0xFFFF_8000_DEAD_BEC0}
FN = {"xg_quant": (1, 4), "xg_quant4": (2, 4), "xg_gemm": (0, 7)}
allok = True
for label, path in (("BEFORE fix (git c0acebc~1)", f"{here}/stub/int8fast_before.py"), ("AFTER fix (working tree)", f"{here}/stub/int8fast_after.py")):
    m = load(path, "i8_" + label[:5].strip()); L = m._xg(); print(f"\n=== {label}: argtypes xg_quant4 = {getattr(L.xg_quant4, 'argtypes', None)}")
    for pl, pv in PTRS.items():
        for fname, (fi, npt) in FN.items():
            S.stub_reset(); ptrs = [pv + 0x10 * k for k in range(npt)]; ints = [15491, 15520, 5376] if fname != "xg_gemm" else [15520, 21504, 2688]
            try: getattr(L, fname)(*ptrs, *ints)
            except Exception as e: print(f"  {fname:10s} {pl:18s}: python raised {type(e).__name__}: {e}"); continue
            rp, ri, n = recv(fi); sent_p = ptrs; got_p = rp[:npt]; ok = (got_p == sent_p) and (ri == ints) and n == 1; allok &= ok if "AFTER" in label else True
            if not ok or fname == "xg_quant4":
                print(f"  {fname:10s} {pl:18s}: sent ptrs {[hex(x) for x in sent_p][:4]}  recv {[hex(x) for x in got_p][:4]} | sent ints {ints} recv {ri} | {'MATCH' if ok else 'MISMATCH'}"
                      + ("" if ok else f" | per-arg: " + ",".join("=" if a == b else ("lo32-of-sent" if (a & 0xFFFFFFFF) == b else ("sext-lo32" if ((a & 0xFFFFFFFF) | (0xFFFFFFFF00000000 if a & 0x80000000 else 0)) == b else "OTHER")) for a, b in zip(sent_p, got_p))))
            else: print(f"  {fname:10s} {pl:18s}: MATCH")
print("\nAFTER-fix all calls match:", allok); sys.exit(0 if allok else 1)
