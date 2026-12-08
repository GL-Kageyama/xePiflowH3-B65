"""Guard-region arena for out-of-bounds detection of the hand-written kernels (XFA_GUARD=1).
Every workspace/index buffer is carved from one arena with MARGIN bytes of pattern on both sides.
check(): margins unchanged -> no OOB write.  refill(pat) + rerun + bitwise-equal output -> no OOB read."""
import os, torch
MARGIN = 1 << 20
ON = os.environ.get("XFA_GUARD") == "1"
class Arena:
    def __init__(s, dev, total=10 << 30): s.buf = torch.zeros(total, dtype=torch.uint8, device=dev); s.off = 0; s.items = []; s.pat = 0xA5
    def alloc(s, shape, dtype, zero=False):
        n = 1
        for x in shape: n *= x
        nb = (n * torch.empty(0, dtype=dtype).element_size() + 4095) // 4096 * 4096
        lo = s.off + MARGIN; hi = lo + nb; assert hi + MARGIN <= s.buf.numel(), "arena full"
        s.items.append((lo, nb)); s.off = hi
        t = s.buf[lo:lo + n * torch.empty(0, dtype=dtype).element_size()].view(dtype).view(shape)
        s.refill_one(lo, nb)
        if zero: t.zero_()
        return t
    def refill_one(s, lo, nb):
        s.buf[lo - MARGIN:lo].fill_(s.pat); s.buf[lo + nb:lo + nb + MARGIN].fill_(s.pat)
    def refill(s, pat):
        s.pat = pat
        for lo, nb in s.items: s.refill_one(lo, nb)
    def check(s):
        bad = []
        for i, (lo, nb) in enumerate(s.items):
            a = s.buf[lo - MARGIN:lo]; b = s.buf[lo + nb:lo + nb + MARGIN]
            if (a != s.pat).any().item() or (b != s.pat).any().item(): bad.append(i)
        return bad
_arena = {}
def arena(dev):
    if dev not in _arena: _arena[dev] = Arena(dev)
    return _arena[dev]
def mk(shape, dtype, dev, zero=False):
    if not ON: return (torch.zeros if zero else torch.empty)(shape, dtype=dtype, device=dev)
    return arena(dev).alloc(shape if isinstance(shape, tuple) else (shape,), dtype, zero)
def adopt(t):
    """copy a torch-produced index/bias tensor into the arena so the kernel reads it through guarded memory"""
    if not ON: return t
    g = arena(t.device).alloc(tuple(t.shape), t.dtype); g.copy_(t); return g
