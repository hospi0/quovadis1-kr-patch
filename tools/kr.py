# -*- coding: utf-8 -*-
r"""한글 장면 만들기(2026-12-21) — build_scene(장면, {번호: 번역}) → (TEX, FNT)
  조판: 줄 17칸, 창 3줄 · 빈 줄(\n\n) = 쪽 나눔(3줄 단위로 채움) · 낱말 단위 줄바꿈 · 부호 뒤 공백 삭제(전역 규칙, 줄임표 뒤 포함)
  글꼴: 갈무리14 가로 굵게 16×16 · 부호 . , 는 칸 왼쪽 아래(원문 。、 자리) · 원문 부호 그림은 그대로 재사용"""
import os, re, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); os.chdir(ROOT)
from PIL import Image, ImageDraw, ImageFont
import tex, glyphs as g
MAXT, MAXG = 0xA000, 852                       # 적재 0x060B4770~0x060BE770 · 글꼴 0x06099580~0x060A0000(0KRNL 상수)
W, ROWS = 17, 3; F = ImageFont.truetype('C:/claude/utils/font/Galmuri-v2.40.3/Galmuri14.ttf', 15)
_J = {}


def jp():
    """원문 글자 → 그림(부호·영문·숫자 재사용)"""
    if not _J:
        M = dict(l.split('\t')[:2] for l in open('data/glyphs.tsv', encoding='utf-8').read().split('\n')); T, G, C = g.corpus()
        for k, c in M.items(): _J[c] = G[k]
    return _J


PUN = '…!?“”ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789()・=「」『』'


ALIAS = {'=': '＝', '─': 'ー', '―': 'ー'}               # 번역의 반각 = · 줄표 → 원문 글꼴 그림(12-21)


def known(c): return c in ALIAS or c in ' .,·~%\'-:;/+&×' or '가' <= c <= '힣' or c in PUN and c in jp() or c.isascii() and c.isalnum()


def glyph(c):
    if c in ' 　': return bytes(32)
    if c in ALIAS: return jp()[ALIAS[c]]
    if c in jp() and re.match('[぀-ヺー一-鿿]', c): return jp()[c]      # 번역 안 된 원문
    if c in '.,':                                    # 칸 왼쪽 아래, 쉼표는 꼬리
        a = np.zeros((16, 16), bool); a[11:14, 2:5] = 1
        if c == ',': a[14, 3:5] = 1; a[15, 2:4] = 1
        return np.packbits(a).tobytes()
    if c in '…!?“”ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789()・=「」『』' and c in jp(): return jp()[c]
    im = Image.new('L', (16, 16)); d = ImageDraw.Draw(im); d.fontmode = '1'; h = F.getbbox('한'); b = F.getbbox(c); y = (16 - (h[3] - h[1])) // 2 - h[1]
    x = (15 - (b[2] - b[0])) // 2 - b[0]
    d.text((x, y), c, font=F, fill=255); a = np.asarray(im) > 110; assert a.any(), c
    a = a | np.roll(a, 1, 1)
    return np.packbits(a).tobytes()


def layout(t):
    """번역 → [[칸 …] …] 줄 목록 · 칸 = 글자 또는 ('c', 제어)"""
    # 12-21 하스피 스샷 «이리나, 벤자민,     준비는»: 줄 안 줄바꿈→공백 바꾸기를 부호 뒤 공백 지우기보다 «먼저» — 쉼표 뒤 줄바꿈이 공백으로 남았음
    t = re.sub(r'(?<!\\n)(?<![.!?…”~])\\n(?!\\n|“|\{0)', ' ', t); t = re.sub(r'([.,!?:;…~”』」)·]) +', r'\1', t); t = re.sub(r'(?<=[가-힣]) +(?=[!?])', '', t); out = []; pages = t.split('\\n\\n')
    for pi, pg in enumerate(pages):
        L = []
        for para in pg.split('\\n'):
            cur = []; n = 0
            for w in para.split(' '):
                k = re.findall(r'\{..\}|.', w); m = sum(len(x) == 1 for x in k)
                if n and n + 1 + m > W: L.append(cur); cur, n = [], 0
                if n: cur.append(' '); n += 1
                for x in k:
                    if len(x) == 1:
                        if n == W: L.append(cur); cur, n = [], 0
                        n += 1
                    cur.append(x)
            L.append(cur)
        if pi < len(pages) - 1: L += [[]] * (-len(L) % ROWS)
        out += L
    return out


def build_scene(sc, tr):
    """tr {번호: 번역} — 없는 번호는 원문 그대로(글자 그림째)"""
    d, f, base, S = tex.load(sc); lines = []; raw = {}
    for i, (v, s) in enumerate(S):
        if i in tr: lines.append(layout(tr[i]))
        else: raw[i] = s; lines.append([])
    use = {f[c * 32:c * 32 + 32] for s in raw.values() for c in s if c < 0x0A0D}; cs = sorted({x for L in lines for l in L for x in l if len(x) == 1}); G = [f[:32]]; ix = {}; at = {f[:32]: 0}
    for g_ in [glyph(c) for c in cs] + sorted(use):
        if g_ not in at: at[g_] = len(G); G.append(g_)
    for c in cs: ix[c] = at[glyph(c)]
    fnt = b''.join(G); body = bytearray(); P = []
    for i, L in enumerate(lines):
        P.append(base + 4 * len(S) + len(body))
        if i in raw:
            for c in raw[i]: body += struct.pack('>H', c if c >= 0x0A0D else at[f[c * 32:c * 32 + 32]])
        for l in L:
            for x in l: body += struct.pack('>H', ix[x] if len(x) == 1 else 0xFF00 | int(x[1:3], 16))
            body += struct.pack('>H', 0x0A0D)
        body += b'\xff\xff'
    t = struct.pack('>%dI' % len(P), *P) + bytes(body); assert len(G) <= MAXG and len(t) <= MAXT, ('⛔메모리 한도', sc, len(G), len(t))
    return t, fnt, lines, len(d), len(f)


def kaikyu():
    """계급 글꼴 階級少尉中大佐准将元帥 → 한글 한 글자씩({10}{10} 자리에 두 글자로 찍힘)"""
    return b''.join(glyph(c) for c in '계급소위중대령준장원수')


def load_test(p):
    R = dict(l.rstrip('\n').split('\t') for l in open(p, encoding='utf-8')); return {int(k): R[v[1:]] if v[0] == '=' else v for k, v in R.items()}


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); T, N, L, a, b = build_scene('S01', load_test('data/test_s01.tsv'))
    print('TEX', len(T), '/', a, '· FNT', len(N), '/', b, '· 글자', len(N) // 32)
    for i in (0, 12, 13, 24, 45): print(i, [''.join(l) for l in L[i]])
    n = 6; im = Image.new('L', (17 * 16 * 3 + 20, n * (3 * 20 * 3 + 20)), 60)
    for q, i in enumerate((0, 12, 13, 15, 24, 45)):
        A = np.zeros((60, 272), np.uint8)
        for r, l in enumerate(L[i][:3]):
            for c, x in enumerate([x for x in l if len(x) == 1]): A[r * 20:r * 20 + 16, c * 16:c * 16 + 16] = g.bits(glyph(x)) * 235
        im.paste(Image.fromarray(A).resize((816, 180), 0), (10, 10 + q * 200))
    im.save('work/test_s01_x3.png')
