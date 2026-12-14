"""CPU-only study: split INT8 activation a = 16*a_hi + a_lo (and weight w = 16*w_hi + w_lo) into 4-bit planes; s4xs4 base product + corrections.
Real captured activations (/data/xepiflow/acts), real int8 checkpoint weights, row splits / output-channel subsample from w4_eval json
(calib rows select, TEST rows evaluate; 1024 output channels). Error = ||Y-Yref||_F/||Yref||_F, Yref = fp32 rotated X @ dequantised int8 W^T (INT8 itself is NOT 0).
Representation: a_hi=floor(a/16) in [-8,7] (s4), a_lo=a-16*a_hi in [0,15] (u4); same for w. DPAS supports u4xs4 / u4xu4 per-operand precision.
Base (uncorrected unit) = (16a_hi+8)(16w_hi+8) = 256 a_hi w_hi + 128 a_hi.1 + 128 1.w_hi + 64 : one s4xs4 product + rank-1 epilogue terms (row sum of a_hi, col sum of w_hi).
Cost model, units of one full INT8 pass: s4 pass = 0.5. 4-product correction: uncorrected unit 0.5, corrected 2.0 -> 0.5+1.5c.
 Alternative (s8 fallback for a corrected unit, int8 copies of a and w also resident): corrected 1.0 -> 0.5+0.5c.
usage: w4split_cpu.py [layer...]  (default 12 layers); writes json to $W4SPLIT_OUT (default /tmp/claude-1000/s/165048422719/scratchpad)
"""
import sys, os, json, struct, time, torch
torch.set_num_threads(os.cpu_count()); torch.manual_seed(0)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "custom_nodes"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
CK = "/data/xepiflow/ComfyUI/models/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors"
fh = open(CK, "rb"); n_ = struct.unpack("<Q", fh.read(8))[0]; hd = json.loads(fh.read(n_)); base = 8 + n_
def get(k):
    v = hd[k]; fh.seek(base + v["data_offsets"][0]); b = bytearray(fh.read(v["data_offsets"][1] - v["data_offsets"][0]))
    return torch.frombuffer(b, dtype={"I8": torch.int8, "F32": torch.float32}[v["dtype"]]).reshape(v["shape"])
OUT = os.environ.get("W4SPLIT_OUT", "/tmp/claude-1000/s/165048422719/scratchpad")
NSUB = 1024
CG = [0, .05, .1, .15, .2, .25, .33, .5, .67, .75, .9, 1.0]
def nrm(t): return t.double().pow(2).sum().item()
def spearman(a, b):
    ra = a.argsort().argsort().float(); rb = b.argsort().argsort().float(); ra -= ra.mean(); rb -= rb.mean(); return float((ra * rb).sum() / (ra.norm() * rb.norm()))
def pearson(a, b):
    a = a.double() - a.double().mean(); b = b.double() - b.double().mean(); return float((a * b).sum() / (a.norm() * b.norm()))
def split(t):                                  # int-valued float tensor in [-127,127] -> (hi s4, lo u4)
    hi = torch.floor(t / 16); return hi, t - 16 * hi
def act_int(X):                                # per-token symmetric int8
    s = (X.abs().amax(1, keepdim=True) / 127).clamp_(min=1e-10); return torch.round(X / s).clamp_(-127, 127), s
def gptq_mixed(W, Hinv, cor, block=128):
    """GPTQ over int-weight units; uncorrected columns -> grid 16q+8 (q in [-8,7]) (= w_hi plane), corrected columns -> int8 grid. Hinv: upper Cholesky of H^-1."""
    N, K = W.shape; Wq = W.clone(); Q = torch.zeros_like(W)
    for i0 in range(0, K, block):
        i1 = min(i0 + block, K); Wb = Wq[:, i0:i1].clone(); Eb = torch.zeros_like(Wb); Hb = Hinv[i0:i1, i0:i1]
        for j in range(i1 - i0):
            w = Wb[:, j]
            q = torch.round(w).clamp_(-127, 127) if cor[i0 + j] else torch.round((w - 8) / 16).clamp_(-8, 7) * 16 + 8
            Q[:, i0 + j] = q; e = (w - q) / Hb[j, j]; Wb[:, j:] -= e[:, None] * Hb[j, j:][None, :]; Eb[:, j] = e
        Wq[:, i1:] -= Eb @ Hinv[i0:i1, i1:]
    return Q
