# -*- coding: utf-8 -*-
r"""원문 추출(2026-12-21) → data/ja.tsv : id(장면_번호) · 화자(장면 안 번호, CHT 기록 둘째 바이트) · 원문(\n) · 같은 글이면 첫 칸 id
  글자 = data/glyphs.tsv(그림 해시 → 글자) · {00}~{12} = 제어(00~07 표정/얼굴로 추정, 10~12 계급·이름 자리로 추정) · 되돌림 검사 포함"""
import collections, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import disc, tex, glyphs as g


def speakers(sc):
    c = disc.read('/%s.CHT' % sc); P = []
    while struct.unpack_from('>H', c, 4 * len(P))[0] == 0x60B: P.append(struct.unpack_from('>I', c, 4 * len(P))[0] - 0x60B0000)
    return [c[p + 1] if P[i + 1] - p == 24 else None for i, p in enumerate(P[:-1])]


def main():
    sys.stdout.reconfigure(encoding='utf-8'); M = {l.split('\t')[0]: l.split('\t')[1] for l in open('data/glyphs.tsv', encoding='utf-8').read().split('\n')}; I = {v: k for k, v in M.items()}
    assert len(I) == len(M), '같은 글자로 판정된 그림'
    first = {}; rows = []; sz = 0
    for sc in tex.scenes():
        d, f, base, S = tex.load(sc); sp = speakers(sc); idx = {g.H(f[k * 32:k * 32 + 32]): k for k in range(len(f) // 32 - 1, -1, -1)}
        for i, (v, s) in enumerate(S):
            t = ''.join('\\n' if c == 0x0A0D else '{%02X}' % (c & 255) if c >= 0xFF00 else M[g.H(f[c * 32:c * 32 + 32])] for c in s)
            b = []; q = 0                                              # 되돌림
            while q < len(t):
                if t.startswith('\\n', q): b.append(0x0A0D); q += 2
                elif t[q] == '{': b.append(0xFF00 | int(t[q + 1:q + 3], 16)); q += 4
                else: b.append(idx[I[t[q]]]); q += 1
            key = lambda c: c if c >= 0xA0D else g.H(f[c * 32:c * 32 + 32])
            assert [key(x) for x in b] == [key(x) for x in s], (sc, i)
            k = '%s_%03d' % (sc, i); ref = first.get(t, ''); first.setdefault(t, k); rows.append((k, '' if i >= len(sp) or sp[i] is None else str(sp[i]), t, ref)); sz += 0 if ref else len(t.encode())
    open('data/ja.tsv', 'w', encoding='utf-8', newline='\n').write('id\t화자\t원문\t같은글\n' + ''.join('\t'.join(r) + '\n' for r in rows))
    print('칸', len(rows), '· 고유', sum(not r[3] for r in rows), '· 화자 있음', sum(bool(r[1]) for r in rows), '· 고유 원문 %d KB' % (sz // 1024)); print('화자 번호', collections.Counter(r[1] for r in rows).most_common(14))


if __name__ == '__main__': main()
