"""Fused INT8-DPAS tile selector + FAT-native sparse attention bridge (xfa/libsel_*.so + xfa/libfat_sp.so). NOT production; inactive unless sparse.cfg mode is "xsel" / "xsel_calib".
 calibrate(q, k, step, blk)  : accumulate per-head second moments Sq = q^T q, Sk = k^T k (bf16 [1,H,S,128] sdpa layout) into $XSEL_DIR/mom_{step}_{blk}.pt   (calibration seed only)
 attention(q, k, v, step, blk, keep, m): projection (bf16 DPAS) -> selector -> count-threshold list -> pack -> sparse FAT; returns [1,H,S,128] like sdpa.
Projection matrices: $XSEL_DIR/P_{step}_{blk}.pt = {"PA": [H,128,32], "PB": [H,128,32]} produced offline by bench/xsel_train.py from the moments (train seed != eval seed)."""
import os, ctypes, math, time, json, logging, torch, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xfa_guard import mk
XSEL_DIR = os.environ.get("XSEL_DIR", "/data/xepiflow/xsel"); P = ctypes.c_void_p; I = ctypes.c_int
_L = {}; _ws = {}; _P = {}; _mom = {}
def _libs():
    if not _L:
        sel = ctypes.CDLL(os.environ["XSEL_LIB"]); fat = ctypes.CDLL(os.environ["XFAT_SP_LIB"])
        sel.xsel_projk.argtypes = [P] * 5 + [ctypes.c_long, I, I, I]; sel.xsel_projq.argtypes = [P] * 5 + [ctypes.c_long, I, I, I, I, I, I, ctypes.c_float]
        sel.xsel_mass.argtypes = [P] * 7 + [I] * 5; sel.xsel_list.argtypes = [P] * 4 + [I] * 6; sel.xsel_list_h.argtypes = [P] * 5 + [I] * 6
        fat.xfat_pack.argtypes = [P] * 4 + [ctypes.c_long, I, I, I] + [P] * 6 + [ctypes.c_float]; fat.xfat_attn_sp.argtypes = [P] * 8 + [I] * 3 + [P, P, I]
        _L.update(sel=sel, fat=fat)
    return _L["sel"], _L["fat"]
def calibrate(q, k, step, blk):
    key = (step, blk); H = q.shape[1]
    if key not in _mom: _mom[key] = [torch.zeros(H, 128, 128, dtype=torch.float32, device=q.device), torch.zeros(H, 128, 128, dtype=torch.float32, device=q.device), 0]
    m = _mom[key]
    for s0 in range(0, q.shape[2], 2048):   # chunked: the 24 GB card is nearly full, no full-size fp32 copies
        qf = q[0, :, s0:s0 + 2048].float(); kf = k[0, :, s0:s0 + 2048].float(); m[0] += torch.bmm(qf.transpose(1, 2), qf); m[1] += torch.bmm(kf.transpose(1, 2), kf)
    m[2] += q.shape[2]
    os.makedirs(XSEL_DIR, exist_ok=True); torch.save({"Sq": m[0].cpu(), "Sk": m[1].cpu(), "n": m[2]}, f"{XSEL_DIR}/mom_{step}_{blk}.pt")
def _packT(Pm, dev): return Pm.to(dev).view(Pm.shape[0], 8, 8, 2, 4, 8).permute(0, 4, 1, 5, 2, 3).contiguous().to(torch.bfloat16).view(torch.int32).contiguous()
def _proj(step, blk, dev):
    from xfa_attn import _ws as XW   # cached INSIDE xfa_attn._ws so that release_ws frees it after every sampling run (the card is full; a resident copy forces a partial model load)
    key = ("xsel_P", step, blk, dev.index)
    if key not in XW:
        d = torch.load(f"{XSEL_DIR}/P_{step}_{blk}.pt", map_location="cpu"); XW[key] = (_packT(d["PA"], dev), _packT(d["PB"], dev))
    return XW[key]
def _errfile():
    f = XSEL_DIR + '/diag.on'
    return open(f).read().strip() if os.path.exists(f) else None   # diag.on contains the output jsonl path
_last = [None]; _T = {}; _TN = [0]; _logged = [False]
def _t(name, f):
    if not os.path.exists(XSEL_DIR + "/time.on"): return f()
    torch.xpu.synchronize(); t0 = time.time(); r = f(); torch.xpu.synchronize(); a = _T.setdefault(name, [0, 0.0]); a[0] += 1; a[1] += time.time() - t0; return r
def _report():
    if os.path.exists(XSEL_DIR + "/time.on") and _TN[0] % 96 == 0: logging.info("XSEL_TIME (ms/call, synchronised stages) " + " ".join(f"{k}: {v[1]/v[0]*1e3:.2f}" for k, v in _T.items()))
def _kh(keep, H, nkb0, dev):
    """keep: float, or per-head list (values >= 1.0 -> that head runs dense)"""
    kl = [keep] * H if isinstance(keep, (int, float)) else list(keep)
    return torch.tensor([nkb0 if x >= 1.0 else max(1, int(round(x * nkb0))) for x in kl], dtype=torch.int32, device=dev)
