# -*- coding: utf-8 -*-
"""자막 동영상(work/kr/*.cpk) → 트랙 1 제자리: 바뀐 섹터만 EDC/ECC 다시 계산, 되읽기 검사"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.append(r'C:\claude\project\anearth-kr-patch\tools')
import cdmode1, disc
NAMES = ('OPENING', 'DEAD', 'GOODBYE', 'ENDING')


def fix(L):
    """[(원래 섹터 2352 B, 새 자료 2048 B)] → [새 섹터]"""
    o = []
    for s, u in L: q = bytearray(s); q[16:2064] = u; o.append(bytes(cdmode1.fix(q)))
    return o


def put(out, log=print):
    done = []
    with open(out, 'r+b') as f:
        T = {n: (l, s) for n, l, s in disc.files()}
        for n in NAMES:
            l, s = T['/%s.CPK' % n]; new = open('work/kr/%s.cpk' % n, 'rb').read(); assert len(new) == s, n; new += bytes(-s % 2048); f.seek(l * 2352); raw = f.read(len(new) // 2048 * 2352); J = []
            for i in range(len(new) // 2048):
                q = raw[i * 2352:i * 2352 + 2352]; u = new[i * 2048:i * 2048 + 2048]
                if q[16:2064] != u: J.append((i, q, u))
            K = [J[i:i + 500] for i in range(0, len(J), 500)]
            for part, R in ((part, fix([(q, u) for _, q, u in part])) for part in K):
                for (i, _, _), z in zip(part, R): f.seek((l + i) * 2352); f.write(z)
            f.flush(); f.seek(l * 2352); raw = f.read(len(raw)); assert b''.join(raw[i:i + 2064][16:] for i in range(0, len(raw), 2352)) == new, n
            log('동영상 %s 바뀐 섹터 %d / %d · 되읽기 같음' % (n, len(J), len(new) // 2048)); done.append(n + '.CPK')
    return done
