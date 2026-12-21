# -*- coding: utf-8 -*-
r"""번역용 TSV(2026-12-21) → my files/tsv/QV1_대사_NN.tsv — 18 KB(UTF-8) 단위, 같은 글은 첫 칸만, 이야기 번호 순(S01·B01·S02…)
  열: id · 화자 · 원문 · 번역(빈칸). 화자 이름 = CHT 얼굴 번호(게임 전체 공통), 확실한 것만 이름·나머지는 번호"""
import os, re, sys
NM = {'0': 'イリナ', '1': 'ハル', '2': 'イリナ', '3': 'ベンジャミン', '4': 'アディラ', '5': 'ウォルフ', '6': 'サレス', '7': 'ロッジェス', '9': 'フォレスティ?', '12': 'サリバン', '13': 'ラミス?', '15': '通信士', '16': 'ホリー', '63': 'ウルリヒ', '68': 'カーン提督', '78': 'マリア', '86': 'サレス', '': '안내', '255': '효과음'}
LIM = 18 * 1024; HEAD = 'id\t화자\t원문\t번역\n'


def main():
    sys.stdout.reconfigure(encoding='utf-8'); os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    R = [l.rstrip('\n').split('\t') for l in open('data/ja.tsv', encoding='utf-8')][1:]
    R.sort(key=lambda r: (int(r[0][1:3]), r[0][0] != 'S', r[0])); seen = set(); F = [[]]; sz = len(HEAD.encode())
    for r in R:
        if r[2] in seen or not re.sub(r'\\n|\{..\}|\s', '', r[2]): continue
        seen.add(r[2]); l = '%s\t%s\t%s\t\n' % (r[0], NM.get(r[1], r[1]), r[2]); n = len(l.encode())
        if sz + n > LIM: F.append([]); sz = len(HEAD.encode())
        F[-1].append(l); sz += n
    os.makedirs('my files/tsv', exist_ok=True); assert not os.listdir('my files/tsv'), '이미 넘긴 TSV 있음'
    for i, f in enumerate(F): open('my files/tsv/QV1_대사_%02d.tsv' % (i + 1), 'w', encoding='utf-8', newline='\n').write(HEAD + ''.join(f))
    print('파일', len(F), '· 줄', sum(map(len, F)), '· 마지막', sum(len(l.encode()) for l in F[-1]), 'B')


if __name__ == '__main__': main()
