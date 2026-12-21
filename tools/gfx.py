# -*- coding: utf-8 -*-
r"""메뉴·이름·제목 글자 그림 한글화(2026-12-21) — data/gfx_ko.tsv(그림 id · 원문 · 번역) + data/terms.tsv(용어) → {파일: 새 바이트}
  번역 안 {일본어} = 용어표의 한글(용어표만 고치면 그림 전부 다시 그려짐)
  · 원본처럼: 도트 글꼴(갈무리11, 칸 좁으면 좁은꼴) 1px 획 + 1px 테두리, 세로 그라데이션 = 그 그림의 줄마다 가장 많은 몸통 값, 팔레트 번호 그대로
  · 판 있는 그림(이름표 6·타이틀 486·불러오기 40A·명중 406)은 글자·테두리 값을 판 값으로 되돌린 빈 판 위에 얹음
  · 부제 SUB(320×40 명조, 회색 15단계) · 바뀐 그림은 디스크 전체에서 같은 바이트 사본까지 바꿈
  python tools/gfx.py → 검사 + work/gfx/*.png(원본|한글 비교)"""
import collections, json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); os.chdir(ROOT)
from PIL import Image, ImageDraw, ImageFont
import disc, sprt
G = 'C:/claude/utils/font/Galmuri-v2.40.3/'
F14 = ImageFont.truetype(G + 'Galmuri14.ttf', 15); F11C = ImageFont.truetype(G + 'Galmuri11-Condensed.ttf', 12); F11 = ImageFont.truetype(G + 'Galmuri11.ttf', 12)
MJ = 'C:/claude/utils/font/nanum-myeongjo/'
BASE = {7: ('B01.CHR', 0x10140), 6: ('B01.CHR', 0x56C0), 0x407: ('E01.CHR', 0x7640), 0x20D: ('E01.CHR', 0x29C00), 0x409: ('E01.CHR', 0x5D640), 0x406: ('E01.CHR', 0x5ABC0), 0x20A: ('E01.CHR', 0x21DC0), 0x20E: ('E01.CHR', 0x2E800),
        0x486: ('E02.CHR', 0), 0x40C: ('E05.CHR', 0), 0x40A: ('E06.CHR', 0), 0x300: ('E07.CHR', 0x900), 0x310: ('E07.CHR', 0x2880), 0x320: ('E07.CHR', 0x16880), 0x330: ('E07.CHR', 0x19080), 0x3D0: ('E07.CHR', 0x1B600)}
FONT = {}                                                             # 전부 갈무리11 — 원본 글자 세로 14(테두리 포함)를 넘지 않게(하스피 «원본보다 크지 않아?»)
PLATE = {6: ({1, 29, 106, 255}, 193, 106, 1), 0x40A: ({170, 246}, 244, 246, 170)}   # 글자 값들, 판 값, 몸통, 테두리


def terms(): return {l.split('\t')[0]: l.rstrip('\n').split('\t')[1] for l in open('data/terms.tsv', encoding='utf-8') if l.strip()}


def table():
    T = terms(); out = []
    for l in list(open('data/gfx_ko.tsv', encoding='utf-8'))[1:]:
        i, ja, ko = l.rstrip('\n').split('\t'); out.append((i, ja, re.sub(r'\{(.+?)\}', lambda m: T[m.group(1)], ko)))
    return out


def originals():
    O = {}
    for g, (fn, b) in BASE.items():
        d = disc.read('/' + fn); o = b
        for i, k, w, h in sprt.flat(g): O['%X:%d.%d' % (g, i, k)] = (fn, o, np.frombuffer(d[o:o + w * h], np.uint8).reshape(h, w)); o += w * h
    d = disc.read('/CX_O2.DAT')
    for n in range(60): o = 0x1F00 + n * 0x3200; O['SUB:%d' % n] = ('CX_O2.DAT', o, np.frombuffer(d[o:o + 12800], np.uint8).reshape(40, 320))
    for n in range(12): o = 0x200 + n * 0x240; O['SUBC:%d' % n] = ('CX_O2.DAT', o, np.frombuffer(d[o:o + 576], np.uint8).reshape(24, 24))
    return O


