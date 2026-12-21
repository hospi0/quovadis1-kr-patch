# -*- coding: utf-8 -*-
r"""새 게임 연출(ST_O00~07 음성) — ① 인물 소개 판 6장(CX_O1.DAT 0x49E00 + k×0x9200, 앞 0x200 팔레트, 192×192) ② 음성 자막 훅 (2026-12-21)
  CX_O1.DAT 는 연출 내내 하위 램 0x00200000 에 통째로 남아 있고 0x280A00~0x296000 이 빈다(스테이트 8벌) → 파일 뒤에 코드+자막 그림을 붙임(캐시 안 타는 0x20280A00 에서 실행)
  0KRNL.BIN 은 연출 함수들의 상수(함수 주소)만 바꿈: 0x06044D0E(화면마다 한 번) → 감싼 함수, 0x0604460C(음성 재생 요청, r4 = "ST_O0n.AIF") → 감싼 함수
  시계 = [0x0607C901] 이 3(재생 중)이 된 뒤 화면 수(60 fps). 그림 = VDP1 명령 칸 94(지역 좌표 0)·95(자막), 그림 0x78000/0x79800 번갈아, 색 찾기 표 0x7F000(흰 0x77CA · 검정 0x7601 = 연출 내내 고정 색)
  0x0603D000 이 명령 칸 96개를 비우므로 건너뛰기·다음 장면에 안 남음"""
import os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); os.chdir(ROOT)
import numpy as np
from PIL import Image, ImageDraw
import disc, gfx, sh2asm
BASE, FREE, KB = 0x20280A00, 0x20296000, 0x6010000
FRAME = [0x6042648, 0x6042698, 0x6042834, 0x604292C, 0x6042D0C, 0x6042DD8, 0x6042F34]; PLAY = [0x6042778, 0x6042C48, 0x6042DF0]
CARD = [('할·발란신', '자디시', '우주력 1706년 8월 14일', '185센티', '높은 이상에 불타는 열혈한.', '유연한 지휘로 실전에 강함.'), ('이리나·뮐러', '브루트=코흐', '우주력 1706년 12월 22일', '164센티', '냉정 침착한 천재 전술가.', '긍지 높고 의지가 강하다.'),
        ('벤자민·백', '케네스리드', '우주력 1704년 4월 17일', '181센티', '정보 수집에 능한 책략가.', '할의 둘도 없는 악우.'), ('아딜라·칸', '케네스리드', '우주력 1706년 1월 9일', '167센티', '명랑 쾌활한 노력가.', '이리나의 좋은 상담 상대.'),
        ('볼프·드렉셀', '브루트=코흐', '우주력 1706년 5월 29일', '193센티', '근면하고 식견 높은 엘리트.', '지기 싫어하는 일면도 있다.'), ('살레스·마테라', '마제스', '우주력 1706년 12월 13일', '182센티', '완고하고 의심이 많다.', '대국에 혐오감을 품고 있다.')]


def mask(t, f):
    """gfx.mask 와 같으나 «한» 위로 솟는 글자(벤·뷔…)의 윗줄을 안 자름 — 줄 전체 높이(위 1 + 13~14)"""
    x = 2; im = Image.new('L', (800, 26)); d = ImageDraw.Draw(im); d.fontmode = '1'; top = f.getbbox('한')[1]
    for c in t:
        if c == ' ': x += max(4, round(f.getlength(' '))); continue
        d.text((x, 4 - top), c, font=f, fill=255); x += round(f.getlength(c))
    a = np.asarray(im) > 127; assert not a[0:3].any() and not a[20:].any(), (t, np.flatnonzero(a.any(1))[[0, -1]]); xs = np.flatnonzero(a.any(0)); return a[3:20, xs[0]:xs[-1] + 1]


