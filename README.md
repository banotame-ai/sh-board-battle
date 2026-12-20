# ⚔️ 영웅 보드대전 v2: 중세 체스 & 초한대전 장기

6세 아이와 가족이 함께하는 캐릭터 3D 보드 게임 (v2) — GitHub Pages PWA 배포판.

- 주소(예정): https://banotame-ai.github.io/sh-board-battle/
- 설치: 갤럭시 탭 크롬에서 주소 열기 → ⋮ → 앱 설치(홈 화면에 추가)

## 무엇이 들어 있나
- **중세 체스 3D** — 인간·엘프 연합(병사·기사·마법사·성탑·여왕·왕) vs 오크·다크엘프 군단, 캐릭터 기물 12종
- **초한대전 장기 3D** — 초(항우) vs 한(유방), 기물 14종(전차·포·마·상·사·졸·대장군), 궁성 대각선·빅장·포의 다리 규칙
- **📚 단계별 배우기** — 체스 6월드 27수업 / 장기 6월드 27수업 (설명·문제·기보 따라두기, 별 3개·첫 클리어 코인 +10)
- **🤖 CPU 대전 3단계** — 🐣 쉬움(1수+무작위) / ⚔️ 보통(2~3수) / 👑 어려움(반복심화 4~5수, 시간상한) + 진영 선택
- **👥 2인 대전** — 한 기기 번갈아 대전, `↺ 시점 돌리기`(180° 카메라 회전), 무르기·힌트, 이어하기 저장

## 파일
- `index.html` — 단일 HTML 앱 (three.js r128 로컬 로드, 텍스처·기물 모두 절차적 생성)
- `three.min.js` — three.js r128 (오프라인 캐시)
- `manifest.webmanifest` — PWA 매니페스트 (상대 경로 `./`)
- `sw.js` — 서비스워커 (HTML network-first, 자산 stale-while-revalidate, 캐시 `sh-board-battle-v2-1`)
- `icon-192.png`, `icon-512.png`, `apple-touch-icon.png`, `lobby-hero.jpg`

## 업데이트 방법
새 `index.html`을 올리면 앱을 켤 때(온라인) 자동으로 최신 버전이 반영됩니다. 자산 목록이 바뀌면 `sw.js`의 `CACHE_NAME`을 올려 주세요.

## 소스
앱 소스는 `games/sh-board-battle-v2-src/` (조각을 `build.py`로 합쳐 `games/sh-board-battle-v2/index.html` 생성).
