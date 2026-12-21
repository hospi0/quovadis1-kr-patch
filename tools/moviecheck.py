# -*- coding: utf-8 -*-
"""data/movie_sub.tsv(영상·시작·끝·원문·번역) 검사: 시간 겹침 · 두 줄(16px, 최대 296px) · 읽는 빠르기(초당 14자 초과) · 부호 뒤 공백 · 가나·한자 · 용어표"""
import re, sys
from PIL import ImageFont
sys.stdout.reconfigure(encoding='utf-8'); F = ImageFont.truetype('C:/claude/utils/font/Galmuri-v2.40.3/Galmuri14.ttf', 15)
T = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1] for l in open('data/terms.tsv', encoding='utf-8') if l.strip()}


def wrap(t, W=296):
    """한 줄 → 안 되면 가장 고른 두 줄(띄어쓰기·부호 뒤에서만)"""
    if F.getlength(t) <= W: return [t]
    c = [(max(F.getlength(t[:i].rstrip()), F.getlength(t[i:].lstrip())), i) for i in range(1, len(t)) if t[i] == ' ' or t[i - 1] in ',.!?…']; w, i = min(c)
    return [t[:i].rstrip(), t[i:].lstrip()] if w <= W else None


if __name__ == '__main__':
    p = None; n = bad = 0
    for l in open('data/movie_sub.tsv', encoding='utf-8'):
        m, s, e, ja, ko = l.rstrip('\n').split('\t'); s, e = float(s), float(e); n += 1; E = []
        if p and p[0] == m and s < p[1] - .01: E.append('시간 겹침')
        if e <= s: E.append('시간')
        if not wrap(ko): E.append('폭')
        if len(ko.replace(' ', '')) / (e - s) > 9: E.append('빠름 %.1f자/초' % (len(ko.replace(' ', '')) / (e - s)))
        if re.search(r'[,.!?…·] ', ko): E.append('부호 뒤 공백')
        if re.search(r'[぀-ヿ一-鿿]', ko): E.append('일본어')
        for k, v in T.items():
            if k in ja and v not in ko and not any(k in q and q != k and q in ja for q in T): E.append('용어 %s=%s' % (k, v))
        if E: bad += 1; print(m, s, ko, E)
        p = (m, e)
    print('줄', n, '걸림', bad)
