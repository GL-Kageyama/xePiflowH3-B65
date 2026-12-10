"""Classify ALL device time of prof_trace.json: kernel -> cpu_op (External id) -> op name + input dims; GEMM-like ops get FLOPs and effective TOPS."""
import json, collections, re
t = json.load(open("/data/xepiflow/prof_trace.json"))["traceEvents"]
cpu = {}
for e in t:
    if e.get("cat") == "cpu_op": cpu[e["args"].get("External id")] = e
dev = [e for e in t if e.get("cat") in ("kernel", "gpu_memcpy", "gpu_memset")]
tot = sum(e["dur"] for e in dev); print("device time total %.2f s, events %d" % (tot / 1e6, len(dev)))
agg = collections.defaultdict(lambda: [0.0, 0, 0.0])
def flops(op, dims):
    try:
        if op in ("aten::_int_mm", "aten::mm") and len(dims) >= 2 and len(dims[0]) == 2: m, k = dims[0]; n = dims[1][1]; return 2.0 * m * k * n
        if op in ("aten::addmm",) and len(dims[1]) == 2: m, k = dims[1]; n = dims[2][1]; return 2.0 * m * k * n
    except Exception: pass
    return 0.0
for e in dev:
    c = cpu.get(e["args"].get("External id")); n = e["name"]
    if n in ("XG", "XQ") or n.startswith(("FAI2", "FAS", "FAJ", "FAI")): key = ("[custom] " + n[:24], "")
    elif c: dims = c["args"].get("Input Dims"); key = (c["name"] + " <- " + n[:34], str(dims)[:70] if c["name"] in ("aten::_int_mm", "aten::mm", "aten::addmm", "aten::copy_", "aten::cat", "aten::index") else "")
    else: key = (n[:60], "")
    a = agg[key]; a[0] += e["dur"]; a[1] += 1
    if c: a[2] += flops(c["name"], c["args"].get("Input Dims") or [])
rows = sorted(agg.items(), key=lambda x: -x[1][0])
print("%9s %6s %8s  op / shape" % ("ms", "n", "TOPS"))
for (k, s), (d, n, f) in rows[:42]: print(f"{d/1e3:9.1f} {n:6d} {(f/(d*1e-6)/1e12 if f else 0):8.1f}  {k}  {s}")
fam = collections.Counter()
for (k, s), (d, n, f) in agg.items():
    key = "GEMM int8 (XG + _int_mm)" if k.startswith("[custom] XG") or "_int_mm" in k else "attention (FAI2/FAS)" if k.startswith(("[custom] FA")) else "bf16 mm / micro_sdpa" if ("aten::mm" in k or "micro_sdpa" in k or "gemm_kernel" in k) else "memcpy/cat/copy" if ("Memcpy" in k or "copy_" in k or "cat" in k.lower()) else "rms_rope/_k/_epilogue/_quant" if k.split(" <- ")[0] in ("_k", "_k2", "_epilogue", "_quant_rows") else "elementwise/norm/other"
    fam[key] += d
print("families:"); [print(f"  {v/1e6:6.2f} s  {k}") for k, v in fam.most_common()]