def card(a, T):
    """소개 판: 연보라 글자만 지우고(영문 이름표·테두리·혈액형 그대로) 한글 — 줄마다 208→231 그라데이션, 오른쪽 아래 그림자 254"""
    n = a.copy(); R = [(12, 30, 8, 186), (50, 66, 20, 186), (82, 97, 20, 186), (114, 129, 20, 100), (146, 177, 20, 187)]; x0 = None
    for (y0, y1, l, r), i in zip(R, range(5)):
        t = np.isin(a[y0:y1, l:r], [208, 225, 226, 227, 228, 229, 230, 231]); xs = np.flatnonzero(t.any(0)); x0 = xs[0] + l if i != 1 else x0; n[y0:y1, l:r] = np.where(np.isin(a[y0:y1, l:r], [208, 225, 226, 227, 228, 229, 230, 231, 254]), 0, a[y0:y1, l:r])
        if i == 1: x0 = xs[0] + l
        for k, (s, y) in enumerate([(T[0], 14), (T[1], 53), (T[2], 85), (T[3], 117), (T[4], 147)][i:i + 1] + ([(T[5], 160)] if i == 4 else [])):
            f = gfx.F14 if i == 0 else gfx.F11; m = mask(s, f); q = np.flatnonzero(m.any(1)); m = m[q[0]:q[-1] + 1]
            if i == 0:                                         # 이름 가운뎃점 = 3×3
                L, R_ = [mask(x, f) for x in s.split('·')]; D = np.zeros((17, 9), bool); D[6:9, 3:5] = 1; m = np.hstack([L, D, R_]); m = m[np.flatnonzero(m.any(1))[0]:]; m = m[:np.flatnonzero(m.any(1))[-1] + 1]
            if i == 0: m = np.pad(m, ((0, 0), (0, 1))); m = m | np.roll(m, 1, 1)
            h, w = m.shape; assert x0 + w + 2 < 189, (s, x0, w); g = [208] * 4 + [225, 226, 227, 228, 229, 230, 231, 231]; Y, X = np.nonzero(m)
            for d in ((1, 1), (2, 2)) if i == 0 else ((1, 1),): n[Y + y + d[0], X + x0 + d[1]] = 254
            n[Y + y, X + x0] = np.array(g, np.uint8)[(Y * 12 // h).clip(0, 11)]
    return n


def subs():
    R = {}
    for l in open('data/intro_sub.tsv', encoding='utf-8'): k, s, e, ja, ko = l.rstrip('\n').split('\t'); R.setdefault(int(k), []).append((float(s), float(e), ja, ko))
    return R


def wrap(t, W=300):
    f = lambda s: mask(s, gfx.F14).shape[1]
    if f(t) <= W: return [t]
    c = [(max(f(t[:i].rstrip()), f(t[i:].lstrip())), i) for i in range(1, len(t)) if t[i] == ' ' or t[i - 1] in ',.!?']; w, i = min(c); assert w <= W, (t, w); return [t[:i].rstrip(), t[i:].lstrip()]


def picture(t):
    """자막 → (값 0 투명·1 흰·2 검정 배열, 폭 8의 배수)"""
    M = []
    for s in wrap(t): m = mask(s, gfx.F14); M.append(np.pad(m[:16], ((1, 1), (2, 2))) if not m[16].any() else np.pad(m, ((1, 0), (2, 2))))          # 줄 높이 18 → 겹쳐 16 간격
    w = (max(m.shape[1] for m in M) + 7) & ~7; a = np.zeros((16 * len(M) + 2, w), np.uint8)
    for i, m in enumerate(M):
        x = (w - m.shape[1]) // 2; o = np.zeros_like(a, bool); o[i * 16:i * 16 + 18, x:x + m.shape[1]] = m
        d = o.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1): d |= np.roll(np.roll(o, dy, 0), dx, 1)
        a[d & (a == 0)] = 2; a[o] = 1
    return a


CODE = '''
frame:
 sts.l pr,@-r15
 mov.l #0x06044D0E,r1
 jsr @r1
 nop
 mov.l r0,@-r15
 mov.l #vars,r4
 mov.l @r4,r5
 tst r5,r5
 bf haveTrack
 bra out
 nop
haveTrack:
 mov.l #0x0607C901,r1
 mov.b @r1,r0
 extu.b r0,r0
 mov.l @(4,r4),r6
 tst r6,r6
 bf running
 cmp/eq #3,r0
 bt running
 bra out
 nop
running:
 add #1,r6
 mov.l r6,@(4,r4)
 mov #0,r7
 tst r0,r0
 bf search
 mov.l r7,@r4
 bra compare
 nop
search:
 mov.l @r5,r1
 mov.l @(4,r5),r2
 cmp/hs r1,r6
 bf compare
 cmp/hs r2,r6
 bf found
 add #16,r5
 bra search
 nop
found:
 mov r5,r7
compare:
 mov.l @(8,r4),r1
 cmp/eq r1,r7
 bf change
out:
 mov.l @r15+,r0
 lds.l @r15+,pr
 rts
 nop
 .pool
change:
 mov.l r7,@(8,r4)
 tst r7,r7
 bf show
 mov.l #hide,r5
 bra putcmd
 nop
show:
 mov.l @(12,r4),r3
 mov.l #0x1800,r1
 xor r1,r3
 mov.l r3,@(12,r4)
 mov.l #0x25C78000,r2
 add r3,r2
 mov.l @(8,r7),r5
 mov.l @(12,r7),r6
 mov.l #expand,r3
decode:
 mov.b @r5+,r0
 extu.b r0,r0
 shll r0
 mov.w @(r0,r3),r1
 mov.w r1,@r2
 add #2,r2
 add #-1,r6
 tst r6,r6
 bf decode
 mov.l #0x25C7F000,r2
 mov.l #lut,r3
 mov #16,r6
lutloop:
 mov.w @r3+,r1
 mov.w r1,@r2
 add #2,r2
 add #-1,r6
 tst r6,r6
 bf lutloop
 mov r7,r5
 mov.l #cmdofs,r1
 add r1,r5
 mov.l @(12,r4),r3
 tst r3,r3
 bt putcmd
 add #64,r5
putcmd:
 mov.l #0x25C00BC0,r2
 mov #32,r6
cmdloop:
 mov.w @r5+,r1
 mov.w r1,@r2
 add #2,r2
 add #-1,r6
 tst r6,r6
 bf cmdloop
 bra out
 nop
 .pool
play:
 mov.l #vars,r1
 mov r4,r2
 add #5,r2
 mov.b @r2,r0
 add #-48,r0
 mov #7,r2
 and r2,r0
 shll2 r0
 mov.l #tracks,r2
 mov.l @(r0,r2),r3
 mov.l r3,@r1
 mov #0,r3
 mov.l r3,@(4,r1)
 mov.l #0x0604460C,r2
 jmp @r2
 nop
'''


def build():
    """→ (새 CX_O1.DAT, 새 0KRNL.BIN, 사건 목록) · 덧붙임 = [변수 16 B][색 찾기 표][숨김 명령 64 B][펼침 표 512 B][트랙 표 32 B][사건 16 B…][명령 128 B × 사건][코드][그림 2비트]"""
    d = bytearray(disc.read('/CX_O1.DAT')); assert BASE - 0x20200000 == len(d)
    for k in range(6): o = 0x49E00 + k * 0x9200 + 0x200; a = np.frombuffer(bytes(d[o:o + 36864]), np.uint8).reshape(192, 192); d[o:o + 36864] = card(a, CARD[k]).tobytes()
    S = subs(); ev = [(k, max(0, round(s * 60)), round(e * 60), ko, picture(ko)) for k in range(8) for s, e, ja, ko in S[k]]; at = {}; p = BASE
    def put(n, z): nonlocal p; at[n] = p; p += (z + 3) & ~3
    put('vars', 16); put('lut', 32); put('hide', 64); put('expand', 512); put('tracks', 32); n = len(ev) + 8; put('events', 16 * n); put('cmds', 128 * n); T = CODE.replace('#cmdofs', '#0xC0DE0F5')
    skip = struct.pack('>16H', 0xA, 0, 0, 0, 0, 0, 0x140, *[0] * 9); at['code'] = p
    # 사건 i 의 명령 두 벌 = cmds + i*128 — 사건 주소에서 구하려고 «r7 + 차이» 대신 사건마다 16 B:128 B 비율이라 사건 칸을 144 B 로 묶음
    E = 144; p = at['events']; put('events', E * n); at['code'] = p; at['cmdofs'] = 16
    src = CODE.replace('add #16,r5\n bra search', 'mov.l #%d,r1\n add r1,r5\n bra search' % E)
    for k in ('vars', 'lut', 'hide', 'expand', 'tracks', 'cmdofs'): src = re.sub(r'#%s\b' % k, '#0x%X' % at[k], src)
    code = sh2asm.assemble(src, at['code']); play = at['code'] + _label(src, 'play'); put('code', len(code)); img = b''; ip = p; body = {}
    ex = b''.join(struct.pack('>H', sum(((b >> (6 - 2 * i)) & 3) << (12 - 4 * i) for i in range(4))) for b in range(256)); L = []; tr = []; i = 0
    for k in range(8):
        tr.append(at['events'] + E * len(L))
        for _, s, e, ko, a in [x for x in ev if x[0] == k]:
            h, w = a.shape; q = a.reshape(h, w // 4, 4); b = (q[..., 0] << 6 | q[..., 1] << 4 | q[..., 2] << 2 | q[..., 3]).astype(np.uint8).tobytes(); assert w * h // 2 <= 0x1800
            c = [struct.pack('>16H', 0xA, *[0] * 15) + struct.pack('>16H', 0, 0, 0x88, 0x7F000 // 8, (0x78000 + 0x1800 * v) // 8, w // 8 << 8 | h, (320 - w) // 2, 222 - h, *[0] * 8) for v in (0, 1)]
            L.append(struct.pack('>IIII', s, e, ip + len(img), len(b)) + c[0] + c[1]); img += b + bytes(-len(b) % 4)
        L.append(struct.pack('>IIII', 0xFFFFFFFF, 0xFFFFFFFF, 0, 0) + bytes(128))
    ext = bytearray(p - BASE)
    def w(n, b): ext[at[n] - BASE:at[n] - BASE + len(b)] = b
    w('lut', struct.pack('>16H', 0, 0x77CA, 0x7601, *[0] * 13)); w('hide', skip + skip); w('expand', ex); w('tracks', struct.pack('>8I', *tr)); w('events', b''.join(L)); w('code', code); ext += img; assert BASE + len(ext) <= FREE, ('빈 메모리 넘침', len(ext))
    k = bytearray(disc.read('/0KRNL.BIN'))
    for A, old, new in ((FRAME, 0x6044D0E, at['code']), (PLAY, 0x604460C, play)):
        for x in A: assert struct.unpack_from('>I', k, x - KB)[0] == old, hex(x); struct.pack_into('>I', k, x - KB, new)
    return bytes(d) + bytes(ext), bytes(k), ev, at, play


def _label(src, name):
    """라벨까지의 바이트(중간 풀 포함) — 앞부분만 어셈블"""
    return len(sh2asm.assemble(src[:src.index('\n%s:' % name) + 1], 0))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); d, k, ev, at, play = build(); print('CX_O1 %d → %d B · 자막 %d개 · 빈 자리 %d 중 %d' % (len(disc.read('/CX_O1.DAT')), len(d), len(ev), FREE - BASE, len(d) - 0x80A00), {n: hex(v) for n, v in at.items()}, hex(play))
    C = np.load('work/cram31.npy'); o = Image.new('RGB', (588, 392), (90, 90, 90))
    for i in range(6): a = np.frombuffer(d[0x4A000 + i * 0x9200:0x4A000 + i * 0x9200 + 36864], np.uint8).reshape(192, 192); z = C[0x600 + a.astype(int)]; z[a == 0] = (40, 0, 30); o.paste(Image.fromarray(z), (i % 3 * 196, i // 3 * 196))
    o.resize((1764, 1176), 0).save('work/gfx/CARD.png')
