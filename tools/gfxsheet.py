# -*- coding: utf-8 -*-
"""무압축 8비트 그림 띠를 시트로: sheet(파일, 시작, 폭, 높이, 장수, 열) — 값 순위로 밝기(0 = 투명)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, disc
from PIL import Image, ImageDraw
_c = {}


def sheet(fn, at, w, h, n, cols, sc=2):
    d = _c.setdefault(fn, disc.read('/' + fn)); im = Image.new('L', (cols * (w * sc + 6), ((n + cols - 1) // cols) * (h * sc + 14)), 90); dr = ImageDraw.Draw(im)
    for k in range(n):
        t = d[at + k * w * h:at + (k + 1) * w * h]
        if len(t) < w * h: break
        a = np.frombuffer(t, np.uint8).reshape(h, w); u = np.unique(a); lut = np.zeros(256, np.uint8); lut[u] = np.linspace(0, 255, len(u))
        x, y = k % cols * (w * sc + 6), k // cols * (h * sc + 14); im.paste(Image.fromarray(lut[a]).resize((w * sc, h * sc), 0), (x, y + 11)); dr.text((x, y), '%x' % (at + k * w * h), fill=255)
    return im
