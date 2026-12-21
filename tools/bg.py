# -*- coding: utf-8 -*-
"""배경 그림 B*.BIN(VDP2 8비트 16×16 칸) = 팔레트 256색(512 B) + 칸 256 B × N(0번 빈칸 포함, 칸 안 = 8×8 네 개 좌상·우상·좌하·우하) + 지도 u32 32×32(4,096 B) — 무압축"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, disc
MAP = 4096


def names(): return [n[1:] for n, l, s in disc.files() if s and n.startswith('/B') and n.endswith('.BIN')]


def load(n):
    """→ (팔레트 256×3, 칸 N×16×16, 지도 32×32)"""
    d = disc.read('/' + n); N = (len(d) - 512 - MAP) // 256; assert 512 + N * 256 + MAP == len(d), n
    pal = np.array([((v & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v >> 10 & 31) * 255 // 31) for v in struct.unpack('>256H', d[:512])], np.uint8)
    c = np.frombuffer(d, np.uint8, N * 256, 512).reshape(N, 2, 2, 8, 8).transpose(0, 1, 3, 2, 4).reshape(N, 16, 16)
    return pal, c, np.array(struct.unpack('>1024I', d[-MAP:])).reshape(32, 32)


def image(c, m, w=20, h=14):
    m = m & 0x3FFF; return np.vstack([np.hstack([c[m[y, x]] if m[y, x] < len(c) else np.zeros((16, 16), np.uint8) for x in range(w)]) for y in range(h)])


if __name__ == '__main__':
    from PIL import Image, ImageDraw
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.makedirs('work/bg', exist_ok=True); L = names(); per = 20
    for s in range(0, len(L), per):
        o = Image.new('RGB', (5 * 384, 4 * 284), (60, 60, 90)); dr = ImageDraw.Draw(o)
        for q, n in enumerate(L[s:s + per]):
            p, c, m = load(n); a = image(c, m); im = Image.fromarray(p[a]); im.save('work/bg/%s.png' % n[:-4]); o.paste(im.resize((380, 266)), (q % 5 * 384, q // 5 * 284 + 14)); dr.text((q % 5 * 384, q // 5 * 284), '%s %d %x' % (n, len(c), int(m.max())), fill=(255, 255, 0))
        o.save('work/bg/_sheet%d.png' % (s // per))
