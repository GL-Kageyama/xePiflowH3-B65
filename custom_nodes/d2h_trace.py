import os, collections, traceback
if os.environ.get("PROF_D2H") == "1":
    import torch, comfy.samplers as S
    cnt = collections.Counter()
    def site():
        for fr in reversed(traceback.extract_stack()[:-2]):
            if "site-packages/torch" not in fr.filename:
                return f"{fr.filename.split('/')[-2]}/{fr.filename.split('/')[-1]}:{fr.lineno} {fr.name}"
        return "?"
    def wrap(cls, name):
        o = getattr(cls, name)
        def f(self, *a, **k):
            if self.device.type == "xpu": cnt[(name, site())] += 1
            return o(self, *a, **k)
        setattr(cls, name, f)
    for n in ("item", "cpu", "tolist", "numpy", "__bool__", "__float__", "__int__"): wrap(torch.Tensor, n)
    o_to = torch.Tensor.to
    def to(self, *a, **k):
        d = k.get("device", a[0] if a and isinstance(a[0], (str, torch.device)) else None)
        if self.device.type == "xpu" and d is not None and torch.device(d).type == "cpu": cnt[("to_cpu", site())] += 1
        return o_to(self, *a, **k)
    torch.Tensor.to = to
    if os.environ.get("PROF_CAT") == "1":
        import torch as _t
        big = collections.Counter(); bigb = collections.Counter()
        def wrapf(mod, name):
            o = getattr(mod, name)
            def f(*a, **k):
                try:
                    ts = a[0] if name == "cat" else [a[0]]
                    nb = sum(t.numel() * t.element_size() for t in ts if hasattr(t, "numel")) if name == "cat" else a[0].numel() * a[0].element_size()
                    if nb > 50e6: big[(name, site())] += 1; bigb[(name, site())] += nb
                except Exception: pass
                return o(*a, **k)
            setattr(mod, name, f)
        wrapf(_t, "cat"); wrapf(_t, "concat")
        _oc = _t.Tensor.contiguous
        def cont(self, *a, **k):
            if self.device.type == "xpu" and self.numel() * self.element_size() > 50e6 and not self.is_contiguous(): big[("contiguous", site())] += 1; bigb[("contiguous", site())] += self.numel() * self.element_size()
            return _oc(self, *a, **k)
        _t.Tensor.contiguous = cont
        _ocl = _t.Tensor.clone
        def clone(self, *a, **k):
            if self.device.type == "xpu" and self.numel() * self.element_size() > 50e6: big[("clone", site())] += 1; bigb[("clone", site())] += self.numel() * self.element_size()
            return _ocl(self, *a, **k)
        _t.Tensor.clone = clone
    orig = S.CFGGuider.sample; st = {"n": 0}
    def sample(self, *a, **k):
        st["n"] += 1; cnt.clear()
        r = orig(self, *a, **k)
        open(os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "d2h.txt"), "w").write("\n".join(f"{v:6d} {k}" for k, v in cnt.most_common(25)))
        if os.environ.get("PROF_CAT") == "1":
            open(os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "bigops.txt"), "w").write("\n".join(f"{big[k]:5d} calls {bigb[k]/1e9:8.2f} GB  {k}" for k, _ in bigb.most_common(25))); big.clear(); bigb.clear()
        return r
    S.CFGGuider.sample = sample
NODE_CLASS_MAPPINGS = {}
