import os
if os.environ.get("PROF") == "1":
    import torch, comfy.samplers as S
    orig = S.CFGGuider.sample
    state = {"n": 0}
    def sample(self, *a, **k):
        state["n"] += 1
        if state["n"] != int(os.environ.get("PROF_RUN", 2)):
            return orig(self, *a, **k)
        from torch.profiler import profile, ProfilerActivity
        with profile(activities=([ProfilerActivity.XPU] if os.environ.get('PROF_XPU_ONLY') else [ProfilerActivity.CPU, ProfilerActivity.XPU]), with_stack=bool(os.environ.get('PROF_STACK')), record_shapes=bool(os.environ.get('PROF_STACK'))) as p:
            r = orig(self, *a, **k); torch.xpu.synchronize()
        if os.environ.get('PROF_TRACE'): p.export_chrome_trace(os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "prof_trace.json"))
        open(os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "prof.txt"), "w").write(p.key_averages().table(sort_by="self_xpu_time_total", row_limit=40, max_name_column_width=80))
        if os.environ.get('PROF_STACK'):
            out = []
            for e in p.key_averages(group_by_stack_n=7, group_by_input_shape=True):
                if e.key in ('aten::cat', 'aten::copy_', 'aten::to', 'aten::contiguous', 'aten::clone', 'aten::_to_copy', 'Memcpy D2M (Device -> Host (User Allocated))', 'aten::index', 'aten::mul_', 'aten::mul', 'aten::add_', 'aten::_int_mm', 'aten::addcmul_', 'aten::mm'):
                    t = getattr(e, 'self_device_time_total', None) or getattr(e, 'self_xpu_time_total', 0)
                    if t > 20000 or e.key == 'aten::_int_mm': out.append((t, e.key, e.count, str(e.input_shapes)[:120], ' <- '.join(f.split('/')[-1] for f in e.stack[:7])))
            out.sort(reverse=True)
            open(os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "prof_stack.txt"), "w").write("\n".join(f"{t/1e3:9.1f} ms n={n:5d} {k} {sh} :: {st}" for t, k, n, sh, st in out[:60]))
        return r
    S.CFGGuider.sample = sample
NODE_CLASS_MAPPINGS = {}
