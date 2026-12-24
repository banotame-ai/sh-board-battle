# TASK.md — 현재 발주서

발주자: 한 실장(Pickle) · 검수: 한 실장
대상 저장소: `banotame-ai/sh-board-battle` (루트 `index.html` 단일 파일 앱, GitHub Pages 배포)
배포: https://banotame-ai.github.io/sh-board-battle/
이전 발주: `TASK-002-done.md` (TASK 002 — 로비 2.5D 아크릴 스탠드 기물 개편, 완료·머지됨) · `TASK-prev-v2.md` (TASK 001)
기준 커밋: `2d2265d` (2026-12-24 `main` · `sw.js` 104줄, 라이브 `sw.js`와 동일)

---

## TASK 003 — 서비스워커 오프라인 완전 강화: 밝은 HTML 안내 카드 + 개별 프리캐시 + `ignoreSearch` 통일 + 3초 타임아웃 + `redirected` 래핑

### 왜
- 2026-12-24 라이브 실측(`work/offline-audit/REPORT.md`): 이 앱은 S1(첫 방문 뒤 오프라인)·S2(`?test=1`+오프라인)·S3a는 통과하지만, **캐시를 전부 비우면(S3b) 503 `text/plain` 한 줄(흰 바탕 왼쪽 위 검은 글씨: “오프라인 상태예요. 인터넷에 연결한 뒤 다시 열어 주세요.”)** 만 뜬다 — 앱 안내라기보다 오류 메시지다.
- 함께 손볼 약점: 프리캐시 `cache.addAll` 일괄 의존(파일 1개 실패 시 설치 전체 실패), `caches.match`에 `ignoreSearch` 미적용(HTML 폴백·자산 모두), HTML 요청 타임아웃 없음(느린 와이파이에서 흰 화면이 오래 남음), 폴백 응답의 `redirected` 래핑 없음(`/sh-board-battle` → `/sh-board-battle/` 같은 이동에서 redirected 응답을 내비게이션에 돌려주면 거부될 수 있음).
- **게임 로직·로비·기물 자산·저장 데이터는 100% 그대로.** 이번에 바뀌는 동작은 `sw.js` 하나다.

### 기준 상태 (현행 `sw.js` — 이 상태에서 시작)
- `const CACHE_NAME = 'sh-board-battle-v2-6';`
- `PIECE_ASSETS` 26종(`./assets/pieces/<키>.webp`) + `PRECACHE` 8개(`./`, **`./index.html`**, `./manifest.webmanifest`, `./lobby-hero.jpg`, `./icon-192.png`, `./icon-512.png`, `./apple-touch-icon.png`, `./three.min.js`) = **34항목**.
- `install`: `cache.addAll(PRECACHE)` → `self.skipWaiting()`. `activate`: 옛 캐시 삭제 + `clients.claim()`.
- `isHTMLRequest`: `request.mode==='navigate'` 또는 `destination==='document'` 또는 경로가 `/`·`/index.html`·`.html`로 끝남.
- HTML: network-first — `fetch(request, {cache:'no-store'})` → 캐시 가능하면 `cache.put(request, copy)`; 실패 시 `caches.match(request)` → `caches.match('./index.html')` → `caches.match('./')` → **`new Response('오프라인 상태예요. 인터넷에 연결한 뒤 다시 열어 주세요.', {status:503, headers:{'Content-Type':'text/plain; charset=utf-8'}})`**.
- 자산: stale-while-revalidate — `caches.match(request)`(ignoreSearch 없음) → 백그라운드 `fetch` + `cache.put(request, copy)`; 오프라인·실패 시 캐시 → 없으면 `new Response('', {status:504, statusText:'Offline'})`.
- `index.html`의 `navigator.serviceWorker.register('./sw.js')`·`controllerchange` 리로드 처리는 이미 있음(그대로).

### 무엇을 (5대 오프라인 강화 규칙 + 버전 범프 — 하나라도 빠지면 미완료)

1. **`cache.addAll()` 제거 — 항목별 프리캐시**
   - `install`에서 `PRECACHE` 항목을 **하나씩** `fetch(new Request(url, { cache: 'reload' }))`로 받아 응답이 `ok`일 때만 `cache.put(url, …)` 한다. `Promise.allSettled` 같은 개별 격리로 **파일 하나가 실패해도 나머지는 담기고 설치가 계속**되어야 한다.
   - 성공 항목이 1개 이상이면 설치 계속 + `self.skipWaiting()`. 전부(0개) 실패했을 때만 throw(다음 방문에 다시 시도). `activate`의 옛 캐시 삭제 + `clients.claim()` 유지.
   - `cache.addAll`을 코드에서 완전히 없앤다.
