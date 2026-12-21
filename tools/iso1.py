# -*- coding: utf-8 -*-
"""트랙 1 쓰기(2026-12-21) — 같은 섹터 수면 제자리, 넘치면 «모든 폴더의 파일 끝»(SB_VOICE 뒤) 빈 뒷간격 앞에 붙임. 바뀐 섹터만 EDC/ECC. 끝에 «바꾼 파일·디렉터리 밖 변화 0» 검사
  put(원본, 결과, {이름: 바이트}) → (옮긴 파일들, 늘어난 섹터)"""
import importlib.util, os, shutil, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import disc
_s = importlib.util.spec_from_file_location('yuna_iso', r'C:\claude\project\yunaremix-kr-patch\tools\iso.py'); iso = importlib.util.module_from_spec(_s); _s.loader.exec_module(iso)


def put(src, out, F, log=print):
    shutil.copyfile(src, out); total = os.path.getsize(src) // 2352; allf = disc.files(); end = max(l + (s + 2047) // 2048 for n, l, s in allf); touched = set(); moved = []
    with open(out, 'r+b') as f:
        def w(lba, u):
            f.seek(lba * 2352); q = f.read(2352)
            if len(q) == 2352 and q[16:2064] == u: return
            f.seek(lba * 2352); f.write(iso.sector(lba, u)); touched.add(lba)
        for k in range(end, total): f.seek(k * 2352 + 16); assert not any(f.read(2048)), ('뒷간격이 비어 있지 않음', k)
        dl, dd, E = iso.entries(f); E = {n: (l, s, o) for n, l, s, o in E}; cur = end; allow = set(range(dl, dl + len(dd) // 2048)) | {16}; dst = {}
        for n, data in F.items():
            l, s, o = E[n]; have, need = (s + 2047) // 2048, (len(data) + 2047) // 2048
            if need > have: moved.append(n); l = cur; have = need; cur += need
            dst[n] = l; allow |= set(range(l, l + have)); data_ = data + bytes(have * 2048 - len(data))
            for i in range(have): w(l + i, data_[i * 2048:i * 2048 + 2048])
            struct.pack_into('<I', dd, o + 2, l); struct.pack_into('>I', dd, o + 6, l); struct.pack_into('<I', dd, o + 10, len(data)); struct.pack_into('>I', dd, o + 14, len(data))
        for i in range(len(dd) // 2048): w(dl + i, bytes(dd[i * 2048:i * 2048 + 2048]))
        grow = cur - end
        if grow:
            pvd = bytearray(iso.read_user(f, 16)); v = struct.unpack_from('<I', pvd, 80)[0] + grow; struct.pack_into('<I', pvd, 80, v); struct.pack_into('>I', pvd, 84, v); w(16, bytes(pvd))
            for k in range(cur, total + grow): w(k, bytes(2048))
            allow |= set(range(end, total + grow))
        f.flush(); dl, dd, E = iso.entries(f); E = {n: (l, s) for n, l, s, o in E}                    # 되읽기
        for n, data in F.items(): l, s = E[n]; assert l == dst[n] and s == len(data) and iso.read_user(f, l, (s + 2047) // 2048)[:s] == data, n
        for n, l, s in allf:
            if n.count('/') == 1 and s and n[1:] not in F: assert E[n[1:]] == (l, s), n
    bad = 0
    with open(src, 'rb') as a, open(out, 'rb') as b:
        for k in range(0, total, 512):
            x, y = a.read(512 * 2352), b.read(512 * 2352)
            if x != y: bad += sum(1 for i in range(len(x) // 2352) if k + i not in allow and x[i * 2352:i * 2352 + 2352] != y[i * 2352:i * 2352 + 2352])
    assert not bad, ('⛔파일 밖이 바뀜', bad); assert os.path.getsize(out) == (total + grow) * 2352
    log('파일 %d개 · 바뀐 섹터 %d · 끝으로 옮김 %d개 %s · 트랙 %d → %d 섹터 · 파일 밖 변화 0 · 되읽기 같음' % (len(F), len(touched), len(moved), moved[:8], total, total + grow)); return moved, grow
