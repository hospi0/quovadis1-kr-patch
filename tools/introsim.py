# -*- coding: utf-8 -*-
"""자막 훅 흉내 검사 — 만든 CX_O1·0KRNL 바이트를 진짜 스테이트(30~37) 메모리에 얹고 play → frame 을 화면마다 돌려 모든 자막의 시작·끝·그림·명령·레지스터 보존·건드린 메모리를 확인, 장면 합성 시트 work/gfx/INTRO.png"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
from PIL import Image
import intro, sh2sim, state
d, k, ev, at, play = intro.build(); shots = []; C = np.load('work/cram31.npy')
KEEP = {i: 0x11110000 + i for i in range(8, 15)}
for tr in range(8):
    m = state.ram('work/states/%d.state' % (30 + tr)); M = sh2sim.Mem(); L = M.add(0x00200000, 1 << 20, m['L']); H = M.add(0x06000000, 1 << 20, m['H']); V = M.add(0x05C00000, 0x80000, m['V1']); L[:len(d)] = d; H[0x10000:0x10000 + len(k)] = H[0x10000:0x10000 + len(k)]
    assert not any(m['L'][0x80A00:len(d)]), '빈 자리 아님'; L0, H0, V0 = bytes(L), bytes(H), bytes(V); name = 0x606BB38 if tr < 7 else 0x606BB2C; H[name - 0x6000000 + 5] = 48 + tr; H0 = bytes(H); got = []; calls = {'n': 0}
    def orig(st):
        calls['n'] += 1
        def f(regs, mem): regs[0] = 0x5A; [regs.__setitem__(i, 0xDEAD0000 + i) for i in range(1, 8)]
        return f
    def go(pc, **r):
        R = {**{i: 0xBAD0000 + i for i in range(16)}, **KEEP, 15: 0x060FFF00, **r}; regs = [R[i] for i in range(16)]
        out = sh2sim.run(M, pc, regs, calls={0x6044D0E: orig(0), 0x604460C: lambda regs, mem: got.append(regs[4])}); return out
    H[0x7C901] = 0; r = go(play, **{}) if False else sh2sim.run(M, play, [0, 0, 0, 0, name, 0, 0, 0, *[KEEP[i] for i in range(8, 15)], 0x060FFF00], calls={0x604460C: lambda regs, mem: got.append(regs[4])}); assert got == [name], got
    E = [e for e in ev if e[0] == tr]; seen = {}; mx = 0
    for t in range(-40, E[-1][2] + 30):
        H[0x7C901] = 1 if t < -20 else 2 if t < 0 else 3
        regs = [0xBAD0000 + i for i in range(16)]; [regs.__setitem__(i, v) for i, v in KEEP.items()]; regs[15] = 0x060FFF00
        out = sh2sim.run(M, at['code'], regs, calls={0x6044D0E: lambda g, mem: [g.__setitem__(i, 0xDEAD0000 + i) for i in range(1, 8)] and g.__setitem__(0, 0x5A)}); rr = out[0] if isinstance(out, tuple) else out or regs
        assert rr[0] == 0x5A and all(rr[i] == v for i, v in KEEP.items()) and rr[15] == 0x060FFF00, (tr, t, [hex(x) for x in rr])
        c = struct.unpack('>16H', V[0xBE0:0xC00]); f = t + 1; want = next((e for e in E if e[1] <= f < e[2]), None)
        if not want or t < 0: assert c[0] == 0xA and c[6] == 0x140, (tr, t, c)
        elif want[3] not in seen:
            seen[want[3]] = t; a = want[4]; h, w = a.shape; assert c[0] == 0 and c[2] == 0x88 and c[3] * 8 == 0x7F000 and c[5] == (w // 8 << 8 | h) and c[6] == (320 - w) // 2 and c[7] == 222 - h, c
            q = np.frombuffer(bytes(V[c[4] * 8:c[4] * 8 + w * h // 2]), np.uint8); p = np.stack([q >> 4, q & 15], 1).reshape(h, w); assert (p == a).all(), want[3]; assert struct.unpack('>3H', V[0x7F000:0x7F006]) == (0, 0x77CA, 0x7601) and V[0xBC0:0xBC2] == b'\0\x0a' and not any(V[0xBCC:0xBD0])
            if len(seen) in (1, 2) and os.path.exists('work/states/%d.png' % (30 + tr)): shots.append((tr, a))
    assert len(seen) == len(E); H[0x7C901] = 0; sh2sim.run(M, at['code'], [0] * 15 + [0x060FFF00], calls={0x6044D0E: lambda g, mem: None}); assert struct.unpack('>H', V[0xBE0:0xBE2])[0] == 0xA
    x = np.frombuffer(bytes(V), np.uint8) != np.frombuffer(V0, np.uint8); z = np.flatnonzero(x); assert all(0xBC0 <= i < 0xC00 or 0x78000 <= i < 0x7F020 for i in z[[0, -1]]) and not x[0xC00:0x78000].any()
    x = np.flatnonzero(np.frombuffer(bytes(L), np.uint8) != np.frombuffer(L0, np.uint8)); assert all(0x80A00 <= i < 0x80A10 for i in x); x = np.flatnonzero(np.frombuffer(bytes(H), np.uint8) != np.frombuffer(H0, np.uint8)); assert all(i == 0x7C901 or 0xFFE00 <= i < 0xFFF00 for i in x), [hex(i) for i in x[:5]]
    print('ST_O%02d 자막 %d개 통과 · 화면 %d장' % (tr, len(E), E[-1][2] + 70))
o = Image.new('RGB', (4 * 324, (len(shots) + 3) // 4 * 228), (60, 60, 90))
for i, (tr, a) in enumerate(shots):
    b = np.array(Image.open('work/states/%d.png' % (30 + tr)).convert('RGB').resize((320, 224))); 
    if 1 <= tr <= 6:
        c = np.frombuffer(d[0x4A000 + (tr - 1) * 0x9200:0x4A000 + (tr - 1) * 0x9200 + 36864], np.uint8).reshape(192, 192); n = c > 0; w = b[16:208, 112:304]; w[:] = np.where(n[..., None], C[0x600 + c.astype(int)], (30, 8, 34))
    h, w = a.shape; r = b[222 - h:222, (320 - w) // 2:(320 - w) // 2 + w]; r[a == 1] = 248; r[a == 2] = 0; o.paste(Image.fromarray(b), (i % 4 * 324, i // 4 * 228))
o.save('work/gfx/INTRO.png'); print('전부 통과')
