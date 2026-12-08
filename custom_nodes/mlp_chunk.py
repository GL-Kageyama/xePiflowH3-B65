"""MLP_CHUNK=<rows>: run MiniMax MLP (fc1 -> swiglu(input_act) -> fc2) over row chunks; rows are independent, so results are unchanged while the
fc1 output (28672 wide) and swiglu output (14336 wide) shrink from full-M to chunk-M. Off by default (MLP_CHUNK unset/0)."""
import os
CH = int(os.environ.get("MLP_CHUNK", "0"))
CFG = os.path.join(os.environ.get("XEPI_ROOT", "/data/xepiflow"), "mlp_chunk.cfg"); _st = {"m": None, "ch": CH}
def _cur():
    """runtime switch: file mlp_chunk.cfg holds the chunk rows (0 = off); absent file = MLP_CHUNK"""
    try: m = os.stat(CFG).st_mtime_ns
    except FileNotFoundError: m = 0
    if m != _st["m"]: _st["m"] = m; _st["ch"] = int(open(CFG).read().strip()) if m else CH
    return _st["ch"]
if CH > 0 or os.environ.get("MLP_CHUNK_RT") == "1":
    import torch, comfy.ops
    from comfy.ldm.minimax import model as mm
    _orig = mm.MLP.forward
    def forward(self, x):
        lead = x.shape[:-1]; M = x.numel() // x.shape[-1]; CHr = _cur()
        if CHr <= 0 or M <= CHr: return _orig(self, x)
        x2 = x.reshape(M, x.shape[-1]); out = None
        for r0 in range(0, M, CHr):
            y = comfy.ops.linear_input_act(self.fc2, self.fc1(x2[r0:r0 + CHr]), "swiglu")
            if out is None: out = torch.empty((M, y.shape[-1]), dtype=y.dtype, device=y.device)
            out[r0:r0 + CHr] = y
        return out.reshape(*lead, out.shape[-1])
    mm.MLP.forward = forward
NODE_CLASS_MAPPINGS = {}
