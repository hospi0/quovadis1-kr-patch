# -*- coding: utf-8 -*-
r"""고유 글자 그림 → 글자 판독(2026-12-21)
  shape : 일본어 굵은 글꼴들로 JIS 글자를 16×16 에 그려 모양 점수(위치 ±1 이동) → work/glyph/shape.npz
  prep  : 고유 대사 줄을 게임 글꼴 4배로 그려 work/ocr/img_*.png + layout.json (tools/winocr.ps1 로 읽음)
  vote  : OCR 표 + 모양 점수 → work/glyph/map.tsv (눈 검토 고침은 work/glyph/fix.tsv 해시\t글자 가 우선)"""
import collections, hashlib, json, os, sys, unicodedata
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); os.chdir(ROOT)
from PIL import Image, ImageDraw, ImageFont
import tex
H = lambda b: hashlib.sha1(b).hexdigest()[:12]
bits = lambda b: np.unpackbits(np.frombuffer(b, np.uint8)).reshape(16, 16)


def corpus():
    """[(장면, 번호, [그림 bytes | 제어 int | 0x0A0D])] · {해시: (그림, 쓰인 횟수)}"""
    T = []; G = {}; C = collections.Counter()
    for sc in tex.scenes():
        d, f, b, S = tex.load(sc)
        for i, (v, s) in enumerate(S):
            o = []
            for c in s:
                if c * 32 + 32 <= len(f): g = f[c * 32:c * 32 + 32]; o.append(g); G[H(g)] = g; C[H(g)] += 1
                else: o.append(c)
            T.append((sc, i, o))
    return T, G, C


def jis():
    out = {}
    for hi in range(0x81, 0xF0):
        if 0xA0 <= hi < 0xE0: continue
        for lo in range(0x40, 0xFD):
            if lo == 0x7F: continue
            try: c = bytes([hi, lo]).decode('shift_jis')
            except UnicodeDecodeError: continue
            if len(c) == 1: out[c] = 0 if hi < 0x88 else 1 if (hi, lo) < (0x98, 0x73) else 2
    return out


def shape():
    from concurrent.futures import ThreadPoolExecutor
    T, G, C = corpus(); K = sorted(G); J = jis(); ch = sorted(J)
    A = np.stack([bits(G[k]) for k in K]).astype(np.float32)
    F = [('C:/Windows/Fonts/msgothic.ttc', 0, 16, '1'), ('C:/Windows/Fonts/msgothic.ttc', 0, 15, '1'), ('C:/Windows/Fonts/msgothic.ttc', 0, 14, '1'), ('C:/Windows/Fonts/BIZ-UDGothicB.ttc', 0, 15, 'L'), ('C:/Windows/Fonts/YuGothB.ttc', 0, 15, 'L'), ('C:/Windows/Fonts/meiryob.ttc', 0, 15, 'L')]
    best = np.full((len(K), len(ch)), -1, np.float32); ex = {}
    a0 = A.reshape(len(K), -1); na = np.linalg.norm(a0, axis=1) + 1e-6
    for path, ix, sz, mode in F:
        ft = ImageFont.truetype(path, sz, index=ix); R = np.zeros((len(ch), 20, 20), np.float32)
        for i, c in enumerate(ch):
            im = Image.new('L', (40, 40)); dr = ImageDraw.Draw(im); dr.fontmode = mode; dr.text((10, 10), c, font=ft, fill=255); m = np.asarray(im) / 255.
            ys, xs = np.nonzero(m > .3)
            if len(ys): cy, cx = (ys.min() + ys.max() + 1) // 2, (xs.min() + xs.max() + 1) // 2; R[i] = m[cy - 10:cy + 10, cx - 10:cx + 10]
        for bold in ((0, 1) if mode == '1' else (0,)):
            r0 = np.maximum(R, np.roll(R, 1, 2)) if bold else R
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    r = r0[:, 2 + dy:18 + dy, 2 + dx:18 + dx].reshape(len(ch), -1); s = a0 @ r.T / na[:, None] / (np.linalg.norm(r, axis=1) + 1e-6)[None]; best = np.maximum(best, s)
        print(path.split('/')[-1], sz, '완전 일치에 가까움(>0.995)', int((best.max(1) > .995).sum()), '중앙값 %.3f' % np.median(best.max(1)), flush=True)
    os.makedirs('work/glyph', exist_ok=True); np.savez_compressed('work/glyph/shape.npz', S=best, K=np.array(K), ch=np.array(ch), lv=np.array([J[c] for c in ch]))


