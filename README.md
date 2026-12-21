# 쿼바디스 (QuoVadis, 세가 새턴 일본판) 한글 패치

- 원본: `QuoVadis (Japan)` 2트랙 중 트랙 1(데이터)에 xdelta 패치 — 적용 방법·md5 는 릴리즈 묶음의 readme.txt
- 바뀌는 것: 대사 전부, 메뉴·이름표 등 그림 글자, 배경 그림 글자, 타이틀 로고, 동영상 4편 자막, 새 게임 연출 음성 자막
- 빌드: `python tools/mergetr.py` → `python tools/imp.py data/tr` → `python tools/build.py` (원본 디스크 필요) · 배포 `python tools/make_dist.py`
- 기록: docs/00_이어하기.md
