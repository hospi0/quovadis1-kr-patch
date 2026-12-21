# -*- coding: utf-8 -*-
r"""번역 한 벌 만들기(2026-12-21) — python tools/mergetr.py → data/tr/QV1_대사_NN.tsv(36개, id·화자·원문·번역)
  입력: my files/tsv(원문 틀) + my files/번역(하스피 초벌, 읽기만) + data/tr_mine/NN.tsv(내 번역: 01~06·25)
  1) 표기 통일 RULES(정규식, 하스피 12-21 결정: 할·브루트=코흐·벤자민·아딜라 / 2편: 이브코어·자디시 / 나머지 terms.tsv)
  2) 손 고침 data/ko_fix.tsv(id · 찾기 · 바꾸기, 한 줄에 정확히 한 번 있어야 함 — 없으면 멈춤)
  ⛔my files/번역 은 고치지 않는다. 고침은 전부 RULES·ko_fix.tsv 에 남겨 다시 돌려도 같은 결과"""
import collections, glob, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)

# (원문 조건 또는 None, 찾기, 바꾸기)
HA = [('와의', '과의'), ('가', '이'), ('는', '은'), ('를', '을'), ('와', '과'), ('랑', '이랑'), ('라면', '이라면'), ('라고', '이라고'), ('구나', '이구나'), ('예요', '이에요'), ('였', '이었'), ('다운', '다운'), ('처럼', '처럼'), ('도', '도'), ('의', '의'), ('만', '만'), ('에게', '에게'), ('한테', '한테'), ('님', '님'), ('', '')]
RULES = [('ハル', r'하루(?!빨리|이틀|하루|종일|라도|에도|가 다르게|아침|밤)' + j + r'(?![가-힣])' if j else r'하루(?!빨리|이틀|하루|종일|라도|에도|가 다르게|아침|밤|[가-힣])', '할' + k) for j, k in HA] + [
    (None, r'[부블브]루?르?트=(\\n)?코흐', lambda m: '브루트=' + (m.group(1) or '') + '코흐'),
    (None, r'[부블브]루?르?트코흐', '브루트=코흐'),
    (None, r'자디[슈쉬]', '자디시'),
    (None, r'벤저민', '벤자민'),
    (None, r'아디라', '아딜라'),
    (None, r'사레스', '살레스'),
    (None, r'모턴', '모튼'),
    (None, r'(?<![가-힣])로제스', '롯제스'),
    (None, r'[앨아]리시아', '알리시아'),
    ('ウォルフ', r'(?<![가-힣])울프', '볼프'),
    (None, r'바란신', '발란신'),
    (None, r'이베르카츠', '이벨카츠'),
    (None, r'이브코아', '이브코어'),
    (None, r'보이트랜더', '보이트란더'),
    (None, r'힌클', '힝클'),
    (None, r'데니츠', '되니츠'),
    (None, r'라틀리', '라트리'),
    (None, r'크루스크', '쿠르스크'),
    ('バック', r'(?<![가-힣])벅(?=[^가-힣]|이|은|을|의|과|와|에|도|한테|이랑|\{|$)', '백'),
    ('百年式典', r'백년식전|백년 기념식|백 주년 기념식', '100주년 기념식'),
    ('宙域', r'우주 영역|우주 구역|(?<![가-힣])주역(?=[^가-힣]|의|을|에|으로|이|은|과|$)', '우주역'),
    (None, r'평화함대', '평화 함대'), (None, r'사관후보생', '사관 후보생'), (None, r'졸업시험', '졸업 시험'), (None, r'모의전투', '모의 전투'),
    (None, r'자하비(요새|기지)', lambda m: '자하비 ' + m.group(1)),
    ('制圧ライン', r'제압 라인', '제압선'),
    ('黑い雷', r'검은 (뇌명|번개)', '검은 천둥'),
]


