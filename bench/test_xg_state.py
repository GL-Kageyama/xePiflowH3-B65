"""Weight-state safety test for the fused GEMM path: in-place repack must never be confused with the original layout.
run: XG_LIB=.../libxg.so python test_xg_state.py"""
import sys, torch
sys.path.insert(0, "/home/shi3z/xepiflow/custom_nodes")
import int8fast as F
dev = "xpu"; torch.manual_seed(0); N, K = 16384, 5376
W0 = torch.randint(-127, 128, (N, K), dtype=torch.int8, device=dev); ws = torch.rand(N, device=dev) * 0.01 + 0.001; bias = torch.randn(N, device=dev).to(torch.bfloat16)
def call(W, x, fused=True):
    F._XG, saved = (F._XG if fused else False), F._XG
    try: return F.int8_linear_fast(x, W, ws, bias, torch.bfloat16, False, 256)
    finally: F._XG = saved
F._xg(); assert F._XG, "set XG_LIB"
ok = True
def chk(name, cond, extra=""):
    global ok; ok &= bool(cond); print(("PASS " if cond else "FAIL ") + name, extra)
for M in (15491, 100):
    x = (torch.randn(M, K, device=dev) * 2).to(torch.bfloat16); tag = f"M={M}"
    ref = call(W0.clone(), x, fused=False)
    Wa = W0.clone(); o1 = call(Wa, x); rel = ((o1.float() - ref.float()).norm() / ref.float().norm()).item()
    chk(tag + " fused vs reference", rel < 2e-3, f"rel {rel:.2e}"); chk(tag + " weight was repacked in place", not torch.equal(Wa, W0))
    o2 = call(Wa, x); chk(tag + " second call (already packed) identical", torch.equal(o1, o2))
    Wb = W0.clone(); o3 = call(Wb, x); chk(tag + " reload (fresh unpacked copy, new address) identical", torch.equal(o1, o3))
    Wc = Wa.cpu().to(dev); snap = Wc.clone(); o4 = call(Wc, x); chk(tag + " CPU round trip of packed weight identical", torch.equal(o1, o4)); chk(tag + " packed copy not repacked twice", torch.equal(Wc, snap))
    Wa.copy_(W0); o5 = call(Wa, x); chk(tag + " restore original into SAME tensor/address -> repacked correctly", torch.equal(o1, o5))
    Wd = Wb.clone(); o6 = call(Wd, x); chk(tag + " clone of packed weight identical", torch.equal(o1, o6))
# runtime toggle: on -> off -> on
import os
x = (torch.randn(15491, K, device=dev) * 2).to(torch.bfloat16); ref = call(W0.clone(), x, fused=False)
Wt = W0.clone(); on1 = call(Wt, x); chk("toggle: packed under 'on'", not torch.equal(Wt, W0))
open(F.XG_CFG, "w").write("off"); off1 = call(Wt, x); chk("toggle: 'off' restores original layout in place", torch.equal(Wt, W0))
chk("toggle: 'off' output matches reference path", ((off1.float() - ref.float()).norm() / ref.float().norm()).item() < 1e-6)
open(F.XG_CFG, "w").write("on"); on2 = call(Wt, x); chk("toggle: back 'on' identical to first 'on'", torch.equal(on1, on2))
print("ALL PASS" if ok else "SOME FAILED")