def mask(t, font, track=0, space=None):
    """도트 글자 한 줄 → 켜짐 배열(글꼴 줄 높이 그대로)"""
    x = 2; P = []; asc = font.getbbox('한')
    for c in t:
        if c == ' ': x += space or max(4, round(font.getlength(' '))); continue
        P.append((x, c)); x += round(font.getlength(c)) + track
    im = Image.new('L', (x + 8, 24)); d = ImageDraw.Draw(im); d.fontmode = '1'
    for a, c in P: d.text((a, 3 - asc[1]), c, font=font, fill=255)
    a = np.asarray(im) > 127; xs = np.flatnonzero(a.any(0)); return a[3:3 + asc[3] - asc[1] + 1, xs[0]:xs[-1] + 1]


def dil(a, diag=True):
    p = np.pad(a, 1); o = p.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if diag or not (dx and dy): o |= np.roll(np.roll(p, dy, 0), dx, 1)
    return o


def style(a, text=None):
    """원본 그림 → (테두리 값, 줄마다 몸통 값, 몸통 켜짐)"""
    if text: body = a == text[2]; return text[3], [text[2]] * a.shape[0], body
    v = collections.Counter(a[a != 0].tolist()); out = 255 if 255 in v else v.most_common(1)[0][0]; body = (a != 0) & (a != out)
    L = [collections.Counter(r[b].tolist()).most_common(1)[0][0] if b.any() else None for r, b in zip(a, body)]; ks = [i for i, x in enumerate(L) if x is not None]
    return out, [L[min(ks, key=lambda k: abs(k - i))] for i in range(len(L))], body


def put(dst, t, font, cx, cy, out, rows, lim, clip, track=0):
    """글자 가운데 (cx, cy) — 테두리까지 [lim0, lim1) 안, 안 들어가면 자간 → 빈칸 줄임. clip = 그려도 되는 자리"""
    for fo, tr, sp in ((font, track, None), (font, track, 4), (font, track - 1, 4), (font, track - 1, 3), (F11, 0, 4), (F11C, 0, 3)):     # 뒤 둘 = 좁은 글꼴(원본도 넘치는 칸만 반폭)
        m = mask(t, fo, tr, sp)
        if m.shape[1] + 2 <= lim[1] - lim[0]: break
    else: raise AssertionError(('폭 넘침', t, m.shape[1] + 2, lim))
    if fo is not font: tr = '좁은 글꼴'
    ys = np.flatnonzero(m.any(1)); h = m.shape[0]; H = dst.shape[0]; y = int(round(cy - h / 2)); y = min(max(y, 1 - ys[0]), H - 1 - (ys[-1] + 1)); x = int(round(cx - m.shape[1] / 2)); x = min(max(x, lim[0] + 1), lim[1] - 1 - m.shape[1])
    o = dil(m); Y, X = np.nonzero(o); Y = Y + y - 1; X = X + x - 1; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < dst.shape[1]); assert ok.all(), ('밖', t)
    if clip is not None:                                          # 판 안에 들어가는 가장 가까운 줄
        for q in (0, 1, -1, 2, -2, 3):
            if (Y + q >= 0).all() and (Y + q < H).all() and clip[Y + q, X].all(): Y = Y + q; y += q; break
        else: raise AssertionError(('판 밖', t))
    dst[Y, X] = out
    Y, X = np.nonzero(m); dst[Y + y, X + x] = np.array(rows, np.uint8)[Y + y]; return tr, sp