def orphan(t):
    """쪽마다(빈 줄로 나뉜 쪽 묶음) 마지막 화면에 짧은 꼬리(한 줄, 6칸 이하)만 남는 쪽 수 — imp.check 와 같은 기준(12-21 모든 쪽으로 넓힘)"""
    import kr, imp
    t = imp.norm(t); bad = 0
    for pg in t.split('\\n\\n'):
        L = kr.layout(pg)
        if len(L) > 3 and len(L) % 3 == 1 and sum(len(x) == 1 and bool(re.match("[가-힣A-Za-z0-9]", x)) for x in L[-1]) <= 6 and L[-2]: bad += 1
    return bad, -(-len(kr.layout(t)) // 3)


def unorphan(t):
    """짧은 꼬리 쪽 없애기 — ⛔글자는 하나도 안 바꿈(하스피: 쪽 넘친다고 번역 깎지 말 것)
      1) 쪽 안의 강제 줄바꿈(\\n 하나)을 풀어 자동 줄바꿈으로 3줄에 들어가면 그것
      2) 아니면 그 쪽을 문장 끝(. ! ? … ”)·쉼표 자리에서 두 쪽으로 고르게 나눔(쪽 수 최소, 줄 수 차이 최소)"""
    import kr, imp
    o, n = orphan(t)
    if not o: return t
    P = t.split('\\n\\n')
    for k in range(len(P) - 1, -1, -1):
        q = P[:]; q[k] = q[k].replace('\\n', ' '); u = '\\n\\n'.join(q); o2, n2 = orphan(u)
        if o2 < o and n2 <= n: return unorphan(u)
    best = None
    for k, pg in enumerate(P):
        if not orphan(pg)[0]: continue
        pg = re.sub(r'\\n$', '', pg)
        for m in list(re.finditer(r'(?<=[.!?…”,─])(?:\\n| )*(?=[가-힣“…{(])', pg)) + [x for x in re.finditer(r'(?<=[가-힣])(?:\\n| )+(?=[가-힣“…])', pg) if re.search(r'(지만|는데|은데|니까|해서|어서|아서|면서|려면|면|고|며|서|데|듯이|도록|거나)$', pg[:x.start()])]:
            a, b = pg[:m.start()], pg[m.end():]
            if not re.search('[가-힣]', a) or not re.search('[가-힣]', b) or a[-1:] + b[:1] in ('……', '──', '…─', '─…'): continue   # 말줄임표·줄표 가운데는 안 자름
            q = P[:]; q[k] = a + '\\n\\n' + b; u = '\\n\\n'.join(q); o2, n2 = orphan(u)
            if o2 >= o: continue
            la, lb = len(kr.layout(imp.norm(a))), len(kr.layout(imp.norm(b)))
            key = (o2, n2, la % 3 != 0 and la > 3, not re.match(r'[.!?…”,]', pg[m.start() - 1]), abs(min(la, 3) - min(lb, 3)))
            if best is None or key < best[0]: best = (key, u)
    return unorphan(best[1]) if best else t


def rows(p):
    return [l.rstrip('\n').split('\t') for l in list(open(p, encoding='utf-8-sig'))[1:] if l.strip()]


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    T = {}
    for p in glob.glob('my files/번역/*.tsv'):
        for r in rows(p): T[r[0]] = r[3] if len(r) > 3 else ''
    for p in glob.glob('data/tr_mine/*.tsv'):
        for l in open(p, encoding='utf-8'):
            if l.strip(): i, t = l.rstrip('\n').split('\t'); assert i not in T or not T[i], i; T[i] = t
    FX = collections.defaultdict(list)
    if os.path.exists('data/ko_fix.tsv'):
        for l in open('data/ko_fix.tsv', encoding='utf-8'):
            if l.strip() and not l.startswith('#'): i, a, b = l.rstrip('\n').split('\t'); FX[i].append((a, b))
    os.makedirs('data/tr', exist_ok=True); hit = collections.Counter(); nfix = 0; empty = []; norph = 0; sys.path.insert(0, 'tools')
    for p in sorted(glob.glob('my files/tsv/QV1_대사_*.tsv')):
        out = ['id\t화자\t원문\t번역']
        for i, sp, ja, *_ in rows(p):
            t = T.get(i, '')
            if not t.strip(): empty.append(i)
            for cond, a, b in RULES:
                if cond and cond not in ja.replace('\\n', ''): continue
                t, n = re.subn(a, b, t); hit[b if isinstance(b, str) else a[:8]] += n
            for a, b in FX.get(i, []):
                if a == '*': t = b; nfix += 1; continue                # 줄 통째
                assert t.count(a) == 1, (i, a, t); t = t.replace(a, b); nfix += 1
            u = unorphan(t); norph += u != t; t = u
            out.append('\t'.join((i, sp, ja, t)))
        open('data/tr/' + os.path.basename(p), 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
    used = {i for i in FX}; print('파일 36 · 빈 번역 %d %s · 규칙 바꿈 %d · 손 고침 %d · 꼬리 쪽 풀기 %d' % (len(empty), empty[:5], sum(hit.values()), nfix, norph))
    print('  ' + ' '.join('%s %d' % x for x in hit.most_common() if x[1]))


if __name__ == '__main__': main()
