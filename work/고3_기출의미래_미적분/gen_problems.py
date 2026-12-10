import fitz,sys,re,json
import numpy as np
pdf,out=sys.argv[1],sys.argv[2]
d=fitz.open(pdf)
X0,X1=22,575; BODY=(20,825); DPI=100; sc=DPI/72
# 글자 x 범위 확인
mx=[1e9,-1]
ev=[]
for pno in range(d.page_count):
    for b in d[pno].get_text("dict")["blocks"]:
        if b.get("type")==0:
            mx[0]=min(mx[0],b["bbox"][0]); mx[1]=max(mx[1],b["bbox"][2])
        for l in b.get("lines",[]):
            t="".join(s["text"] for s in l["spans"]).strip()
            if t.startswith("[문제]"): ev.append(("Q",pno,l["bbox"][1],l["bbox"][3]))
            elif t.startswith("[정답"): ev.append(("A",pno,l["bbox"][1],l["bbox"][3]))
print("text x range",mx)
ev.sort(key=lambda e:(e[1],e[2]))
qs=[e for e in ev if e[0]=="Q"]; ans=[e for e in ev if e[0]=="A"]
assert len(qs)==len(ans)
# 페어 순서 검증
for i in range(len(ev)): assert ev[i][0]==("Q" if i%2==0 else "A"), ev[i]
cache={}
def gray(p):
    if p not in cache:
        pm=d[p].get_pixmap(dpi=DPI,colorspace=fitz.csGRAY)
        cache[p]=np.frombuffer(pm.samples,dtype=np.uint8).reshape(pm.height,pm.stride)[:, :pm.width]
    return cache[p]
def trim(p,top,bot):
    g=gray(p); a=int(top*sc); b=int(bot*sc)
    seg=g[a:b,int(X0*sc):int(X1*sc)]
    rows=np.where((seg<200).sum(1)>0)[0]
    if len(rows)==0: return None
    return (max(top,(a+rows[0])/sc-4), min(bot,(a+rows[-1]+1)/sc+5))
probs=[]; warn=[]
for i,(q,a) in enumerate(zip(qs,ans)):
    num=i+1
    parts=[]
    p=q[1]; top=q[3]+1
    while True:
        bot = a[2]-3 if p==a[1] else BODY[1]
        r=trim(p,top,bot)
        if r: parts.append((p,r))
        if p==a[1]: break
        p+=1; top=BODY[0]
    if not parts: warn.append(("empty",num)); continue
    for k,(p,(t,b)) in enumerate(parts):
        it={"num":num,"label":str(num),"page":p+1,"pdf_page":p,"column":"0","bbox":[X0,round(t,1),X1,round(b,1)]}
        if k: it["continued"]=True
        probs.append(it)
    if len(parts)>1: warn.append(("multi",num,[x[0]+1 for x in parts]))
    h=sum(b-t for _,(t,b) in parts)
    if h<25 : warn.append(("small",num,round(h)))
json.dump({"pdf":pdf.replace("\\","/").split("/")[-1],"problems":probs},open(out,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(len(qs),"problems",len(probs),"items")
for w in warn:
    if w[0]!="multi": print(w)
print("multi", sum(1 for w in warn if w[0]=="multi"))
