# -*- coding: utf-8 -*-
"""그림 도구 넷(gfx·bgkr·logo·shipkr)의 결과를 합침 — 같은 파일은 원본과 다른 바이트만 모으고, 같은 자리를 둘이 다르게 고치면 멈춤"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bgkr, disc, gfx, logo, shipkr


def build(log=print):
    S = {'gfx': gfx.build(log)[1], 'ship': shipkr.build(log), 'bg': {k: v[2] for k, v in bgkr.build().items()}}; L = {}
    for fn, (o, a, n) in logo.build().items(): d = bytearray(disc.read('/' + fn)); d[o:o + 71680] = n.tobytes(); L[fn] = bytes(d)
    S['logo'] = L; F = {}; M = {}
    for t, D in S.items():
        for k, v in D.items():
            o = np.frombuffer(disc.read('/' + k), np.uint8)
            if len(v) != len(o): assert k not in F, k; F[k] = v; continue
            v = np.frombuffer(v, np.uint8); m = v != o; c = F.get(k); c = o.copy() if c is None else c; p = M.get(k, np.zeros(len(o), bool)); both = m & p; assert (c[both] == v[both]).all(), (k, t, int(both.sum())); c[m] = v[m]; F[k] = c; M[k] = p | m
    F = {k: v if isinstance(v, bytes) else v.tobytes() for k, v in F.items()}; log('합친 파일', len(F), {t: len(D) for t, D in S.items()}); return F


if __name__ == '__main__': sys.stdout.reconfigure(encoding='utf-8'); build()
