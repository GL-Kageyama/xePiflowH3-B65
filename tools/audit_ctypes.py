"""Audit: C `extern "C"` exports (xfa/*.cpp) vs Python ctypes argtypes/restype (custom_nodes, bench). No GPU, nothing is called.
C side parsed from source (multi-line signatures); Python side: every `<obj>.<name>.argtypes = <expr>` is evaluated with ctypes names. Types compared by category, not mechanically widened."""
import re, glob, ctypes, os, sys
R = os.path.join(os.path.dirname(__file__), "..")
CT = {"int": ctypes.c_int, "long": ctypes.c_long, "float": ctypes.c_float, "ptr": ctypes.c_void_p, "size_t": ctypes.c_size_t, "double": ctypes.c_double}
def cat(t):
    t = t.replace("const", "").strip()
    return "ptr" if "*" in t else t
def parse_c():
    exp = {}
    for p in sorted(glob.glob(f"{R}/xfa/*.cpp")):
        s = open(p).read()
        for m in re.finditer(r'extern "C"\s*(?:\{[^}]*?)?\s*\b(int|void|long)\s+((?:xfa|xg|f1|hq|hq2)\w*)\s*\(([^)]*)\)', s, re.S):
            ret, name, args = m.groups(); a = [x.strip() for x in args.replace("\n", " ").split(",") if x.strip()]
            ts = [cat(re.sub(r"\b\w+$", "", x).strip() if "*" not in x else x.split("*")[0] + "*") for x in a]
            exp.setdefault(name, []).append((os.path.basename(p), ret, ts))
        # functions inside an `extern "C" {` block (xfa_lib.cpp): signatures at line start
        if "extern \"C\" {" in s:
            blk = s[s.index('extern "C" {'):]
            for m in re.finditer(r'^(int|void|long)\s+(xfa\w*)\s*\(([^)]*)\)', blk, re.S | re.M):
                ret, name, args = m.groups(); a = [x.strip() for x in args.replace("\n", " ").split(",") if x.strip()]
                ts = [cat(re.sub(r"\b\w+$", "", x).strip() if "*" not in x else x.split("*")[0] + "*") for x in a]
                if not any(name == n and f == os.path.basename(p) for n, v in exp.items() for f, _, _ in v): exp.setdefault(name, []).append((os.path.basename(p), ret, ts))
    return exp
def parse_py():
    got = {}; called = {}
    ns = dict(ctypes=ctypes, vp=ctypes.c_void_p, VP=ctypes.c_void_p, i=ctypes.c_int, I=ctypes.c_int)
    for p in sorted(glob.glob(f"{R}/custom_nodes/*.py") + glob.glob(f"{R}/bench/*.py")):
        s = open(p).read()
        for m in re.finditer(r'\.((?:xfa|xg|f1|hq|hq2)\w*)\.argtypes\s*=\s*([^\n;]+)', s):
            try: v = eval(m.group(2).split("#")[0].strip(), ns); got.setdefault(m.group(1), []).append((os.path.basename(p), v))
            except Exception as e: got.setdefault(m.group(1), []).append((os.path.basename(p), f"UNEVALUABLE {e}"))
        for m in re.finditer(r'\b[A-Za-z_]\w*\.((?:xfa|xg|f1|hq|hq2)\w*)\(', s):
            if not re.search(r'argtypes', s[max(0, m.start() - 0):m.start()]): called.setdefault(m.group(1), set()).add(os.path.basename(p))
    return got, called
def py_cat(t):
    for k, v in CT.items():
        if t is v or (k == "int" and t is ctypes.c_int): return k
    return str(t)
exp, (got, called) = parse_c(), parse_py(); bad = 0
print(f"{'function':18s} {'C ret':5s} C args -> python argtypes verdict")
for name in sorted(exp):
    cs = exp[name]
    for f, ret, ts in cs:
        pys = [(pf, v) for pf, v in got.get(name, [])]
        if not pys:
            print(f"{name:18s} {ret:5s} ({f}) {len(ts)} args: {'NO argtypes anywhere' if name in called else 'not called from python'}" + ("  <-- CALLED WITHOUT argtypes" if name in called else "")); bad += name in called; continue
        for pf, v in pys:
            if isinstance(v, str): print(f"{name:18s} {pf}: {v}"); bad += 1; continue
            pc = [py_cat(x) for x in v]
            if pc == ts: print(f"{name:18s} {ret:5s} ({f}) ok in {pf} ({len(ts)} args)")
            else: print(f"{name:18s} MISMATCH ({f}) vs {pf}:\n   C : {ts}\n   Py: {pc}"); bad += 1
print("\nrestype: all exports return int or void; Python default restype is c_int -> return value is read as int (for `void` exports the value is undefined and must not be used).")
print("void exports:", sorted({n for n, v in exp.items() for _, r, _ in v if r == "void"}))
print(f"\naudit problems: {bad}")
