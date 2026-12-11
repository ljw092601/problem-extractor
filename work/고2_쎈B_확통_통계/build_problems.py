import sys,json,os
sys.path.insert(0,r'C:/Users/ljw09/Desktop/promblem_area')
from core import extract as X
pdf=r'C:/Users/ljw09/Desktop/promblem_area/work/_src/고2/쎈/확통쎈B통계.pdf'
lay=sys.argv[1]; out=sys.argv[2]; sheets=len(sys.argv)>3
cfg=X.load_layout(lay)
probs=[]; pages=[]
for rng in cfg["pages"]:
    pages+=list(range(rng[0],rng[1]+1))
for p in pages:
    c=dict(cfg); c["source"]="text"   # 번호는 전부 manual_labels → OCR 불필요
    c["columns"]=c["columns_even"]=cfg["page_columns"][str(p)]
    pr,_=X.extract(pdf,c,[p])
    probs+=pr
rep=X.make_report(probs,pages,[])
os.makedirs(out,exist_ok=True)
json.dump({"pdf":os.path.basename(pdf),"problems":probs},open(os.path.join(out,'problems.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
txt=X.report_text(rep); open(os.path.join(out,'report.txt'),'w',encoding='utf-8').write(txt+"\n"); print(txt)
if sheets:
    s=X.contact_sheets(pdf,probs,os.path.join(out,'sheets')); print(len(s),'sheets')