def prep():
    T, G, C = corpus(); os.makedirs('work/ocr', exist_ok=True); seen = set(); L = []; SC = 4; P, X0, LH, GH = 70, 40, 110, 64
    for sc, i, o in T:
        cur = []
        for g in o + [0x0A0D]:
            if g == 0x0A0D:
                k = tuple(H(x) if isinstance(x, bytes) else x for x in cur)
                if len(k) >= 2 and k not in seen: seen.add(k); L.append([x for x in cur if isinstance(x, bytes)])
                cur = []
            else: cur.append(g)
    imgs = []; per = 40
    for n in range(0, len(L), per):
        im = Image.new('L', (X0 * 2 + 19 * P, LH * per + 40), 255); lines = []
        for r, l in enumerate(L[n:n + per]):
            y = 20 + r * LH
            for c, g in enumerate(l[:19]): im.paste(Image.fromarray(255 - bits(g) * 255).resize((GH, GH), Image.LANCZOS), (X0 + c * P + 3, y))
            lines.append(dict(y=y, cells=[H(g) for g in l[:19]]))
        nm = 'img_%04d.png' % (n // per); im.save('work/ocr/' + nm); imgs.append(dict(img=nm, lines=lines))
    json.dump(dict(pitch=P, x0=X0, lineh=LH, glyph=GH, images=imgs), open('work/ocr/layout.json', 'w')); print('줄', len(L), '그림', len(imgs))


def vote():
    L = json.load(open('work/ocr/layout.json')); V = collections.defaultdict(collections.Counter); P, X0, LH, GH = L['pitch'], L['x0'], L['lineh'], L['glyph']
    nk = lambda c: {'一': '一'}.get(c, unicodedata.normalize('NFKC', c))
    for im in L['images']:
        for row in open('work/ocr/' + im['img'].replace('.png', '.txt'), encoding='utf-8-sig'):
            f = row.rstrip('\n').split('\t')
            if len(f) < 5 or not f[0].strip(): continue
            t = f[0].replace(' ', ''); X, Y, W, Hh = map(float, f[1:5]); li = min(im['lines'], key=lambda l: abs(l['y'] + GH / 2 - Y - Hh / 2))
            for i, c in enumerate(t):
                j = int((X + (i + .5) * W / len(t) - X0) // P)
                if 0 <= j < len(li['cells']): V[li['cells'][j]][nk(c)] += 1
    Z = np.load('work/glyph/shape.npz'); S, K, ch, lv = Z['S'], list(Z['K']), [str(c) for c in Z['ch']], Z['lv']; ci = {}
    for j, c in enumerate(ch): ci.setdefault(nk(c), j)
    T, G, C = corpus(); fix = {}
    if os.path.exists('work/glyph/fix.tsv'):
        for l in open('work/glyph/fix.tsv', encoding='utf-8'):
            a = l.rstrip('\n').split('\t')
            if len(a) > 1: fix[a[0]] = a[1]
    st = collections.Counter(); R = []
    for i, k in enumerate(K):
        v = V.get(k, collections.Counter()); tot = sum(v.values()); r = S[i]; b = float(r.max()); top = [ch[j] for j in np.argsort(-r)[:5]]; sc = {}
        for c in {c for c, _ in v.most_common(5)} | {nk(c) for c in top}:
            s = v[c] / tot if tot else 0
            s += 6 * (float(r[ci[c]]) - b) - (.08 if lv[ci[c]] == 2 else 0) if c in ci else -.3
            sc[c] = s
        o = sorted(sc, key=sc.get, reverse=True); c = fix.get(k, o[0]); m = sc[o[0]] - (sc[o[1]] if len(o) > 1 else -1)
        oc = v.most_common(1)[0][0] if v else ''; cf = 'fix' if k in fix else 'A' if oc == o[0] == nk(top[0]) and v[oc] / tot > .6 else 'B' if m > .4 else 'C'
        st[cf] += 1; R.append((k, c, cf, C[k], '%.2f' % m, ' '.join('%s%d' % x for x in v.most_common(4)), ''.join(top)))
    R.sort(key=lambda r: ({'C': 0, 'B': 1, 'A': 2, 'fix': 3}[r[2]], r[1]))
    open('work/glyph/map.tsv', 'w', encoding='utf-8').write('\n'.join('\t'.join(map(str, r)) for r in R)); print(dict(st))
    dup = collections.Counter(r[1] for r in R); print('같은 글자로 판정된 그림', [(c, n) for c, n in dup.most_common(60) if n > 1])


def sheet():
    """판정 시트: 그림(3배) + 판정 글자, 줄마다 번호 — work/glyph/sheet_<n>.png"""
    T, G, C = corpus(); R = [l.split('\t') for l in open('work/glyph/map.tsv', encoding='utf-8').read().split('\n')]
    ft = ImageFont.truetype('C:/Windows/Fonts/YuGothB.ttc', 40); sf = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 15); per, cols = 160, 16
    for n in range(0, len(R), per):
        im = Image.new('L', (cols * 112, (per // cols) * 70), 255); d = ImageDraw.Draw(im)
        for q, r in enumerate(R[n:n + per]):
            x, y = q % cols * 112, q // cols * 70; im.paste(Image.fromarray(255 - bits(G[r[0]]) * 255).resize((48, 48), 0), (x + 4, y + 18)); d.text((x + 56, y + 14), r[1], font=ft, fill=0); d.text((x + 4, y), '%d %s' % (n + q, r[2]), font=sf, fill=90); d.rectangle((x, y, x + 111, y + 69), outline=190)
        im.save('work/glyph/sheet_%02d.png' % (n // per))
    print('시트', (len(R) + per - 1) // per)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); globals()[sys.argv[1]]()
