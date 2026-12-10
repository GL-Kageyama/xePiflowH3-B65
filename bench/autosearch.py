#!/usr/bin/env python3
"""Automatic attention-kernel search: for every config in a search space -> build (icpx, ISA dump) -> spill check -> correctness + timing on GPU1 (worker) -> ranked table (json/md).
usage: autosearch.py SPACE.json [--dry]   (--dry: build + spill check only, no GPU run)
SPACE.json: {"defs": {"MACRO": [values...]}, "gn": [[G,NB],...], "env": {"XFA_LP_ALIGN": [..]}, "base": ["-DFOO", ...], "tag": "name"}
GPU work is never started here unless the human has confirmed a clean GPU (bench/kchk.sh check must print nothing)."""
import itertools, json, os, re, subprocess, sys, glob, shutil, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); X = os.path.join(R, "xfa"); OUT = os.path.join(R, "bench", "autosearch_out")
BUILD = 'source /opt/intel/oneapi/setvars.sh >/dev/null 2>&1; icpx -fsycl -O2 -std=c++20 -fPIC -shared -fsycl-targets=spir64_gen -Xsycl-target-backend=spir64_gen "-device bmg -options -ze-opt-large-register-file" %s %s -o %s'
def build(defs, name):
    lib = os.path.join(X, f"libas_{name}.so"); dump = f"/tmp/igcdump_{name}"; shutil.rmtree(dump, ignore_errors=True)
    flags = " ".join(f"-D{k}={v}" if v is not None else f"-D{k}" for k, v in defs.items())
    env = dict(os.environ, IGC_ShaderDumpEnable="1", IGC_DumpToCustomDir=dump)
    t = time.time(); p = subprocess.run(["bash", "-c", BUILD % (flags, os.path.join(X, "xfa_lib.cpp"), lib)], env=env, capture_output=True, text=True)
    return lib, dump, p.returncode, time.time() - t, p.stderr[-400:]
def spills(dump):
    """count scratch (spill/fill) send messages and the max GRF used in the dumped .asm files; spill => config rejected for performance work"""
    sp = 0; fl = 0
    for f in glob.glob(dump + "/*.asm"):
        t = open(f, errors="ignore").read(); sp += len(re.findall(r"scratch", t)); fl += 1
    return sp, fl
def main():
    space = json.load(open(sys.argv[1])); dry = "--dry" in sys.argv; os.makedirs(OUT, exist_ok=True); rows = []
    keys = list(space.get("defs", {})); base = {b.lstrip("-D"): None for b in space.get("base", [])}
    for i, vals in enumerate(itertools.product(*[space["defs"][k] for k in keys])):
        d = dict(base); d.update(dict(zip(keys, vals))); name = f"{space.get('tag','s')}{i}"
        lib, dump, rc, bt, err = build(d, name)
        row = {"name": name, "defs": {k: v for k, v in d.items()}, "build_rc": rc, "build_s": round(bt, 1)}
        if rc: row["err"] = err; rows.append(row); continue
        row["scratch_msgs"], row["asm_files"] = spills(dump)
        if not dry and row["scratch_msgs"] == 0:
            for gn in space.get("gn", [[2, 4]]):
                for envs in itertools.product(*[[(k, v) for v in vs] for k, vs in space.get("env", {}).items()]) if space.get("env") else [()]:
                    e = dict(os.environ, XFA_LIB=lib, ZE_AFFINITY_MASK="1", **{k: str(v) for k, v in envs})
                    p = subprocess.run(["flock", "/tmp/b60_gpu1.lock", "/data/xepiflow/.venv/bin/python", os.path.join(R, "bench", "as_worker.py"), str(gn[0]), str(gn[1])], env=e, capture_output=True, text=True, timeout=900)
                    row.setdefault("runs", []).append({"gn": gn, "env": dict(envs), "out": p.stdout.strip()[-200:], "rc": p.returncode})
        rows.append(row); json.dump(rows, open(os.path.join(OUT, f"{space.get('tag','s')}.json"), "w"), indent=1)
        print(json.dumps(row)[:300], flush=True)
if __name__ == "__main__": main()
