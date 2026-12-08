"""GEMM under model-like conditions: distinct weights in sequence (40 blocks), optional SDPA / elementwise kernels between the GEMMs,
with GPU clock + power sampled from sysfs (card index given by CARD, must match the xpu device used)."""
import os, sys, time, glob, threading, torch, torch.nn.functional as F
dev = "xpu"; M = 15491; NB = 40; CARD = os.environ.get("CARD", "0")
base = f"/sys/class/drm/card{CARD}/device"; hw = glob.glob(base + "/hwmon/hwmon*")[0]
class Mon(threading.Thread):
    def __init__(s): super().__init__(daemon=True); s.f = []; s.p = []; s.run_ = True
    def run(s):
        e0 = int(open(hw + "/energy1_input").read()); t0 = time.time()
        while s.run_:
            time.sleep(0.2); e1 = int(open(hw + "/energy1_input").read()); t1 = time.time()
            s.f.append(int(open(base + "/tile0/gt0/freq0/act_freq").read())); s.p.append((e1 - e0) / 1e6 / (t1 - t0)); e0, t0 = e1, t1
def run(label, fn):
    fn(); torch.xpu.synchronize(); m = Mon(); m.start(); t0 = time.time()
    for _ in range(3): fn()
    torch.xpu.synchronize(); dt = (time.time() - t0) / 3; m.run_ = False; time.sleep(0.3)
    f = sorted(m.f)[len(m.f) // 2] if m.f else 0; p = max(m.p) if m.p else 0
    print(f"{label:46s} {dt/NB*1e3:7.1f} ms/block  {1194e12/ (2*M*(21504*5376+5376*7168+28672*5376+5376*14336)) * 0 + 2*M*(21504*5376+5376*7168+28672*5376+5376*14336)/(dt/NB)/1e12:6.1f} TOPS  clk {f} MHz  power max {p:.0f} W", flush=True)
shapes = (("qkv", 21504, 5376), ("out", 5376, 7168), ("fc1", 28672, 5376), ("fc2", 5376, 14336))
W = [[torch.randint(-127, 127, (N, K), dtype=torch.int8, device=dev) for _, N, K in shapes] for _ in range(NB)]
X = {K: torch.randint(-127, 127, (M, K), dtype=torch.int8, device=dev) for K in (5376, 7168, 14336)}
q = torch.randn(1, 56, M, 128, device=dev, dtype=torch.bfloat16); k = torch.randn_like(q); v = torch.randn_like(q)
h = torch.randn(M, 5376, device=dev, dtype=torch.bfloat16)
def gemms(b, between=None):
    for i, (_, N, K) in enumerate(shapes):
        torch._int_mm(X[K], W[b][i].t())
        if between: between(i)
def same():
    for b in range(NB): gemms(0)
def distinct():
    for b in range(NB): gemms(b)
def with_sdpa():
    for b in range(NB):
        gemms(b, lambda i: F.scaled_dot_product_attention(q, k, v) if i == 0 else None)
def with_alu():
    for b in range(NB):
        gemms(b, lambda i: (h.mul_(1.001), h.add_(0.001)))
def gemm_only_same(): 
    for b in range(NB): gemms(0)
print(f"card{CARD}: power cap {int(open(hw+'/power1_cap').read())/1e6:.0f} W")
run("same weight repeated", same)
run("distinct weights (40 blocks)", distinct)
run("distinct + elementwise between", with_alu)
run("distinct + SDPA between (GEMM+SDPA time)", with_sdpa)
