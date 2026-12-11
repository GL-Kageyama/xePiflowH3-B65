#!/usr/bin/env python3
"""Independent GPU health check. usage: gpu_health.py CARD   (CARD = 0|1 ; 0 -> 0000:03:00.0 200 W, 1 -> 0000:08:00.0 120 W)
Every test runs in its own subprocess with a timeout (SIGTERM only, never SIGKILL). A hung / failing test stops the run: no further job is submitted to that GPU.
New kernel-log lines for the card's BDF that appear DURING this run are reported separately from older (past) errors, which are only listed as context.
exit code: 0 healthy, 2 test failed, 3 new kernel error during the run, 4 a test hung (device must be left alone)."""
import os, subprocess, sys, time, json, signal, textwrap
BDF = {"0": "0000:03:00.0", "1": "0000:08:00.0"}
ERR = r"xe %s.*(CAT error|Engine reset|reset failed|Timedout job|TLB invalidation|Fault response|wedged|GT.*fail)"
def klog(bdf, since):
    out = subprocess.run(["journalctl", "-k", "--since", since, "--utc", "--no-pager"], capture_output=True, text=True).stdout
    import re
    return [l[:200] for l in out.splitlines() if re.search(ERR % re.escape(bdf), l)]
TESTS = {
"enumerate": ("""
import torch
n = torch.xpu.device_count(); assert n >= 1, "no XPU device visible"
p = torch.xpu.get_device_properties(0); print(f"devices visible={n} name={p.name} mem={p.total_memory/2**30:.1f} GiB")""", 60),
"vram": ("""
import torch
d = torch.device("xpu"); base = torch.xpu.memory_allocated(); bufs = [torch.empty(2**28, dtype=torch.float32, device=d) for _ in range(8)]   # 8 GiB
for i, b in enumerate(bufs): b.fill_(float(i))
torch.xpu.synchronize(); assert all(float(b[12345].item()) == i for i, b in enumerate(bufs)), "fill readback mismatch"
b = None; del bufs; torch.xpu.synchronize(); torch.xpu.empty_cache(); assert torch.xpu.memory_allocated() == base, "allocation not released"
print("alloc/free 8 GiB ok")""", 120),
"copy": ("""
import torch
g = torch.Generator().manual_seed(1); x = torch.randint(0, 255, (256 * 2**20,), dtype=torch.uint8, generator=g)   # 256 MiB
y = x.to("xpu"); torch.xpu.synchronize(); z = y.cpu()
assert torch.equal(x, z), "H2D->D2H roundtrip mismatch"
print("H2D/D2H 256 MiB roundtrip bit-exact")""", 120),
"alu": ("""
import torch
g = torch.Generator().manual_seed(2); a = torch.randn(4096, 4096, generator=g); b = torch.randn(4096, 4096, generator=g)
ad, bd = a.to("xpu"), b.to("xpu"); r = (ad * bd + ad.sin() - bd.exp().clamp(max=10)).sum(dim=1); torch.xpu.synchronize()
ref = (a * b + a.sin() - b.exp().clamp(max=10)).sum(dim=1); e = ((r.cpu() - ref).abs().max() / ref.abs().max()).item(); assert e < 1e-4, f"ALU mismatch {e}"
print(f"fp32 ALU elementwise+reduce rel max err {e:.2e}")""", 120),
"dpas": ("""
import torch
g = torch.Generator().manual_seed(3)
a = torch.randint(-127, 127, (2048, 4096), dtype=torch.int8, generator=g); b = torch.randint(-127, 127, (4096, 2048), dtype=torch.int8, generator=g)
r = torch._int_mm(a.to("xpu"), b.to("xpu")); torch.xpu.synchronize(); ref = a.int() @ b.int(); assert torch.equal(r.cpu(), ref), "int8 DPAS GEMM mismatch (exact integer compare)"
x = torch.randn(2048, 2048, generator=g).bfloat16(); y = torch.randn(2048, 2048, generator=g).bfloat16()
rb = (x.to("xpu") @ y.to("xpu")).float().cpu(); refb = x.float() @ y.float(); e = ((rb - refb).norm() / refb.norm()).item(); assert e < 1e-2, f"bf16 GEMM err {e}"
print(f"int8 GEMM exact; bf16 GEMM relL2 {e:.2e}")""", 180),
"queue": ("""
import torch, time
d = "xpu"; x = torch.randn(1024, 1024, device=d); s = torch.xpu.Stream(); t = time.time()
with torch.xpu.stream(s):
    for _ in range(200): x = (x @ x).tanh()
ev = torch.xpu.Event(); ev.record(s); s.synchronize(); torch.xpu.synchronize(); assert ev.query(), "event not complete after sync"
assert torch.isfinite(x).all().item(); print(f"200 queued kernels + event + sync ok ({time.time()-t:.2f} s)")""", 120),
}
def main():
    card = sys.argv[1] if len(sys.argv) > 1 else "1"; bdf = BDF[card]; start = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
    past = klog(bdf, "-24 hours")
    print(f"[health] card{card} {bdf}  start {start} UTC"); print(f"[health] past kernel errors in last 24 h (context only, NOT counted): {len(past)}" + ("".join("\n    " + l for l in past[-3:]) if past else ""))
    if klog(bdf, "-10 min"): print("[health] error within the last 10 min on this card -> refusing to submit any test job"); sys.exit(3)
    env = dict(os.environ, ZE_AFFINITY_MASK=card); res = {}
    for name, (code, to) in TESTS.items():
        p = subprocess.Popen([os.environ.get("HEALTH_PY", "/data/xepiflow/.venv/bin/python"), "-c", textwrap.dedent(code)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); t = time.time()
        try: out, _ = p.communicate(timeout=to); ok = p.returncode == 0
        except subprocess.TimeoutExpired:
            p.send_signal(signal.SIGTERM)
            try: p.communicate(timeout=60)
            except subprocess.TimeoutExpired: pass
            print(f"[health] {name}: HUNG after {to} s (SIGTERM sent, no SIGKILL); stopping, device must be left alone"); sys.exit(4)
        res[name] = ok; print(f"[health] {name}: {'PASS' if ok else 'FAIL'} ({time.time()-t:.1f} s) {out.strip().splitlines()[-1][:160] if out.strip() else ''}")
        new = klog(bdf, start)
        if new: print("[health] NEW kernel errors during this run (after test %s):" % name); [print("    " + l) for l in new]; sys.exit(3)
        if not ok: print(out[-600:]); sys.exit(2)
    print(f"[health] card{card}: ALL PASS, no new kernel errors"); sys.exit(0)
main()
