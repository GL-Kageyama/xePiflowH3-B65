import json, sys
a = json.load(open(sys.argv[1])); b = json.load(open(sys.argv[2])); print(len(a), len(b), "records")
for i, (x, y) in enumerate(zip(a, b)):
    if x != y: print(f"FIRST DIFFERENCE at record {i}: {x[0]}  sum {x[1]!r} vs {y[1]!r} (abs-sum {x[2]!r} vs {y[2]!r})"); break
else: print("IDENTICAL")
nd = sum(1 for x, y in zip(a, b) if x != y); print("differing records:", nd, "of", len(a))
