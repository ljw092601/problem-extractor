# -*- coding: utf-8 -*-
"""중3 비상 교과서 3~6단원: 여러 layout 으로 나눠 extract 한 뒤 쪽 순서로 합친다.
사용: python build.py <단원번호> <출력폴더> [--sheets]
"""
import json
import os
import sys

sys.path.insert(0, r"C:\Users\ljw09\Desktop\promblem_area")
import fitz  # noqa
from core import extract as X  # noqa

SRC = r"C:\Users\ljw09\Desktop\promblem_area\work\_src\중3\비상\2015개정 중3 수학-비상 교과서 {}단원 한글.pdf"

# 개념 쪽 '문제 NN' 뱃지(이미지) xref → 번호
BADGES = {
    3: {473: 1, 536: 2, 538: 3, 803: 4, 1144: 5, 1167: 6},
    4: {499: 1, 501: 2, 575: 3, 636: 4, 664: 5, 719: 6},
    5: {454: 1, 455: 2, 585: 3, 586: 4, 1020: 3, 1013: 4, 1046: 5},
    6: {523: 1, 596: 3},
}
# 태그(의사소통·수학+스포츠·열린 문제 등)가 붙은 뱃지: (쪽, xref) → 번호
COMPOSITE = {
    3: {(8, 650): 1},
    4: {},
    5: {(10, 645): 2, (23, 1092): 2},
    6: {(6, 525): 2, (7, 598): 4, (8, 678): 5, (11, 821): 1, (12, 871): 2, (22, 1251): 2},
}
# 2단 복습 쪽: 왼쪽 번호 x 에 따른 묶음
REVIEW = {
    3: {"A": [13, 14, 30, 31, 39], "B": [33], "C": [34], "D": [35], "E": [40]},
    4: {"A": [20, 21, 29], "B": [23], "C": [24], "D": [25], "E": [30]},
    5: {"A": [12, 13, 26, 27, 35], "B": [29], "C": [30], "D": [31], "E2": [36]},
    6: {"A": [13, 14, 23, 24, 33], "B": [27], "C": [28], "D2": [29], "E2": [34]},
}
COLS = {
    "A": [{"x": [50, 302], "label_x": [55, 70]}, {"x": [318, 582], "label_x": [322, 337]}],
    "B": [{"x": [48, 311], "label_x": [54, 68]}, {"x": [316, 566], "label_x": [320, 334]}],
    "C": [{"x": [34, 297], "label_x": [38, 52]}, {"x": [301, 567], "label_x": [306, 320]}],
    "D": [{"x": [28, 294], "label_x": [32, 46]}, {"x": [299, 560], "label_x": [300, 312]}],     # 가운데 선 x=296
    "D2": [{"x": [28, 290], "label_x": [32, 46]}, {"x": [295, 560], "label_x": [296, 310]}],    # 가운데 선 x=292
    "E": [{"x": [22, 280], "label_x": [26, 40]}, {"x": [285, 548], "label_x": [288, 300]}],     # 가운데 선 x=282
    "E2": [{"x": [22, 285], "label_x": [26, 40]}, {"x": [290, 552], "label_x": [294, 306]}],    # 가운데 선 x=287
}
# 아랫끝 직접 지정 (쪽, 번호) → y. 여백 판단으로는 풀이 설명이 딸려 오거나 (2) 그림이 잘리는 곳
FIX = {
    3: {(2, 3): 652, (10, 2): 258, (11, 3): 288, (12, 4): 582, (30, 2): 740},
    4: {(2, 3): 666, (16, 4): 758, (21, 10): 752},
    5: {(2, 3): 660, (8, 3): 228, (12, 1): 765, (20, 3): 212, (25, 3): 448, (26, 1): 732, (31, 14): 408},
    6: {(2, 1): 460, (2, 2): 645, (28, 10): 734},
}
BASE = {"source": "text", "label_regex": "^(\\d{1,2})$", "groups": False, "drop_outliers": False}


def badge_labels(doc, n):
    out = []
    for pn, page in enumerate(doc, 1):
        for i in page.get_image_info(xrefs=True):
            x0, y0, x1, y1 = i["bbox"]
            num = BADGES[n].get(i["xref"]) if x0 < 150 and (x1 - x0) < 80 else None
            if num is None:
                num = COMPOSITE[n].get((pn, i["xref"]))
            if num is not None:
                out.append({"page": pn, "col": 0, "y": round(y0, 1), "num": num})
    return out


def layouts(doc, n):
    man = badge_labels(doc, n)
    pages = sorted({m["page"] for m in man})
    L = {}
    L["concept"] = {**BASE, "pages": [[p, p] for p in pages], "label_x_note": "번호는 이미지 뱃지 → manual_labels",
                    "body": [60, 782], "columns": [{"x": [52, 552], "label_x": [0, 1]}],
                    "manual_labels": man, "top_pad": 3, "bot_pad": 6, "gap_stop": 40}
    L["prep"] = {**BASE, "pages": [[2, 2]], "text_size": [14.5, 15.5], "body": [330, 700],
                 "columns": [{"x": [215, 562], "label_x": [220, 245]}], "top_pad": 6, "bot_pad": 6, "gap_stop": 30}
    for g, pl in REVIEW[n].items():
        L["review" + g] = {**BASE, "pages": [[p, p] for p in pl], "text_size": [15.5, 16.5], "body": [75, 792],
                           "columns": COLS[g], "top_pad": 15, "bot_pad": 12, "gap_stop": 40}
    return L


def main():
    n = int(sys.argv[1])
    out = sys.argv[2]
    pdf = SRC.format(n)
    doc = fitz.open(pdf)
    L = layouts(doc, n)
    allp = []
    reps = []
    for name, cfg in L.items():
        cfg.setdefault("ocr_dpi", [150, 200])
        probs, rep = X.extract(pdf, cfg)
        for p in probs:
            p["_part"] = name
        allp += probs
        reps.append(f"[{name}] " + X.report_text(rep).replace("\n", "\n   "))
    order = {"0": 0, "L": 0, "R": 1}
    allp.sort(key=lambda p: (p["page"], order.get(p["column"], 0), p["bbox"][1]))
    used = set()
    for p in allp:
        p.pop("_part", None)
        k = (p["page"], p["num"])
        if k in FIX[n]:
            p["bbox"][3] = FIX[n][k]
            used.add(k)
    assert used == set(FIX[n]), set(FIX[n]) - used
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "problems.json"), "w", encoding="utf-8") as f:
        json.dump({"pdf": os.path.basename(pdf), "problems": allp}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "layout.json"), "w", encoding="utf-8") as f:
        json.dump({"note": "여러 부분 layout 으로 따로 extract 한 뒤 쪽 순서로 합침, 일부 아랫끝은 fix_bottom 으로 직접 지정 (NOTES.md 참고)",
                   "parts": L, "fix_bottom": [{"page": k[0], "num": k[1], "y1": v} for k, v in FIX[n].items()]},
                  f, ensure_ascii=False, indent=1)
    rep_txt = f"합계 문제 {len(allp)}개\n" + "\n".join(reps)
    with open(os.path.join(out, "report.txt"), "w", encoding="utf-8") as f:
        f.write(rep_txt + "\n")
    print(rep_txt)
    if len(sys.argv) > 3:
        X.contact_sheets(pdf, allp, sys.argv[3])


if __name__ == "__main__":
    main()
