# 교사용: 문제 bbox 아래쪽을 풀이(색 0x00aeef, 단 왼쪽 줄머리에서 시작하는 줄) 시작 바로 위로 줄인다
import json, sys, fitz
pdf, pj = sys.argv[1], sys.argv[2]
SOL = 0x00aeef
doc = fitz.open(pdf)
d = json.load(open(pj, encoding="utf-8"))
LEFT = {"L": (56.7, 42.5), "R": (348.7, 334.5)}  # (홀, 짝) 줄머리 x
nos = []
for p in d["problems"]:
    x0, y0, x1, y1 = p["bbox"]
    lx = LEFT[p["column"]][0 if p["page"] % 2 else 1]
    pg = doc[p["pdf_page"]]
    best = None
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            s = l["spans"][0]
            bx0, by0 = l["bbox"][0], l["bbox"][1]
            if s["color"] == SOL and abs(bx0 - lx) < 4 and y0 + 20 < by0 < y1:
                if best is None or by0 < best: best = by0
    if best is None:
        nos.append((p["page"], p["num"], p["bbox"])); continue
    # 문제 글자(검정) 아랫끝: 근호 등 키 큰 조각(높이>14)은 빼고 span 단위로
    blk = [sp["bbox"][3] for b in pg.get_text("dict")["blocks"] for l in b.get("lines", []) for sp in l["spans"]
           if sp["color"] == 0x231f20 and sp["text"].strip() and x0 - 2 <= sp["bbox"][0] <= x1
           and y0 < sp["bbox"][1] < best and sp["bbox"][3] - sp["bbox"][1] <= 14]
    p["bbox"][3] = round(max([best - 3] + [v + 1 for v in blk]), 1)
MANUAL = {140: 370.5}   # 풀이 첫 줄이 bbox 바로 아래 걸침 → 보기 ④⑤ 아래로 직접
for p in d["problems"]:
    if p["num"] in MANUAL: p["bbox"][3] = MANUAL[p["num"]]
json.dump(d, open(pj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("cut", len(d["problems"]) - len(nos), "no-sol", nos)
