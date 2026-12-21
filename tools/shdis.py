# -*- coding: utf-8 -*-
"""0KRNL.BIN(적재 0x06010000) SH-2 해석: python tools/dis.py 시작 끝 — PC 상대 상수 값 주석"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capstone as cs, disc
K = disc.read('/0KRNL.BIN'); B = 0x6010000
def u32(a): return struct.unpack_from('>I', K, a - B)[0]
def dis(a, b):
    m = cs.Cs(cs.CS_ARCH_SH, cs.CS_MODE_SH2 | cs.CS_MODE_BIG_ENDIAN); o = []
    while a < b:
        w = struct.unpack_from('>H', K, a - B)[0]; i = next(m.disasm(K[a - B:a - B + 2], a), None); t = '%s %s' % (i.mnemonic, i.op_str) if i else '.word %04x' % w; c = ''
        if w >> 12 == 0xD: v = u32((a & ~3) + 4 + (w & 255) * 4); t = 'mov.l #%08x,r%d' % (v, w >> 8 & 15); s = K[v - B:v - B + 16] if B <= v < B + len(K) else b''; c = ' ; "%s"' % s.split(b'\0')[0].decode() if s[:3].isalnum() and s[0] < 128 else ''
        elif w >> 12 == 9: v = struct.unpack_from('>h', K, a + 4 + (w & 255) * 2 - B)[0]; t = 'mov.w #%x,r%d' % (v, w >> 8 & 15)
        elif w >> 12 in (10, 11): d = w & 0xFFF; d -= (d & 0x800) * 2; t = ('bra', 'bsr')[(w >> 12) - 10] + ' %x' % (a + 4 + d * 2)
        elif w >> 8 in (0x89, 0x8B, 0x8D, 0x8F): d = w & 255; d -= (d & 128) * 2; t = {0x89: 'bt', 0x8B: 'bf', 0x8D: 'bt/s', 0x8F: 'bf/s'}[w >> 8] + ' %x' % (a + 4 + d * 2)
        o.append('%07x %04x %s%s' % (a, w, t, c)); a += 2
    return o
if __name__ == '__main__': sys.stdout.reconfigure(encoding='utf-8'); print('\n'.join(dis(int(sys.argv[1], 16), int(sys.argv[2], 16))))
