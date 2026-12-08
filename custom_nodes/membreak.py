"""MEMBREAK=1: per-call VRAM attribution. For each tracked call kind: live allocation before the call (weights + live activations) and the transient increase inside it.
Writes /data/xepiflow/membreak.json. NOTE: resets torch peak stats on every tracked call (memwatch's per-sample peak is then meaningless; use G['peak'])."""
import os, json, torch
ON = os.environ.get("MEMBREAK") == "1"
S = {}; G = {"peak": 0, "events": [], "calls": 0}
def track(kind, f, *a, **k):
    if not ON: return f(*a, **k)
    before = torch.xpu.memory_allocated(); torch.xpu.reset_peak_memory_stats()
    r = f(*a, **k); torch.xpu.synchronize()
    pk = torch.xpu.max_memory_allocated(); after = torch.xpu.memory_allocated()
    e = S.setdefault(kind, {"n": 0, "max_before_GB": 0, "max_transient_GB": 0, "max_peak_GB": 0, "max_after_GB": 0})
    e["n"] += 1; e["max_before_GB"] = max(e["max_before_GB"], before / 1e9); e["max_transient_GB"] = max(e["max_transient_GB"], (pk - before) / 1e9)
    e["max_peak_GB"] = max(e["max_peak_GB"], pk / 1e9); e["max_after_GB"] = max(e["max_after_GB"], after / 1e9)
    if pk > G["peak"]: G["peak"] = pk; G["events"] = (G["events"] + [[kind, round(before / 1e9, 3), round((pk - before) / 1e9, 3), round(pk / 1e9, 3)]])[-6:]
    G["calls"] += 1
    if G["calls"] % 50 == 0: json.dump({"global_peak_GB": G["peak"] / 1e9, "last_peak_events(kind,before,transient,peak)": G["events"], "kinds": S}, open(os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "membreak.json"), "w"), indent=1)
    return r
