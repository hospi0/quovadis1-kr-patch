# -*- coding: utf-8 -*-
"""SPRT_DAT(하위 램 0x200000) = 그림 크기 표: 기록 (묶음, 번호, A, B) 12 B @0x6324~0x8100 · B → (FFFD, 색, 폭, 높이, FFFF FFFF)… 순서 = CHR 안 그림 순서(8비트 줄 그림, 무압축)"""
import collections, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import disc


def groups():
    d = disc.read('/SPRT_DAT'); u16 = lambda o: struct.unpack_from('>H', d, o)[0]; u32 = lambda o: struct.unpack_from('>I', d, o)[0]; G = collections.OrderedDict(); j = 0x6324
    while u32(j + 4) >> 16 == 0x20:
        b = u32(j + 8) - 0x200000; o = []
        while b + 8 <= len(d) and u16(b) == 0xFFFD: o.append((u16(b + 4), u16(b + 6))); b += 12
        G.setdefault(u16(j), []).append((u16(j + 2), o)); j += 12
    return G


def flat(g): return [(i, k, w, h) for i, I in groups()[g] for k, (w, h) in enumerate(I)]
