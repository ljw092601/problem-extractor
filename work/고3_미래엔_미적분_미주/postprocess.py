# -*- coding: utf-8 -*-
"""후처리: 제목/꼬리표에서 아래 끝 자르기, 바로 위 꼬리표·서술형 뱃지 포함, 단 맨 위 이어진 조각(continued) 추가.
python post.py <출판사> <raw problems.json> <out problems.json>"""
import fitz, json, re, sys
sys.path.insert(0, r'C:/Users/ljw09/Desktop/promblem_area')
from core.extract import content_bottom, TRIM_DPI

pub, raw, outp = sys.argv[1], sys.argv[2], sys.argv[3]
slug = f'고3_{pub}_미적분_미주'
lay = json.load(open(f'work/{slug}/layout.json', encoding='utf-8'))
data = json.load(open(raw, encoding='utf-8'))
probs = data['problems']
d = fitz.open(f'work/_src/고3/[{pub}]미적분 교과서 문제 한글 미주.pdf')
cols = lay['columns']; body = lay['body']; TP = lay['top_pad']; BP = lay['bot_pad']; GAP = lay['gap_stop']
HEAD = re.compile(r'^(\d-\d-\d\.?\s|\d-\d-\d\.|스스로 익히는|\d-\d\.\s|중단원 마무리|대단원 마무리|확인 학습 문제|마무리 문제|단원 마무리|대단원 평가|중단원 평가|스스로 마무리|.{0,6}마무리.{0,6}$)')
TAG = re.compile(r'^(\[(?!그림)[^\]]{1,25}\]$|\[\s*(생각|탐구 융합|수학 실험실|교과 역량 키우기|생각과 ?활동|과정을 평가|생각을 넓|수학 들여다보기)|※)')
WORD = {'탐구', '서술형', '활동', '함께하기', '창의 융합', '창의융합', '문제 해결', '생각 넓히기'}
last_page = lay['pages'][0][1]
log = []


def items_of(pg):
    out = []
    for b in pg.get_text('dict')['blocks']:
        if b['type'] == 1:
            w, h = b['bbox'][2] - b['bbox'][0], b['bbox'][3] - b['bbox'][1]
            out.append(('BADGE' if (h < 25 and w < 170) else 'IMG', tuple(b['bbox']), ''))
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans'] if s['size'] > 3).strip()
            if not t:
                continue
            k = 'HEAD' if HEAD.match(t) and len(t) < 40 else 'TAG' if TAG.match(t) else 'WORD' if t in WORD else 'TXT'
            out.append((k, tuple(l['bbox']), t))
    return out


def in_col(bb, c):
    cx = (bb[0] + bb[2]) / 2; cy = (bb[1] + bb[3]) / 2
    return c['x'][0] <= cx <= c['x'][1] and body[0] < cy < body[1]