def mincross(cs, es, thr):
    """smallest c on grid (linear interp between points) with err<=thr; None if never"""
    for i in range(len(cs)):
        if es[i] <= thr:
            if i == 0: return cs[0]
            return cs[i - 1] + (cs[i] - cs[i - 1]) * (es[i - 1] - thr) / (es[i - 1] - es[i])
    return None

def run(name, do_gptq=True):
    t0 = time.time(); ev = json.load(open(f"/data/xepiflow/w4eval/w4eval_{name}.json")); rows = ev["rows"]; K = ev["K"]
    sub = torch.tensor(ev["out_channels"][:NSUB]); x = torch.load(f"/data/xepiflow/acts/{name}.pt").float()
    w = get(name + ".weight"); ws = get(name + ".weight_scale").reshape(-1, 1)[sub]; wi = w[sub].float()                      # int8 weights, rotated (production) basis
    Hp = _build_hadamard(256, device="cpu", dtype=torch.bfloat16).float()
    rt = lambda a: (a.reshape(len(a), K // 256, 256) @ Hp).reshape(len(a), K)
    Xc, Xt = rt(x[torch.tensor(rows["calib"])]), rt(x[torch.tensor(rows["test"])])
    Wdq = wi * ws; refc, reft = Xc @ Wdq.t(), Xt @ Wdq.t()
    wh, wl = split(wi); wmid = 16 * wh + 8; N = len(sub)
    d = dict(layer=name, N=N, K=K, ntest=len(Xt), ncal=len(Xc))
    P = {}                                                                                      # per split precomputed
    for tag, X, ref in (("c", Xc, refc), ("t", Xt, reft)):
        ai, s = act_int(X); ah, al = split(ai); amid = 16 * ah + 8; f = s * ws.t()                  # f[n,N] dequant factor
        P[tag] = dict(X=X, ref=ref, ai=ai, ah=ah, al=al, amid=amid, s=s, f=f, Yex=(ai @ wi.t()) * f, Ybase=(amid @ wmid.t()) * f)
    # ---------- Task 1: exactness ----------
    ai, ah, al = P["t"]["ai"].double(), P["t"]["ah"].double(), P["t"]["al"].double(); wd, whd, wld = wi.double(), wh.double(), wl.double()
    ex = ai @ wd.t(); dec = 256 * (ah @ whd.t()) + 16 * (ah @ wld.t()) + 16 * (al @ whd.t()) + al @ wld.t()
    assert (ex - dec).abs().max().item() == 0.0
    parts = [ah @ whd.t(), ah @ wld.t(), al @ whd.t(), al @ wld.t()]
    # per-product int32 partial range over full K and worst-case bound (K*max|a|*max|w|)
    d["exact"] = dict(maxabs_diff=0.0, hi_range=[int(P["t"]["ah"].min()), int(P["t"]["ah"].max())], lo_range=[int(P["t"]["al"].min()), int(P["t"]["al"].max())],
                      whi_range=[int(wh.min()), int(wh.max())], wlo_range=[int(wl.min()), int(wl.max())], max_int8_acc=float(ex.abs().max()),
                      max_hihi=float(parts[0].abs().max()), bound_int32_hihi=K * 64, bound_int8=K * 127 * 127, int32_limit=2 ** 31)
    # ---------- base errors ----------
    et = lambda Y: nrm(Y - reft) ** 0.5 / nrm(reft) ** 0.5
    pt = P["t"]
    Yfloor = 256 * (pt["ah"] @ wh.t()) * pt["f"]
    d["E_int8"] = et(pt["Yex"]); d["E_base_mid"] = et(pt["Ybase"]); d["E_base_floor_nooffset"] = et(Yfloor)
    # activation-only / weight-only bounds (NOT executable: s4xs8 absent)
    d["E_A8_Whi(mid)"] = et((pt["ai"] @ wmid.t()) * pt["f"]); d["E_Ahi(mid)_W8"] = et((pt["amid"] @ wi.t()) * pt["f"])
    # 3 correction products individually (base + one)  [each +0.5]
    ahd, ald, whd2, wld2 = pt["ah"], pt["al"], wh, wl
    ys = {"+hi*lo(w)": 16 * (ahd @ wld2.t()), "+lo(a)*hi": 16 * (ald @ whd2.t()), "+lo*lo": ald @ wld2.t()}
    # correct decomposition: base-mid vs floor: report error of single added products on top of floor-base without offsets
    d["E_floor+products"] = {k: et((256 * (ahd @ whd2.t()) + v) * pt["f"]) for k, v in ys.items()}
    d["E_floor+hi*lo+lo*hi"] = et((256 * (ahd @ whd2.t()) + ys["+hi*lo(w)"] + ys["+lo(a)*hi"]) * pt["f"])
    # ---------- (a) K-block ----------
    d["kblock"] = {}
    for bs in (64, 128, 256):
        nb = K // bs; Ec = torch.zeros(nb); Pr1 = torch.zeros(nb); Pr2 = torch.zeros(nb); Et = torch.zeros(nb); Pt1 = torch.zeros(nb); Pt2 = torch.zeros(nb)
        D = []
        for tag in ("c", "t"):
            p = P[tag]
            ares = p["ai"] - p["amid"]; wres = wi - wmid          # a - mid product, residual in int units (range -8..7 w/ clipping at top)
            for b in range(nb):
                sl = slice(b * bs, (b + 1) * bs)
                Db = ((p["ai"][:, sl] @ wi[:, sl].t()) - (p["amid"][:, sl] @ wmid[:, sl].t())) * p["f"]
                e = nrm(Db)
                # residual-energy proxies: P1 = sum s^2 |a_res|^2 (activation lo-part energy);  P2 = P1*|W_b|^2(dequantised)+ |a_b|^2*|w_res|^2 (out-contribution style)
                r1 = ((ares[:, sl] ** 2).sum(1) * p["s"][:, 0] ** 2).sum().item()
                wn2 = ((wi[:, sl] * ws) ** 2).sum().item() / N
                an2 = (p["X"][:, sl] ** 2).sum().item(); wr2 = ((wres[:, sl] * ws) ** 2).sum().item() / N
                r2 = r1 * wn2 + an2 * wr2
                if tag == "c": Ec[b] = e; Pr1[b] = r1; Pr2[b] = r2
                else: Et[b] = e; Pt1[b] = r1; Pt2[b] = r2; D.append(Db)
        D = torch.stack(D)                                                      # [nb,n,N] test
        e0 = pt["Ybase"] - reft; err = lambda sel: nrm(e0 + D[sel].sum(0)) ** 0.5 / nrm(reft) ** 0.5 if len(sel) else nrm(e0) ** 0.5 / nrm(reft) ** 0.5
        def curve(order): return [err(order[: int(round(c * nb))]) for c in CG]
        g = torch.Generator().manual_seed(5); rnd = torch.randperm(nb, generator=g)
        E0 = et(pt["Ybase"]); kb = dict(
            observed_calib=curve(Ec.argsort(descending=True)), resid_P1=curve(Pr1.argsort(descending=True)), resid_P2=curve(Pr2.argsort(descending=True)),
            random=curve(rnd), oracle_test=curve(Et.argsort(descending=True)), sqrt_law=[E0 * (1 - c) ** 0.5 for c in CG])
        kb["corr_calibEnergy_vs_testEnergy"] = (pearson(Ec, Et), spearman(Ec, Et))
        kb["corr_P1_vs_testEnergy"] = (pearson(Pt1, Et), spearman(Pt1, Et)); kb["corr_P2_vs_testEnergy"] = (pearson(Pt2, Et), spearman(Pt2, Et))
        kb["corr_P1calib_vs_calibEnergy"] = (pearson(Pr1, Ec), spearman(Pr1, Ec))
        kb["energy_cv"] = float(Et.std() / Et.mean()); kb["top10pct_share"] = float(Et.sort(descending=True).values[: max(1, nb // 10)].sum() / Et.sum())
        d["kblock"][bs] = kb; del D
        # GPTQ weights for the w_hi plane (block 128 only), calibration Hessian
        if bs == 128 and do_gptq:
            H = (Xc.t() @ Xc) / len(Xc); dm = torch.diag(H).mean(); H += torch.eye(K) * 0.01 * dm; dead = torch.diag(H) == 0; H[dead, dead] = 1
            Hinv = torch.linalg.cholesky(torch.cholesky_inverse(torch.linalg.cholesky(H.double())), upper=True).float(); del H
            order = Ec.argsort(descending=True); gp = {}
            for c in (0, .25, .5, .75, .9):
                cor_b = torch.zeros(nb, dtype=torch.bool); cor_b[order[: int(round(c * nb))]] = True; cor = cor_b.repeat_interleave(bs)
                Wq = gptq_mixed(wi, Hinv, cor)
                Y = ((pt["amid"][:, ~cor] @ Wq[:, ~cor].t()) + (pt["ai"][:, cor] @ Wq[:, cor].t())) * pt["f"]; gp[c] = et(Y)
            kb["gptq_observed_calib"] = gp; del Hinv
    # ---------- (b) output tile ----------
    d["tile"] = {}
    for T in (128, 256):
        nt = N // T; col = lambda Y, ref: ((Y - ref) ** 2).double().sum(0).reshape(nt, T).sum(1)
        cb_c, cx_c = col(P["c"]["Ybase"], refc), col(P["c"]["Yex"], refc); cb_t, cx_t = col(pt["Ybase"], reft), col(pt["Yex"], reft)
        tot = nrm(reft); gain_c, gain_t = cb_c - cx_c, cb_t - cx_t
        def tcurve(order): return [((cb_t.sum() - gain_t[order[: int(round(c * nt))]].sum()).item() / tot) ** 0.5 for c in CG]
        rnd = torch.randperm(nt, generator=torch.Generator().manual_seed(6))
        d["tile"][T] = dict(observed_calib=tcurve(gain_c.argsort(descending=True)), random=tcurve(rnd), oracle_test=tcurve(gain_t.argsort(descending=True)),
                            corr_calib_vs_test=(pearson(gain_c, gain_t), spearman(gain_c, gain_t)), cv=float(gain_t.std() / gain_t.mean()))
    # ---------- (c) token rows ----------
    n = len(Xt); rb = ((pt["Ybase"] - reft) ** 2).double().sum(1); rx = ((pt["Yex"] - reft) ** 2).double().sum(1); gain = rb - rx; tot = nrm(reft)
    def rcurve(order): return [((rb.sum() - gain[order[: int(round(c * n))]].sum()).item() / tot) ** 0.5 for c in CG]
    sc = pt["s"][:, 0] ** 2                                                   # runtime-known proxy: err ~ s_tok^2 (a_res energy ~ constant)
    rn = ((pt["X"] ** 2).sum(1))                                              # alt proxy: row energy
    d["row"] = dict(runtime_s2=rcurve(sc.argsort(descending=True)), runtime_rowenergy=rcurve(rn.argsort(descending=True)), oracle=rcurve(gain.argsort(descending=True)),
                    random=rcurve(torch.randperm(n, generator=torch.Generator().manual_seed(7))),
                    corr_s2_vs_rowgain=(pearson(sc, gain), spearman(sc, gain)), corr_rowenergy_vs_gain=(pearson(rn, gain), spearman(rn, gain)),
                    corr_rowgain_calib_s2_transfer=None)
    # row error ratio base / exact (INT8) sanity
    d["row"]["median_row_rel_err_base"] = float((rb / (reft.double() ** 2).sum(1)).sqrt().median()); d["row"]["cv_gain"] = float(gain.std() / gain.mean())
    d["time_s"] = time.time() - t0
    return d
def interp(cs, es, c): return es[CG.index(c)]
if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or [f"blocks.{b}.{m}" for b in (2, 25, 47) for m in ("attn.qkv_proj", "attn.out_proj", "mlp.fc1", "mlp.fc2")]
    os.makedirs(OUT, exist_ok=True)
    for nm in names:
        fn = f"{OUT}/w4split_{nm}.json"
        if os.path.exists(fn) and "--force" not in sys.argv: print("skip", nm); continue
        d = run(nm); json.dump(d, open(fn, "w"))
        k = d["kblock"][128]
        print(f"{nm}: E_int8 {d['E_int8']:.4f} E_base(mid) {d['E_base_mid']:.4f} floor-nooff {d['E_base_floor_nooffset']:.4f} | kblock128 c=.5 obs {k['observed_calib'][CG.index(.5)]:.4f} rnd {k['random'][CG.index(.5)]:.4f} | {d['time_s']:.0f}s", flush=True)