def seat(dst, t, font, cx, cy, out, body, clip):
    """판(clip) 안에 테두리까지 들어가는 가장 가까운 자리(위아래 먼저 4px, 좌우는 멀리까지) → 안 되면 자간·좁은 글꼴"""
    H, W = clip.shape; C = np.pad(clip.astype(int).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    for fo, tr, sp in ((font, 0, None), (F11, 0, None), (F11, -1 if font is F11 else 0, 4), (F11, 0, 4), (F11C, 0, 3)):
        m = mask(t, fo, tr, sp); r = m.any(1); m = m[np.flatnonzero(r)[0]:np.flatnonzero(r)[-1] + 1]; o = dil(m); h, w = o.shape; y0, x0 = int(round(cy - h / 2)), int(round(cx - w / 2)); Y, X = np.nonzero(o)
        for d in sorted(((dy, dx) for dy in range(-4, 5) for dx in range(-40, 41)), key=lambda d: abs(d[0]) * 3 + abs(d[1])):
            y, x = y0 + d[0], x0 + d[1]
            if y < 0 or x < 0 or y + h > H or x + w > W: continue
            if C[y + h, x + w] - C[y, x + w] - C[y + h, x] + C[y, x] < o.sum() or not clip[Y + y, X + x].all(): continue
            dst[Y + y, X + x] = out; Y, X = np.nonzero(m); dst[Y + y + 1, X + x + 1] = body; return ('좁은 글꼴' if fo is not font else tr, sp) if (fo is not font or tr or sp) else None
    raise AssertionError(('판에 안 들어감', t))


def runs(b):
    """글자 줄 묶음(세로) → [(y0, y1)]"""
    r = b.any(1); o = []; s = None
    for i, v in enumerate(list(r) + [False]):
        if v and s is None: s = i
        if not v and s is not None: o.append((s, i)); s = None
    return o


def draw(i, a, ko):
    g = i.split(':')[0]
    if g in ('SUB', 'SUBC'): return subtitle(a, ko), None
    gi = int(g, 16); f = FONT.get(gi, F11); H, W = a.shape; new = a.copy(); note = None
    if gi in PLATE:
        tv, pv, bv, ov = PLATE[gi]; txt = np.isin(a, list(tv)); out, rows, body = style(a, PLATE[gi]); new[txt] = pv; clip = new == pv; L = ko.split('|'); f = F11 if len(L) == 2 else f; by = np.isin(a, [bv, 255]) if gi == 6 else body
        R = runs(by)
        if len(L) == 2:                                          # 두 줄 제목: 원본 두 줄의 자리
            mid = max(range(R[0][0] + 8, R[-1][1] - 8), key=lambda y: -by[y].sum()); R = [(R[0][0], mid), (mid + 1, R[-1][1])]
        else: R = [(R[0][0], R[-1][1])]
        for t, (y0, y1) in zip(L, R):
            xs = np.flatnonzero(by[y0:y1].any(0)); note = seat(new, t, f, (xs[0] + xs[-1] + 1) / 2, (y0 + y1) / 2, out, bv, new == pv) or note
        return new, note
    if gi == 0x486 and i.split(':')[1].split('.')[0] in ('10', '11'):
        pv = 195 if i.endswith('.0') else 117; tv = np.isin(a, [140, 141, 142, 143, 255]); b = np.where(tv, a, 0); out, rows, body = style(b); xs = np.flatnonzero(body.any(0)); ys = np.flatnonzero(body.any(1)); new[tv] = pv
        return new, put(new, ko, f, (xs[0] + xs[-1] + 1) / 2, (ys[0] + ys[-1] + 1) / 2, out, rows, (6, W - 12), new == pv)
    if gi == 0x406: return gauge(i, a, ko), None
    if gi == 0x20A: return turn(a, ko), None
    out, rows, body = style(a); ys = np.flatnonzero(body.any(1)); xs = np.flatnonzero(body.any(0)); new[:] = 0; lim = (0, W); cx = (xs[0] + xs[-1] + 1) / 2
    if i == '40C:16.0': lim = (30, W); cx = (30 + W) / 2                 # 왼쪽은 숫자 자리
    elif abs(cx - W / 2) < 6: cx = W / 2
    return new, put(new, ko, f, cx, (ys[0] + ys[-1] + 1) / 2, out, rows, lim, None)


def gauge(i, a, ko):
    """명중·대미지·효과: 바탕 139, 글자 테두리 138, 획은 줄마다 색(위에서부터) — 원본 글자·테두리를 139 로 지우고 같은 자리에. 맨 끝 9(거의 검정)는 가로획이 묻혀 앞줄 색"""
    new = a.copy(); box = (slice(3, 19), slice(2, 42)); reg = a[box]; t = ~np.isin(reg, [138, 139]) & (np.arange(3, 19)[:, None] < 16); t[:, 0] &= reg[:, 0] == 244; ys = np.flatnonzero(t.any(1))
    ram = [collections.Counter(reg[y][t[y]].tolist()).most_common(1)[0][0] for y in range(ys[0], ys[-1] + 1)]; ram = [r if r != 9 else ram[-2] for r in ram]
    e = t | ((reg == 138) & (np.arange(3, 19)[:, None] < 17)); new[box][e] = 139
    m = mask(ko, F11); r = np.flatnonzero(m.any(1)); m = m[r[0]:r[-1] + 1]; y0 = ys[0] + 3; o = dil(m); Y, X = np.nonzero(o); new[Y + y0 - 1, X + 4] = 138; Y, X = np.nonzero(m); new[Y + y0, X + 5] = np.array(ram, np.uint8)[np.minimum(Y, len(ram) - 1)]; return new


def turn(a, ko):
    """«ターン» → «턴»: 가로 2배 기울인 글자(줄 색 = 원본 순서) + 갈색 모서리(36, 오른쪽 아래 1px) + 떨어진 검은 그림자(1, 글자 안쪽은 비움)"""
    new = np.zeros_like(a); m = mask(ko, F14); r = np.flatnonzero(m.any(1)); m = m[r[0]:r[-1] + 1].repeat(2, 1); h, w = m.shape; H, W = a.shape; assert h <= H - 2, h
    b = np.zeros((H, W), bool); x0 = 5
    for y in range(h): s = (h - 1 - y) // 3; b[y, x0 + s:x0 + s + w] |= m[y]
    hull = np.maximum.accumulate(b, 1) & np.maximum.accumulate(b[:, ::-1], 1)[:, ::-1]; sh = lambda q, dy, dx: np.pad(q, ((dy, 0), (dx, 0)))[:H, :W]
    new[sh(b, 2, 5) & ~hull] = 1; new[sh(b, 1, 1)] = 36; ram = np.array([4, 3, 33, 33, 2, 2, 2, 33, 33, 3, 3, 4, 5, 5, 5, 5], np.uint8); Y, X = np.nonzero(b); new[Y, X] = ram[Y]; return new


_mj = {}
def subtitle(a, ko):
    """명조 부제: 8배로 그려 줄인 알파 → 회색 값(15 가장 밝음, 1·2·3… 14 어두움)"""
    import glob
    H, W = a.shape; S = 8; big = W > 100; size = 20; p = [x for x in glob.glob(MJ + '**/*.ttf', recursive=True) if 'ExtraBold' in x or 'Bold' in x]; f = _mj.setdefault(size, ImageFont.truetype(sorted(p, key=lambda x: 'ExtraBold' not in x)[0], size * S))
    track = 3 if big and len(ko) < 14 else 1; ws = [f.getlength(c) if c != ' ' else size * S * .38 for c in ko]; tw = sum(ws) + track * S * (len(ko) - 1)
    im = Image.new('L', (W * S, H * S)); d = ImageDraw.Draw(im); b = f.getbbox('한'); x = (W * S - tw) / 2; y = (H * S - (b[3] - b[1])) / 2 - b[1]; assert tw < (W - (6 if big else 2)) * S, ko
    for c, w in zip(ko, ws): d.text((x, y), c, font=f, fill=255); x += w + track * S
    v = np.asarray(im.resize((W, H), Image.BOX)).astype(float) / 255 * 31; lv = np.array([0] + [29 - 2 * (k - 1) if k < 7 else 16 - 2 * (k - 7) for k in range(1, 15)] + [31.]); q = np.abs(v[..., None] - lv).argmin(-1); q[v < 1.5] = 0; return q.astype(np.uint8)


def build(log=print):
    O = originals(); new = {}; notes = []
    for i, ja, ko in table():
        fn, o, a = O[i]; n, t = draw(i, a, ko); assert n.shape == a.shape; new[i] = (a, n)
        if t and (t[0] or t[1]): notes.append((ko, t))
        if i[:4] not in ('SUB:', 'SUBC', '20A:'): assert set(np.unique(n)) <= set(np.unique(a)) | {0}, ('새 색', i)
    F = {}; cnt = collections.Counter()
    for n, l, s in disc.files():
        if n.endswith(('.AIF', '.CPK', '.TEX', '.FNT', '.CHT', '.BG')) or n.startswith('/SB_VOICE'): continue
        d = disc.read(n); b = None
        for i, (a, k) in new.items():
            t = a.tobytes(); p = d.find(t)
            while p >= 0:
                b = b or bytearray(d); b[p:p + len(t)] = k.tobytes(); cnt[i] += 1; p = d.find(t, p + len(t))
        if b: F[n[1:]] = bytes(b)
    assert all(cnt[i] for i in new); log('그림', len(new), '· 바뀐 자리', sum(cnt.values()), '· 파일', len(F), '· 자간·빈칸 줄임', len(notes)); return new, F, notes


def preview(new):
    C = json.load(open('work/cram.json')); PAL = {'7': ('scene', 7), '6': ('tag', 3), '407': ('e01b', 7), '20D': ('e01', 7), '409': ('ship', 7), '406': ('ship', 6), '20A': ('e01', 7), '20E': ('e01', 7), '486': ('e02', 6), '40C': ('e05', 6), '300': ('e07', 4), '310': ('e07', 4), '320': ('e07', 4), '330': ('e07', 4), '3D0': ('e07', 4)}
    os.makedirs('work/gfx', exist_ok=True); lf = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 13); GR = collections.OrderedDict()
    for i, v in new.items(): GR.setdefault(i.split(':')[0], []).append((i, v))
    for g, L in GR.items():
        S = 2 if g == 'SUB' else 3; h, w = max(v[0].shape[0] for _, v in L), max(v[0].shape[1] for _, v in L); cw = w * S * 2 + 24; ch = h * S + 20; cols = max(1, 1900 // cw); im = Image.new('RGB', (cw * cols, ch * ((len(L) + cols - 1) // cols)), (52, 60, 88)); d = ImageDraw.Draw(im)
        for q, (i, vs) in enumerate(L):
            x, y = q % cols * cw, q // cols * ch; d.text((x + 2, y + 1), i, font=lf, fill=(255, 255, 0))
            for e, a in enumerate(vs):
                if g in PAL and not (g == '486' and i.split(':')[1][:2] in ('10', '11')): p, b = PAL[g]; lut = np.array(C[p][b * 256:b * 256 + 256], np.uint8)
                elif g == '486': lut = np.array(C['e02sel'][5 * 256:5 * 256 + 256], np.uint8)
                elif g.startswith('SUB'): lut = np.array([0] + [(29 - 2 * (k - 1) if k < 7 else 16 - 2 * (k - 7)) * 8 for k in range(1, 15)] + [255] + [0] * 240, np.uint8)[:, None].repeat(3, 1)
                else: lut = np.zeros((256, 3), np.uint8); lut[244] = 150; lut[170] = 70; lut[246] = 255
                z = lut[a].copy(); z[a == 0] = (52, 60, 88) if not g.startswith('SUB') else (0, 0, 0); im.paste(Image.fromarray(z).resize((a.shape[1] * S, a.shape[0] * S), 0), (x + 2 + e * (w * S + 8), y + 18))
        im.save('work/gfx/%s.png' % g)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); new, F, N = build(); print(N[:60]); preview(new)