2. **`redirected: true` 해제(clean Response 래핑) + `./index.html` 프리캐시 제외**
   - `PRECACHE`에서 **`./index.html`을 뺀다**(폴더 URL `./`과 나머지 33항목 유지 → **33항목**).
   - **clean 래핑 헬퍼**(예: `unredirect(response)`): `!response.redirected`면 그대로, `redirected === true`면 `response.blob()` → `new Response(body, { status, statusText, headers })`를 돌려준다.
   - 적용 지점(전부): ① 프리캐시 `cache.put` 전 저장본 ② `fetch` 응답이 redirected일 때(예: `/sh-board-battle` → `/sh-board-battle/` 301, 또는 `/index.html` 경로) 내비게이션에 돌려주기 전 ③ 캐시에서 꺼낸 폴백 응답 ④ 캐시 hit가 redirected일 때. **캐시 안에 `redirected: true` 응답이 남지 않게** 한다.
   - HTML 오프라인 폴백 순서: `caches.match(request, {ignoreSearch:true})` → `caches.match('./index.html', {ignoreSearch:true})` → `caches.match('./', {ignoreSearch:true})` → 각 결과 clean 래핑 → 모두 없으면 `offlinePage()`(아래 5).
3. **모든 `caches.match`에 `{ ignoreSearch: true }` 통일**
   - HTML 내비게이션·정적 자산(stale-while-revalidate의 캐시 조회·재조회)·모든 폴백(`request`·`./index.html`·`./`)에 `{ignoreSearch:true}`가 하나도 빠지지 않게 한다. `?test=1` 등 쿼리 파라미터가 붙어도 오프라인에서 앱이 열려야 한다(HTML 폴백뿐 아니라 자산 요청에도 적용).
4. **내비게이션 3초 타임아웃 폴백 (느린·불안정 와이파이 대응)**
   - `const HTML_TIMEOUT_MS = 3000;` + `AbortController` + `setTimeout(() => controller.abort(), HTML_TIMEOUT_MS)`.
   - `fetch(request, { cache: 'no-store', signal: controller.signal })`가 3초 안에 성공하면 그 응답(redirected면 clean 래핑)을 주고, `isCacheable`이면 `cache.put(request, cleanCopy)`. 3초 초과 또는 실패면 `clearTimeout` + `controller.abort()` 후 위 **캐시 폴백**으로 넘어간다. 성공·실패 양쪽 모두 타이머를 정리한다.
   - 온라인일 때는 지금처럼 network-first로 최신 `index.html`을 받는다(캐시 우선으로 바꾸지 말 것).
5. **밝은 HTML 오프라인 안내 카드 — `text/plain` 전면 제거**
   - 캐시가 완전히 비었을 때(S3b) 지금의 503 `text/plain` 한 줄 대신 **스타일드 HTML 카드**를 내비게이션(문서) 요청에만 응답한다. 조건: `Content-Type: text/html; charset=utf-8`, **`Cache-Control: no-store`**, status 200 권장(503도 가능 — 단 화면에 카드가 그대로 그려지고 콘솔 리소스 오류 0), **외부 요청 0건**(인라인 CSS만, 외부 웹폰트·이미지 URL 금지 — 이모지로 그림).
   - 디자인: **앱 테마색**(남색 `#122033`~`#0f1a2c` 그라디언트 배경 + 금색 `#ffd98a`/`#e0a541` 포인트, 크림 `#f5eedd` 글씨 — 로비의 아크릴 스탠드·금빛 톤과 어울리게), 큰 이모지(♞ 또는 ⚔️), 제목 「오프라인 상태예요」, 안내 「인터넷에 연결한 뒤 다시 시도해 주세요」, **`🔄 다시 시도` 버튼**(`onclick="location.reload()"`, 금색 배경·어두운 글씨, 최소 44px·높이 56px 이상, 큰 글씨) — 폰 390×844·태블릿 1024×768·1280×800에서 가운데 정렬로 깔끔하게. 카드 패널을 밝은 크림색으로 해도 좋지만 앱 테마(금색·남색)를 반드시 쓴다.
   - 자산 요청 실패는 지금처럼 504(빈 응답). 검은 `text/plain` 응답은 `sw.js` 어디에도 남기지 않는다.
6. **캐시 버전 1단계 범프 + 문서 표기**
   - `CACHE_NAME`을 `'sh-board-battle-v2-6'` → **`'sh-board-battle-v2-7'`** 로 올린다. `activate`가 옛 `sh-board-battle-v2-6`을 지우고 `clients.claim()`까지 하는지 확인한다.
   - `README.md`의 캐시 표기(`sh-board-battle-v2-6` → `sh-board-battle-v2-7`)를 맞춘다. `index.html`·`assets/*`·`manifest.webmanifest`·`three.min.js`·`lobby-hero.jpg`·아이콘·`tools/*`·`CLAUDE.md`·`TASK-002-done.md`·`TASK-prev-v2.md`는 **한 글자도 변경 금지**.
7. **유지 사항 (하나라도 빠지면 미완료 · 바꾸면 실패)**
   - 기존 게임 기능 100%: 로비(`#cardChess`·`#cardJanggi`·기물 26종·`#pwaInstallBtn`·`beforeinstallprompt`·삼성 인터넷 안내 모달), 단계별 배우기, CPU 3단계, 2인 대전, 한국 장기 규칙(象 강 건너기·用자 행마), 사운드, `window.__shBoardBattleV2`.
   - 저장: `shBoardBattle_v2`(옛 `shBoardBattle_v1` 마이그레이션) 키 이름·필드 의미·진도·코인·별·무승부 100% 유지(초기화 금지).
   - 자산 stale-while-revalidate 유지(캐시로 바로 보여 주고 뒤에서 최신으로 교체), 오프라인에서 이미 캐시된 기물·`three.min.js`·아이콘 정상 로드.
   - `index.html`의 SW 등록·업데이트(`controllerchange` 리로드) 코드는 그대로.

