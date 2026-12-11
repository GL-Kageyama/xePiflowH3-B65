"""No-GPU pseudo-fault test of gpu_guard (uses a temp quarantine dir; the jobs are plain python/sleep processes that never touch a GPU)."""
import os, sys, tempfile, time, threading, json
os.environ["GPU_GUARD_QDIR"] = tempfile.mkdtemp(prefix="gg_test_"); sys.path.insert(0, os.path.dirname(__file__))
import gpu_guard as g
PY = sys.executable; mark = os.path.join(os.environ["GPU_GUARD_QDIR"], "B_ran.txt"); res = {}
# 1) healthy job
rc, o, e, st = g.run(1, [PY, "-c", "print('ok')"], label="healthy"); assert st == "ok" and not g.quarantined(1), (rc, st)
# 2) job B queued behind job A on the same card lock; A fails with a fake DEVICE_LOST marker -> B must never run, and later jobs are refused
A = "import time,sys; time.sleep(3); print('level_zero backend failed with error: 20 (UR_RESULT_ERROR_DEVICE_LOST)'); sys.exit(1)"
B = f"open({mark!r},'w').write('B ran')"
def jb(): res["B"] = g.run(1, [PY, "-c", B], label="queued_B")
def ja(): res["A"] = g.run(1, [PY, "-c", A], label="faulting_A", env={"XFA_LIB": "/home/shi3z/xepiflow/xfa/libxg_test_s4.so"})
ta = threading.Thread(target=ja); ta.start(); time.sleep(1); tb = threading.Thread(target=jb); tb.start(); ta.join(); tb.join()
assert res["A"][3] == "GPU_FAULT", res["A"][3]; assert g.quarantined(1); assert not os.path.exists(mark), "queued job B ran after the fault!"
print("A:", res["A"][3], "| B status:", res["B"][3], "rc", res["B"][0], "| B command executed:", os.path.exists(mark))
# 3) later job on the faulted card is refused; another card is unaffected
rc, o, e, st = g.run(1, [PY, "-c", "print('should not run')"], label="after_fault"); assert st == "REFUSED" and rc == 97 and "should not run" not in o
rc, o, e, st = g.run(0, [PY, "-c", "print('card0 ok')"], label="other_card"); print("after fault, same card ->", "REFUSED", "| other card ->", st)
ev = json.load(open(g.qpath(1)))["evidence"]; print("evidence:", sorted(os.listdir(ev))); info = json.load(open(ev + "/info.json")); print("saved:", {k: (v if k in ("reason", "label") else "...") for k, v in info.items() if k in ("reason", "label", "libs", "devcoredump")}); 
print("PASS: fault -> quarantine, queued job never executed, later jobs refused, evidence saved")
