"""FAT-native sparse micro-benchmark with a FIXED pseudo-random KV-block mask (performance bound only, NOT a quality configuration).
usage: fat_sp_bench.py NB RUN   env FATSP_LIB. For keep% in 100,75,50,25: mask-list generation, attention, pack, and pack+mask+attn (5-call loops, 2 repeats) + a 60-call sustained mean/last20.
Cards: ZE_AFFINITY_MASK=1 (card1 0000:08:00.0, 120 W) via flock /tmp/b60_gpu1.lock."""
import sys, os, time, ctypes, math, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
from xfa_guard import mk
NB = int(sys.argv[1]); RUN = int(sys.argv[2]); dev = "xpu"; F = "/data/xepiflow/qkv/s0_b10.pt"
lib = ctypes.CDLL(os.environ["FATSP_LIB"]); P = ctypes.c_void_p; I = ctypes.c_int
lib.xfat_pack.argtypes = [P] * 4 + [ctypes.c_long, I, I, I] + [P] * 6 + [ctypes.c_float]
lib.xfat_attn_sp.argtypes = [P] * 8 + [I] * 3 + [P, P, I]; lib.xfat_mklist.argtypes = [P, P, P, I, I, I, I, I]
d = torch.load(F, map_location="cpu"); q, k, v = [d[x][0].transpose(0, 1).contiguous().to(dev) for x in ("q", "k", "v")]
S, H, Dd = q.shape; Lp = (S + 31) // 32 * 32; n = H * Lp * Dd; nkb = Lp // 16; QGS = 8; NQG = (nkb + QGS - 1) // QGS; maxl = nkb
w = dict(QB=mk((n // 4,), torch.int32, dev), KA=mk((n // 4,), torch.int32, dev), VT=mk((n // 2,), torch.int32, dev), sq=mk((H * Lp,), torch.float32, dev), sk=mk((H * Lp,), torch.float32, dev), bk=mk((Lp,), torch.float32, dev), O=mk((Lp, H * Dd), torch.bfloat16, dev),
         LST=mk((H * NQG * maxl,), torch.int32, dev), CNT=mk((H * NQG,), torch.int32, dev))
qp = torch.xpu.current_stream(q.device).sycl_queue; p = lambda k_: w[k_].data_ptr(); mul = (1.0 / math.sqrt(Dd)) * 1.4426950408889634
def pack(): lib.xfat_pack(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, p("QB"), p("KA"), p("VT"), p("sq"), p("sk"), p("bk"), mul)
def mask(pct): lib.xfat_mklist(qp, p("LST"), p("CNT"), H, Lp, pct, RUN, maxl)
def attn(): lib.xfat_attn_sp(qp, p("QB"), p("KA"), p("VT"), p("sq"), p("sk"), p("bk"), p("O"), H, Lp, NB, p("LST"), p("CNT"), maxl)
def T(f, n=5):
    torch.xpu.synchronize(); t = time.time()
    for _ in range(n): f()
    torch.xpu.synchronize(); return (time.time() - t) / n * 1000
pack(); mask(100); attn(); torch.xpu.synchronize(); o100 = w["O"][:S].clone(); torch.save(o100.cpu(), "/tmp/fatsp_out100.pt")
print(f"NB={NB} run={RUN} S={S} H={H} nkb={nkb} NQG={NQG}  finite {bool(torch.isfinite(o100.float()).all())}")
for pct in (100, 75, 50, 25):
    mask(pct); torch.xpu.synchronize(); kept = w["CNT"].float().mean().item() / nkb * 100
    r = []
    for rep in range(2):
        tm = T(lambda: mask(pct)); ta = T(attn); tp = T(pack); tt = T(lambda: (pack(), mask(pct), attn()))
        r.append((tm, ta, tp, tt))
    ts = []
    for _ in range(60):
        t0 = time.time(); pack(); mask(pct); attn(); torch.xpu.synchronize(); ts.append((time.time() - t0) * 1000)
    print(f"keep {pct:3d}% (actual {kept:5.1f}%): " + " | ".join(f"mask {a:.2f} attn {b:.2f} pack {c:.2f} total {d:.2f}" for a, b, c, d in r) + f" | sustained mean {sum(ts)/60:.1f} last20 {sum(ts[-20:])/20:.1f} ms")
