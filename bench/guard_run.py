"""usage: guard_run.py CARD LABEL TIMEOUT -- cmd...   runs cmd through gpu_guard.run (flock, fault detection, quarantine); env passes through."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__)); import gpu_guard
c = int(sys.argv[1]); lab = sys.argv[2]; to = int(sys.argv[3]); argv = sys.argv[sys.argv.index("--") + 1:]
rc, out, err, st = gpu_guard.run(c, argv, env=dict(os.environ), timeout=to, label=lab)
print(out); print(err[-1500:], file=sys.stderr); print(f"[guard] status={st} rc={rc}"); sys.exit(0 if st == "ok" else 1)
