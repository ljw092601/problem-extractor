import fitz, sys, re, json
def items(path):
    d=fitz.open(path)
    ev=[]
    for pno in range(len(d)):
        pg=d[pno]
        lines=[]
        for b in pg.get_text("dict")["blocks"]:
            for l in b.get("lines",[]):
                t="".join(s["text"] for s in l["spans"]).strip()
                if t: lines.append((t,l["bbox"]))
        for t,bb in lines:
            if t=="#강":
                row=sorted([(x[1][0],x[0]) for x in lines if abs(x[1][1]-bb[1])<3])
                ev.append(("H",pno,bb[1],[r[1] for r in row]))
            elif t.startswith("[문제]"): ev.append(("Q",pno,bb[1],t))
            elif t.startswith("[정답"): ev.append(("A",pno,bb[1],t))
    return d,ev
if __name__=="__main__":
    d,ev=items(sys.argv[1])
    from collections import Counter
    print(Counter(e[0] for e in ev))
    seq=[e[0] for e in ev]
    s="".join(seq); print(s.replace("HQA","."))
    for e in ev:
        if e[0]=="H": print(e[1]+1, e[3])
