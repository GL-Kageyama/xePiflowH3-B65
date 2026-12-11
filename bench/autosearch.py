#!/usr/bin/env python3
"""Automatic attention-kernel search: for every config in a search space -> build (icpx, ISA dump) -> spill check -> correctness + timing on GPU1 (worker) -> ranked table (json/md).
usage: autosearch.py SPACE.json [--dry]   (--dry: build + spill check only, no GPU run)
SPACE.json: {"defs": {"MACRO": [values...]}, "gn": [[G,NB],...], "env": {"XFA_LP_ALIGN": [..]}, "base": ["-DFOO", ...], "tag": "name"}
GPU work is never started here unless the human has confirmed a clean GPU (bench/kchk.sh check must print nothing)."""
import itertools, json, os, re, subprocess, sys, glob, shutil, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); X = os.path.join(R, "xfa"); OUT = os.path.join(R, "bench", "autosearch_out")
BUILD = 'source /opt/intel/oneapi/setvars.sh >/dev/null 2>&1; icpx -fsycl -O2 -std=c++20 -fPIC -shared -fsycl-targets=spir64_gen -Xsycl-target-backend=spir64_gen "-device bmg -options -ze-opt-large-register-file" %s %s -o %s'
def build(defs, name):
    lib = os.path.join(X, f"libas_{name}.so"); dump = f"/tmp/igcdump_{name}"; shutil.rmtree(dump, ignore_errors=True)
    flags = " ".join((f"-D{k}={v}" if v is not None else f"-D{k}") for k, v in defs.items() if v != "OFF")   # "OFF" = macro absent
    env = dict(os.environ, IGC_ShaderDumpEnable="1", IGC_DumpToCustomDir=dump)
    t = time.time(); p = subprocess.run(["bash", "-c", BUILD % (flags, os.path.join(X, "xfa_lib.cpp"), lib)], env=env, capture_output=True, text=True)
    return lib, dump, p.returncode, time.time() - t, p.stderr[-400:]
def spills(dump):
    """per-kernel count of spilled GRF variables ('spilled -> Scratch' in the dumped ISA asm). returns {kernel_symbol: n}"""
    d = {}
    for f in glob.glob(dump + "/*.asm"):
        t = open(f, errors="ignore").read(); m = re.search(r"^//\.kernel (\S+)", t, re.M)
        if m: d[m.group(1)] = len(re.findall(r"spilled -> Scratch", t))
    return d
def kernel_spills(sp, gn, pats):
    """spills of the kernels this (G,NB) point can dispatch: name contains one of pats (FAI2 / FAL / FAI7 ...) and carries the G/NB template args"""
    sig = f"ILi{gn[0]}ELi{gn[1]}E"
    return {k: v for k, v in sp.items() if any(p in k for p in pats) and (sig in k or "FAI7" in k)}   # FAI7<GQ> carries no G/NB template args
def parse(out):
    m = re.search(r"([0-9.]+) ms relL2 (\S+)", out or "")
    if not m: return None, None, False
    ms = float(m.group(1)); e = float(m.group(2)) if m.group(2) != "nan" else float("nan")
    return ms, e, (e == e and e < 0.02)   # correctness gate: relL2 must be finite and < 0.02 (same order as the E6 attention error budget 0.0064-0.0165)
def rank(rows, tag):
    good = []
    for r in rows:
        for x in r.get("runs", []):
            ms, e, ok = parse(x["out"]); x.update(ms=ms, relL2=e, correct=ok)
            if ok: good.append((ms, r["name"], r["defs"], x["gn"], x["env"], e))
    good.sort(key=lambda t: t[0])
    with open(os.path.join(OUT, f"{tag}_ranked.md"), "w") as f:
        f.write("| ms | name | defs | G,NB | env | relL2 |\n|---|---|---|---|---|---|\n")
        for g in good: f.write(f"| {g[0]:.2f} | {g[1]} | {g[2]} | {g[3]} | {g[4]} | {g[5]:.5f} |\n")
    return good
def main():
    space = json.load(open(sys.argv[1])); dry = "--dry" in sys.argv; os.makedirs(OUT, exist_ok=True); rows = []
    keys = list(space.get("defs", {})); base = {b.lstrip("-D"): None for b in space.get("base", [])}
    for i, vals in enumerate(itertools.product(*[space["defs"][k] for k in keys])):
        d = dict(base); d.update(dict(zip(keys, vals))); name = f"{space.get('tag','s')}{i}"
        lib, dump, rc, bt, err = build(d, name)
        row = {"name": name, "defs": {k: v for k, v in d.items()}, "build_rc": rc, "build_s": round(bt, 1)}
        if rc: row["err"] = err; rows.append(row); print("BUILD FAILED", json.dumps(row)[:300], flush=True); continue
        sp = spills(dump); pats = space.get("kernels", ["FAI2", "FAL", "FAI7"]); row["spills"] = {f"{g[0]},{g[1]}": kernel_spills(sp, g, pats) for g in space.get("gn", [[2, 4]])}
        if True:
            for gn in space.get("gn", [[2, 4]]):
                if dry or any(row["spills"][f"{gn[0]},{gn[1]}"].values()): continue   # spilling (or dry): never timed
                for envs in itertools.product(*[[(k, v) for v in vs] for k, vs in space.get("env", {}).items()]) if space.get("env") else [()]:
                    import gpu_guard as GG
                    e = dict(os.environ, XFA_LIB=lib, ZE_AFFINITY_MASK="1", **{k: str(v) for k, v in envs})
                    rc_, out_, err_, st_ = GG.run(1, ["/data/xepiflow/.venv/bin/python", os.path.join(R, "bench", "as_worker.py"), str(gn[0]), str(gn[1])], env=e, timeout=900, label=f"autosearch:{name}:{gn}")
                    row.setdefault("runs", []).append({"gn": gn, "env": dict(envs), "out": out_.strip()[-200:], "rc": rc_, "status": st_})
                    class _K: pass
                    k = _K(); k.returncode = 0 if st_ in ("ok", "failed") else 3; k.stdout = (st_ + " " + err_[-300:])
                    if k.returncode:   # GPU error: record the culprit configuration, stop the whole search, submit nothing more
                        row["GPU_ERROR"] = k.stdout.strip()[-400:]; rows.append(row); json.dump(rows, open(os.path.join(OUT, f"{space.get('tag','s')}.json"), "w"), indent=1)
                        open(os.path.join(OUT, "CULPRIT.txt"), "a").write(json.dumps({"time": time.strftime("%F %T"), "defs": d, "gn": gn, "env": dict(envs), "lib": lib, "kernel_log": row["GPU_ERROR"]}) + "\n")
                        print("GPU ERROR during", name, gn, "-> search aborted, culprit recorded in CULPRIT.txt", flush=True); sys.exit(3)
        rows.append(row); json.dump(rows, open(os.path.join(OUT, f"{space.get('tag','s')}.json"), "w"), indent=1)
        print(json.dumps(row)[:300], flush=True)
    rank(rows, space.get("tag", "s")); json.dump(rows, open(os.path.join(OUT, f"{space.get('tag','s')}.json"), "w"), indent=1)
if __name__ == "__main__": main()
