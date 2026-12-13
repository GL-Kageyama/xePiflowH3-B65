"""sustained timing (pack+attention, N back-to-back calls) for engine fai2 (XFA_LIB, xfa_attn.xfa_attention) or fat (FAT_LIB, NB). Samples card1 act_freq (MHz) and package power (energy1 delta / time) during the run.
usage: sust_worker.py fai2 N | fat NB N     prints first5/last20 per-call ms, mean act_freq of the last half, avg power W, total s; saves output of call 1 to /tmp/out_<engine>.pt"""
import sys, os, time, ctypes, math, glob, threading, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
from xfa_guard import mk
eng = sys.argv[1]; dev = "xpu"; F = "/data/xepiflow/qkv/s0_b10.pt"
d = torch.load(F, map_location="cpu"); q, k, v = [d[x][0].transpose(0, 1).contiguous().to(dev) for x in ("q", "k", "v")]; S, H, Dd = q.shape
if eng == "fai2":
    import xfa_attn as X; N = int(sys.argv[2]); run = lambda: X.xfa_attention(q, k, v, 2, 4)
else:
    NB = int(sys.argv[2]); N = int(sys.argv[3]); lib = ctypes.CDLL(os.environ["FAT_LIB"]); P = ctypes.c_void_p
    lib.xfat_pack.argtypes = [P] * 4 + [ctypes.c_long, ctypes.c_int, ctypes.c_int, ctypes.c_int] + [P] * 6 + [ctypes.c_float]; lib.xfat_attn.argtypes = [P] * 8 + [ctypes.c_int] * 3
    Lp = (S + 31) // 32 * 32; n = H * Lp * Dd
    w = dict(QB=mk((n // 4,), torch.int32, dev), KA=mk((n // 4,), torch.int32, dev), VT=mk((n // 2,), torch.int32, dev), sq=mk((H * Lp,), torch.float32, dev), sk=mk((H * Lp,), torch.float32, dev), bk=mk((Lp,), torch.float32, dev), O=mk((Lp, H * Dd), torch.bfloat16, dev))
    qp = torch.xpu.current_stream(q.device).sycl_queue; p = lambda k_: w[k_].data_ptr(); mul = (1.0 / math.sqrt(Dd)) * 1.4426950408889634
    def run():
        lib.xfat_pack(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, p("QB"), p("KA"), p("VT"), p("sq"), p("sk"), p("bk"), mul)
        lib.xfat_attn(qp, p("QB"), p("KA"), p("VT"), p("sq"), p("sk"), p("bk"), p("O"), H, Lp, NB); return w["O"][:S]
base = "/sys/class/drm/card1/device"; hw = glob.glob(base + "/hwmon/*")[0]; rd = lambda f: int(open(f).read())
o = run().clone(); torch.xpu.synchronize(); torch.save(o.cpu(), f"/tmp/out_{os.environ.get('OUTTAG', eng)}.pt")
for _ in range(3): run()
torch.xpu.synchronize(); fr = []; stop = False
def samp():
    while not stop: fr.append((time.time(), rd(base + "/tile0/gt0/freq0/act_freq"))); time.sleep(0.05)
th = threading.Thread(target=samp); th.start(); e0 = rd(hw + "/energy1_input"); t0 = time.time(); ts = []
for _ in range(N):
    t = time.time(); run(); torch.xpu.synchronize(); ts.append((time.time() - t) * 1000)
e1 = rd(hw + "/energy1_input"); t1 = time.time(); stop = True; th.join()
half = t0 + (t1 - t0) / 2; f2 = [f for tt, f in fr if tt >= half]
print(f"{eng} first5 {sum(ts[:5])/5:.1f} ms last20 {sum(ts[-20:])/20:.1f} ms mean {sum(ts)/N:.1f} | act_freq(2nd half) {sum(f2)/max(1,len(f2)):.0f} MHz | pkg power {(e1-e0)/1e6/(t1-t0):.1f} W (energy1) | cap {rd(hw+'/power1_cap')/1e6:.0f} W | total {t1-t0:.1f} s")
