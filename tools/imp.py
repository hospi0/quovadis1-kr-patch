# -*- coding: utf-8 -*-
r"""번역 받기(2026-12-21): python tools/imp.py <번역 TSV 폴더 또는 파일…> → data/ko.tsv(id · 번역) + work/qa/*.txt
  받자마자 하는 검사(전부 파일로 남김): 빠진 id · 모르는 id · 빈 번역 · 원문 그대로 · 가나·한자 · 제어 {..} 개수·순서 · 글꼴 밖 글자 · 용어(data/terms.tsv) · 계급 {10}~{12} 뒤 조사 · 쪽·줄 넘침
  고쳐 넣는 것(자동): 부호 뒤 공백 · ... → …… · 물결·가운뎃점 · 한글（漢字） 병기 삭제 — 그 밖은 손대지 않고 알리기만
  ⛔띄어쓰기는 건드리지 않음"""
import collections, csv, glob, io, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); os.chdir(ROOT)
CT = re.compile(r'\{[0-9A-F]{2}\}'); JPN = re.compile(r'[぀-ヺー一-鿿ｦ-ﾟ]')
SUB = [(r'\r', ''), (r'\n', r'\\n'), (r'(\\n){3,}', r'\\n\\n'), ('　', ' '), (r'([가-힣])[(（][぀-ヿ一-鿿・]+[)）]', r'\1'), (r'。', '.'), (r'、', ','), (r'！', '!'), (r'？', '?'), (r'・・・+|\.{3,}', '……'), (r'(?<!…)…(?!…)', '……'), (r'・', '·'), (r'ー', '~'), (r'〜|～', '~'), (r'["＂]([^"＂]*)["＂]', r'“\1”'), (r"[’‘]", "'"), (r'([,.!?:;…~”』」)·]) +(?=[^\s])', r'\1'), (r' +(\\n|$)', r'\1'), (r'(\\n) +', r'\1'), (r'  +', ' ')]


def norm(t):
    for a, b in SUB: t = re.sub(a, b, t)
    return re.sub(r'^(\\n)+|(\\n)+$', '', t.strip())


def source():
    """{id: (화자, 원문, 같은글 id)}"""
    return {r[0]: (r[1], r[2], r[3]) for r in (l.rstrip('\n').split('\t') for l in list(open('data/ja.tsv', encoding='utf-8'))[1:])}


def blank(t): return not re.sub(r'\\n|\{..\}|\s', '', t)


def read(paths):
    R = {}; dup = []
    for p in sorted(q for a in paths for q in ([a] if os.path.isfile(a) else glob.glob(os.path.join(a, '**', '*.tsv'), recursive=True))):
        t = open(p, encoding='utf-8-sig').read(); rows = list(csv.reader(io.StringIO(t), delimiter='\t', quoting=csv.QUOTE_NONE if not re.search(r'(^|\t)"[^\t]*\n', t) else csv.QUOTE_MINIMAL)); h = rows[0]; assert 'id' in h and '번역' in h, (p, h); i, k = h.index('id'), h.index('번역')
        for r in rows[1:]:
            if not r or not r[i].strip(): continue
            v = r[k] if len(r) > k else ''
            if r[i] in R and R[r[i]][0] != v: dup.append((r[i], p))
            R[r[i]] = (v, os.path.basename(p))
    return R, dup


def terms(): return {l.split('\t')[0]: l.rstrip('\n').split('\t')[1] for l in open('data/terms.tsv', encoding='utf-8') if l.strip()}


