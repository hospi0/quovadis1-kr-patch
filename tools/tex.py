# -*- coding: utf-8 -*-
r"""쿼바디스 1 장면 글(.TEX)·글꼴(.FNT) 읽기(2026-12-21)
  TEX = u32 BE 포인터 ×n(첫 포인터 − 적재 주소 = 표 크기) + u16 BE 글자 번호 열(0x0A0D 줄바꿈 · 0xFFFF 끝) · FNT = 16×16 1비트 32 B × 글자 수(그 장면에 쓰는 글자만)"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import disc


def scenes(): return [n[1:-4] for n, l, s in disc.files() if n.endswith('.TEX')]


def load(sc):
    d = disc.read('/%s.TEX' % sc); f = disc.read('/%s.FNT' % sc); n = 1
    p0 = struct.unpack_from('>I', d, 0)[0]
    # 표 크기: 적재 주소를 모르므로 «포인터가 오름차순이고 0x060xxxxx 인 동안»
    P = []
    while len(P) * 4 + 4 <= len(d):
        v = struct.unpack_from('>I', d, len(P) * 4)[0]
        if v >> 16 not in (0x60B, 0x60A, 0x60C, 0x609): break
        P.append(v)
    base = min(P) - 4 * len(P); out = []
    for v in P:
        o = v - base; s = []
        while o + 2 <= len(d):
            c = struct.unpack_from('>H', d, o)[0]; o += 2
            if c == 0xFFFF: break
            s.append(c)
        out.append((v, s))
    return d, f, base, out


if __name__ == '__main__':
    import collections
    sys.stdout.reconfigure(encoding='utf-8'); tot = coll = 0; G = collections.Counter(); W = collections.Counter(); H = collections.Counter(); bad = []; mxf = 0; B = set(); odd = collections.Counter()
    for sc in scenes():
        d, f, base, T = load(sc); B.add(hex(base)); nf = len(f) // 32; mxf = max(mxf, nf); end = 0
        for v, s in T:
            tot += 1; body = [c for c in s if c != 0x0A0D]; coll += len(body); end = max(end, v - base + 2 * len(s) + 2)
            for c in body:
                if c < nf: G[f[c * 32:c * 32 + 32]] += 1
                else: odd[c] += 1
            L = [[]]
            for c in s:
                if c == 0x0A0D: L.append([])
                else: L[-1].append(c)
            for l in L: W[len(l)] += 1
            H[len(L)] += 1
        if end != len(d) or len(f) % 32: bad.append((sc, end, len(d), len(f) % 32))
    print('장면', len(scenes()), '· 문자열', tot, '· 글자', coll, '· 서로 다른 글자 그림', len(G), '· 한 장면 최대 글자', mxf, '· 적재 주소', sorted(B))
    print('줄 폭', sorted(W.items())); print('줄 수', sorted(H.items())); print('글꼴 밖 번호', odd.most_common(12)); print('끝이 안 맞는 것', bad[:10])