new = []
order = []  # reading order key
for pno in range(1, last_page + 1):
    pg = d[pno - 1]
    its = items_of(pg)
    gray = pg.get_pixmap(dpi=TRIM_DPI, colorspace=fitz.csGRAY); sc = TRIM_DPI / 72
    for ci, c in enumerate(cols):
        col = 'LR'[ci]
        ci_items = [it for it in its if in_col(it[1], c)]
        seps = [it for it in ci_items if it[0] in ('HEAD', 'TAG')]
        mine = [p for p in probs if p['page'] == pno and p['column'] == col]
        mine.sort(key=lambda p: p['bbox'][1])
        # 1) 아래 끝: 문제 안에 걸린 제목/꼬리표에서 자르기
        for p in mine:
            ly = p['bbox'][1] + TP
            bdg = [it for it in ci_items if it[0] == 'BADGE' and any(0 <= q['bbox'][1] + TP - it[1][3] < 45 for q in mine)]
            cut = [s[1][1] for s in seps + bdg if ly + 8 < s[1][1] < p['bbox'][3]]
            if cut:
                lim = min(cut) - 3
                nb = min(lim, content_bottom(gray, sc, c['x'][0], c['x'][1], p['bbox'][1], lim, GAP) + BP)
                log.append(f"{pno}{col} {p['num']}: 아래 {p['bbox'][3]:.0f}→{nb:.0f} (제목/꼬리표 {min(cut):.0f})")
                p['bbox'][3] = round(nb, 1)
        # 2) 위: 바로 위 꼬리표·뱃지·단어 포함
        for i, p in enumerate(mine):
            floor = mine[i - 1]['bbox'][3] if i else body[0]
            lab = p['bbox'][1] + TP
            pfloor = (mine[i - 1]['bbox'][1] + TP + 20) if i else body[0]
            strad = [it for it in ci_items if it[0] in ('TXT', 'IMG') and it[1][1] < lab - 1 and it[1][3] > lab + 2 and it[1][1] >= pfloor]
            # 픽셀로 번호 줄 위로 붙은 잉크(여는 중괄호 위 줄 등)를 6pt 빈 줄까지 따라 올라감
            st = min([lab - 1] + [it[1][1] for it in strad])
            px0, px1 = int(c['x'][0] * sc), int(c['x'][1] * sc)
            ry, blank, inkt = int(st * sc), 0, None
            while ry > pfloor * sc and blank < 6 * sc:
                row = gray.samples[ry * gray.stride + px0: ry * gray.stride + px1]
                if min(row) < 150:
                    inkt, blank = ry, 0
                else:
                    blank += 1
                ry -= 1
            if inkt is not None:
                strad.append(('PIX', (0, inkt / sc, 0, lab), ''))
            if strad:
                ny = round(max(pfloor, min(it[1][1] for it in strad) - 2), 1)
                if ny < p['bbox'][1]:
                    log.append(f"{pno}{col} {p['num']}: 위(번호 줄 걸침) {p['bbox'][1]:.0f}→{ny:.0f}")
                    p['bbox'][1] = ny
                    if i and mine[i - 1]['bbox'][3] > ny - 1:
                        q = mine[i - 1]; lim = ny - 1
                        nb = min(lim, content_bottom(gray, sc, c['x'][0], c['x'][1], q['bbox'][1], lim, GAP) + BP)
                        log.append(f"{pno}{col} {q['num']}: 아래(다음 번호 줄 걸침) {q['bbox'][3]:.0f}→{nb:.0f}")
                        q['bbox'][3] = round(nb, 1)
                        floor = q['bbox'][3]
            while True:
                ly = p['bbox'][1]
                cand = [it for it in ci_items if it[0] in ('TAG', 'BADGE', 'WORD') and it[1][3] <= ly + TP + 2
                        and ly + TP - it[1][3] < 30 and it[1][1] >= floor - 1 and it[1][1] < ly]
                if not cand:
                    break
                ny = max(body[0], min(it[1][1] for it in cand) - 3)
                if ny >= ly:
                    break
                log.append(f"{pno}{col} {p['num']}: 위 {ly:.0f}→{ny:.0f} {[it[2] or it[0] for it in cand]}")
                p['bbox'][1] = round(ny, 1)
        # 3) 단 맨 위 이어진 조각
        first_ev = min([p['bbox'][1] for p in mine] + [s[1][1] for s in seps] + [body[1]])
        top_items = [it for it in ci_items if it[1][3] <= first_ev + 1 and it[0] not in ('HEAD', 'TAG', 'BADGE', 'WORD')]
        top_items = [it for it in top_items if not (it[0] == 'TXT' and re.fullmatch(r'[\d|\s]+', it[2]))]
        if top_items:
            lim = first_ev - 3
            # 맨 위 항목이 제목/꼬리표가 아닌지 (이어진 내용인지)
            allf = sorted(ci_items, key=lambda it: it[1][1])
            if allf and allf[0][0] in ('HEAD', 'TAG', 'WORD'):
                log.append(f"{pno}{col}: 맨 위 꼬리표/제목 뒤 번호 없는 내용 {top_items[0][2][:30]!r} y{top_items[0][1][1]:.0f}~{first_ev:.0f} → 건너뜀(확인 필요)")
            else:
                nb = min(lim, content_bottom(gray, sc, c['x'][0], c['x'][1], body[0], lim, GAP) + BP)
                new.append({'page': pno, 'column': col, 'bbox': [c['x'][0], body[0], c['x'][1], round(nb, 1)]})
                log.append(f"{pno}{col}: 이어진 조각 y{body[0]}~{nb:.0f} 첫 줄 {top_items[0][2][:30]!r}")
        # 4) 마지막 문제 아래 남은 내용
        if mine:
            lb = mine[-1]['bbox'][3]
            rest = [it for it in ci_items if it[1][1] > lb + 2 and it[0] not in ('HEAD', 'TAG')]
            nxt_sep = [s[1][1] for s in seps if s[1][1] > lb]
            if nxt_sep:
                rest = [it for it in rest if it[1][1] < min(nxt_sep)]
            rest = [it for it in rest if not (it[0] == 'TXT' and re.fullmatch(r'[\d|\s]+', it[2]))]
            if rest:
                log.append(f"{pno}{col}: ⚠ {mine[-1]['num']} 아래 남은 내용 y{rest[0][1][1]:.0f} {rest[0][2][:30]!r} ({len(rest)}개)")
        # 중간 문제 사이 남은 내용
        for i, p in enumerate(mine[:-1]):
            q = mine[i + 1]
            rest = [it for it in ci_items if p['bbox'][3] + 2 < it[1][1] and it[1][3] < q['bbox'][1] - 1
                    and it[0] not in ('HEAD', 'TAG', 'BADGE', 'WORD')]
            if rest:
                log.append(f"{pno}{col}: ⚠ {p['num']}~{q['num']} 사이 남은 내용 y{rest[0][1][1]:.0f} {rest[0][2][:30]!r} ({len(rest)}개)")

