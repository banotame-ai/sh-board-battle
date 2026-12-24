# TASK.md — 현재 발주서

발주자: 한 실장(Pickle) · 검수: 한 실장
대상 저장소: `banotame-ai/sh-board-battle` (main 기준 `1b8d92d`)
작업 브랜치: 자동워커가 만든 `claude/task-<TASK.md 커밋 해시 7자리>` — **main checkout/merge/push 금지**(CLAUDE.md §2). 로컬 커밋까지만.

---

## TASK 002 — 로비(첫 화면) 2.5D 아크릴 스탠드 기물 전면 개편

### 왜
- 보스가 2026-12-23 밤 앱 첫 화면을 보고 **"보드 대전이라고 해서 만들어진 게 딱히 첫 화면이 체스랑 아니면 장기를 고르는 화면이 그렇게 막 예쁘지가 않다"**고 지적했다.
- 지금 로비(`index.html` 255~315행, TASK 작성 시점 기준)의 카드 아트는 **동그란 원형 배지에 ♞·♞, 楚·VS·漢 글자만** 놓은 임시 그림이다. 반면 저장소에는 2026-12-23 커밋 `4caa054`에서 승인된 **2.5D 일러스트 아크릴 스탠드 기물 26종**이 이미 들어 있고, 게임 화면은 이 기물로 멋지게 돌아간다. **로비만 이 자산을 쓰지 않고 있다.**
- 6세 아들이 첫 화면을 보고 "이거 해 볼래!" 하고 누르고 싶어야 한다. 로비를 실제 기물 일러스트 중심의 밝은 보드게임 아케이드 화면으로 **전면 개편**한다.

### 저장소에 실제 존재하는 기물 이미지 (직접 확인함 · 이 경로 밖의 이미지 경로를 지어내지 말 것)
전부 `assets/pieces/<키>.webp`, **384×384 RGBA 투명 WebP**, 화이트 아크릴 다이컷 테두리·광택 베이크 포함, 합계 26종(1.2MB). 상대 경로 `./assets/pieces/<키>.webp`로 쓴다.

| 게임 · 진영 | 파일 키 (`.webp` 생략) |
|---|---|
| 체스 · 백(⚪ 인간·엘프 연합) | `chess_w_p`(병사) `chess_w_n`(기사) `chess_w_b`(마법사) `chess_w_r`(성탑) `chess_w_q`(여왕) `chess_w_k`(왕) |
| 체스 · 흑(⚫ 오크·다크엘프 군단) | `chess_b_p` `chess_b_n` `chess_b_b` `chess_b_r` `chess_b_q` `chess_b_k` |
| 장기 · 초(🔵 초나라 항우) | `janggi_c_k`(대장군) `janggi_c_r`(전차) `janggi_c_p`(포) `janggi_c_m`(마) `janggi_c_e`(상) `janggi_c_g`(사) `janggi_c_z`(졸) |
| 장기 · 한(🔴 한나라 유방) | `janggi_h_k` `janggi_h_r` `janggi_h_p` `janggi_h_m` `janggi_h_e` `janggi_h_g` `janggi_h_z` |

그 밖의 루트 이미지: `lobby-hero.jpg`(1344×756, 현재 히어로 배너 배경), `icon-192.png`, `icon-512.png`, `apple-touch-icon.png`. **새 이미지 생성·외부 URL·CDN은 금지**(로컬 자산만).

### 무엇을
1. **로비 아트 전면 교체 — 실제 기물 이미지로 역동적 구성**
   - 두 게임 카드(`#cardChess`, `#cardJanggi`)의 원형 배지(`.emblem`)·글자 `VS`·`楚`/`漢` 단독 아트를 없애고, **위 표의 실제 아크릴 스탠드 `<img>`**로 꾸민다.
   - **필수 사용 기물 8종**(아래 8장은 로비 화면에 반드시 보여야 한다):
     - 체스 카드: `./assets/pieces/chess_w_k.webp`, `./assets/pieces/chess_w_n.webp`, `./assets/pieces/chess_b_k.webp`, `./assets/pieces/chess_b_q.webp`
     - 장기 카드: `./assets/pieces/janggi_c_k.webp`, `./assets/pieces/janggi_c_r.webp`, `./assets/pieces/janggi_h_k.webp`, `./assets/pieces/janggi_h_r.webp`
   - 여기에 각 카드 1~2종(예: `chess_w_q`, `chess_b_n`, `janggi_c_p`, `janggi_h_m`)을 더해 **총 8종 이상의 서로 다른 기물**을 쓴다. 히어로 배너에도 기물을 조합해 써도 좋다(권장).
   - **역동적 배치**: 양 진영 기물이 서로 마주 보거나(좌우 대치) 대각선으로 겹쳐 선 구도, 크기 차이(대표 기물 크게 + 뒤쪽 작게), 살짝 기울임, 진영별 배경 발광(체스: 하늘빛 남색 + 금색 / 장기: 주홍·보랏빛 + 옥색), 바닥 그림자, **둥둥 떠다니는 bob 애니메이션**과 누르면 살짝 튀는 반응. `@media (prefers-reduced-motion: reduce)`에서는 애니메이션을 끈다.
   - 장식 이미지는 `pointer-events:none`, `draggable="false"`, `alt=""`/`aria-hidden="true"`(또는 의미 있는 alt), `decoding="async"`. 버튼·제목 글자를 가리지 않게 배치한다.
   - 필수 8종은 `<link rel="preload" as="image" type="image/webp" href="./assets/pieces/...">`로 미리 받는다.
