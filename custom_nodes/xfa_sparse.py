"""Block-sparse INT8 attention on the Xe2 ESIMD kernel (xfa/libxfa8.so, FAS): Spark-style Reblock + tile-mean top-k + Reweight,
with the K/V loop driven by per-64-query-tile index lists. Builder is torch (gathers into the kernel's virtual key order)."""
import math, ctypes, torch, torch.nn.functional as F
from spark_attn import reblock, T
from xfa_attn import _L, _ws
LOG2E = 1.4426950408889634

def _lib():
    L = _L()
    if not hasattr(L, "_sp"):
        L.xfa_sparse_pack.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_long, ctypes.c_long] + [ctypes.c_int] * 5 + [ctypes.c_void_p] * 8 + [ctypes.c_float]
        L.xfa_sparse_attn.argtypes = [ctypes.c_void_p] * 13 + [ctypes.c_int] * 5
        L._sp = True
    return L

@torch.no_grad()
def xfa_sparse_attention(q, k, v, V0, rho=0.2, hc=14, G=2, NB=4, timing=None, perm_in=None, ret_perm=False):
    """q,k,v [1,H,L,D] bf16 views of [L,H,D] storage. Returns [1,H,L,D] (view of a token-major [L,H*D] buffer)."""
    _, H, S, D = q.shape; dev = q.device; sc = 1 / math.sqrt(D)
    nv = S - V0; nt = nv // T; vid = nt * T
    sink_idx = torch.cat([torch.arange(0, V0), torch.arange(V0 + vid, S)]).to(dev); ns = sink_idx.numel()
    nsp = (ns + 63) // 64 * 64                      # exact-query rows padded to a 64 tile (also key sink rows, multiple of 32 suffices; 64 keeps tiles aligned)
    ntp = (nt + 31) // 32 * 32                      # representative rows padded to 32
    kk = max(1, round(rho * nt))
    import time as _t
    def _tick(n):
        if timing is not None: torch.xpu.synchronize(); timing[n] = timing.get(n, 0) + _t.time() * 1e3 - timing.get('_t', _t.time() * 1e3); timing['_t'] = _t.time() * 1e3
    if timing is not None: torch.xpu.synchronize(); timing['_t'] = _t.time() * 1e3
    q0, k0, v0 = q[0], k[0], v[0]                   # [H,S,D] strided views
    perm = (reblock(k0[:, V0:V0 + vid]) + V0) if perm_in is None else perm_in         # [H,vid] absolute token ids
    _tick('reblock')
    Lq = nsp + vid; Lk = nsp + vid + ntp
    rows_q = torch.zeros(Lq, H, D, dtype=q.dtype, device=dev); rows_k = torch.zeros(Lk, H, D, dtype=q.dtype, device=dev); rows_v = torch.zeros_like(rows_k)
    rows_q[:ns] = q0[:, sink_idx].transpose(0, 1); rows_k[:ns] = k0[:, sink_idx].transpose(0, 1); rows_v[:ns] = v0[:, sink_idx].transpose(0, 1)
    nsb = nsp // 32; vb0 = nsp // 32; rb0 = (nsp + vid) // 32; nrb = ntp // 32
    nb_v = nsb + 2 * kk + nrb                       # list length of a video tile
    nb_e = nsb + vid // 32                          # exact tiles: sinks + every video block
    lst_v = torch.empty(H, nt, nb_v, dtype=torch.int32, device=dev); bias_v = torch.zeros(H, nt, nb_v, 32, dtype=torch.float32, device=dev)
    for h0 in range(0, H, hc):
        hs = slice(h0, min(H, h0 + hc)); hh = hs.stop - hs.start; ar = torch.arange(hs.start, hs.stop, device=dev)[:, None]
        p = perm[hs]
        Kt = k0[ar, p].view(hh, nt, T, D); Vt = v0[ar, p].view(hh, nt, T, D); Qt = q0[ar, p].view(hh, nt, T, D)
        rows_q[nsp:, hs] = Qt.reshape(hh, vid, D).transpose(0, 1); rows_k[nsp:nsp + vid, hs] = Kt.reshape(hh, vid, D).transpose(0, 1); rows_v[nsp:nsp + vid, hs] = Vt.reshape(hh, vid, D).transpose(0, 1)
        kbar = Kt.float().mean(2); R = torch.einsum("hid,hjd->hij", Qt.float().mean(2), kbar) * sc
        R = R + torch.diag_embed(torch.full((hh, nt), float("inf"), device=dev))
        sel = R.topk(kk, dim=-1).indices
        keep = torch.zeros(hh, nt, nt, dtype=torch.bool, device=dev); keep.scatter_(2, sel, True)
        qa = q0[hs, V0:V0 + vid].float().mean(1)
        lg = torch.einsum("hjtd,hd->hjt", Kt.float(), qa) * sc
        w = torch.softmax(lg, -1).unsqueeze(-1)
        kt = (w * Kt.float()).sum(2); vt = (w * Vt.float()).sum(2)
        beta = torch.logsumexp(lg, -1) - torch.einsum("hjd,hd->hj", kt, qa) * sc
        rows_k[nsp + vid:nsp + vid + nt, hs] = kt.transpose(0, 1).to(q.dtype); rows_v[nsp + vid:nsp + vid + nt, hs] = vt.transpose(0, 1).to(q.dtype)
        # lists
        sb = torch.arange(nsb, device=dev, dtype=torch.int32)
        tiles = sel.sort(-1).values.to(torch.int32)                               # [hh,nt,kk]
        blk = (vb0 + tiles.unsqueeze(-1) * 2 + torch.arange(2, device=dev, dtype=torch.int32)).reshape(hh, nt, 2 * kk)
        lst_v[hs, :, :nsb] = sb; lst_v[hs, :, nsb:nsb + 2 * kk] = blk; lst_v[hs, :, nsb + 2 * kk:] = torch.arange(rb0, rb0 + nrb, dtype=torch.int32, device=dev)
        b = torch.full((hh, nt, nrb * 32), -1e30, device=dev); rep = beta.unsqueeze(1).expand(hh, nt, nt).masked_fill(keep, -30000.0) * LOG2E
        b[:, :, :nt] = rep; bias_v[hs, :, nsb + 2 * kk:] = b.view(hh, nt, nrb, 32)
    _tick('gather+select+reweight')
    bias_v[:, :, :nsb].view(H, nt, nsb * 32)[:, :, ns:] = -1e30                  # padded sink key rows
    # exact tiles share one list/bias (all heads)
    ntex = nsp // 64
    lst_e = torch.cat([torch.arange(nsb, dtype=torch.int32, device=dev), torch.arange(vb0, vb0 + vid // 32, dtype=torch.int32, device=dev)])
    bias_e = torch.zeros(nb_e, 32, device=dev); bias_e[:nsb].view(-1)[ns:] = -1e30
    # flat storage: [exact list | exact bias] shared, then per-(h,tile) video lists
    lst_all = torch.cat([lst_e, lst_v.reshape(-1)]); bias_all = torch.cat([bias_e.reshape(-1), bias_v.reshape(-1)])
    NQT64 = Lq // 64
    off = torch.empty(H, NQT64, dtype=torch.int32, device=dev); nbq = torch.empty(H, NQT64, dtype=torch.int32, device=dev)
    off[:, :ntex] = 0; nbq[:, :ntex] = nb_e
    off[:, ntex:] = nb_e + (torch.arange(H, device=dev, dtype=torch.int32)[:, None] * nt + torch.arange(nt, device=dev, dtype=torch.int32)[None]) * nb_v; nbq[:, ntex:] = nb_v
    orow = torch.full((H, Lq), S, dtype=torch.int32, device=dev)
    orow[:, :ns] = sink_idx.to(torch.int32); orow[:, nsp:] = perm.to(torch.int32)
    _tick('lists')
    key = ("s", dev.index, H, Lq, Lk)
    if key not in _ws:
        _ws[key] = dict(Q8=torch.empty(H * Lq * D // 4, dtype=torch.int32, device=dev), K8=torch.empty(H * Lk * D // 4, dtype=torch.int32, device=dev),
                        V8=torch.empty(H * Lk * D // 4, dtype=torch.int32, device=dev), sq=torch.empty(H * Lq, device=dev), sk=torch.empty(H * Lk, device=dev),
                        bk=torch.empty(Lk, device=dev), sv=torch.empty(H * D, device=dev), am=torch.empty(H * D, device=dev),
                        O=torch.empty(S + 1, H * D, dtype=torch.bfloat16, device=dev))
    w = _ws[key]; P = lambda n: w[n].data_ptr(); qp = torch.xpu.current_stream(dev).sycl_queue; L = _lib()
    L.xfa_sparse_pack(qp, rows_q.data_ptr(), rows_k.data_ptr(), rows_v.data_ptr(), rows_q.stride(0), rows_k.stride(0), H, Lq, Lq, Lk, Lk,
                      P("Q8"), P("K8"), P("V8"), P("sq"), P("sk"), P("sv"), P("bk"), P("am"), sc * LOG2E)
    _tick('(alloc)') if False else None
    L.xfa_sparse_attn(qp, P("Q8"), P("K8"), P("V8"), P("sq"), P("sk"), P("sv"), bias_all.data_ptr(), P("O"), lst_all.data_ptr(), off.data_ptr(), nbq.data_ptr(), orow.data_ptr(), H, Lq, Lk, G, NB)
    _tick('pack+kernel')
    out = w["O"][:S].view(S, H, D).transpose(0, 1).unsqueeze(0)
    return (out, perm) if ret_perm else out
