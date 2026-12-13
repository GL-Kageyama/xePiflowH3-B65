import re,collections,glob,sys
def blocks(f):
    L=open(f).read().split("\n"); bb="pre"; B=collections.OrderedDict()
    for l in L:
        m=re.match(r"^(BB_\d+):",l)
        if m: bb=m.group(1); continue
        m=re.match(r"^\s*(\([^)]*\))?\s*([a-z][a-z0-9_.]*)\s",l)
        if m and "//" in l:
            op=m.group(2)
            if op.startswith("load.ugm"): op="load.ugm"+("(null=prefetch)" if re.search(r"\bnull\b",l) else "")
            elif op.startswith("store"): op="store"
            elif op.startswith("send"): op="send"
            else: op=op.split(".")[0]
            B.setdefault(bb,collections.Counter())[op]+=1
    return B
for f in sys.argv[1:]:
    B=blocks(f); big=max(B.items(),key=lambda kv:kv[1].get("dpas",0)); c=big[1]
    print(f.split("__")[-1], "loop",big[0],"instr",sum(c.values()),dict(c.most_common()))
    print("  whole kernel instr",sum(sum(x.values()) for x in B.values()))
