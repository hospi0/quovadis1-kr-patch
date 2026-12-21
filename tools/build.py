# -*- coding: utf-8 -*-
r"""전체 빌드(2026-12-21) → work/build/QuoVadis (Japan) (Track 1).bin
  python tools/build.py [test] [nomovie]
    대사 = data/ko.tsv(tools/imp.py 가 만듦) — 같은 글은 첫 칸 번역, 번역 없는 칸은 일본어 그대로 · test = S01 시험 번역(data/test_s01.tsv)만
    새 게임 연출 = tools/intro.py(인물 소개 판 6장 + 음성 자막 훅 — 0KRNL 상수 10곳, CX_O1 뒤에 코드)
    그림 = tools/allgfx.py(work/cache 에 보관 — 도구·표가 바뀌면 다시 그림) · 계급 글꼴 KAIKYU.FNT · 자막 동영상 work/kr/*.cpk(기본 포함)
  ⛔F: 설치는 하지 않음(허락받고 따로 복사)"""
import glob, hashlib, os, pickle, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); os.chdir(ROOT)
import disc, imp, intro, iso1, kr, tex
OUT = 'work/build/QuoVadis (Japan) (Track 1).bin'; MOVIES = ('OPENING', 'DEAD', 'GOODBYE', 'ENDING')


def graphics():
    h = hashlib.md5(b''.join(open(p, 'rb').read() for p in ['tools/%s.py' % x for x in ('gfx', 'bg', 'bgkr', 'logo', 'shipkr', 'allgfx', 'sprt')] + ['data/gfx_ko.tsv', 'data/terms.tsv'])).hexdigest(); p = 'work/cache/gfx_%s.pkl' % h
    if os.path.exists(p): return pickle.load(open(p, 'rb'))
    import allgfx; F = allgfx.build(); os.makedirs('work/cache', exist_ok=True); [os.remove(q) for q in glob.glob('work/cache/gfx_*.pkl')]; pickle.dump(F, open(p, 'wb')); return F


def scenes(test=False):
    S = imp.source(); F = {}; n = m = 0; big = []
    if test: K = {'S01_%03d' % i: t for i, t in kr.load_test('data/test_s01.tsv').items()}
    else: K = dict(l.rstrip('\n').split('\t') for l in list(open('data/ko.tsv', encoding='utf-8'))[1:])
    for sc in tex.scenes():
        tr = {}; c = 0
        while (i := '%s_%03d' % (sc, c)) in S:
            t = K.get(i) or K.get(S[i][2]); blank = imp.blank(S[i][1])
            if t and not blank: tr[c] = t
            n += not blank; m += bool(t) and not blank; c += 1
        if not tr: continue
        T, N, L, a, b = kr.build_scene(sc, tr); F[sc + '.TEX'], F[sc + '.FNT'] = T, N; big.append((len(T), len(N) // 32, sc))
    print('대사 장면 %d · 칸 %d / %d 번역 · 글 최대 %s · 글자 최대 %s' % (len(big), m, n, max(big)[::2], max((g, s) for _, g, s in big))); return F


def main():
    sys.stdout.reconfigure(encoding='utf-8'); os.makedirs('work/build', exist_ok=True); t0 = time.time()
    F = scenes('test' in sys.argv); F['KAIKYU.FNT'] = kr.kaikyu(); assert len(F['KAIKYU.FNT']) == len(disc.read('/KAIKYU.FNT')); F['CX_O1.DAT'], F['0KRNL.BIN'] = intro.build()[:2]; G = graphics(); assert not set(F) & set(G); F.update(G)
    if 'nomovie' not in sys.argv:
        for m in MOVIES: F[m + '.CPK'] = open('work/kr/%s.cpk' % m, 'rb').read(); assert len(F[m + '.CPK']) == len(disc.read('/%s.CPK' % m)), m
    iso1.put(disc.BIN, OUT, F); print('md5', hashlib.md5(open(OUT, 'rb').read()).hexdigest(), '· %.0f초' % (time.time() - t0))


if __name__ == '__main__': main()
