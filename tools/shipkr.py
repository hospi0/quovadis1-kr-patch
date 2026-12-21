# -*- coding: utf-8 -*-
r"""함선 제원 판(CX_ZK01~55 @0x3200) · 정보 판 세 개(CX_2) · 인물 판(CX_ZC* = CX_2 +23040) 에 박힌 글자 한글화(2026-12-21) — 폭 320 줄 그림
  무기·사거리·공격=·명중= : CX_2 의 글자 없는 같은 판(0x10200)을 깔고 다시 씀. 무기 이름은 E01 407 그림과 테두리 모양을 대조해 알아냄(gfx_ko.tsv 의 번역)
  아이콘 한 글자: 移이 空대(대공) 回회 防방 攻공 命명 難난
  python tools/shipkr.py → work/gfx/SHIP.png"""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); os.chdir(ROOT)
import numpy as np
import disc, gfx
P3 = 0x10200; SH = 23040
ICON = {'CX_2.DAT': [(0, 23, [(132, '이'), (168, '대'), (204, '공'), (240, '방'), (276, '난')]), (0, 143, [(120, '명'), (168, '회'), (216, '공'), (264, '방')]), (P3, 23, [(1, '이'), (49, '대'), (97, '회'), (145, '방')])]}
RNG = {}


def icons(b, L):
    """b = 1차원 값 배열(제자리 수정)"""
    for base, y0, I in L:
        for x0, t in I:
            ix = base + (np.arange(y0, y0 + 14)[:, None] * 320) + np.arange(x0, x0 + 16)[None]; r = b[ix]; out = 255 if (r == 255).sum() > 40 else 79; bv = 66 if (r == 66).sum() > 30 else 14; assert (r == bv).sum() > 35 and (r == out).sum() > 80, (t, x0); tv = [out, bv, 72, 73, 74, 68, 71]
            m = np.isin(r, tv); o = r.copy()
            col = [collections.Counter(r[:, x][~m[:, x]].tolist()).most_common(1)[0][0] if (~m[:, x]).any() else None for x in range(16)]
            for x in range(16):
                if col[x] is None: col[x] = next(col[q] for d in range(1, 16) for q in (x - d, x + d) if 0 <= q < 16 and col[q] is not None)
                o[m[:, x], x] = col[x]
            xs = np.flatnonzero(m.any(0)); k = gfx.mask(t, gfx.F11); q = np.flatnonzero(k.any(1)); k = k[q[0]:q[-1] + 1]; cx = (xs[0] + xs[-1] + 1) / 2; ys = np.flatnonzero(m.any(1)); y = int(round((ys[0] + ys[-1] + 1) / 2 - k.shape[0] / 2)); x = int(round(cx - k.shape[1] / 2)); y = min(max(y, 1), 13 - k.shape[0]); x = max(x, 1)
            Y, X = np.nonzero(gfx.dil(k)); o[Y + y - 1, X + x - 1] = out; Y, X = np.nonzero(k); o[Y + y, X + x] = bv; b[ix] = o


def slot(z, B, y0, y1, x0, x1, t, right=False):
    """글자 자리 하나: 빈 판으로 되돌리고 한글(테두리 값·줄마다 몸통 값 = 원본)"""
    r = z[y0:y1, x0:x1]; d = r != B[y0:y1, x0:x1]
    out = 255 if (r == 255).sum() > 40 else 79
    if (r == out).sum() < 40: return False
    d &= ~np.isin(r, np.unique(B[y0:y1, x0:x1])) | (r == out); body = d & (r != out); ys, xs = np.flatnonzero(d.any(1)), np.flatnonzero((r == out).sum(0) > 1); L = [collections.Counter(l[q].tolist()).most_common(1)[0][0] if q.any() else None for l, q in zip(r, body)]; ks = [i for i, v in enumerate(L) if v is not None]; L = np.array([L[min(ks, key=lambda k: abs(k - i))] for i in range(len(L))], np.uint8)
    r[:] = B[y0:y1, x0:x1]; k = gfx.mask(t, gfx.F11); q = np.flatnonzero(k.any(1)); k = k[q[0]:q[-1] + 1]; w = k.shape[1]; x = xs[-1] + 1 - 1 - w if right else int(round((xs[0] + xs[-1] + 1 - w) / 2)); x = min(max(x, 1), x1 - x0 - 1 - w); assert x >= 1, t; y = int(round((ys[0] + ys[-1] + 1 - k.shape[0]) / 2)); y = min(max(y, 1), y1 - y0 - 1 - k.shape[0])
    Y, X = np.nonzero(gfx.dil(k)); r[Y + y - 1, X + x - 1] = out; Y, X = np.nonzero(k); r[Y + y, X + x] = L[Y + y]; return True


def weapons():
    O = gfx.originals(); return [(ko, O[i][2] == 255) for i, ja, ko in gfx.table() if i.startswith('407:') and O[i][2].shape[1] == 80]


