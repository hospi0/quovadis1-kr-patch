# -*- coding: utf-8 -*-
"""구운 동영상 검사: 크기·머리·항목 수·소리 조각 바이트 같음 · 4의 배수 · 조각 최대·1초 데이터량(원본 이하) · 자막 장면 시트 → python tools/moviever.py 이름…"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(os.path.dirname(HERE)); import filmcpk, moviesub
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
for n in sys.argv[1:]:
    a, b = (filmcpk.read(open(p % n, 'rb').read()) for p in ('work/movie/%s.cpk', 'work/kr/%s.cpk')); assert os.path.getsize('work/movie/%s.cpk' % n) == os.path.getsize('work/kr/%s.cpk' % n)
    A, B = a['stab'], b['stab']; assert len(A) == len(B) and a['base'] == b['base']; au = [i for i, e in enumerate(A) if e[2] == 0xFFFFFFFF]; assert all(a['chunks'][i] == b['chunks'][i] for i in au); assert all(x[2:] == y[2:] for x, y in zip(A, B)); assert all(e[0] % 4 == 0 and e[1] % 4 == 0 for e in B)
    for i, c in enumerate(b['chunks']):
        if i not in set(au[:0]) and A[i][2] != 0xFFFFFFFF: assert int.from_bytes(c[1:4], 'big') == len(c) - 8 and c[4:10] == a['chunks'][i][4:10], i
    R = lambda s: max(sum(e[1] for e in s[k:k + 19]) for k in range(len(s) - 19)); print(n, '항목', len(B), '· 영상 최대', max(e[1] for e in A if e[2] != 0xFFFFFFFF), '→', max(e[1] for e in B if e[2] != 0xFFFFFFFF), '· 약 1초 데이터 최대', R(A), '→', R(B))
    ev = moviesub.events(moviesub.rows()[n], moviesub.times(n)[-1][1], lambda *a: None); T = moviesub.times(n); w = [next(k for k, t in enumerate(T) if t[0] >= (s + e) / 2) for s, e, _ in ev]
    os.makedirs('work/movie/chk', exist_ok=True); subprocess.run([moviesub.FFBIN + '/ffmpeg.exe', '-v', 'error', '-y', '-i', 'work/kr/%s.cpk' % n, '-vf', "select='%s',tile=5x%d:padding=4" % ('+'.join('eq(n\\,%d)' % k for k in w), (len(w) + 4) // 5), '-frames:v', '1', 'work/movie/chk/%s.png' % n], check=True)