### 검증 (필수 — CLAUDE.md §5 절차, REPORT.md에 실측값)
- [ ] **정적 확인**: `node --check sw.js`(또는 구문 오류 0), `cache.addAll` 문자열 0건, `caches.match(` 호출 전부에 `ignoreSearch: true`, `HTML_TIMEOUT_MS = 3000`, `Cache-Control`·`no-store`·`다시 시도`·`location.reload()` 존재, `CACHE_NAME === 'sh-board-battle-v2-7'`, `PRECACHE` 33개(`./index.html` 없음, 기물 26종·`three.min.js`·`./` 포함).
- [ ] **Playwright 오프라인 실측** — 시나리오마다 새 브라우저 컨텍스트, `context.set_offline(True)`, 로컬 서버의 하위 경로(`/sh-board-battle/`) 기준, **폰 390×844**와 **태블릿 1024×768(+1280×800)**:
  - [ ] **S1**: 온라인 1회 방문 → SW `ready`/`active`/`controller`·`sh-board-battle-v2-7` 캐시 생성 확인 → 페이지 닫고 오프라인 → 새 페이지 루트 URL: **200 `text/html`**, 로비 정상(`#cardChess`·`#cardJanggi` 보임), 기물 이미지 13장 이상 `naturalWidth>0`, `console.error`·`pageerror` 0. **캐시 전 항목 `response.redirected === false`** 확인(SW 내부 캐시 순회).
  - [ ] **S2**: 같은 설치 상태에서 오프라인 + `?test=1` → 로비 정상(200 `text/html`), 자산(three.min.js·기물)도 정상 로드.
  - [ ] **3초 타임아웃**: HTML 내비게이션 응답을 3초 넘게 지연(CDP `Network.emulateNetworkConditions` 지연 또는 테스트 서버의 지연 응답 모드) → **약 3초 안에 캐시된 로비 HTML로 폴백**해 화면이 뜨는지, 실제 경과 시간(ms)을 기록. 온라인 복귀 후 network-first로 서버의 최신 HTML(예: 끝에 주석 마커를 넣은 응답)이 반영되는지 확인.
  - [ ] **S3a(참고)**: 캐시에 `index.html` 이름 항목은 이제 없지만, 캐시에서 `./` 항목만 남기고 지워도 `./index.html` 폴백 없이 동작하는지 — 또는 캐시에서 루트 항목을 지우고 `./index.html`만 남겼을 때도 열리는지 확인.
  - [ ] **S3b**: 캐시 전체 삭제 후 오프라인 루트 → **`text/html; charset=utf-8` HTML 카드**, `Cache-Control: no-store`, 「오프라인 상태예요」, `🔄 다시 시도` 버튼(높이 ≥44px·`onclick`에 `location.reload()`), **외부 요청 0건**, `text/plain` 아님 — 폰·태블릿 스크린샷.
  - [ ] **경로 회귀**: 온라인에서 `/sh-board-battle`(슬래시 없음 → 301)과 `/sh-board-battle/index.html`로 열어도 정상 로비(redirected 래핑 확인).
  - [ ] **기존 기능 회귀**: 로비 1024×768 한 화면(`#lobby.scrollHeight <= innerHeight`, `[data-act]` 8버튼 뷰포트 안, 기물 8종 이상 `naturalWidth===384`, 겹침 0), 390×844 가로 넘침 0; `📚 단계별 배우기`·`🤖 CPU 대전` 진입 스모크; `shBoardBattle_v2` 저장 JSON 미리 심고 새로고침 후 진도·코인·별 유지; `window.__shBoardBattleV2.verifyLessons()` 오류 0; `tools/test-task001.py`(실행 가능하면) 통과. 오프라인에서 이미 캐시된 기물·`three.min.js`로 게임 화면이 열리는지 1회 확인.
- [ ] **보고**: `REPORT.md`를 **TASK 003 보고로 새로 작성**(1 요약 / 2 TASK 003 요청 대응표 / 3 검증 표 — 실제 수치·응답 시간·캐시 항목 수 / 4 변경 파일·커밋 해시 / 5 스크린샷 경로 / 6 미확인·한계 / 7 한 실장이 할 일). `PROPOSALS.md` 갱신. 스크린샷·테스트 스크립트는 저장소 밖에 두고 커밋하지 않는다.

### Git · 보고
- 작업 브랜치 `claude/task-<TASK.md 커밋 해시 7자리>`에서만 커밋한다. **`main` push/merge 금지**(한 실장 검수 후 머지·배포).
- 커밋 메시지 `TASK 003: 서비스워커 오프라인 완전 강화 (sh-board-battle-v2-7)`. 변경 파일·커밋 해시·검증 표·스크린샷 경로·미확인 사항을 `REPORT.md`에 적는다.
