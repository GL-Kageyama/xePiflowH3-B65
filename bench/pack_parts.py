"""card1 kernel-only: time pack_qb / pack_ka / pack_vt separately via the profiler-free sync loop. Uses xfat_pack with SYCL_PI trace? -> instead time the three by calling xfat_pack variants if exported."""
import sys, os, time, ctypes, math, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
from xfa_guard import mk
lib = ctypes.CDLL(sys.argv[1]); P = ctypes.c_void_p; I = ctypes.c_int; dev = "xpu"
d = torch.load("/data/xepiflow/qkv/s0_b10.pt", map_location="cpu"); q, k, v = [d[x][0].transpose(0, 1).contiguous().to(dev) for x in ("q", "k", "v")]
S, H, Dd = q.shape; Lp = (S + 31) // 32 * 32; n = H * Lp * Dd
w = dict(QB=mk((n // 4,), torch.int32, dev), KA=mk((n // 4,), torch.int32, dev), VT=mk((n // 2,), torch.int32, dev), sq=mk((H * Lp,), torch.float32, dev), sk=mk((H * Lp,), torch.float32, dev), bk=mk((Lp,), torch.float32, dev))
qp = torch.xpu.current_stream(q.device).sycl_queue; p = lambda k_: w[k_].data_ptr(); mul = 1.0 / math.sqrt(128) * 1.4426950408889634
for nm in ("xfat_pack", "xfat_pack_qb", "xfat_pack_ka", "xfat_pack_vt"):
    if not hasattr(lib, nm): print("missing", nm); continue
    f = getattr(lib, nm)
    if nm == "xfat_pack": f.argtypes = [P] * 4 + [ctypes.c_long, I, I, I] + [P] * 6 + [ctypes.c_float]; call = lambda: f(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, p("QB"), p("KA"), p("VT"), p("sq"), p("sk"), p("bk"), mul)
    elif nm == "xfat_pack_qb": f.argtypes = [P, P, ctypes.c_long, I, I, I, P, P, ctypes.c_float]; call = lambda: f(qp, q.data_ptr(), q.stride(0), H, S, Lp, p("QB"), p("sq"), mul)
    elif nm == "xfat_pack_ka": f.argtypes = [P, P, ctypes.c_long, I, I, I, P, P, P]; call = lambda: f(qp, k.data_ptr(), k.stride(0), H, S, Lp, p("KA"), p("sk"), p("bk"))
    else: f.argtypes = [P, P, ctypes.c_long, I, I, I, P]; call = lambda: f(qp, v.data_ptr(), v.stride(0), H, S, Lp, p("VT"))
    call(); torch.xpu.synchronize(); t = time.time()
    for _ in range(10): call()
    torch.xpu.synchronize(); print(f"{nm}: {(time.time()-t)/10*1000:.3f} ms")
if len(sys.argv) > 2:   # compare all pack outputs with a saved reference (first run: save)
    torch.xpu.synchronize(); cur = {k_: w[k_].cpu() for k_ in ("QB", "KA", "VT", "sq", "sk", "bk")}
    if sys.argv[2] == "save": torch.save(cur, "/tmp/pack_ref.pt"); print("saved")
    else:
        ref = torch.load("/tmp/pack_ref.pt"); print("identical to reference:", {k_: bool((cur[k_] == ref[k_]).all()) for k_ in cur})
