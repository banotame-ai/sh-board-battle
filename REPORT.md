# REPORT — TASK 003 서비스워커 오프라인 완전 강화 (`sh-board-battle-v2-7`)

## 1. 요약
- `sw.js`만 고쳤어요(+ `README.md` 캐시 표기 한 줄). 게임 로직·로비·기물 자산·저장 데이터는 손대지 않았어요.
- `cache.addAll` 제거 → 항목별 프리캐시, `./index.html` 프리캐시 제외(33항목), `redirected` clean 래핑, 모든 `caches.match`에 `ignoreSearch`, HTML 3초 타임아웃, 캐시가 비었을 때 밝은 HTML 안내 카드 — TASK 1~7 모두 완료.
- 로컬 하위 경로(`/sh-board-battle/`) 서버 + Playwright 실측 **48/48 PASS**, 업그레이드·부분 실패 격리 **2/2 PASS**, 기존 `tools/test-task001.py` exit 0(콘솔·페이지 에러 0).

## 2. TASK 003 요청 대응표
| TASK.md 항목 | 결과 | 상태 |
|---|---|---|
| 1. `cache.addAll` 제거 — 항목별 프리캐시 | `PRECACHE.map(url => fetch(new Request(url,{cache:'reload'})))` → `ok`일 때만 `unredirect` 후 `cache.put(url, …)`, `Promise.allSettled`로 격리. 성공 0개일 때만 throw, 아니면 `skipWaiting()`. `cache.addAll` 문자열 0건. 실측: 파일 2개 404여도 31개 담기고 `activated` | 완료 |
| 2. `redirected` clean 래핑 + `./index.html` 제외 | `unredirect(response)` 헬퍼(redirected면 `blob()` → `new Response(body,{status,statusText,headers})`). 적용: ① 프리캐시 put 전 ② HTML fetch 응답 ③ 캐시 폴백 ④ 자산 캐시 hit·네트워크 응답. `PRECACHE` 33항목(`./` 포함, `./index.html` 없음). HTML 폴백 순서 `request` → `./index.html` → `./` (모두 ignoreSearch) → `offlinePage()` | 완료 |
| 3. 모든 `caches.match`에 `{ ignoreSearch: true }` | `caches.match(` 5곳 전부 `{ ignoreSearch: true }` 리터럴(HTML 3곳·자산 조회·자산 재조회) | 완료 |
| 4. 내비게이션 3초 타임아웃 | `HTML_TIMEOUT_MS = 3000` + `AbortController` + `setTimeout(abort)`, `fetch(request,{cache:'no-store',signal})`. 성공 시 `clearTimeout` → clean 래핑 → `isCacheable`면 `cache.put`. 실패/초과 시 `clearTimeout`+`abort()` → 캐시 폴백. 온라인 network-first 유지 | 완료 |
| 5. 밝은 HTML 오프라인 안내 카드 | `offlinePage()` — 200, `text/html; charset=utf-8`, `Cache-Control: no-store`, 인라인 CSS만(외부 요청 0), 남색 그라디언트(`#1d3150`→`#122033`→`#0f1a2c`) + 금색 테두리/제목(`#ffd98a`) + 크림 글씨(`#f5eedd`), ♞⚔️ 이모지, 「오프라인 상태예요」/「인터넷에 연결한 뒤 다시 시도해 주세요」, `🔄 다시 시도` 버튼(`onclick="location.reload()"`, 금색 그라디언트 `#ffd98a`→`#e0a541`, 높이 60px, 24px 굵은 글씨). 자산 실패는 504 빈 응답 유지. `text/plain` 0건 | 완료 |
| 6. 캐시 버전 범프 + 문서 | `CACHE_NAME = 'sh-board-battle-v2-7'`, README 표기 갱신. 실측: v2-6 설치 상태에서 업데이트 → 캐시 `['sh-board-battle-v2-7']`만 남고 controller 교체. 변경 금지 파일 미변경(`git diff --stat` = `sw.js`, `README.md`만) | 완료 |
| 7. 유지 사항 | 로비·배우기·CPU·2인·장기 규칙·저장·SWR·SW 등록 코드 그대로(`index.html` 미변경). 회귀 실측 통과(아래 표) | 완료 |

