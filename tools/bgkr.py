# -*- coding: utf-8 -*-
r"""배경에 박힌 글자 한글화(2026-12-21) — B1A(상태 화면 판 네 개) · B40~B43(저장 안내, 명조) · B48(에필로그) → build() = {파일: 새 바이트}
  팔레트는 그대로. B1A 는 칸 제자리, 안내문은 화면을 새로 그려 칸을 다시 나눔(칸 수가 달라짐)
  python tools/bgkr.py → work/gfx/BG.png (원본|한글)"""
import collections, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); os.chdir(ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import bg, disc, gfx
MJ = 'C:/claude/utils/font/nanum-myeongjo/'
NOTE = {'B4000000.BIN': '본체 RAM의 백업 준비가\n되어 있지 않습니다.\n\n세가 새턴 본체의 저장 데이터 관리 화면에서\n모든 기록을 지워 주십시오.',
        'B4100000.BIN': '카트리지 RAM의 백업 준비가\n되어 있지 않습니다.\n\n세가 새턴 본체의 저장 데이터 관리 화면에서\n모든 기록을 지워 주십시오.',
        'B4200000.BIN': '게임에 필요한 여유 용량이 없어\n기록을 저장할 수 없습니다.\n\n쿼바디스의 기록을 저장하려면\n386블록의 여유 용량이 필요합니다.\n스타트 버튼을 누르면\n기록할 수 없는 상태로 게임을 시작합니다.',
        'B4300000.BIN': '기록에 이상이 있어 불러올 수 없습니다.', 'B4800000.BIN': '에필로그'}


def rebuild(a, pal, m0, d):
    """320×224 값 그림 → 파일: 같은 칸은 하나로, 화면 밖 지도 칸은 원래대로(0번)"""
    C = {}; m = np.zeros((32, 32), int); L = []
    for y in range(14):
        for x in range(20):
            k = a[y * 16:y * 16 + 16, x * 16:x * 16 + 16].tobytes()
            if k not in C: C[k] = len(L); L.append(np.frombuffer(k, np.uint8).reshape(2, 8, 2, 8).transpose(0, 2, 1, 3).tobytes())
            m[y, x] = C[k]
    return d[:512] + b''.join(L) + struct.pack('>1024I', *m.ravel().tolist())


def note(n, t):
    import glob
    d = disc.read('/' + n); pal, c, m = bg.load(n); a = bg.image(c, m); lum = pal.astype(int).sum(1); S = 8; ep = n.startswith('B48')
    ys = np.flatnonzero((lum[a] > 200).any(1)); L = t.split('\n'); bold = [x for x in glob.glob(MJ + '**/*.ttf', recursive=True)]
    f = ImageFont.truetype(next(x for x in bold if ('ExtraBold' in x if ep else ('Bold' in x and 'Extra' not in x))), (22 if ep else 15) * S)
    im = Image.new('L', (320 * S, 224 * S)); dr = ImageDraw.Draw(im); cy = (ys[0] + ys[-1] + 1) / 2 * S; h = 18 * S; b = f.getbbox('한')
    if len(d) < 25000 and len(L) > 2: h = 16 * S; cy = (round((cy / S - len(L) * 8) / 16) * 16 + len(L) * 8) * S      # B40·B41: 줄마다 칸 한 줄에 맞춰 칸 수를 아낌(원래 섹터 수 안)
    for i, s in enumerate(L):
        ws = [f.getlength(q) if q != ' ' else 5 * S for q in s]; w = sum(ws); assert w < 312 * S, (s, w / S); x = (320 * S - w) / 2; y = cy + (i - (len(L) - 1) / 2) * h - (b[1] + b[3]) / 2
        for q, z in zip(s, ws): dr.text((x, y), q, font=f, fill=255); x += z
    v = np.asarray(im.resize((320, 224), Image.BOX)).astype(int); u = np.unique(a); black = collections.Counter(a.ravel().tolist()).most_common(1)[0][0]
    q = u[np.abs(v[..., None] * 3 * min(1, lum[u].max() / 765) - lum[u]).argmin(-1)].astype(np.uint8); q[v < 14] = black
    return a, q, rebuild(q, pal, m, d)


def status():
    n = 'B1A00000.BIN'; d = bytearray(disc.read('/' + n)); pal, c, m = bg.load(n); a = bg.image(c, m); new = a.copy(); F = gfx.F11
    # 훈장 목록: 노란 글자(9) + 오른쪽 아래 1px 그림자(47) — 같은 줄 오른쪽 초록 무늬로 메움
    y0, y1, x0, x1 = 55, 72, 182, 244; r = new[y0:y1, x0:x1]; t = ~((r >= 143) & (r <= 157)); src = a[y0:y1, x0 + 64:x1 + 64].copy(); src[:, :8] = a[y0:y1, x0 + 74:x0 + 82]; assert ((src >= 143) & (src <= 157)).mean() > .98; r[t] = src[t]
    k = gfx.mask('훈장 목록', F); Y, X = np.nonzero(k); ox, oy = (x0 + x1 - k.shape[1]) // 2, 57; new[Y + oy + 1, X + ox + 1] = 47; new[Y + oy, X + ox] = 9
    # 함대 운용 · 대공 전투: 판 안쪽 글자 값 → 판 값, 글자 줄 색은 원본 줄 색
    for t, (y0, y1, x0, x1) in (('함대 운용', (129, 142, 73, 132)), ('대공 전투', (129, 142, 169, 228))):
        r = new[y0:y1, x0:x1]; o = r.copy(); cnt = collections.Counter(o.ravel().tolist()); pv = cnt.most_common(1)[0][0]; tv = [v for v, q in cnt.items() if v != pv and pal[v].astype(int).sum() > (330 if t[0] == '함' else 260)]; tm = np.isin(o, tv)
        rows = [collections.Counter(l[z].tolist()).most_common(1)[0][0] if z.any() else None for l, z in zip(o, tm)]; ks = [i for i, v in enumerate(rows) if v is not None]; rows = [rows[min(ks, key=lambda k: abs(k - i))] for i in range(len(rows))]
        r[:, 4:] = pv
        glow = [v for v in cnt if v not in tv and v != pv and v in (52, 53, 54, 55, 56) or t[0] == '대' and v in set(a[129:142, 166:169].ravel().tolist())]
        for x in range(4): r[~np.isin(o[:, x], glow), x] = pv
        k = gfx.mask(t, F); k = k[np.flatnonzero(k.any(1))[0]:]; k = k[:np.flatnonzero(k.any(1))[-1] + 1]; Y, X = np.nonzero(k); oy = (y1 - y0 - k.shape[0] + 1) // 2; r[Y + oy, X + (x1 - x0 - k.shape[1]) // 2] = np.array(rows, np.uint8)[Y + oy]
    # 사용 가능 진형: 글자(125, 가운데 96·64) 좌우로 분홍 번짐 54·55 → 바탕 189(위아래 줄 56)
    y0, y1, x0, x1 = 154, 166, 115, 205; r = new[y0:y1, x0:x1]; k0 = gfx.mask('사용 가능 진형', F); k0 = k0[np.flatnonzero(k0.any(1))[0]:]; k0 = k0[:np.flatnonzero(k0.any(1))[-1] + 1]; k = np.zeros((y1 - y0, x1 - x0), bool); ox = (x1 - x0 - k0.shape[1]) // 2; k[:k0.shape[0], ox:ox + k0.shape[1]] = k0
    s = lambda q, n: np.pad(q, ((0, 0), (max(n, 0), max(-n, 0))))[:, max(-n, 0):][:, :q.shape[1]]
    n1 = s(k, 1) | s(k, -1); n2 = s(k, 2) | s(k, -2); r[:] = 189; r[[0, -1]] = 56; r[n2] = 55; r[n1] = 54; r[k] = 125; v = np.zeros_like(k); v[5:7] = k[5:7]; r[v] = 96
    for y in (153, 166): z = new[y, x0:x1]; z[z == 55] = 255
    for i in range(280):                                      # 칸 제자리 쓰기(바뀐 칸은 한 자리에서만 쓰여야 함)
        y, x = divmod(i, 20); w = new[y * 16:y * 16 + 16, x * 16:x * 16 + 16]
        if (w != a[y * 16:y * 16 + 16, x * 16:x * 16 + 16]).any():
            q = int(m[y, x]); assert (m[:14, :20] == q).sum() == 1; d[512 + q * 256:768 + q * 256] = w.reshape(2, 8, 2, 8).transpose(0, 2, 1, 3).tobytes()
    return a, new, bytes(d)


def build():
    R = {'B1A00000.BIN': status()}
    for n, t in NOTE.items(): R[n] = note(n, t); assert (len(R[n][2]) + 2047) // 2048 <= (len(disc.read('/' + n)) + 2047) // 2048, ('섹터 넘침', n, len(R[n][2]))
    return R


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); R = build(); o = Image.new('RGB', (4 * 326, 3 * 230), (60, 60, 90))
    for i, (n, (a, q, f)) in enumerate(R.items()):
        p = bg.load(n)[0]; N = (len(f) - 4608) // 256; print(n, '칸', (len(disc.read('/' + n)) - 4608) // 256, '→', N, len(f))
        for e, z in enumerate((a, q)): o.paste(Image.fromarray(p[z]), ((i % 2 * 2 + e) * 326, i // 2 * 230))
    o.save('work/gfx/BG.png'); z = Image.fromarray(bg.load('B1A00000.BIN')[0][R['B1A00000.BIN'][1]]); z.crop((60, 50, 260, 176)).resize((1600, 1008), 0).save('work/gfx/BG_상태확대.png')
