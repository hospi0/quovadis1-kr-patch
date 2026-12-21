# -*- coding: utf-8 -*-
r"""쿼바디스 1 배포 묶음(12-22, 2편 tools/make_dist.py 옮김) — dist/QuoVadis_KR_<VER>/ : 트랙 1 xdelta + xdelta.exe + readme.txt(CP949) + 한글패치_적용.bat(CP949)
  바뀌는 트랙: 트랙 1(데이터, 넘친 파일을 끝에 붙여 조금 길어짐) — 트랙 2(오디오)·cue 는 원본 그대로.
  검증: 원본 트랙 → xdelta 적용 → md5 = 빌드 결과 md5 = F: 설치본.
  python tools/make_dist.py [--readme]   (먼저 python tools/build.py)
"""
import hashlib, os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

VER = 'v0.9'
XDELTA = r'C:\claude\utils\xdelta.exe'
ROMS = r'D:\hospi\My Documents\한글패치\SS\ss'
OUT = os.path.join(ROOT, 'work', 'build')
NAME = 'QuoVadis_KR_' + VER
TITLE = '쿼바디스 (QuoVadis, 세가 새턴 일본판) 한글 패치 ' + VER
DISCS = [(1, 2, (1,))]                           # (장, 트랙 수, 패치할 트랙)


def rom(n):
    return 'QuoVadis (Japan)'


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest().upper()


HEAD = """{tracks}개의 트랙으로 이루어진 {rom} 의
트랙 {t}번에 패치하시면 됩니다.

원본md5 : {o}
패치md5 : {d}

입니다.
"""

BODY = """

[ 적용 방법 ]

  1) 원본 트랙 파일을 이 폴더에 복사
{bins}
  2) 한글패치_적용.bat 실행 → 이름 끝에 [KR] 이 붙은 파일이 만들어집니다
  3) 만든 파일 이름을 원본 트랙 1 이름으로 바꿔 넣고, 트랙 2 와 cue 는 그대로 쓰세요
     (패치한 트랙 1 은 원본보다 조금 커집니다. 정상입니다)

  직접 적용:
    xdelta.exe -d -s "원본 트랙" "패치 파일" "결과 파일"
  (Delta Patcher 같은 xdelta3 GUI 도구로 적용해도 됩니다. 원본이 다르면 xdelta 가 적용을 거부합니다.)


[ 바뀌는 것 ]

  - 대사 전부(이야기 장면·전투 중 대사·선택지·안내)
  - 메뉴·이름표·선택지·장소·진형·함종·무기·함대 이름 등 그림 글자, 화(話) 부제·불러오기 장 제목
  - 상태 화면·백업 안내 등 배경 그림 글자, 함선 제원 판
  - 타이틀 로고 "쿼바디스"
  - 동영상 4편(오프닝·전사·이별·엔딩) 한글 자막
  - 새 게임 연출(인물 소개) 음성 자막과 인물 소개 판


[ 알려진 점 ]

  - 타이틀 단추 START / LOAD / OPTION 등 원래 영어인 글자는 그대로 두었습니다.
  - 음성은 원본(일본어) 그대로입니다.
  - 이상한 곳이 있으면 알려 주세요.
"""

BAT = r"""@echo off
chcp 949 >nul
set "XD=%~dp0xdelta.exe"
set DONE=0
{blocks}
if "%DONE%"=="0" (
  echo   [오류] 원본 트랙 파일을 이 폴더에 넣어 주세요 - readme 참고.
  pause & exit /b 1
)
echo   완료
pause
"""

BLOCK = r"""if exist "%~dp0{bin}" (
  "%XD%" -d -f -s "%~dp0{bin}" "%~dp0{patch}" "%~dp0{kbin}"
  if errorlevel 1 (
    echo   [오류] 트랙 {t} 패치 실패 - 원본이 다를 수 있습니다 - readme 의 원본md5 확인.
    pause & exit /b 1
  )
  echo   트랙 {t}: "{kbin}"
  set DONE=1
)
"""


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    d = os.path.join(ROOT, 'dist', NAME)
    only = '--readme' in sys.argv
    if not only:
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)
    heads, blocks, bins = [], [], []
    for n, tracks, pts in DISCS:
        for t in pts:
            b = '%s (Track %d).bin' % (rom(n), t)
            src = os.path.join(ROMS, rom(n), b); out = os.path.join(OUT, b)
            patch = '%s_Track%d.xdelta' % (NAME, t); pp = os.path.join(d, patch)
            if not only: subprocess.run([XDELTA, '-e', '-9', '-f', '-s', src, out, pp], check=True)
            chk = os.path.join(d, '_check.bin')
            subprocess.run([XDELTA, '-d', '-f', '-s', src, pp, chk], check=True)
            o, want, got = md5(src), md5(out), md5(chk)
            os.remove(chk)
            assert got == want, ('패치 적용 결과가 빌드와 다름', n, t, got, want)
            heads.append(HEAD.format(tracks=tracks, rom=rom(n), t=t, o=o, d=want))
            kbin = '%s (Track %d) [KR].bin' % (rom(n), t)
            blocks.append(BLOCK.format(bin=b, patch=patch, kbin=kbin, n=n, t=t))
            bins.append('       "%s"' % b)
            print('%d장 트랙 %d 원본md5 %s → 패치md5 %s · %s %d B' % (n, t, o, want, patch, os.path.getsize(pp)))
    shutil.copy2(XDELTA, os.path.join(d, 'xdelta.exe'))
    readme = TITLE + '\n' + '=' * 60 + '\n\n' + '\n\n'.join(heads) + BODY.format(bins='\n'.join(bins))
    open(os.path.join(d, 'readme.txt'), 'wb').write(readme.replace('\n', '\r\n').encode('cp949'))
    open(os.path.join(d, '한글패치_적용.bat'), 'wb').write(BAT.format(blocks=''.join(blocks)).replace('\n', '\r\n').encode('cp949'))
    z = os.path.join(ROOT, 'dist', NAME + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(d)):
            zf.write(os.path.join(d, f), NAME + '/' + f)
    print('✅', d)
    for f in sorted(os.listdir(d)):
        print('  %-56s %12d' % (f, os.path.getsize(os.path.join(d, f))))
    print('  zip %s %d B · md5 %s' % (os.path.basename(z), os.path.getsize(z), md5(z)))


if __name__ == '__main__':
    main()