## 3. 검증 표
실행 명령 (스크립트는 저장소 밖 `D:\pickle-junior\_verify\sh-board-battle-task003\`):
```
node --check sw.js
python -I test_task003.py ../../sh-board-battle ./out      # 48/48 PASS, exit 0
python -I test_upgrade.py ../../sh-board-battle ./tmp      # 2/2 PASS
CHROME_PATH=<playwright chromium-1260 chrome.exe> python -I tools/test-task001.py . ../_verify/sh-board-battle-task003/t001   # exit 0
```
| 항목 | 결과 |
|---|---|
| 정적: `node --check sw.js` | 구문 오류 0 |
| 정적: `cache.addAll` / `text/plain` 문자열 | 0건 / 0건 |
| 정적: `caches.match(` 전부 `ignoreSearch: true` | 5/5 |
| 정적: `HTML_TIMEOUT_MS = 3000`, `Cache-Control`·`no-store`·`다시 시도`·`location.reload()` | 모두 존재 |
| 정적: `CACHE_NAME`, `PRECACHE` | `sh-board-battle-v2-7`, 33개(기물 26·`three.min.js`·`./` 포함, `./index.html` 없음) |
| S1 (폰 390×844 / 태블릿 1024×768 / 1280×800) | SW `activated`·controller 있음, 캐시 이름 `['sh-board-battle-v2-7']`, 33항목, **redirected=false 33/33**. 오프라인 새 페이지 루트 200 `text/html; charset=utf-8`, `#cardChess`·`#cardJanggi` 보임, 기물 img 14/14 `naturalWidth>0`, 에러 0 (응답 159~167ms) |
| S2 오프라인 `?test=1` | 3개 뷰포트 모두 200 `text/html`, 로비 정상, 기물 14/14, `THREE` 로드됨, 에러 0. 자산 쿼리(`three.min.js?v=9`, `chess_w_k.webp?x=1`)도 오프라인 200 |
| 오프라인 게임 화면 (폰) | CPU 체스 진입 → canvas·기물 32개, 에러 0 (스크린샷 확인) |
| 3초 타임아웃 (서버 HTML 응답 8초 지연) | 경과 **3201ms / 3219ms / 3203ms**(폰/1024/1280) 만에 캐시된 로비로 폴백, 지연 응답 마커 미포함 |
| 온라인 복귀 network-first | 서버 HTML 끝 마커(`<!-- TASK003-FRESH-MARKER -->`)가 응답·캐시(`./`) 양쪽에 반영 (3개 뷰포트) |
| S3a-1 HTML 캐시는 `./`만 | 오프라인 `/sh-board-battle/index.html?s3a=1` → 200 로비, 에러 0 |
| S3a-2 루트 항목 삭제, `./index.html`만 | 오프라인 루트 → 200 로비(`./index.html` 폴백), 에러 0 |
| S3b 캐시 전체 삭제 → 오프라인 루트 | 3개 뷰포트 모두 200, `text/html; charset=utf-8`, `Cache-Control: no-store`, 버튼 `🔄 다시 시도` 60×220px, `onclick=location.reload()`, **외부 요청 0·추가 요청 0**, 카드 상하좌우 가운데, 가로 넘침 0, 에러 0. 온라인 복귀 후 버튼 클릭 → 로비 |
| 경로 회귀 | `/sh-board-battle`(301) → `/sh-board-battle/` 로비, `/sh-board-battle/index.html` 로비, 에러 0 |
| redirected 래핑 | 페이지 `fetch('/sh-board-battle')`(301 follow) → 페이지가 받은 응답 `redirected:false`, 캐시 저장본도 `redirected:false`, 캐시 전체 redirected 항목 0 |
| 업그레이드 v2-6 → v2-7 | `['sh-board-battle-v2-6']` → `['sh-board-battle-v2-7']`(33항목), 새 SW가 controller, 에러 0 |
| 프리캐시 부분 실패 | `lobby-hero.jpg`·`janggi_h_z.webp` 404 상태에서도 31개 담기고 `activated` |
| 회귀: 로비 1024×768 | `#lobby.scrollHeight 768 <= 768`, `[data-act]` 8/8 뷰포트 안, 겹침 0, 기물 14장 `naturalWidth===384` |
| 회귀: 390×844 | 가로 넘침 0 (scrollWidth 390), 에러 0 |
| 회귀: 진입 스모크 | 📚 배우기 → `worlds`, 🤖 CPU → `#cpuSheet` 열림, 에러 0 |
| 회귀: 저장 보존 | `shBoardBattle_v2`에 coins 137·wins 4·stars 2개 심고 새로고침 → 그대로 |
| 회귀: `verifyLessons()` | 54수업·89단계, errors `[]` |
| 회귀: `tools/test-task001.py` | exit 0, consoleErrors·pageErrors `[]`, offlineReload true |
| 드로우콜 | 이번 변경은 `sw.js`뿐이라 렌더링 경로 변경 없음 — 별도 측정 안 함 |

## 4. 변경 파일 · 커밋
- 수정: `sw.js`(전면 재작성, 104 → 약 175줄), `README.md`(캐시 표기 1줄)
- 생성/갱신: `REPORT.md`, `PROPOSALS.md`
- 커밋: `7cf65de` TASK 003: 서비스워커 오프라인 완전 강화 (sh-board-battle-v2-7) / 이어서 REPORT·PROPOSALS 커밋(`git log -1`로 확인)

## 5. 스크린샷 (저장소 밖, 커밋 안 함)
`D:\pickle-junior\_verify\sh-board-battle-task003\out\`
- `s3b-offline-card-phone.png` / `-tablet1024.png` / `-tablet1280.png` — 남색 배경·금 테두리 카드, ♞⚔️, 금색 `🔄 다시 시도` 버튼이 가운데 정렬, 잘림 없음 (직접 확인)
- `s1-offline-phone.png` — 오프라인 로비 정상
- `s2-offline-game-phone.png` — 오프라인 체스 2.5D 게임 화면, 기물 스탠드 정상 (직접 확인)
- `lobby-1024.png`, `lobby-phone.png` — 회귀 로비
- `results.json`, `log.txt` — 실측 원본

## 6. 미확인·한계
- 실측은 Windows의 Playwright Chromium(1260) 헤드리스 기준이에요. 실제 갤럭시 탭 크롬·삼성 인터넷 설치 앱(standalone)에서는 확인하지 못했어요(미확인).
- GitHub Pages의 실제 301(`/sh-board-battle` → `/sh-board-battle/`)은 로컬 서버로 흉내 냈어요. 브라우저 내비게이션 요청은 `redirect: manual`이라 SW가 받는 건 opaqueredirect이고, 리다이렉트 뒤 새 내비게이션은 일반 200이에요. redirected 래핑은 페이지 fetch(follow)로 실제 동작을 확인했어요.
- 3초 타임아웃은 서버 지연 응답 모드로 검증했고 CDP 네트워크 에뮬레이션으로는 하지 않았어요.
- 라이브 배포 주소 반영은 머지 후에만 가능해 확인하지 않았어요.

## 7. 한 실장이 할 일
- 브랜치 `claude/task-32acb6e` 검수 → `main` 머지(push는 자동워커가 이 브랜치만 올려요. 저는 push하지 않았어요).
- 머지 후 라이브에서 한 번 접속 → 캐시 `sh-board-battle-v2-7` 교체 확인, 탭에서 비행기 모드로 재접속 확인 권장.
