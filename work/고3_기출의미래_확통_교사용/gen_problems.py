import sys, json, fitz
sys.path.insert(0, ".")
from gen_items import items
SRC = "C:/Users/ljw09/Desktop/promblem_area/work/_src/고3/기출의미래/"
X0, X1, BT, BB = 22, 580, 20, 805
DPI = 100; SC = DPI / 72

def dark_rows(gray, y0, y1):
    s = gray.samples; st = gray.stride
    px0, px1 = int(X0 * SC), int(X1 * SC)
    rows = []
    for ry in range(max(0, int(y0 * SC)), min(gray.height, int(y1 * SC))):
        if min(s[ry * st + px0: ry * st + px1]) < 150:
            rows.append(ry)
    return rows

def build(name):
    path = SRC + f"2021 EBS 수능 기출의미래-{name}-한글(교사용).pdf"
    d, ev = items(path)
    grays = {}
    def g(p):
        if p not in grays: grays[p] = d[p].get_pixmap(dpi=DPI, colorspace=fitz.csGRAY)
        return grays[p]
    out, meta = [], []
    for i in range(0, len(ev), 3):
        H, Q, A = ev[i:i + 3]
        assert (H[0], Q[0], A[0]) == ("H", "Q", "A")
        code = H[3][7][-4:]; num = int(code)
        qline_bot = None
        pq = d[Q[1]]
        for b in pq.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                t = "".join(s["text"] for s in l["spans"]).strip()
                if t.startswith("[문제]") and abs(l["bbox"][1] - Q[2]) < 1: qline_bot = l["bbox"][3]
        pieces = []
        for p in range(Q[1], A[1] + 1):
            y0 = qline_bot + 1 if p == Q[1] else BT
            y1 = A[2] - 2 if p == A[1] else BB
            rows = dark_rows(g(p), y0, y1)
            if not rows: continue
            top = max(y0, rows[0] / SC - 4); bot = min(y1, rows[-1] / SC + 5)
            pieces.append((p, top, bot))
        for k, (p, top, bot) in enumerate(pieces):
            it = {"num": num, "label": code, "page": p + 1, "pdf_page": p, "column": "0",
                  "bbox": [X0, round(top, 1), X1, round(bot, 1)]}
            if k: it["continued"] = True
            out.append(it)
        meta.append((num, H[3][1], H[3][3], H[3][5], Q[1] + 1, len(pieces)))
    return path, out, meta

if __name__ == "__main__":
    name, slug = sys.argv[1], sys.argv[2]
    path, out, meta = build(name)
    import os
    os.makedirs(f"C:/Users/ljw09/Desktop/promblem_area/work/{slug}", exist_ok=True)
    with open(f"C:/Users/ljw09/Desktop/promblem_area/work/{slug}/problems.json", "w", encoding="utf-8") as f:
        json.dump({"pdf": os.path.basename(path), "problems": out}, f, ensure_ascii=False, indent=1)
    with open(f"meta_{slug}.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)
    hs = sorted(o["bbox"][3] - o["bbox"][1] for o in out)
    print(slug, "items", len(meta), "pieces", len(out), "continued", sum(1 for o in out if o.get("continued")),
          "min h", hs[:5], "median", hs[len(hs)//2], "max", hs[-3:])