2. **6세 아들이 보기 좋은 밝은 보드게임 아케이드 톤**
   - 기존의 어둡고 밋밋한 남색 일변도를 벗어나 **밝고 경쾌한 아케이드 감성**으로 바꾼다: 진영별 컬러 그라데이션, 전구·별·리본 장식, 큼직한 `VS` 엠블럼, 카드 제목 크게, 버튼 색을 더 선명하게, 로비 배경에 부드러운 빛무리/격자 패턴 등. 색 대비는 유지해 글자가 잘 읽혀야 한다.
   - 카드 안 버튼 4개(`📚 단계별 배우기`, `🤖 CPU 대전`, `👥 2인 대전`, `▶ 이어하기`)는 **라벨·아이콘·`.btn` 계열 색(blue/green/ghost) 의미를 유지**하고, 터치 타겟 44px 이상.
   - 타이틀·부제·진영 표시(인간·엘프 연합 vs 오크·다크엘프 / 초나라 항우 vs 한나라 유방)와 코인·승리·별 진행 바는 그대로 보여 준다.
3. **반응형 — 갤럭시 탭 가로(1024×768) 한 화면, 폰 세로(390×844) 안 깨짐**
   - **1024×768 가로**: 스크롤 없이 한 화면에 핵심 선택지가 균형 있게 들어온다. 즉 `#lobby.scrollHeight <= window.innerHeight`(허용 오차 1px)이고, 두 카드의 버튼 8개(`[data-act]`)가 전부 뷰포트 안(0 ≤ top, bottom ≤ 768)에 보인다. 짧은 높이(768px)에서는 히어로를 과감히 낮추고 카드 아트·간격을 조정해 맞춘다.
   - **390×844 세로**: 가로 넘침 0(`document.documentElement.scrollWidth <= window.innerWidth`, `#lobby`의 `scrollWidth <= clientWidth`), 기물 이미지가 화면 밖으로 잘리지 않으며, 텍스트·버튼과 겹치지 않는다. 세로 스크롤은 허용하되 첫 화면에서 체스 카드가 보이게 한다.
   - 1024×768·390×844 양쪽에서 **기물 이미지와 버튼/제목 사각형이 겹치지 않는다**(`getBoundingClientRect` 겹침 0건 + 스크린샷 눈 확인).
   - 1280×800(CLAUDE.md 기본 검증 폭)에서도 깨지지 않아야 한다.
4. **기존 기능 100% 보존 (로비 한정 개편 · 게임 로직 무변경)**
   - 아래 로비 DOM id·구조를 유지한다(JS가 참조함): `#lobby`, `#hCoins`, `#hWins`, `#hSound`, `#pwaInstallBtn`, `#pwaInstallLbl`, `#pwaInstallGuide` 및 `[data-pwa-close]`, `#cardChess`, `#cardJanggi`, `#progChess`, `#barChess`, `#progJanggi`, `#barJanggi`, `#resumeChess`, `#resumeJanggi`, `#lobbyFoot`, `[data-act="learn|cpu|two|resume"][data-game="chess|janggi"]` 8개 버튼, `#heroImg`/히어로 섹션.
   - `renderLobby()`·`setSound()`·`showScreen()`·월드/배우기·CPU 시트·2인 대전·결과 오버레이·게임 HUD는 동작 변경 없음. 로비 공통 CSS 변경이 다른 화면(`#worlds`, `#gameUI`, `.sheet`, `.overlay`, `.btn`)을 망가뜨리지 않게 한다(필요하면 로비 전용 선택자로 스코프).
   - **한국 장기 규칙(象 강 건너기 허용·用자 행마), CPU 3단계, 2인 대전, 사운드, `localStorage` 키 `shBoardBattle_v2`/`shBoardBattle_v1` 마이그레이션, 진도·코인·별·무승부 저장, `window.__shBoardBattleV2` 핸들 전부 그대로.**
   - **📲 앱 설치 버튼**(`beforeinstallprompt` 원탭 설치 + 삼성 인터넷 안내 모달, `1b8d92d`에서 추가)을 로비에서 그대로 보이게 두고 동작도 유지한다. (로컬 `localhost`에서 버튼이 보이고 클릭 시 안내 모달이 열리는지 확인)