# continued 조각 끼워 넣기: 읽는 순서상 바로 앞 문제 다음
def key(p):
    return (p['page'], p['column'], p['bbox'][1])
allp = sorted(probs, key=key)
for n in new:
    prev = [p for p in allp if key(p) < (n['page'], n['column'], n['bbox'][1]) and not p.get('continued')]
    pv = prev[-1]
    item = {'num': pv['num'], 'label': pv['label'], 'page': n['page'], 'pdf_page': n['page'] - 1,
            'column': n['column'], 'bbox': n['bbox'], 'continued': True}
    if 'num_end' in pv:
        item['num_end'] = pv['num_end']
    allp.append(item)
    allp.sort(key=key)
# '활동 평가'(자기/모둤 평가표) 빼기: 뱃지 옆 '평가해 보자' 줄에서 아래를 자르고, '평가 항목' 표로 시작하는 조각은 버림
keep = []
for p in allp:
    pg = d[p['page'] - 1]
    x0, y0, x1, y1 = p['bbox']
    evs = [r.y0 for r in pg.search_for('평가해 보자') + pg.search_for('새롭게 알게 된') if x0 <= r.x0 <= x1 and y0 + 10 < r.y0 < y1]
    bd = [it[1][1] for it in items_of(pg) if it[0] == 'BADGE' and x0 <= it[1][0] <= x1 and any(e - 30 <= it[1][1] <= e + 5 for e in evs)]
    evs = evs + bd
    if p.get('continued'):
        first = [l for l in items_of(pg) if l[0] == 'TXT' and x0 <= l[1][0] <= x1 and l[1][1] >= y0]
        first.sort(key=lambda l: l[1][1])
        if any('평가 항목' in l[2] for l in first if l[1][1] < y0 + 80):
            log.append(f"{p['page']}{p['column']} {p['num']}: 평가표 조각 버림")
            continue
    if evs:
        lim = min(evs) - 6
        gray = pg.get_pixmap(dpi=TRIM_DPI, colorspace=fitz.csGRAY)
        nb = min(lim, content_bottom(gray, TRIM_DPI / 72, x0, x1, y0, lim, GAP) + BP)
        log.append(f"{p['page']}{p['column']} {p['num']}: 활동 평가 빼기 아래 {y1:.0f}→{nb:.0f}")
        p['bbox'][3] = round(nb, 1)
    keep.append(p)
allp = keep
# 손질: 신사고 38쪽 '공학 도구 활용' 제목 그림(35,315~377) → 226 에서 빼고 227 에 붙임
if pub == '신사고':
    for p in allp:
        if p['page'] == 38 and p['column'] == 'L' and p['num'] == 226 and not p.get('continued'):
            p['bbox'][3] = min(p['bbox'][3], 310.0); log.append('38L 226: 손질 아래 → 310')
        if p['page'] == 38 and p['column'] == 'L' and p['num'] == 227 and not p.get('continued'):
            p['bbox'][1] = 312.0; log.append('38L 227: 손질 위 → 312 (공학 도구 활용 제목 포함)')
data['problems'] = allp
json.dump(data, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n'.join(log))
print(f'문제 {len([p for p in allp if not p.get("continued")])}, 이어진 조각 {len(new)}')
