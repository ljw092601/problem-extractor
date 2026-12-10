# -*- coding: utf-8 -*-
"""기출의미래 수학1 (한글 편집 교사용): [문제] ~ [정답/모범답안] 사이를 문제 영역으로 자른다.
num = 문항코드 일련번호(20106-NNNN), label = '#번' 값."""
import json, re, sys
import fitz

pdf, out = sys.argv[1], sys.argv[2]
X0, X1 = 24, 576
BODY = [34, 828]
PAD = 4
doc = fitz.open(pdf)


def lines(page):
    res = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            if t:
                res.append((l["bbox"][1], l["bbox"][3], l["bbox"][0], t))
    return sorted(res)


def ink_rows(page):
    pix = page.get_pixmap(dpi=100, colorspace=fitz.csGRAY)
    sc = 100 / 72
    w, h = pix.width, pix.height
    a, b = int(X0 * sc), int(X1 * sc)
    s = pix.samples
    rows = []
    for y in range(h):
        row = s[y * w + a: y * w + b]
        rows.append(min(row) < 160)
    return rows, sc


def trim(rows, sc, y0, y1):
    """y0~y1(pt) 안에서 잉크가 있는 첫/마지막 줄 → (top, bot) pt 또는 None"""
    r0, r1 = max(0, int(y0 * sc)), min(len(rows) - 1, int(y1 * sc))
    ink = [r for r in range(r0, r1 + 1) if rows[r]]
    if not ink:
        return None
    return ink[0] / sc, (ink[-1] + 1) / sc


# 문서 전체 사건 목록: (pno, y, kind, data)
events = []
for pno, page in enumerate(doc):
    ls = lines(page)
    for i, (y0, y1, x, t) in enumerate(ls):
        if t.startswith("[문제]"):
            events.append((pno, y1, "Q", None))
        elif t.startswith("[정답/모범답안]"):
            events.append((pno, y0, "A", None))
    txt = page.get_text()
    for m in re.finditer(r"#번\s*(\S+)\s*#문항코드\s*20106-(\d{4})", txt):
        # 머리 표 위치: '#번' 줄 y
        hits = page.search_for("20106-" + m.group(2))
        events.append((pno, hits[0].y0 if hits else 0, "H", (m.group(1), int(m.group(2)))))
events.sort(key=lambda e: (e[0], e[1]))

cache = {}
probs = []
cur = None   # (num, label)
qstart = None
for pno, y, kind, data in events:
    if kind == "H":
        cur = data
    elif kind == "Q":
        qstart = (pno, y)
    elif kind == "A":
        if qstart is None or cur is None:
            print("!! 짝 안 맞음", pno + 1, y); continue
        sp, sy = qstart
        first = True
        for p in range(sp, pno + 1):
            if p not in cache:
                cache[p] = ink_rows(doc[p])
            rows, sc = cache[p]
            ya = sy + 2 if p == sp else BODY[0]
            yb = y - PAD if p == pno else BODY[1]
            tb = trim(rows, sc, ya, yb)
            if not tb:
                continue
            item = {"num": cur[1], "label": cur[0], "page": p + 1, "pdf_page": p, "column": "0",
                    "bbox": [X0, round(max(BODY[0], tb[0] - PAD), 1), X1, round(min(yb, tb[1] + PAD), 1)]}
            if not first:
                item["continued"] = True
            first = False
            probs.append(item)
        qstart = None

json.dump({"pdf": pdf.replace("\\", "/").split("/")[-1], "problems": probs},
          open(out, "w", encoding="utf-8"), ensure_ascii=False)
nums = [p["num"] for p in probs if not p.get("continued")]
print("문제", len(nums), "조각", len(probs), "이어짐", sum(1 for p in probs if p.get("continued")))
print("빠진 번호", [i for i in range(1, 282) if i not in nums], "중복", len(nums) - len(set(nums)))
