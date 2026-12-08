"""Block-sparse INT8 attention (no Reblock; video tokens keep raster order, 64-token tiles = consecutive tokens).
Segment packing straight from q/k/v storage: [exact sinks | video tiles | representative K/V]; index lists drive the FAS kernel."""
import math, ctypes, torch
from xfa_attn import _L, _ws
from xfa_guard import mk, adopt
T = 64; LOG2E = 1.4426950408889634
def _lib():
    L = _L()
    if not hasattr(L, "_sp2"):
        vp = ctypes.c_void_p; i = ctypes.c_int
        L.xfa_seg_begin.argtypes = [vp, vp, i]
        L.xfa_seg_qk.argtypes = [vp, vp, vp, ctypes.c_long, ctypes.c_long] + [i] * 7 + [vp] * 4 + [ctypes.c_float]
        L.xfa_seg_vamax.argtypes = [vp, vp, ctypes.c_long, i, i, vp]
        L.xfa_seg_v.argtypes = [vp, vp, ctypes.c_long, i, i, i, i, vp, vp, vp]
        L.xfa_sparse_attn.argtypes = [vp] * 13 + [i] * 5
        L._sp2 = True
    return L

@torch.no_grad()
def xfa_sparse2(q, k, v, V0, rho=0.2, hc=7, G=2, NB=4, timing=None):
    """q,k,v [1,H,S,D] bf16 views of [S,H,D] storage (head stride D, row stride srow). Returns [1,H,S,D]."""
    _, H, S, D = q.shape; dev = q.device; sc = 1 / math.sqrt(D); srow = q.stride(2)
    assert q.stride(1) == D and k.stride(2) == srow and v.stride(2) == srow and q.stride(3) == 1
    nv = S - V0; nt = nv // T; vid = nt * T; ns = V0 + (S - V0 - vid); nsp = (ns + 63) // 64 * 64; ntp = (nt + 31) // 32 * 32
    kk = max(1, round(rho * nt)); Lq = nsp + vid; Lk = nsp + vid + ntp
    import time as _t
    def tick(n):
        if timing is not None:
            torch.xpu.synchronize(); now = _t.time() * 1e3; timing[n] = timing.get(n, 0) + now - timing.get('_t', now); timing['_t'] = now
    if timing is not None: torch.xpu.synchronize(); timing['_t'] = _t.time() * 1e3
    key = ("s2", dev.index, H, Lq, Lk, ns)
    if key not in _ws:
        f32, i32, bf = torch.float32, torch.int32, q.dtype
        _ws[key] = dict(Q8=mk((H * Lq * D // 4,), i32, dev, True), K8=mk((H * Lk * D // 4,), i32, dev, True), V8=mk((H * Lk * D // 4,), i32, dev, True),
                        sq=mk((H * Lq,), f32, dev, True), sk=mk((H * Lk,), f32, dev, True), sv=mk((H * D,), f32, dev, True), am=mk((H * D,), f32, dev, True),
                        O=mk((S + 1, H * D), torch.bfloat16, dev), rq=mk((ns, H, D), bf, dev, True), rk=mk((ns, H, D), bf, dev, True), rv=mk((ns, H, D), bf, dev, True),
                        tk=mk((nt, H, D), bf, dev, True), tv=mk((nt, H, D), bf, dev, True))
    w = _ws[key]; sink_idx = torch.cat([torch.arange(0, V0), torch.arange(V0 + vid, S)]).to(dev)
    q0, k0, v0 = q[0], k[0], v[0]
    nsb = nsp // 32; vb0 = nsp // 32; rb0 = (nsp + vid) // 32; nrb = ntp // 32; nb_v = nsb + 2 * kk + nrb; nb_e = nsb + vid // 32
    lst_v = torch.empty(H, nt, nb_v, dtype=torch.int32, device=dev); bias_all = torch.zeros(nb_e * 32 + H * nt * nb_v * 32, dtype=torch.float32, device=dev)   # one buffer: no torch.cat copy later
    bias_e = bias_all[:nb_e * 32].view(nb_e, 32); bias_v = bias_all[nb_e * 32:].view(H, nt, nb_v, 32)
    qa_all = q0[:, V0:V0 + vid].mean(1, dtype=torch.float32)                      # [H,D] anchor query
    tiles_ar = torch.arange(rb0, rb0 + nrb, dtype=torch.int32, device=dev); sb = torch.arange(nsb, dtype=torch.int32, device=dev); two = torch.arange(2, dtype=torch.int32, device=dev)
    for h0 in range(0, H, hc):
        hs = slice(h0, min(H, h0 + hc)); hh = hs.stop - hs.start
        Kt = k0[hs, V0:V0 + vid].view(hh, nt, T, D); Vt = v0[hs, V0:V0 + vid].view(hh, nt, T, D); Qt = q0[hs, V0:V0 + vid].view(hh, nt, T, D)
        R = torch.einsum("hid,hjd->hij", Qt.mean(2, dtype=torch.float32), Kt.mean(2, dtype=torch.float32)) * sc
        R = R + torch.diag_embed(torch.full((hh, nt), float("inf"), device=dev))
        sel = R.topk(kk, dim=-1).indices
        keep = torch.zeros(hh, nt, nt, dtype=torch.bool, device=dev); keep.scatter_(2, sel, True)
        qa = qa_all[hs]; Kf = Kt.float()
        lg = torch.einsum("hjtd,hd->hjt", Kf, qa) * sc
        wgt = torch.softmax(lg, -1)
        kt = torch.einsum("hjt,hjtd->hjd", wgt, Kf); vt = torch.einsum("hjt,hjtd->hjd", wgt, Vt.float())
        beta = torch.logsumexp(lg, -1) - torch.einsum("hjd,hd->hj", kt, qa) * sc
        w["tk"][:, hs] = kt.transpose(0, 1).to(q.dtype); w["tv"][:, hs] = vt.transpose(0, 1).to(q.dtype)
        tiles = sel.sort(-1).values.to(torch.int32)
        lst_v[hs, :, :nsb] = sb; lst_v[hs, :, nsb:nsb + 2 * kk] = (vb0 + tiles.unsqueeze(-1) * 2 + two).reshape(hh, nt, 2 * kk); lst_v[hs, :, nsb + 2 * kk:] = tiles_ar
        b = torch.full((hh, nt, nrb * 32), -1e30, device=dev); b[:, :, :nt] = beta.unsqueeze(1).expand(hh, nt, nt).masked_fill(keep, -30000.0) * LOG2E
        bias_v[hs, :, nsb + 2 * kk:] = b.view(hh, nt, nrb, 32)
    if ns < nsp: bias_v[:, :, :nsb].view(H, nt, nsb * 32)[:, :, ns:] = -1e30
    ntex = nsp // 64
    lst_e = torch.cat([sb, torch.arange(vb0, vb0 + vid // 32, dtype=torch.int32, device=dev)])
    if ns < nsp: bias_e[:nsb].view(-1)[ns:] = -1e30
    lst_all = torch.cat([lst_e, lst_v.reshape(-1)])
    NQT64 = Lq // 64
    off = torch.empty(H, NQT64, dtype=torch.int32, device=dev); nbq = torch.empty(H, NQT64, dtype=torch.int32, device=dev)
    off[:, :ntex] = 0; nbq[:, :ntex] = nb_e
    off[:, ntex:] = nb_e + (torch.arange(H, device=dev, dtype=torch.int32)[:, None] * nt + torch.arange(nt, device=dev, dtype=torch.int32)[None]) * nb_v; nbq[:, ntex:] = nb_v
    orow = torch.full((H, Lq), S, dtype=torch.int32, device=dev); orow[:, :ns] = sink_idx.to(torch.int32); orow[:, nsp:] = torch.arange(V0, V0 + vid, dtype=torch.int32, device=dev)
    tick('select+reweight+lists')
    w["rq"].copy_(q0[:, sink_idx].transpose(0, 1)); w["rk"].copy_(k0[:, sink_idx].transpose(0, 1)); w["rv"].copy_(v0[:, sink_idx].transpose(0, 1))
    P = lambda n: w[n].data_ptr(); qp = torch.xpu.current_stream(dev).sycl_queue; L = _lib(); c = sc * LOG2E
    vq, vk, vv = q.data_ptr() + V0 * srow * 2, k.data_ptr() + V0 * srow * 2, v.data_ptr() + V0 * srow * 2
    L.xfa_seg_begin(qp, P("am"), H)
    L.xfa_seg_qk(qp, P("rq"), P("rk"), H * D, H * D, H, ns, ns, 0, 0, Lq, Lk, P("Q8"), P("K8"), P("sq"), P("sk"), c)
    L.xfa_seg_qk(qp, vq, vk, srow, srow, H, vid, vid, nsp, nsp, Lq, Lk, P("Q8"), P("K8"), P("sq"), P("sk"), c)
    L.xfa_seg_qk(qp, None, P("tk"), 0, H * D, H, 0, nt, 0, nsp + vid, Lq, Lk, P("Q8"), P("K8"), P("sq"), P("sk"), c)
    L.xfa_seg_vamax(qp, P("rv"), H * D, H, ns, P("am")); L.xfa_seg_vamax(qp, vv, srow, H, vid, P("am")); L.xfa_seg_vamax(qp, P("tv"), H * D, H, nt, P("am"))
    L.xfa_seg_v(qp, P("rv"), H * D, H, ns, 0, Lk, P("am"), P("sv"), P("V8")); L.xfa_seg_v(qp, vv, srow, H, vid, nsp, Lk, P("am"), P("sv"), P("V8")); L.xfa_seg_v(qp, P("tv"), H * D, H, nt, nsp + vid, Lk, P("am"), P("sv"), P("V8"))
    tick('pack')
    bias_all, lst_all, off, nbq, orow = adopt(bias_all), adopt(lst_all), adopt(off), adopt(nbq), adopt(orow)
    L.xfa_sparse_attn(qp, P("Q8"), P("K8"), P("V8"), P("sq"), P("sk"), P("sv"), bias_all.data_ptr(), P("O"), lst_all.data_ptr(), off.data_ptr(), nbq.data_ptr(), orow.data_ptr(), H, Lq, Lk, G, NB)
    tick('kernel')
    return w["O"][:S].view(S, H, D).transpose(0, 1).unsqueeze(0)