def attention(q, k, v, step, blk, keep=0.5, m=16, _full=False):
    """q,k,v: [1,H,S,128] bf16 (sdpa layout, any strides). keep: float or per-head list. XSEL_ERR=<file>: also compute the dense (keep=1) output and append per-head relL2 of this call (diagnostic, slow)."""
    out = _attention(q, k, v, step, blk, 1.0 if _full else keep, m)
    if not _full and os.path.exists(XSEL_DIR + '/dump.on') and not os.path.exists(f'{XSEL_DIR}/dump_{step}_{blk}.pt') and (step, blk) == (0, 10):   # one-shot debug dump (q,k,v inputs and the sparse output)
        torch.save({'q': q.cpu(), 'k': k.cpu(), 'v': v.cpu(), 'o': _last[0][:q.shape[2]].cpu(), 'keep': keep, 'm': m}, f'{XSEL_DIR}/dump_{step}_{blk}.pt')
    if not _full and _errfile():
        H = q.shape[1]; S = q.shape[2]; Ob = _last[0]; osp = Ob[:S].cpu()
        ref = _attention(q, k, v, step, blk, 1.0, m); errs = []
        for h in range(H):
            r_ = ref[0, h].float(); o_ = osp.view(S, H, 128)[:, h].to(q.device).float(); errs.append(((r_ - o_).norm() / r_.norm()).item())
        Ob[:S].copy_(osp.to(q.device)); out = Ob[:S].view(S, H, 128).transpose(0, 1).unsqueeze(0)
        with open(_errfile(), "a") as f: f.write(json.dumps({"step": step, "blk": blk, "keep": keep if isinstance(keep, (int, float)) else "per-head", "m": m, "err": errs}) + "\n")
    _last[0] = None   # never keep a reference to the workspace (release_ws must be able to free it)
    return out
def _attention(q, k, v, step, blk, keep, m):
    sel, fat = _libs(); dev = q.device; _, H, S, D = q.shape; assert D == 128 and m in (16, 32)
    qs = q[0].transpose(0, 1); ks = k[0].transpose(0, 1); vs = v[0].transpose(0, 1)
    assert qs.stride(2) == 1 and qs.stride(1) == 128 and qs.stride(0) == ks.stride(0) == vs.stride(0)
    _A = int(os.environ.get("XFA_LP_ALIGN", 16)); Lp = (S + _A - 1) // _A * _A; assert Lp % 16 == 0
    nkb0 = Lp // 16; nkb = (nkb0 + 15) // 16 * 16; G = (S + 127) // 128; NH = m // 16; kbT = S // 16; assert (nkb0 + 7) // 8 == G
    # share the big pack workspaces (QB/KA/VT/sq/sk/bk/O) with xfa_attn: the card is ~full, a second copy (0.8 GB) pushes the model into a partial load
    from xfa_attn import _ws as XW
    xk = (dev.index, H, Lp)
    if xk not in XW:
        n = H * Lp * D; XW[xk] = dict(Q8=mk((n // 4,), torch.int32, dev), K8=mk((n // 4,), torch.int32, dev), V=mk((n // 2,), torch.int32, dev), sq=mk((H * Lp,), torch.float32, dev), sk=mk((H * Lp,), torch.float32, dev), bk=mk((Lp,), torch.float32, dev), O=mk((Lp, H * D), torch.bfloat16, dev))
    X = XW[xk]; key = ("xsel", dev.index, H, Lp, m)
    if key not in XW:
        XW[key] = dict(LST=mk((H * G * nkb0,), torch.int32, dev), CNT=mk((H * G,), torch.int32, dev), PQ=mk((H * G * NH * 128,), torch.int32, dev), SQ=mk((H * G * NH * 16,), torch.float32, dev),
                        PK=mk((H * nkb * 16 * 8,), torch.int32, dev), SKB=mk((H * nkb,), torch.float32, dev), BK=mk((nkb * 16,), torch.float32, dev), MASS=mk((H * G * NH * nkb,), torch.float32, dev))
        XW[key]["BK"].fill_(0); XW[key]["BK"][S:] = -1e30
    w = dict(XW[key], QB=X["Q8"], KA=X["K8"], VT=X["V"], sq=X["sq"], sk=X["sk"], bk=X["bk"], O=X["O"]); _last[0] = w["O"] if (_errfile() or os.path.exists(XSEL_DIR + "/dump.on")) else None; qp = torch.xpu.current_stream(dev).sycl_queue; p = lambda n_: w[n_].data_ptr(); PA, PB = _proj(step, blk, dev); mul = (1.0 / math.sqrt(D)) * 1.4426950408889634
    _t('pack', lambda: fat.xfat_pack(qp, qs.data_ptr(), ks.data_ptr(), vs.data_ptr(), qs.stride(0), H, S, Lp, p("QB"), p("KA"), p("VT"), p("sq"), p("sk"), p("bk"), mul))
    _t('projk', lambda: sel.xsel_projk(qp, ks.data_ptr(), PB.data_ptr(), p("PK"), p("SKB"), ks.stride(0), S, H, nkb))
    _t('projq', lambda: sel.xsel_projq(qp, qs.data_ptr(), PA.data_ptr(), p("PQ"), p("SQ"), qs.stride(0), S, H, G, NH, 128 // m, 128 // m // 2, mul))
    _t('mass', lambda: sel.xsel_mass(qp, p("PQ"), p("PK"), p("SQ"), p("SKB"), p("BK"), p("MASS"), H, G, NH, nkb, kbT))
    KH = _kh(keep, H, nkb0, dev); _t('list', lambda: sel.xsel_list_h(qp, p("MASS"), p("LST"), p("CNT"), KH.data_ptr(), H * G, G, NH, nkb, nkb0, nkb0))
    _t('attn', lambda: fat.xfat_attn_sp(qp, p("QB"), p("KA"), p("VT"), p("sq"), p("sk"), p("bk"), p("O"), H, Lp, int(os.environ.get("XFAT_NB", 12)), p("LST"), p("CNT"), nkb0))
    _TN[0] += 1; _report()
    if not _logged[0]: _logged[0] = True; logging.info(f"xsel_attn ACTIVE: H={H} S={S} m={m} keep={keep if isinstance(keep,(int,float)) else 'per-head'} step={step} blk={blk}")
    return w["O"][:S].view(S, H, D).transpose(0, 1).unsqueeze(0)
