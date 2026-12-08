"""MEMWATCH=1: time + memory snapshots around model load/unload and sampling. Output: $XEPI_ROOT/memwatch.txt"""
import os, time
NODE_CLASS_MAPPINGS = {}
if os.environ.get("MEMWATCH") == "1":
    import torch, comfy.model_management as mm, comfy.model_patcher as mp, comfy.samplers as S
    OUT = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "memwatch.txt")
    cg = "/sys/fs/cgroup" + open("/proc/self/cgroup").read().strip().split("::")[-1]
    def rd(p):
        try: return open(p).read()
        except Exception: return ""
    def snap():
        st = {l.split()[0]: int(l.split()[1]) for l in rd(cg + "/memory.stat").splitlines() if len(l.split()) == 2}
        vm = {l.split()[0]: int(l.split()[1]) for l in rd("/proc/vmstat").splitlines() if l.startswith(("pswpin", "pswpout"))}
        pr = {l.split(":")[0]: int(l.split()[1]) for l in rd("/proc/self/status").splitlines() if l.startswith(("VmRSS", "VmSwap"))}
        fr, tot = torch.xpu.mem_get_info()
        g = 1e9
        return (f"vram_used {(tot-fr)/g:5.1f}/{tot/g:.1f}G alloc {torch.xpu.memory_allocated()/g:5.1f}G | cg cur {int(rd(cg+'/memory.current') or 0)/g:5.1f}G anon {st.get('anon',0)/g:5.1f} "
                f"file {st.get('file',0)/g:5.1f} swap {int(rd(cg+'/memory.swap.current') or 0)/g:4.1f}G | RSS {pr.get('VmRSS',0)/1e6:5.1f}G | sys swapin {vm.get('pswpin',0)} out {vm.get('pswpout',0)}")
    def log(msg):
        open(OUT, "a").write(f"{time.strftime('%H:%M:%S')} {msg}\n")
    def timed(owner, name, label):
        o = getattr(owner, name)
        def f(*a, **k):
            torch.xpu.synchronize(); t = time.time(); log(f"> {label} {snap()}")
            r = o(*a, **k); torch.xpu.synchronize(); log(f"< {label} {time.time()-t:7.2f}s {snap()}"); return r
        setattr(owner, name, f)
    timed(mm, "load_models_gpu", "load_models_gpu")
    for cls in {mp.ModelPatcher, getattr(mp, "ModelPatcherDynamic", mp.ModelPatcher)}:
        for n in ("unpatch_model", "partially_unload"):
            if n in cls.__dict__: timed(cls, n, f"{cls.__name__}.{n}")
    _o = S.CFGGuider.sample
    def _sample(self, *a, **k):
        torch.xpu.synchronize(); torch.xpu.reset_peak_memory_stats(); t = time.time(); log(f"> sample {snap()}")
        r = _o(self, *a, **k); torch.xpu.synchronize()
        cap = torch.xpu.mem_get_info()[1]; res = torch.xpu.max_memory_reserved()
        if res > 0.95 * cap:
            msg = f"VRAM WARNING: peak reserved {res/1e9:.2f}G > 95% of capacity {cap/1e9:.2f}G -> spill to system RAM / drift risk (lower INT8_CHUNK_MB or free buffers)"
            log(msg); import logging; logging.warning(msg)
        log(f"< sample {time.time()-t:7.2f}s torch peak alloc {torch.xpu.max_memory_allocated()/1e9:.2f}G reserved {torch.xpu.max_memory_reserved()/1e9:.2f}G | {snap()}"); return r
    S.CFGGuider.sample = _sample
    log("memwatch installed " + snap())
