"""Out-of-bounds detection for the hand-written Xe2 kernels. XFA_GUARD=1. For each shape: run with margin pattern A, check margins (OOB write),
refill with pattern B, rerun, require bitwise-identical output (OOB read)."""
import os, sys, subprocess, time, torch
os.environ["XFA_GUARD"] = "1"
sys.path.insert(0, "/home/shi3z/xepiflow/custom_nodes")
import xfa_guard as g
from xfa_attn import xfa_attention, xfa_attention8
from xfa_sparse2 import xfa_sparse2
def kern_log():
    r = subprocess.run("journalctl -k --since '-2min' | grep -E 'xe 0000:0[38]:00.0.*(CAT|reset|Reset|timeout|wedged)' | tail -3", shell=True, capture_output=True, text=True); return r.stdout.strip()
dev = torch.device("xpu"); H = int(os.environ.get("GH", "3")); bad_total = 0
def run(name, fn, S, V0=None):
    global bad_total
    torch.manual_seed(S); D = 128
    qkv = torch.randn(S, 3 * H * D, device=dev, dtype=torch.bfloat16)
    q, k, v = [qkv[:, i * H * D:(i + 1) * H * D].view(S, H, D) for i in range(3)]
    a = g.arena(dev); a.refill(0xA5)
    o1 = fn(q, k, v).clone(); torch.xpu.synchronize(); b1 = a.check()
    a.refill(0x3C)
    o2 = fn(q, k, v).clone(); torch.xpu.synchronize(); b2 = a.check()
    same = bool(torch.equal(o1, o2)); fin = bool(torch.isfinite(o1.float()).all())
    ok = not b1 and not b2 and same and fin; bad_total += (not ok)
    print(f"{name:11s} S={S:6d}: write-OOB {'NONE' if not b1 and not b2 else (b1, b2)}  read-OOB {'NONE' if same else 'DIFFERS'}  finite {fin}  -> {'OK' if ok else 'FAIL'}", flush=True)
    l = kern_log()
    if l: print("KERNEL LOG:", l); sys.exit(2)
shapes = [int(x) for x in os.environ.get("SHAPES", "17,33,97,128,515,1000,2049,4097").split(",")]
for S in shapes:
    run("qk8+bf16pv", lambda q, k, v: xfa_attention(q, k, v, 2, 4), S)
    run("full-int8", lambda q, k, v: xfa_attention8(q, k, v, 2, 4), S)
    if S >= 700:
        V0 = int(os.environ.get("GV0", "40"))
        def sp(q, k, v): return xfa_sparse2(q.transpose(0, 1).unsqueeze(0), k.transpose(0, 1).unsqueeze(0), v.transpose(0, 1).unsqueeze(0), V0, 0.2).transpose(1, 2)[0].reshape(S, -1)
        run("sparse", sp, S)
print("TOTAL FAIL:", bad_total)