5. **sw.js 캐시 버전 갱신 · 자산 누락 0**
   - `sw.js`의 `CACHE_NAME`을 `'sh-board-battle-v2-5'` → **`'sh-board-battle-v2-6'`**으로 올린다. `PRECACHE`의 기물 26종·`lobby-hero.jpg`·아이콘 목록은 그대로 유지하고, 새 자산 파일을 추가했다면 `PRECACHE`에 넣는다.
   - `README.md`의 낡은 캐시 표기(`sh-board-battle-v2-3`)를 `sh-board-battle-v2-6`으로 맞춘다(로비 설명 한 줄 갱신은 자유, `TASK.md`·`TASK-prev-v2.md`·`CLAUDE.md`·`tools/`는 건드리지 않는다).
   - 로비에서 참조하는 모든 이미지 경로가 실제 존재해 HTTP 200이고, `<img>` `complete && naturalWidth > 0`이 전부 참이어야 한다(깨진 이미지 0).
6. **결과 보고 (`REPORT.md` 갱신, CLAUDE.md v2 규칙대로)**
   - `REPORT.md`: 요약 3~5줄 / TASK 002 번호 항목별 대응표 / 검증 표(실제 수치) / 변경 파일·커밋 해시 / 스크린샷 경로 / 미확인·한계 / 한 실장이 할 일. `PROPOSALS.md`도 갱신.
   - 커밋 메시지 예: `TASK 002: 로비 2.5D 아크릴 스탠드 기물 전면 개편`. 스크린샷·임시 파일은 저장소에 커밋하지 않는다.

### 검증 (필수 — 모두 통과할 때까지 스스로 찾아 고친다)
- [ ] **문법·엔진**: JS 구문 오류 0, `window.__shBoardBattleV2.verifyLessons()` 오류 0.
- [ ] **1024×768 로비**: `#lobby` 세로 스크롤 0, `[data-act]` 8버튼 모두 뷰포트 안, 기물 이미지 ≥8종 `naturalWidth===384`, 겹침 0. `console.error` 0 · `pageerror` 0 · 실패 요청 0.
- [ ] **390×844 로비**: 가로 넘침 0, 버튼 높이 ≥44px, 기물 이미지 화면 밖 잘림 0, 겹침 0. `console.error` 0 · `pageerror` 0 · 실패 요청 0.
- [ ] **1280×800 로비**: 깨짐·겹침 0, `console.error` 0.
- [ ] **스크린샷**(저장소 밖 경로, REPORT.md에 경로 기록): 1024×768 로비 / 390×844 로비 / 게임 진입 스모크(체스 또는 장기 CPU 대전 1장면) — 직접 눈으로 확인.
- [ ] **로비 동작 스모크**: ① `📚 단계별 배우기`(체스)→월드 화면 진입→로비 복귀, ② `🤖 CPU 대전`(장기)→시트 열림→`⚔️ 대전 시작!`→`screen==='game'`, ③ `👥 2인 대전` 진입, ④ 소리 토글, ⑤ `shBoardBattle_v2` 저장 JSON 미리 심고 새로고침 후 코인·별·이어하기 버튼 상태 유지, ⑥ `#pwaInstallBtn` 표시·클릭 시 `#pwaInstallGuide` 열림/닫힘.
- [ ] **PWA**: 하위 경로 `/sh-board-battle/` 로컬 서버에서 SW 등록·`sh-board-battle-v2-6` 캐시 생성·이전 캐시 삭제·오프라인 새로고침 성공.

### 보고 형식
`REPORT.md`에 위 검증 표를 **실제 측정값**(scrollHeight/innerHeight, 버튼 rect, 이미지 로드 수, 콘솔 에러 수, 커밋 해시)으로 채운다. 확인하지 못한 항목은 "미확인"과 이유를 적는다. push는 자동워커가 하므로 직접 하지 않는다. 이전 발주서(TASK 001)는 `TASK-prev-v2.md`로 보존했다.
