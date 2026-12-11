"""GPU job guard: every GPU job of the autosearch / test scripts goes through run(). Stops follow-on jobs after the first fault.
 - quarantine flag /data/xepiflow/quarantine/cardN.json is created at the FIRST sign of a fault (DEVICE_LOST / UR_RESULT_ERROR / level_zero backend failed in the job output, a timeout, or a new kernel-log error for the card since the job started);
   while it exists run() REFUSES (rc=97, nothing started) for that card, and every registered waiting/running job of this guard is asked to stop (SIGTERM only, never SIGKILL).
 - evidence saved under /data/xepiflow/quarantine/evidence_<ts>_<label>/: job argv/env subset, stdout/stderr, kernel-log excerpt, md5 + build sidecar (<lib>.build.json if present) of every lib named in env, devcoredump copy if readable.
 - clearing: `python3 bench/gpu_guard.py clear N` requires bench/gpu_health.py N to pass in fresh processes (it refuses within 10 min of an error) and removes the flag; no time-based auto-clear.
Cards: 0 -> 0000:03:00.0 (flock /tmp/b60.lock), 1 -> 0000:08:00.0 (flock /tmp/b60_gpu1.lock, ZE_AFFINITY_MASK=1)."""
import os, sys, json, time, subprocess, signal, hashlib, shutil, re, threading, fcntl
BDF = {0: "0000:03:00.0", 1: "0000:08:00.0"}; LOCK = {0: "/tmp/b60.lock", 1: "/tmp/b60_gpu1.lock"}
QDIR = os.environ.get("GPU_GUARD_QDIR", "/data/xepiflow/quarantine"); os.makedirs(QDIR, exist_ok=True)
MARKERS = re.compile(r"DEVICE_LOST|UR_RESULT_ERROR|level_zero backend failed|PI_ERROR_DEVICE|ZE_RESULT_ERROR|Engine reset|CAT error")
KERR = re.compile(r"(CAT error|Engine reset|reset failed|TLB invalidation fence timeout|wedged|Timedout job|Fault response|exec queue reset)")
_jobs = {}; _lk = threading.Lock()
def qpath(card): return f"{QDIR}/card{card}.json"
def quarantined(card): return os.path.exists(qpath(card))
def _klog(card, since):
    out = subprocess.run(["journalctl", "-k", "--since", since, "--utc", "--no-pager"], capture_output=True, text=True).stdout
    return [l for l in out.splitlines() if f"xe {BDF[card]}" in l and KERR.search(l)]
def _md5(p):
    try: return hashlib.md5(open(p, "rb").read()).hexdigest()
    except Exception as e: return f"unreadable:{e}"
def abort_waiting(card, why):
    with _lk: items = list(_jobs.items())
    for pid, (c, lab) in items:
        if c == card:
            try: os.kill(pid, signal.SIGTERM)
            except ProcessLookupError: pass
def _evidence(card, label, argv, env, out, err, klines, since, reason):
    ts = time.strftime("%Y%m%d_%H%M%S", time.gmtime()); d = f"{QDIR}/evidence_{ts}_{re.sub('[^A-Za-z0-9_.-]', '_', label)}"; os.makedirs(d, exist_ok=True)
    libs = {k: v for k, v in env.items() if k.endswith("_LIB") or k.startswith("XFA_") or k in ("ZE_AFFINITY_MASK", "XG_LIB")}
    info = dict(time_utc=ts, card=card, bdf=BDF[card], label=label, reason=reason, argv=argv, env=libs, libs={k: dict(path=v, md5=_md5(v), build=(json.load(open(v + ".build.json")) if os.path.exists(v + ".build.json") else None)) for k, v in libs.items() if v.endswith(".so")},
                kernel_log=klines[-40:])
    json.dump(info, open(f"{d}/info.json", "w"), indent=1); open(f"{d}/stdout.txt", "w").write(out[-20000:]); open(f"{d}/stderr.txt", "w").write(err[-20000:])
    core = f"/sys/class/drm/card{card}/device/devcoredump/data"
    try: shutil.copyfile(core, f"{d}/devcoredump.bin"); info["devcoredump"] = "copied"
    except Exception as e: info["devcoredump"] = f"not readable: {e}"
    json.dump(info, open(f"{d}/info.json", "w"), indent=1); return d, info
def run(card, argv, env=None, timeout=900, label="job", cwd=None):
    """returns (rc, stdout, stderr, status) ; status in ok | failed | GPU_FAULT | REFUSED.
    The card lock is held by THIS process from before the job starts until the fault decision + quarantine flag are written, so a queued job cannot slip in between a failure and the quarantine."""
    env = dict(env or {}); env.setdefault("ZE_AFFINITY_MASK", str(card))
    fd = os.open(LOCK[card], os.O_RDWR | os.O_CREAT, 0o666)
    try:
        while True:                                   # waiting jobs poll: they give up as soon as the card gets quarantined while they wait
            if quarantined(card): return 97, "", f"REFUSED: card{card} is quarantined ({qpath(card)})", "REFUSED"
            try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB); break
            except BlockingIOError: time.sleep(0.5)
        if quarantined(card): return 97, "", f"REFUSED after lock: card{card} is quarantined", "REFUSED"
        since = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
        p = subprocess.Popen(argv, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=cwd)
        with _lk: _jobs[p.pid] = (card, label)
        reason = None
        try: out, err = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            p.send_signal(signal.SIGTERM); reason = f"timeout {timeout}s (SIGTERM sent, never SIGKILL)"
            try: out, err = p.communicate(timeout=120)
            except subprocess.TimeoutExpired: out, err = "", "(still alive after SIGTERM; left running, card quarantined)"
        finally:
            with _lk: _jobs.pop(p.pid, None)
        time.sleep(0.5); kl = _klog(card, since); txt = (out or "") + (err or "")
        if reason is None and MARKERS.search(txt): reason = "error marker in job output: " + MARKERS.search(txt).group(0)
        if reason is None and kl: reason = "new kernel-log error since job start"
        if reason:
            d, info = _evidence(card, label, argv, env, out or "", err or "", kl, since, reason)
            json.dump(dict(reason=reason, label=label, evidence=d, since=since), open(qpath(card), "w"), indent=1); abort_waiting(card, reason)
            return p.returncode if p.returncode is not None else -1, out, err, "GPU_FAULT"
        return p.returncode, out, err, ("ok" if p.returncode == 0 else "failed")
    finally:
        os.close(fd)                                   # releases the flock only after the quarantine decision
if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "clear":
        c = int(sys.argv[2]); here = os.path.dirname(os.path.abspath(__file__))
        r = subprocess.run([sys.executable, f"{here}/gpu_health.py", str(c)], capture_output=True, text=True); print(r.stdout[-1500:], r.stderr[-300:])
        if r.returncode == 0 and os.path.exists(qpath(c)): os.rename(qpath(c), qpath(c) + f".cleared_{int(time.time())}"); print(f"card{c} quarantine cleared (health check passed)")
        else: print(f"card{c} NOT cleared (health rc={r.returncode})"); sys.exit(1)
    elif len(sys.argv) >= 3 and sys.argv[1] == "status": print(open(qpath(int(sys.argv[2]))).read() if quarantined(int(sys.argv[2])) else "not quarantined")
