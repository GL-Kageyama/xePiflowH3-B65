"""CPU: moments -> bilinear d=32 projection matrices (closed form, SVD of Sq^1/2 Sk^1/2). usage: xsel_train.py [XSEL_DIR]. Reads mom_*.pt, writes P_*.pt. Train data must come from the CALIBRATION seed only."""
import sys, glob, os, torch
d = sys.argv[1] if len(sys.argv) > 1 else "/data/xepiflow/xsel"
def msqrt(C, p):
    e, V = torch.linalg.eigh(C); e = e.clamp(min=1e-6 * e.max()); return (V * e.pow(p)) @ V.T
for f in sorted(glob.glob(f"{d}/mom_*.pt")):
    m = torch.load(f); n = m["n"]; PA = []; PB = []; I = torch.eye(128)
    for h in range(m["Sq"].shape[0]):
        Sq = m["Sq"][h].double() / n; Sk = m["Sk"][h].double() / n; Sq = Sq + 1e-3 * Sq.diagonal().mean() * I.double(); Sk = Sk + 1e-3 * Sk.diagonal().mean() * I.double()
        U, s, Vh = torch.linalg.svd(msqrt(Sq, 0.5) @ msqrt(Sk, 0.5)); PA.append((msqrt(Sq, -0.5) @ U[:, :32] * s[:32].sqrt()).float()); PB.append((msqrt(Sk, -0.5) @ Vh.T[:, :32] * s[:32].sqrt()).float())
    torch.save({"PA": torch.stack(PA), "PB": torch.stack(PB)}, f.replace("mom_", "P_")); print("wrote", f.replace("mom_", "P_"))
