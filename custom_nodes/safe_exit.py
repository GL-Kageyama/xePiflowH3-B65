"""SAFE_EXIT=1: on SIGTERM/SIGINT/normal exit, make sure every queued GPU job has finished before the process (and its Level Zero context / USM allocations) is torn down.
Order: (1) ask the current prompt to stop at the next safe point (ComfyUI interrupt flag), (2) wait until the executor is idle, (3) torch.xpu.synchronize() on every device (blocks for as long as the
GPU needs - never abandons in-flight work), (4) drop module workspaces + empty_cache, (5) exit. Never escalates to a kill; if the GPU is hung this blocks, which is the intended failure mode
(a human decides) rather than tearing down a context with pending copies/kernels (the 2026-12-11 00:12 BCS reset + -ENOENT fault happened during teardown of a hung job)."""
import os
if os.environ.get("SAFE_EXIT", "1") == "1":
    import atexit, signal, sys, time, threading, logging
    import torch
    _done = {"v": False}
    def _quiesce(reason):
        if _done["v"]: return
        _done["v"] = True; t0 = time.time()
        try:
            import comfy.model_management as mm
            mm.interrupt_current_processing(True)
            import server as _srv
            ps = getattr(_srv.PromptServer, "instance", None)
            while ps is not None and (time.time() - t0) < 120:
                q = ps.prompt_queue.get_current_queue_volatile()
                if not q[0]: break
                time.sleep(0.5)
        except Exception as e: logging.warning(f"[safe_exit] queue wait skipped: {e}")
        try:
            for d in range(torch.xpu.device_count()):
                with torch.xpu.device(d): torch.xpu.synchronize()
            for k, m in list(sys.modules.items()):
                if k.split(".")[-1] in ("int8fast", "xfa_attn", "xfa_sparse2"):
                    for a in ("_POOL", "_SCR", "_SGC", "_ws", "_WS", "_BUF", "_cache"):
                        x = getattr(m, a, None)
                        if isinstance(x, dict): x.clear()
            torch.xpu.synchronize(); torch.xpu.empty_cache()
            print(f"[safe_exit] {reason}: all GPU work synchronised, workspaces released ({time.time() - t0:.1f} s)", flush=True)
        except Exception as e: print(f"[safe_exit] {reason}: synchronise failed: {e}", flush=True)
    def _handler(sig, frm):
        threading.Thread(target=lambda: (_quiesce(signal.Signals(sig).name), os._exit(0)), daemon=False).start()   # exit only AFTER quiesce completes; main thread keeps serving meanwhile
    for s in (signal.SIGTERM, signal.SIGINT):
        try: signal.signal(s, _handler)
        except ValueError: pass
    atexit.register(lambda: _quiesce("atexit"))
NODE_CLASS_MAPPINGS = {}