def check(K, S):
    """{id: 번역(다듬은 것)} → {갈래: [글]}"""
    import kr
    Q = collections.OrderedDict((k, []) for k in ('일본어 남음', '원문 그대로', '제어 코드', '글꼴 밖 글자', '용어', '계급 뒤 조사', '쪽 늘어남', '짧은 꼬리 쪽', '낱말 쪼개짐')); T = terms(); TK = sorted(T, key=len, reverse=True)
    for i, t in K.items():
        sp, ja, _ = S[i]; e = lambda c, m='': Q[c].append('%s\t%s\t%s\t%s' % (i, m, ja, t))
        if JPN.search(t): e('일본어 남음', ''.join(sorted(set(JPN.findall(t)))))
        if norm(ja) == t: e('원문 그대로')
        a, b = CT.findall(ja), CT.findall(t)
        if collections.Counter(a) != collections.Counter(b) or [x for x in a if x < '{10}'] != [x for x in b if x < '{10}']: e('제어 코드', '%s → %s' % (''.join(a), ''.join(b)))
        bad = sorted({c for c in re.sub(r'\\n|\{..\}', '', t) if not kr.known(c)})
        if bad: e('글꼴 밖 글자', ''.join(bad))
        r = ja.replace('\\n', '')
        for k in TK:                                           # 긴 이름부터, 찾은 자리는 지움
            if k in r:
                r = r.replace(k, '□')
                if T[k] not in t.replace('\\n', ''): e('용어', '%s=%s' % (k, T[k]))
        m = re.search(r'(\{1[0-2]\}){2}(이|가|은|는|을|를|와|과|로|으로|이다|다|야|아|여|라|이라)(?![가-힣])', t)
        if m: e('계급 뒤 조사', m.group(2))
        L = kr.layout(t); n = -(-len(L) // 3); o = -(-len(re.sub(r'(\\n)+$', '', ja).split('\\n')) // 3)
        if n > o: e('쪽 늘어남', '%d → %d' % (o, n))
        for pg in t.split('\\n\\n'):                              # 쪽 묶음마다(가운데 쪽 꼬리도)
            P = kr.layout(pg)
            if len(P) > 3 and len(P) % 3 == 1 and sum(len(x) == 1 and bool(re.match("[가-힣A-Za-z0-9]", x)) for x in P[-1]) <= 6 and P[-2]: e('짧은 꼬리 쪽', ''.join(x for x in P[-1] if len(x) == 1)); break
        for w in re.split(r' |\\n', CT.sub('', t)):
            if len(w) > kr.W and not re.search(r'[.,!?…]', w[1:kr.W]): e('낱말 쪼개짐', w)
    return Q


def main():
    sys.stdout.reconfigure(encoding='utf-8'); S = source(); R, dup = read(sys.argv[1:]); need = [i for i, r in S.items() if not r[2] and not blank(r[1])]; os.makedirs('work/qa', exist_ok=True)
    K = {i: norm(v) for i, (v, p) in R.items() if i in S and v.strip()}
    same = {}                                                  # 같은 원문인데 TSV 에 대표로 안 실린 줄(같은글 열 빔) → 실린 줄 번역으로(12-21, 15줄)
    for i in sorted(K): same.setdefault(S[i][1], K[i])
    for i in need:
        if i not in K and S[i][1] in same: K[i] = same[S[i][1]]
    K = {i: K[i] for i in S if i in K}
    miss = [i for i in need if i not in K]; unk = [i for i in R if i not in S]
    if os.path.exists('data/ko.tsv'): os.replace('data/ko.tsv', 'data/ko_prev.tsv')
    open('data/ko.tsv', 'w', encoding='utf-8', newline='\n').write('id\t번역\n' + ''.join('%s\t%s\n' % x for x in K.items()))
    print('받은 줄 %d · 번역 있음 %d / 필요 %d · 빠짐 %d · 모르는 id %d · 겹쳐 다름 %d · 다듬은 줄 %d' % (len(R), len(K), len(need), len(miss), len(unk), len(dup), sum(i in R and K[i] != R[i][0].strip() for i in K)))
    open('work/qa/빠짐.txt', 'w', encoding='utf-8').write('\n'.join(miss + unk))
    for c, L in check(K, S).items(): open('work/qa/%s.txt' % c.replace(' ', '_'), 'w', encoding='utf-8').write('\n'.join(L)); print('  %-8s %5d' % (c, len(L)), '' if not L else '예) ' + ' | '.join(L[0].split('\t')[:2]))


if __name__ == '__main__': main()
