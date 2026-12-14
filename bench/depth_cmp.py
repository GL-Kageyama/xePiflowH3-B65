import torch, sys
def L(n): return torch.load(f"/data/xepiflow/depth/{n}.pt")
def rel(a, b): return [((x - y).norm() / y.norm()).item() for x, y in zip(a, b)]
if __name__ == "__main__":
    ref = L(sys.argv[1])
    for n in sys.argv[2:]: print(n, ["%.3e" % r for r in rel(L(n), ref)], "shapes", [tuple(t.shape) for t in L(n)])
