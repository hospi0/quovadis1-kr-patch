# -*- coding: utf-8 -*-
r"""타이틀 로고 «クォヴァディス» → «쿼바디스»(2026-12-21, 하스피 «니가 해주라») — E02.CHR 0x7880 · E03.CHR 0x3600 같은 그림(320×224, 0 투명)
  글자에 가린 V 끝(x147~158, y110~128)은 드러난 화소 + 오른쪽 변 기울기로 되살림. 글자 = 붉은색 58, 가장자리 61·48·54, 테두리 7 1px
  python tools/logo.py → work/gfx/LOGO.png"""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); os.chdir(ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import disc
AT = {'E02.CHR': 0x7880, 'E03.CHR': 0x3600}; INK = [7, 58, 61, 48, 54]; Y0, Y1, X0, X1 = 109, 131, 100, 222


def clean(a):
    n = a.copy(); r = n[Y0:Y1, X0:X1]; t = np.isin(r, INK); r[t] = 0
    for y in range(110, 129):
        R = min(158, round(159.6 - (y - 104) * .3)) if y < 121 else {121: 156, 122: 156, 123: 156, 124: 155, 125: 155, 126: 154, 127: 153, 128: 153}[y]
        for x in range(147 if y < 121 else 149, R + 1):
            if not np.isin(a[y, x], INK) and a[y, x]: continue                   # 드러난 화소는 그대로
            if y >= 121: v = {149: 169}.get(x, 45 if y < 123 else 253 if x == R else 255)
            elif x <= 148: v = (169, 178)[x - 147]
            elif x >= R - 1: v = (254, 41)[x - R + 1]
            elif x >= R - 5: v = (158, 161, 191)[(x + y) % 3]
            else: v = (100, 98, 84, 100, 97)[(x * 2 + y) % 5]
            n[y, x] = v
    s = n[110:121, 149:153]; s[np.isin(s, [64, 52])] = 98                # 탁점 가장자리 붉은 점
    return n


def draw(a, t='쿼바디스', size=22, track=5, cx=160, cy=119.5):
    n = clean(a); S = 12; f = ImageFont.truetype(next(x for x in glob.glob('C:/claude/utils/font/nanum-myeongjo/**/*.ttf', recursive=True) if 'ExtraBold' in x), size * S)
    ws = [f.getlength(c) for c in t]; w = sum(ws) + track * S * (len(t) - 1); im = Image.new('L', (320 * S, 224 * S)); d = ImageDraw.Draw(im); b = f.getbbox(t); x = cx * S - w / 2; y = cy * S - (b[1] + b[3]) / 2
    for c, q in zip(t, ws): d.text((x, y), c, font=f, fill=255, stroke_width=round(.45 * S), stroke_fill=255); x += q + track * S
    v = np.asarray(im.resize((320, 224), Image.BOX)).astype(float) / 255; ink = v > .22; o = ink.copy()
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)): o |= np.roll(np.roll(ink, dy, 0), dx, 1)
    n[o] = 7
    for lo, c in ((.22, 54), (.40, 48), (.58, 61), (.74, 58)): n[ink & (v >= lo)] = c
    return n


def build():
    R = {}
    for fn, o in AT.items():
        d = bytearray(disc.read('/' + fn)); a = np.frombuffer(bytes(d[o:o + 71680]), np.uint8).reshape(224, 320); n = draw(a); d[o:o + 71680] = n.tobytes(); R[fn] = (o, a, n)
    assert (R['E02.CHR'][1] == R['E03.CHR'][1]).all(); return R


if __name__ == '__main__':
    import bg
    o, a, n = build()['E02.CHR']; C = np.array(json.load(open('work/cram.json'))['e02'][1024:1280], np.uint8); p, c, m = bg.load('B3900000.BIN'); B = p[bg.image(c, m)]; im = []
    for z in (a, clean(a), n): q = C[z].copy(); q[z == 0] = B[z == 0]; im.append(q)
    Image.fromarray(np.hstack([im[0], im[2]])).resize((1280, 448), 0).save('work/gfx/LOGO.png'); Image.fromarray(np.vstack([q[98:134, 95:225] for q in im])).resize((130 * 9, 108 * 9), 0).save('work/gfx/LOGO_확대.png'); Image.fromarray(im[2]).resize((1280, 896), 0).save('work/gfx/LOGO_4배.png')