def which(z, B, y0, y1, W):
    r = z[y0:y1, 0:96] == 255; best = []
    for ko, m in W:
        ys = np.flatnonzero(m.any(1)); xs = np.flatnonzero(m.any(0)); q = m[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]; h, w = q.shape
        for y in range(r.shape[0] - h + 1):
            for x in range(96 - w): best.append((np.logical_and(r[y:y + h, x:x + w], q).sum() / max(1, np.logical_or(r[:, 6:90].sum(), 0) or 1, r[:, 6:90].sum(), q.sum()), ko))
    return max(best)


def build(log=print):
    F = {}; b2 = np.frombuffer(disc.read('/CX_2.DAT'), np.uint8).copy(); src = b2.copy(); icons(b2, ICON['CX_2.DAT']); F['CX_2.DAT'] = b2.tobytes(); B = src[P3:P3 + 320 * 104].reshape(104, 320); W = weapons(); S = {}; cnt = collections.Counter()
    for n, l, s in disc.files():
        if n.startswith('/CX_ZC'):
            d = np.frombuffer(disc.read(n), np.uint8).copy(); lo, hi = 320 * 142 - SH, 320 * 160 - SH; assert (d[lo:hi] == src[lo + SH:hi + SH]).all(), n; d[lo:hi] = b2[lo + SH:hi + SH]; F[n[1:]] = d.tobytes()
        if n.startswith('/CX_ZK'):
            d = np.frombuffer(disc.read(n), np.uint8).copy(); assert (d[0x3200 + 320 * 22:0x3200 + 320 * 37] == B[22:37].ravel()).all(), n
            icons(d, [(0x3200, 23, ICON['CX_2.DAT'][2][2])]); z = d[0x3200:0x3200 + 320 * 104].reshape(104, 320)
            for y in (38, 70):
                q, ko = which(z, B, y, y + 16, W); assert q > .6, (n, y, q, ko); cnt[ko] += 1; slot(z, B, y, y + 16, 4, 95, ko)
                k = (z[y:y + 16, 147:186] == 255).tobytes()
                if (z[y:y + 16, 147:186] == 255).sum() > 40: RNG.setdefault(k, []).append((n, y)); S[(n, y)] = k
                a = slot(z, B, y + 16, y + 32, 14, 61, '공격=', True); c = slot(z, B, y + 16, y + 32, 94, 141, '명중=', True); assert a == c, (n, y, a, c)
            F[n[1:]] = d
    # 사거리 갈래: 원본에서 직접 확인한 대표(시트 판독) → 이름
    rep = {('/CX_ZK01.DAT', 38): '장거리', ('/CX_ZK01.DAT', 70): '전방위', ('/CX_ZK09.DAT', 38): '전방', ('/CX_ZK07.DAT', 38): '통상'}; nm = {S[k]: v for k, v in rep.items()}; assert len(nm) == 4 and set(RNG) == set(nm), len(RNG)
    for (n, y), k in S.items():
        d = F[n[1:]]; z = d[0x3200:0x3200 + 320 * 104].reshape(104, 320); slot(z, B, y, y + 16, 146, 191, nm[k], True); cnt[nm[k]] += 1
    for k in list(F): F[k] = F[k] if isinstance(F[k], bytes) else F[k].tobytes(); assert len(F[k]) == len(disc.read('/' + k))
    log('판 파일', len(F), dict(cnt)); return F


if __name__ == '__main__':
    from PIL import Image
    sys.stdout.reconfigure(encoding='utf-8'); F = build(); T = []
    def nz(a): v = np.unique(a); l = np.zeros(256, np.uint8); l[v] = np.linspace(0, 255, len(v)); l[255] = 30; return l[a]
    for n in ('CX_ZK01.DAT', 'CX_ZK04.DAT', 'CX_ZK09.DAT', 'CX_ZK14.DAT', 'CX_ZK11.DAT', 'CX_ZK07.DAT'): T.append(np.hstack([nz(np.frombuffer(x, np.uint8)[0x3200:0x3200 + 320 * 104].reshape(104, 320)[20:104, :192]) for x in (disc.read('/' + n), F[n])]))
    a = [np.frombuffer(x, np.uint8) for x in (disc.read('/CX_2.DAT'), F['CX_2.DAT'])]
    for y, x in ((20, 118), (140, 110)): T.append(np.hstack([nz(np.pad(q[:320 * 200].reshape(200, 320)[y:y + 20, x:x + 192], ((0, 0), (0, max(0, x + 192 - 320))))) for q in a]))
    v = np.vstack(T[:6]); im = Image.fromarray(v); h = v.shape[0] // 2; o = Image.new('L', (384 * 2 + 8, h + 50)); o.paste(im.crop((0, 0, 384, h)), (0, 0)); o.paste(im.crop((0, h, 384, 2 * h)), (392, 0)); o.paste(Image.fromarray(T[6]), (0, h + 4)); o.paste(Image.fromarray(T[7]), (392, h + 4)); o.resize((o.width * 5 // 2, o.height * 5 // 2), 0).save('work/gfx/SHIP.png')
