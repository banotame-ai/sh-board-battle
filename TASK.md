# TASK.md — TASK 004. 진짜 3D 체스·장기 기물 + 기물별 공격 모션 (`sh-board-battle-v3-0`)

> **초안 (한 실장 작성, 2026-12-25 23:xx KST)** — 이 내용을 검수·확정한 뒤 `banotame-ai/sh-board-battle` `main`의 `TASK.md`로 올린다. 기존 `TASK.md`(TASK 003)는 `TASK-003-done.md`로 보존한다(`TASK-002-done.md`·`TASK-prev-v2.md`는 그대로).
> **초안 단계에서는 저장소의 어떤 파일도 건드리지 않았다**(`git fetch origin main`만 실행, `origin/main` = `6d271bd` 그대로).
> **발주**: 한 실장(Pickle) · **대상**: `banotame-ai/sh-board-battle` (GitHub Pages `https://banotame-ai.github.io/sh-board-battle/`) · **검수**: 한 실장
> **기준 상태**: TASK 003 머지 후 `main` — **`6d271bd` · `sw.js` `CACHE_NAME = 'sh-board-battle-v2-7'` · `PRECACHE` 33항목 · `index.html` 3,926줄 / 217,879 B · `three.min.js` r128 로컬 번들 603,445 B · 기물 webp 26장 1,094,126 B · 수업 54개(89단계)**
> `CLAUDE.md`의 규칙(특히 §2 Git — `main` checkout/merge/push 금지, §4 외부 CDN 0·단일 HTML 앱·드로우콜 100 이하, §6 금지 사항)은 그대로 유효하다. 둘이 다르면 **이 문서가 우선**한다.
> 이 문서의 **수치·타임라인(ms)·기물 치수·예산·테스트 훅 이름·id는 정본(fixed spec)**이다. 임의로 바꾸지 말고, 더 좋은 생각은 `PROPOSALS.md`에만 적어라.

---

## 왜 — 창한님(보스) 원문 요구 (2026-12-25 KST)

> "체스랑 장기랑 2D를 종이처럼 쓰는 거니까 진짜 볼품없다. 이거 3D로 만들어요. 그리고 3D로 공격할 때 얘네들이 실제 공격 모션까지 취해서 상대방을 없애는 걸로 하도록 해요."

요구를 세 줄로:
1. **지금 게임 판 위의 기물은 '2D 종이(빌보드 스탠드)'다 → 진짜 입체 3D 기물로 바꾼다.** 체스 6종·장기 7종 모두 납작한 평면·원판 금지. 체스는 스타운턴풍 `LatheGeometry`·`ExtrudeGeometry` 복합 조형, 장기는 두께 있는 팔각 나무 말 + 한자 각인 + 종류별 입체 장식.
2. **3D 공격 모션**: 잡는 수(`capture`) 때 공격자가 기물별 고유한 공격 동작을 실제로 취한 뒤 상대 기물을 없앤다(날아가며 별가루로 팝). 6세 수호 안전 — 유혈·참수·공포 표현 0건, 신나는 카툰 액션.
3. **오프라인 100% · 기존 기능 100% 보존**: 외부 CDN 없이(이미 로컬 `three.min.js` r128 번들 보유) 오프라인에서 그대로 돌고, 규칙 엔진·수업 54개·CPU/2P·한국 장기 象 규칙·로비 2.5D 아크릴 기물 14종·저장 데이터(`shBoardBattle_v2`)는 한 글자도 잃지 않는다.

### 초안 작성 중 확인한 사실 정정 (발주 메모와 다른 점 2가지)

1. **"기존 2D/3D 뷰 토글"은 지금 코드에 없다.** 현재 앱은 WebGL 캔버스 `#c` 하나뿐이고 2D 모드·폴백·토글·WebGL 실패 처리(836행 `new THREE.WebGLRenderer`가 throw하면 IIFE 전체가 멈춤)가 없다. 따라서 TASK 004는 **2D/3D 토글(`#hView`)과 WebGL 미지원 자동 2D 폴백(R2D, Canvas2D)** 을 *새로 만든다*(§7). 3D가 기본, 2D는 저사양 폴백·비교용.
2. **Three.js는 이미 로컬 번들로 있다** — `three.min.js` r128(603,445 B)이 저장소 루트에 있고 `sw.js` `PRECACHE`에 들어가 오프라인에서도 로드된다. 새 라이브러리·CDN·신규 바이너리 자산은 **0개**다.
3. 참고: `index.html`에는 `APP_VERSION` 상수가 없다(버전 문자열은 `sw.js`의 `CACHE_NAME`과 `README.md`에만 있음). 이번에 `<meta name="app-version" content="3-0">` + 핸들 `appVersion`을 추가한다.

---

## 이번 작업의 슬로건

**"종이 스탠드를 내려놓고, 진짜 나무·돌 기물이 뛰어들어 때린다. 인터넷 없이도 60fps."**
단, **기존 규칙·수업·로비·저장 100% 보존 · 유혈 0 · 오프라인 완전 동작 · 드로우콜 100 이하**라는 원칙은 한 글자도 잃지 않는다.

---

## 0. 현재 상태(기준 `6d271bd`) — 실측 사실

| 항목 | 현재 값 |
|---|---|
| 저장소 / 라이브 | `banotame-ai/sh-board-battle` · https://banotame-ai.github.io/sh-board-battle/ |
| 앱 형태 | 단일 `index.html` (3,926줄, 217,879 B) — 인라인 CSS + `<script>` 1개(IIFE) + three.js r128 로컬 로드 |
| SW | `sw.js` 174줄, `CACHE_NAME = 'sh-board-battle-v2-7'`, `PRECACHE` **33항목** = `./` · `manifest.webmanifest` · `lobby-hero.jpg` · 아이콘 3 · `three.min.js` · 기물 webp 26장. `./index.html` 없음. HTML network-first(3초 타임아웃) · 자산 stale-while-revalidate · `ignoreSearch:true` · 개별 프리캐시 · 밝은 오프라인 카드 |
| 3D 스튜디오 | `WebGLRenderer`(antialias, `setPixelRatio(min(dpr,2))`, PCFSoft 2048 그림자, sRGB, ACESFilmic, exposure 0.98) · PMREM 환경맵 · hemi 0.24 + key 1.22 + fill 0.22 + rim 0.48 · `cachedGeo`/`Fig`(병합 빌더)/`mergeFig`(vertex color 병합) 인프라 보유 |
| 판 | 체스: 1024² 목재 타일 텍스처 평면 + 라운드 원목 프레임(Extrude) + 금 인레이. 장기: 1024×1133 판 텍스처(9×10 선·궁성 대각선·楚河漢界·對) 평면 + 프레임 + 인레이. 테이블 원형 메시 |
| **기물(현재)** | `makePieceObj()` = `Group` + **`PlaneGeometry(0.9, 0.9)` 빌보드 1장**(`MeshBasicMaterial` webp 텍스처, 항상 카메라 정면) + 장기 한자 메달 원(`hanjaTopGeo`) + 진영별 `InstancedMesh` 받침대(4개). → **게임 판 위 기물이 곧 평면 종이** |
| 기물 수 | 체스 32개(16×2: p8 n2 b2 r2 q1 k1) · 장기 32개(16×2: k1 r2 p2 m2 e2 g2 z5) |
| 기물 자산 | `assets/pieces/*.webp` 26종(384×384 투명, 합 1,094,126 B) — 로비 DOM(`<img class="pc">` 14장)과 게임 빌보드가 같이 쓴다. 좌표계: `PIECE_KEYS`·`JCH`(초 楚 士 車 包 馬 象 卒 / 한 漢 士 車 包 馬 象 兵) |
| 카메라 | `PerspectiveCamera(42°)`, `view {az, pol, rad, target, flip}`, `fitCamera()`가 HUD 예약 영역(상단 `#gTop`, 하단 `#gBar`/`#lessonPanel`) 안에 판을 NDC `|x| ≤ 0.94`로 자동 피팅. pol = 0.88(가로)/1.0(세로). 드래그 회전·핀치 확대·휠. `flip`은 2P 180° 회전 |
| 이동 연출 | `playMoveAnim()` — 일반 0.27s hop / 잡기 0.42s hop + 피격자 회전·축소 후 제거 / 캐슬링 룩 0.34s / 승급 팝 0.28s. 진입점은 `tryMove()` → `playMoveAnim(mv, done)` (수업·CPU·2P 공통) |
| 피킹 | `screenToCell()` = `Raycaster` → 수평면 `y = CUR.pickY(0.35)` 교점 → 반올림. 기물 레이캐스트 없음 |
| 사운드 | WebAudio `tone()` + `SFX` 10종(click/select/move/capture/check/ok/bad/win/lose/star), `data.sound` 토글 |
| 저장 | `shBoardBattle_v2` = `{v:2, coins, wins, sound, stars:{}, save:null}` + `loadData`/`cleanSave` 병합. 옛 `shBoardBattle_v1` 마이그레이션 |
| 규칙·콘텐츠 | 체스 엔진(`CH_*`/`ch*`), 장기 엔진(`JG_*`/`jg*`, 한국 장기 象 用자·강 건너기), AI 3단계, 수업 `CH_LESSONS`+`JG_LESSONS` = 54수업 89단계(`verifyLessons()` errors `[]`) |
| 뷰/폴백 | **없음** (WebGL 단일, 실패 처리 없음) |
| 검증 도구 | `tools/test-task001.py`(Playwright: 폰 390×844·태블릿 1280×800, 장기 象 규칙 전수·실플레이·오프라인 reload, 각 이동 후 `!busy && turn==='c'` 25초 대기 → 애니메이션이 길어져도 통과), `tools/setup-windows.ps1`, `tools/watch-tasks.ps1` |
| 기준 드로우콜 | 아직 미측정(TASK 002/003 REPORT에 수치 없음) → **클로드가 구현 전에 현재 `metrics().calls`·`triangles` 기준값을 측정해 REPORT에 적는다** |
| 소스 빌드 | README에 `games/sh-board-battle-v2-src/build.py` 언급이 있으나 이 저장소에는 소스 조각 폴더가 없다 → TASK 003처럼 `index.html`을 **직접** 수정한다 |

---

## 0-1. 이번에 바뀌는 것 한눈에 (v2-7 → v3-0)

| 항목 | v2-7 (현재) | v3-0 (이번) |
|---|---|---|
| SW 캐시 | `sh-board-battle-v2-7` | **`sh-board-battle-v3-0`** (`PRECACHE` 33항목 그대로, 새 파일 0) |
| 앱 버전 표기 | 없음 | `<meta name="app-version" content="3-0">` · 핸들 `appVersion: '3-0'` · README 표기 |
| 게임 기물 | 빌보드 아크릴 스탠드 평면 + 원판 받침대(Instanced) | **진짜 3D 조형** — 체스 6종·장기 7종 × 2진영 = **공유 지오메트리 26벌**(§4) |
| 받침대 | `InstancedMesh` 4개(`PED_CAP 20`) | 기물 병합 지오메트리 베이스에 통합(기존 진영 금링·청옥/홍옥/자수정 보석 컬러 계승) — Instanced 받침대 제거 |
| 판 | 평면 타일/선 텍스처 | 체스 **도드라진 타일 슬래브 64칸**(밝음/어둠 병합 2메시, 두께 0.016) · 장기 **입체 격자선 23개**(병합 1메시) + 기존 텍스처·프레임·금 인레이 유지 |
| 카메라 | 쿼터뷰 1종 + 2P flip | **프리셋 2종** 쿼터뷰(기본) ↔ 마주보기(`#bCam`) + **공격 시 자동 줌인/복귀** |
| 터치 피킹 | y=0.35 평면 반올림 | **기물 프록시 레이캐스트 → 보드 평면 폴백 → 최소 44px 스냅** |
| 잡기 연출 | 0.42s hop + 피격자 축소 | **기물별 고유 공격 모션 13종**(체스 6 + 장기 7, §6) + 히트스톱·스파크·먼지 링·별가루 팝·포인트라이트 + 카메라 복귀 |
| 일반 이동 | 0.27s 균일 hop | 기물별 짧은 이동 리듬(220~320ms, 예: 기사 360° 점프) |
| 사운드 | `tone()` 10종 | + 절차적 WebAudio 9종(place/hop/dash/slam/slash/boom/hit/pop/trail) — 파일 0 |
| 모션 모드 | 없음 | `#bMotion` **기본 / 빠름 / 끔** (저장 `motion`, 기본 `normal`) |
| 뷰 모드 | WebGL만 | **3D ↔ 2D 토글**(`#hView`, Canvas2D `#c2d`, 저장 `viewMode`) + **WebGL 미지원 자동 2D 폴백** |
| 저장 | `{v,coins,wins,sound,stars,save}` | **+ `motion`, `camPreset`, `viewMode`** (기존 키·필드 의미 변경 0) |
| 유지 | — | 로비 2.5D 아크릴 기물 14종(DOM·webp 26장) · 규칙 엔진 · 수업 54 · CPU/2P · 장기 象 · SW 5대 오프라인 규칙 · `__shBoardBattleV2` 기존 이름 전부 |

---

## 1. 채택한 3D 방식 (정본 — 다시 논의하지 말 것)

### 1-1. Three.js r128 로컬 번들 유지 (신규 라이브러리·CDN·파일 0)

| 후보 | 용량(추가) | 장점 | 단점 | 결정 |
|---|---|---|---|---|
| **기존 `three.min.js` r128 활용** | **0 B** (이미 603,445 B 프리캐시) | `Fig`·`cachedGeo`·`mergeFig` 병합 빌더, PMREM 환경맵, PCFSoft 그림자, Lathe/Extrude/Torus, sRGB+ACES 파이프라인이 이미 동작·오프라인 검증됨 | r128은 구버전 API(`outputEncoding`) — 이미 그 기준으로 코드가 짜여 있음 | **채택** |
| 새 Three.js 최신판 벤더링 | +600~700 KB | 최신 기능 | 번들 교체 = 기존 파이프라인 전면 재검증 리스크, 용량 증가, 오프라인 재검증 필요 | 기각 |
| 순수 WebGL 직접 구현 | 0 B | 의존성 0 | 행렬·조명·그림자·환경맵·지오메트리 전부 직접 = 작업량 3~4배, 퀄리티 낮음 | 기각 |

**추가되는 바이너리 자산 0개**(신규 텍스처·모델 파일 없음). 모든 새 텍스처(장기 한자 아틀라스 등)는 기존처럼 **런타임 절차적 CanvasTexture**. 코드량 예상: `index.html` +1,100~1,500줄 / **+70~95 KB → 약 290~315 KB** (여전히 단일 HTML, 오프라인 다운로드 크기 변화 0).

### 1-2. 렌더링 구조 — 왜 개별 `Group` + 공유 병합 지오메트리인가

- **기물 1종(타입×진영) = 병합 `BufferGeometry` 1벌**을 `mergeFig()`로 만들어 `cachedGeo`처럼 공유. 체스 6×2 = 12벌, 장기 7×2 = 14벌 → **26벌**.
- 각 기물은 `Group` + `Mesh 1개`. 메시는 타입·진영 공유 지오메트리를 참조(개별 clone 금지, `dispose()` 금지 — `cachedGeo` 공유 규칙과 동일).
- 재질 2개: `pieceMatChess`(vertexColors, roughness 0.40, metalness 0.22, envMapIntensity 1.05) · `pieceMatJanggi`(map = 4×4 한자 아틀라스 1024², vertexColors, roughness 0.46, metalness 0.12, envMapIntensity 0.9). **기물당 드로우콜 1**.
- `InstancedMesh`를 쓰지 않는 이유: ① 기존 `tween`·공격 타임라인·피킹·`GRID`가 기물별 `Group` 조작에 맞춰져 있다 ② 32개면 드로우콜 예산 안 ③ r128 InstancedMesh는 개별 강조(점등·색 플래시)가 안 된다.
- 받침대 `InstancedMesh` 4개(§`ensurePedInstances`·`updatePedestals`)는 제거하고 기물 geometry 베이스에 통합(진영 금링·보석 색은 `PED_FACTION` 값 계승).

### 1-3. 성능 예산 (갤럭시 탭 60fps 목표 · **합격 기준**)

| 지표 | 예산 | 측정 방법 |
|---|---|---|
| 드로우콜(그림자 패스 포함, `metrics().calls`) | **≤ 95** (CLAUDE.md 상한 100, 목표 70) | 체스 시작·장기 시작·공격 중 3시점, 각 1프레임 렌더 뒤 |
| 메인 패스 드로우콜(윤곽) | ≤ 60 | 기물 32 + 판·프레임·테이블 ~5 + 오버레이 ≤ 8 + VFX ≤ 6 + 여유 |
| 삼각형(`metrics().triangles`) | **≤ 170,000** (그림자 패스 포함) | 기물 합 ≤ 50,000 tris (§4 치수표 합계로 보장) |
| 지오메트리 공유 | 기물 지오메트리 **26벌** 고정, 32개 인스턴스 | `geoInfo()` |
| 텍스처 | 추가 ≤ 15장(한자 아틀라스 1 + 2D 보드 캐시 ≤ 6 + VFX 스프라이트 ≤ 4), 각 ≤ 1024² | `renderer.info.memory.textures` |
| 프레임 시간(헤드리스 참고치) | 공격 중 120프레임 평균 ≤ 22ms | `rAF` 시간 평균 (참고, 실기기 미확인으로 REPORT에 명시) |
| 적응 품질(선택) | 롤링 평균 > 26ms가 60프레임 지속 시 `setPixelRatio(1.25)` 1회, `#c` 캔버스 CSS 변화 없음 | 세션 한정, 저장 안 함 |

- `renderer.setPixelRatio(min(dpr,2))`, 2048 그림자, PMREM, 톤매핑은 **그대로**.
- VFX는 전부 **고정 풀**: `Points` 1개(48입자) + 링 메시 2개 + 별 스프라이트 8개 + 포탄 메시 1개 + `PointLight` 1개 → 유휴 시 `visible=false`. 동시 공격은 1건(`G.busy`)뿐이므로 풀 1세트로 충분.

---

## 2. 파일 구조 · 보호 파일

### 2-1. 변경·신규 파일 (이 목록 외는 건드리지 않는다)

| 파일 | 변경 내용 |
|---|---|
| `index.html` | **주 변경 대상**. §2-2 섹션 추가/수정 |
| `sw.js` | **`CACHE_NAME` 한 줄만** `'sh-board-battle-v2-7'` → `'sh-board-battle-v3-0'`. `PRECACHE` 33항목·로직·오프라인 카드·타임아웃 그대로. `node --check sw.js` 통과 |
| `README.md` | 캐시 표기·버전·기능 설명(3D 기물·공격 모션·2D 토글) 갱신 |
| `REPORT.md` · `PROPOSALS.md` | CLAUDE.md §3 형식으로 새로 작성 |
| `tools/test-task004.py` | **신규 허용**(이 파일 1개만). 이번 TASK Playwright E2E 회귀 스크립트. 스크린샷·임시 결과는 저장소 밖 |

### 2-2. `index.html` 새 코드 위치 (기존 줄 번호는 기준 `6d271bd`)

| 위치(기존 기준) | 작업 |
|---|---|
| 5행 근처 `<head>` | `<meta name="app-version" content="3-0">` |
| CSS 38행(`#c`) 근처 | `#c2d`(2D 캔버스, `#c`와 동일 고정 레이아웃, 2D일 때만 표시) · `#bMotion`/`#bCam`/`#hView` 스타일(최소 44×44px, 기존 `.chip`/`#gBar button` 톤) |
| DOM 368행 `#lobby .topbar` | `#hView` 칩 버튼(`🧊 3D` ↔ `🗺️ 2D`, `#hSound` 옆) |
| DOM 473~480행 `#gTop` | `#bMotion` 칩 버튼(`#gTurn` 앞) — 게임·수업 모두에서 항상 보임 |
| DOM 483~488행 `#gBar` | `#bCam` 버튼(`📷 쿼터뷰` ↔ `📷 마주보기`). `bFlip`은 2P 전용 그대로 |
| DOM 365행 `<canvas id="c">` 뒤 | `<canvas id="c2d" hidden aria-label="2D 보드 게임 화면"></canvas>` |
| 573행 `defaultData()`·`loadData()` | 새 필드 기본값·검증(§8) |
| 631~700행 SFX | `noise()` 헬퍼 + 새 효과음 9종(§6-3) |
| 835~960행(렌더러·환경) | `init3D()` 함수로 감싸 실패 시 `viewMode='2d'` 자동 폴백(§7) |
| 952~1242행 `Fig`~`makePieceObj` | **§3.5 새 섹션 `기물 3D 조형`** — `chessGeo`/`janggiGeo`/아틀라스/`makePieceObj` 교체(반환 계약 유지) |
| 1266~1385행 보드 빌더 | 타일 슬래브(체스)·격자선(장기) 추가, `b.top`·오버레이 y·`pickY` 조정 |
| 1386~1450행 카메라 | `CAM_PRESETS` + `fitCamera(preset)` + 공격 카메라 |
| 1460~1520행 오버레이 | y 높이 상향(0.045~0.056) |
| 3010~3090행 렌더 루프·배치 | `billboardPieces`(3D에서는 yaw 고정 → 경량화), `makePieceObj` 대응, `renderNow`/`frame` 2D 분기 |
| 3100행 `screenToCell` | 프록시 레이캐스트 + 44px 스냅(§5-2) |
| **3165행 `playMoveAnim` 앞** | **§6 전투 연출 디렉터 `B3D`** — `playMoveAnim`이 `B3D.move/capture` 호출, `off` 모드는 기존 tween 보존 |
| 3645행 `updateHud` 외 | 버튼 배선·라벨·`disabled` 처리 |
| 3690행 포인터 입력 | 2D 캔버스에도 동일 핸들러 연결 |
| 3725~3835행 `__shBoardBattleV2` | 기존 이름 전부 유지 + 새 훅(§10) |
| **새 섹션 `R2D`** | 2D 폴백 렌더러(§7) |

### 2-3. 보호 파일 (한 글자도 변경 금지)

- `assets/pieces/*.webp` (26장, 1,094,126 B) · `three.min.js` · `manifest.webmanifest` · `icon-192.png` · `icon-512.png` · `apple-touch-icon.png` · `lobby-hero.jpg` · `.nojekyll`
- `tools/test-task001.py` · `tools/setup-windows.ps1` · `tools/watch-tasks.ps1`
- `CLAUDE.md` · `TASK-002-done.md` · `TASK-prev-v2.md` (기존 문서) · `TASK.md`(한 실장이 교체)
- `index.html` 안에서 **값 변경 금지**: 체스·장기 규칙 엔진(`CH_CODE`~`chFindHintMove`, `JG_CODE`~`jgFindHintMove`), AI, `CH_LESSONS`/`JG_LESSONS` 54수업, `GAMEINFO`, `SAVE_KEY='shBoardBattle_v2'`·`OLD_KEY`, 로비 DOM(`#lobby` 내부·`[data-act]` 8버튼·`<img class="pc">`) 및 로비 CSS(`#lobby` 스코프), `manifest` 링크, SW 등록 코드, PWA 설치 버튼 블록.

---

## 3. 정본 명세 — 3D 기물 조형

공통: Y 위, 기물 원점 = 칸 바닥(y = 0). 체스 cell 1.0, 장기 cell 0.9. 병합은 기존 `Fig`(put/sphere/cyl/cone/box/torus/dome/lathe/extrude) + `mergeFig()` 사용. **평면 `PlaneGeometry` 스탠드 금지**(3D 모드에서 기물 메시가 평면이면 실패). 모든 기물 `castShadow = true`, `receiveShadow = true`.

### 3-1. 체스 6종 (스타운턴풍 · 상아/흑요석 + 금장)

| 타입 | 이름 | 높이 | 베이스 r | 최대 r | tris 예산 | 조형 (정본) | 색 (백 / 흑) |
|---|---|---|---|---|---|---|---|
| `p` | 병사 | 0.56 | 0.24 | 0.30 | ≤ 900 | 라테 2단 원판 + 원뿔 목 + 구 머리(0.115) + 목 금링(torus) | 상아 `0xF3E9D2` + 사파이어 금링 / 흑요석 `0x342C40` + 자수정 금링 |
| `n` | 기사 | 0.88 | 0.26 | 0.34 | ≤ 3,400 | 라테 베이스 + **`ExtrudeGeometry` 말머리 실루엣**(깊이 0.16, bevel 0.02, curveSegments 10) + 갈기 쐐기 2개(box) + 가슴 금띠 | 백: 상아 + 사파이어 눈 / 흑: 흑요석 + 자수정 눈 |
| `b` | 마법사(비숍) | 0.86 | 0.25 | 0.30 | ≤ 1,800 | 라테 몸통(홀쭉) + 주교관(구 타원 `ball` 0.15×0.22×0.15) + **대각 홈**(얇은 어두운 box, rz 0.6) + 금 구슬 꼭지 | 백: 상아/사파이어 홈 / 흑: 흑요석/자수정 홈 |
| `r` | 성탑(룩) | 0.74 | 0.27 | 0.33 | ≤ 1,700 | 라테 성벽 몸통 + **성가퀴 6개**(box 0.09×0.11×0.07 원형 배치) + 금띠 torus ×2 | 백: 상아 + 금 성가퀴 / 흑: 흑요석 + 고금 성가퀴 |
| `q` | 여왕 | 1.02 | 0.29 | 0.36 | ≤ 2,800 | 라테 긴 몸통 + **8뿔 왕관**(구 8개 r 0.035 원형 + 금 ring) + 가운데 구 꼭지(0.06) + 보석 1 | 백: 상아 + 사파이어 왕관 구 / 흑: 흑요석 + 자수정 왕관 구 |
| `k` | 왕 | 1.12 | 0.30 | 0.37 | ≤ 3,000 | 라테 가장 긴 몸통 + 두툼한 왕관 띠(cyl + torus) + **십자 꼭지**(box 0.05×0.17×0.05 + 0.13×0.05×0.05, 금) | 백: 상아 + 금 십자 / 흑: 흑요석 + 고금 십자 |

- **진영 색**: 백(인간·엘프 연합) = 상아 `0xF3E9D2` 몸 + 사파이어 `0x2F66D8` 포인트 + 금 `0xF3C75A` / 흑(오크·다크엘프) = 흑요석 `0x342C40` 몸 + 자수정 `0x8A4FD8` 포인트 + 고금 `0xD4A84C` — 기존 `PED_FACTION` 컬러 계승.
- **베이스**: 기존 받침대 대체 — 반지름 0.30~0.37의 2단 원판 + 진영 금링(torus, `ringGeo` 재사용) + 앞뒤 보석 2개(기존처럼 `sphere` sz 0.55).
- **방향(yaw)**: 기물의 '정면'은 상대 진영. 백(+z 쪽, rows 6·7)은 `-z`, 흑은 `+z`. 기사 말머리·왕십자는 그 방향. 2P `flip` 때는 카메라만 반대편으로 가므로 기물을 돌리지 않는다(상대편에서 보면 정면).
- Lathe 프로파일은 14~18점·`seg 14`(기존 `Fig.lathe` 캐시 그대로), `Fig.extrude`는 내부 bevel 0.18·curveSegments 8 유지. tris 초과 시 세그먼트만 줄이고 **형태 특징은 유지**.

### 3-2. 장기 7종 (팔각 옻칠 나무 말 + 한자 각인 + 종류별 장식)

| 타입 | 한자(초/한) | 외접 R | 두께 | 전체 높이 | tris 예산 | 조형 (정본 — 수호가 한눈에 구분) | 진영 색 |
|---|---|---|---|---|---|---|---|
| `k` | 楚 / 漢 | 0.36 | 0.20 | 0.42 | ≤ 1,700 | **2단 팔각** + 위로 3단 보주 꼭지(구 3) + 금테 ring + 상판 글씨 금색 | 초 `0x1F3F9E` 청람 옻 / 한 `0xA8231C` 홍 옻, 공통 금 `0xF2C455` |
| `r` | 車 | 0.34 | 0.16 | 0.24 | ≤ 1,100 | 팔각 원판 + **수레바퀴 장식**: 양옆 림에 torus 바퀴 2개 + 바퀴살 box 2 + 청동 림 | 청동 `0x8A6A3A` + 진영색 |
| `p` | 包 | 0.34 | 0.16 | 0.30 | ≤ 1,100 | 팔각 원판 + 가운데 **포탄 구(0.095)** + 짧은 포신 원뿔(r 0.07, h 0.14) + 주황 띠(`0xE07A2B`) | 진영색 + 주황 + 금 |
| `m` | 馬 | 0.34 | 0.16 | 0.34 | ≤ 1,400 | 팔각 원판 + 앞쪽 **말머리 엑스트루드**(높이 0.20, 깊이 0.10) + 목 금띠 | 진영색 + 상아 `0xF3E9D2` 말머리 + 금 |
| `e` | 象 | 0.35 | 0.17 | 0.30 | ≤ 1,400 | 팔각 원판 + 좌우 **상아(작은 원뿔 2개, h 0.12)** + 코 아치(torus 반) | 진영색 + 상아 `0xF7F1E3` + 청록 `0x2E9E8F` |
| `g` | 士 | 0.33 | 0.15 | 0.26 | ≤ 1,000 | 팔각 원판 + 위 **방패 메달**(팔각 extrude 0.13×0.13, h 0.05) + 은테(`0xC9CED6`) | 진영색 + 은 + 금 |
| `z` | 卒 / 兵 | 0.31 | 0.14 | 0.22 | ≤ 900 | 가장 작은 팔각 + 꼭대기 작은 구(0.05) + 진영색 띠 | 진영색 + 상아/금 |

- **팔각형**: 정팔각 `Shape`(외접 R, 각 45°)을 `ExtrudeGeometry`(depth = 두께, bevel 0.018, bevelSegments 2, curveSegments 1)로. 위/아래 면은 한자 아틀라스, 옆면·베벨은 '옻칠 면' UV.
- **한자 각인**: **아틀라스 1장**(1024×1024 CanvasTexture, 4×4 칸 256px) — 칸 0~13 = 초 7종 + 한 7종(각 칸에 옻칠 바탕 + 진영 테두리 원 + 한자), 칸 14 = 옻칠 단색(본체 옆면·베벨 UV용), 칸 15 = 금 단색 장식용. 글자 값은 기존 `JCH` 그대로(`c: k楚 g士 r車 p包 m馬 e象 z卒 / h: k漢 g士 r車 p包 m馬 e象 z兵`), 폰트는 기존과 같은 명조 계열(`"Noto Serif CJK KR","Noto Serif KR","Batang"`), 글씨 170px 굵게, 밝은 크림/금 + 진한 외곽선으로 **멀리서도 읽히게**. 상판 UV는 칸 전체가 아니라 테두리 안쪽에 맞춘다(글자가 팔각 밖으로 잘리지 않게).
- 기존 `hanjaTopMat`·`hanjaTopGeo`(원형 메달)는 3D 모드에서 사용하지 않는다(함수·캐시는 2D 폴백/롤백 대비로 남겨 둬도 되고, 삭제는 금지).
- 장기 베이스 = 팔각 원판 자체(별도 원형 받침 없음). 그림자 확인.

### 3-3. 조명·재질
- 기존 3점 조명·PMREM·2048 그림자·ACES·exposure 0.98 **유지**. `keyLight.shadow.camera`는 `CUR.shadow`(6.5 / 6.9) 유지.
- 추가: `impactLight = new THREE.PointLight(0xffe6a8, 0, 3.2, 2)` (풀 1개, 타격 시 §6). 카메라 자식 아님 — 월드 좌표.
- 기물 재질: 위 §1-2. 기존 `standeeGeo`·`pieceDepthMaterial`·빌보드 경로는 3D 모드에서 사용 안 함(삭제 금지, 2D/롤백 대비).

### 3-4. 보드 입체화
- **체스**: 기존 1024² 타일 텍스처(`boardTop`)는 아래 판으로 유지. 그 위에 **타일 슬래브 64개** — 밝은 칸 32개 / 어두운 칸 32개를 각각 `Fig.box`로 병합해 2개 메시(밝음 `0xEFDCB8`, 어둠 `0x7E4F2B`, roughness 0.48, metalness 0.02, envMapIntensity 0.55). 크기 0.988×0.016×0.988, 윗면 y = 0.020(아래 판 y=0.004), 칸 사이 0.012 틈으로 원목 바탕이 보임. 칸 좌표 문자(abcdefgh)는 기존 텍스처 좌표 대신 **프레임 안쪽 네 변에 작은 CanvasTexture 스트립 1장**(선택) 또는 텍스처에서 타일 영역만 잘라 쓰도록 UV 조정 — 둘 중 결과가 더 깔끔한 쪽을 클로드가 선택(REPORT에 기록).
- **장기**: 기존 판 텍스처(`boardTop`) 그대로 위에 **입체 격자선**: 가로 10 + 세로 9 + 궁성 대각선 4 = 23개 막대(box 폭 0.014, 높이 0.010, 길이는 선 길이)를 1개 병합 메시(색 `0x2E1C0C`, roughness 0.55)로, y = 0.014. 강(楚河漢界) 상하 경계선만 폭 0.024·높이 0.016으로 굵게. **드로우콜 +1**.
- 프레임·금 인레이·테이블 유지. `BOARD.chess.top` 1.75 → **1.45**, `BOARD.janggi.top` 1.9 → **1.25**(새 기물 최대 높이 + 여유), `pickY` → **0.03**(보드 표면). 오버레이(선택 링·이동 점·마지막 수·힌트) y: last 0.036 / sel 0.045 / dot 0.050 / hint 0.056 / hintArrow 유지. `fitCamera`는 `fit.inside === true`를 세 뷰포트에서 재검증.

---

## 4. 카메라 · 터치 피킹 (정본)

### 4-1. 카메라 프리셋 (`#bCam`, 저장 `camPreset`, 기본 `'quarter'`)
| 프리셋 | pol (가로 / 세로) | target.y | az | 비고 |
|---|---|---|---|---|
| `quarter` 쿼터뷰(기본) | 0.84 / 0.96 | 0.28 | 0 | 3D 기물 입체감이 잘 보이게 기존(0.88/1.0)보다 살짝 낮춤. `fitCamera()` 자동 거리 |
| `duel` 마주보기 | 1.20 / 1.18 | 0.40 | 0 | 두 사람이 판을 사이에 두고 마주 앉은 낮은 시점. `fitCamera()`가 같은 NDC 안전영역으로 거리 자동 계산 |

- `fitCamera()`는 현재 프리셋의 pol·targetY로 피팅(기존 반복 스케일 알고리즘 그대로, `xHalf 0.94`). `view.flip`(2P)은 지금처럼 az + π.
- `#bCam`은 전투(`gBar` 보임)에서만, 누를 때마다 `quarter`↔`duel` + 토스트(`📷 마주보기 시점` / `📷 쿼터뷰`), `sfx('click')`, 저장. 수업에서는 항상 `quarter`.
- **공격 카메라**(normal/fast만): 잡기 시작 시 현재 `view`를 저장 → `target = 공격자·피격자 중점 + (0, 0.35, 0)`, `rad = baseRad × 0.72`, `pol = max(0.62, basePol − 0.12)`, `az = baseAz ± 0.16`(공격 벡터의 수직 방향, 부호는 고정 규칙: 공격 벡터 × up 의 부호) → 160ms 이즈인, 타격 유지, 종료 시 저장한 `view` 값 **정확히 복원**(az/pol/rad/target/flip). 복원 지연 180ms. 사용자 드래그는 `G.busy`로 이미 막힘.

### 4-2. 터치 피킹 v2 (`screenToCell`, ≥ 44px 보장)
1. 각 기물 `Group`에 **투명 프록시** `Mesh`(`CylinderGeometry(반지름 max(0.40, cell×0.44), 높이 = 기물 높이 + 0.18, 12seg)`, `MeshBasicMaterial({visible:false})`, `userData.proxy = true`, `position.y = h/2`) 부착. 피킹용이라 렌더·그림자 제외.
2. 탭 좌표 → `Raycaster` → 현재 게임 기물 프록시들(32개)만 `intersectObjects(list, false)` → 가장 가까운 hit의 기물이 놓인 칸 `{r,c}` 반환.
3. hit 없으면 수평면 `y = 0.03` 교점 → **최근접 칸 스냅**: 칸 중심까지 거리가 `cell × 0.62` 이내면 그 칸, 밖이면 `null`.
4. **최소 터치 보정**: 화면에서 탭 지점과 각 칸 중심(`cellScreen`)의 픽셀 거리가 **22px 이내**인 가장 가까운 칸이 있으면(반대 진영 기물 포함) 그 칸을 우선 반환 → 폰에서 장기 칸 폭 ≈ 40px여도 유효 타겟 ≥ 44px.
5. `screenToCell(x,y)` 이름·반환형(`{r,c}|null`) 유지. `cellScreen(r,c)`도 유지(2D 모드에서는 2D 투영 좌표).

---

## 5. 공격 모션 정본 — `B3D` 전투 연출 디렉터

### 5-1. 구조와 진입점
- `playMoveAnim(mv, done)`은 **유일한 진입점으로 유지**(`tryMove` → 수업·CPU·2P 공통). 내부에서 기존처럼 `A.apply(G.st, mv)`, `GRID` 갱신, `info` 계산 후:
  - `info.cap` 있고 모드 ≠ `off` → `B3D.capture({...})` 실행. 끝나면 기존 `done(info)` 호출(승급 팝 포함).
  - `info.cap` 없고 모드 ≠ `off` → `B3D.move({...})`(기물별 일반 이동 리듬). 끝나면 `done(info)`.
  - 모드 `off` → **기존 `playMoveAnim` 코드 경로 그대로**(0.27s/0.42s, `sfx('move'/'capture')`, 카메라·VFX·새 사운드 없음).
  - 캐슬링 룩·앙파상 룩 처리 기존 유지.
- 타임라인은 **단일 `tween(total, k => ...)` 안에서 경과 ms로 단계 판정**(프레임률 독립, 체인 setTimeout 금지). `mode` 배율: `normal ×1.00`, `fast ×0.55`(히트스톱 ×0.5, 총 340~520ms), `off` = 레거시. `B3D.state = {active, kind, piece, phase, elapsed, total, mode}`.
- 카메라·VFX·사운드·히트스톱·화면 흔들림은 모두 `B3D`가 담당. `G.busy`는 기존처럼 `playMoveAnim` 완료(`done`)까지 `true`.
- 6세 안전: **유혈·상처·참수·비명·공포 표현 0**. 파편은 금색/흰색/진영색 스파크와 별가루만. 피격자는 살짝 튕겨 회전하며 `scale 1→0.08`로 '팝'하고 별가루가 퍼진다(기존 축소 연출의 업그레이드).

### 5-2. 공통 페이즈 (capture · normal 기준)
| 구간 | 길이(ms) | 내용 |
|---|---|---|
| A. 카메라 인 | 0 → 160 | 공격 카메라 이즈인 + 공격자 **준비 동작**(W) 0→W |
| B. 돌진/공격 | W → W+S | 공격자가 피격자 쪽 접촉점(피격 칸 중심에서 공격 방향 −0.28 지점)으로 이동. 이동 시작 시 `dash` 계열 효과음, 트레일 스파크 |
| C. 임팩트 | I = W+S, 히트스톱 **H** | 공격자 접촉점 고정(살짝 납작 0.94)·피격자 흔들림(±0.045, 감쇠)·`impactLight` 점등·스파크 14~24·먼지 링·별 팝 예약·`hit` 사운드·카메라 미세 흔들림(0.03, 110ms) |
| D. 피격자 발사 | I+H → I+H+L | 피격자: 공격 방향으로 **1.15 단위**(포·왕은 1.35) 날아가며 포물선 y 피크 0.55, 회전 rx 2.4·ry 1.6, `scale 1→0.08`(ease-in), 70% 지점에서 별 8개 팝 + `pop` 사운드, 끝에서 씬·`GRID`에서 제거(이미 `GRID`는 비움) |
| E. 공격자 착지 | I+H → I+H+R | 공격자가 접촉점 → 목적 칸 중심으로 이동(포물선 0.30 또는 내려찍기), 착지 순간 납작 0.92→1(80ms)·작은 먼지 링·`place`/`slam` 나무 소리 |
| F. 카메라 복귀 | 착지−20 → +180 | 저장한 `view`로 이즈아웃 복원. 총 길이 = `max(착지+80, 카메라 복귀 끝)` |

### 5-3. 체스 6종 고유 공격 모션 (ms · normal)
| 기물 | 모션 이름 | W | S | I | H | L | R | 총(≈) | 동작 정본 |
|---|---|---|---|---|---|---|---|---|---|
| 폰 `p` | **짧은 찌르기** | 60 | 110 | 170 | 50 | 240 | 180 | **640** | 앞으로 18° 기울여 낮게 찌르기, 0.06 솟음 |
| 기사 `n` | **포물선 점프 스탬프** | 90 | 200 | 290 | 70 | 260 | 200 | **820** | 웅크림(0.86)→높이 0.95 포물선 점프 + 앞돌기 회전(rx 2π) → 아래로 찍기 |
| 비숍 `b` | **대각선 회전 베기** | 80 | 150 | 230 | 60 | 260 | 190 | **780** | 0.10 부상 + 대각선 활공, 몸통 ry 2π 회전 + 빛나는 궤적 |
| 룩 `r` | **정면 들이받기** | 110 | 140 | 250 | 80 | 250 | 200 | **800** | 0.18 뒤로 당겨 웅크림 → 직선 램, 12° 앞기울기, 뒤에 먼지 2개, 히트스톱 80(카메라 흔들림 0.05) |
| 여왕 `q` | **빛줄기 돌진** | 100 | 170 | 270 | 70 | 280 | 210 | **850** | 0.25 부상하며 광채(`impactLight` 0.6 예열) → 0.12 아치 활공, 잔상 트레일 |
| 왕 `k` | **왕관 내려찍기** | 130 | 130 | 260 | 90 | 280 | 220 | **900** | 0.40 솟아 왕관 반짝 → 피격 칸 위(0.7)에서 수직 내려찍기, 임팩트 조명 3.0 |

### 5-4. 장기 7종 고유 공격 모션 (ms · normal)
| 기물 | 모션 이름 | W | S | I | H | L | R | 총(≈) | 동작 정본 |
|---|---|---|---|---|---|---|---|---|---|
| 졸/병 `z` | **전진 태클** | 50 | 100 | 150 | 50 | 230 | 170 | **600** | 낮게 8° 기울여 밀고 들어가기 |
| 사 `g` | **방패 밀쳐내기** | 70 | 120 | 190 | 60 | 240 | 180 | **710** | 방패 메달을 앞세워 밀침, 피격자 **1.35** 밀려남 |
| 상 `e` | **'田'자 대형 쿵 찍기** | 110 | 200 | 310 | 85 | 260 | 210 | **850** | 0.20 부상·웅크림 → 높이 0.85 큰 포물선 → 납작하게 쿵 찍기(충격 링), 피격자 위로 튕김 |
| 마 `m` | **'日'자 도약 내려찍기** | 80 | 180 | 260 | 70 | 260 | 200 | **790** | '日'자 꺾인 2구간 경로(가로 1칸 → 대각 착지), 높이 0.75, 착지 시 내려찍기 |
| 포 `p` | **포물선 포탄 발사 + 착탄** | 120 | 200 | 320 | 60 | 280 | 160 | **860** | 포신 예열·뒤로 기울기 → **포탄 메시**(r 0.11, 주황)가 높이 0.9 포물선으로 날아가 피격 칸 착탄(폭발 링·스파크 24·조명 3.2·`boom`), 공격자는 반동 0.12 후 제자리 복귀 |
| 차 `r` | **고속 돌진** | 80 | 150 | 230 | 75 | 250 | 200 | **780** | 바퀴 흔들기 준비(ry ±0.1) → 빠른 직선 돌진, 잔상 트레일 3 |
| 왕/궁 `k` | **강렬한 파동** | 120 | 150 | 270 | 80 | 300 | 200 | **890** | 0.30 부상·광채 → 직선 0.6 전진하며 **확장 충격파 링**(r 0.2→1.4, 180ms) 발사 → 링이 피격자에 닿으면 임팩트, 피격자 위로 크게 날아감(1.35) |

- 피격자 반응은 모든 기물 공통 규칙(D). 포탄·왕 파동은 "피격 칸에 도착한 순간"이 I.
- **일반 이동**(비-잡기) 리듬(normal): 체스 `p` 220(0.10 hop)·`n` 320(높이 0.55, ry 2π)·`b` 240(0.10)·`r` 240(낮게)·`q` 260(0.08)·`k` 240 / 장기 `z` 200·`g` 210·`e` 280(이단 hop)·`m` 300(0.45 호)·`p` 260·`r` 240·`k` 230. fast = ×0.65. 착지 시 작은 먼지·`place`/`hop` 소리(off 모드 제외).
- 캐슬링 룩: 룩 슬라이드 300ms + 먼지. 승급: 별가루 기둥 + `scale 0.25→1` 바운스 320ms + `pop`/`star` 소리.

### 5-5. VFX 풀 (정본)
| 이펙트 | 구현 | 수명 | 비고 |
|---|---|---|---|
| 스파크 | `THREE.Points` 48정점(위치·색·크기), `PointsMaterial`(map=절차 glow 64², vertexColors, additive, depthWrite false, size 0.16, sizeAttenuation true) | 380ms | 임팩트 14~24개, 중력 −4.5, 색 금 `#FFD86B`·흰 `#FFF6DC`·진영 포인트 |
| 먼지 링 | `RingGeometry(0.15, 0.30, 32)` 수평, additive 크림색 | 320ms | `scale 1→2.6`, `opacity 0.55→0`. 임팩트용·착지용 각 1개(풀 2) |
| 별 팝 | `PlaneGeometry(0.22)` 8장, 별 모양 64² 캔버스(금색 5각 별), additive, 빌보드 | 300ms | 피격자 발사 70% 지점 방사형 비산 |
| 트레일 | 스파크 풀의 소형 입자(18ms 간격 1개, 수명 200ms) | — | 돌진 중 공격자 위치 |
| 포탄 | 구 메시 1개(r 0.11, `MeshBasicMaterial` 0xFFB347, toneMapped false) + 꼬리 스파크 | 비행 200ms | 포 전용 |
| 충격파 | 먼지 링과 같은 지오메트리 재사용(큰 스케일) | 180ms | 왕/궁 전용 |
| 임팩트 조명 | `impactLight` PointLight(0xffe6a8, 0, 3.2, 2) | 160ms | 2.6~3.2 → 0 |
| 카메라 흔들림 | `view.target`·`cam.position`에 감쇠 사인 오프셋(최대 0.05) | 110ms | 이징 外, 복귀 시 원값 |

모든 이펙트는 유휴 시 `visible=false`. `B3D.reset()`이 활성 입자·메시·조명·흔들림을 0으로 되돌린다(테스트가 확인).

### 5-6. WebAudio 합성 효과음 (파일 0 · `data.sound` 존중)
`tone()` 옆에 `noise(dur, {f0, f1, type:'lowpass'|'bandpass'|'highpass', q, gain, delay})` 헬퍼 추가(0.4s 백색 잡음 AudioBuffer 1회 생성 → `BiquadFilter` 주파수 스윕 → 게인 엔벨로프). 새 `SFX` 키:

| 키 | 소리 | 합성 |
|---|---|---|
| `place` | 나무 말 놓는 소리 | noise lowpass 900→400Hz 60ms 0.10 + tone 180→120 80ms triangle 0.10 |
| `hop` | 짧은 튀기 | tone 300→480 70ms sine 0.07 |
| `dash` | 돌진 바람 | noise bandpass 400→1800Hz 180ms 0.12 |
| `slam` | 무거운 쿵 | tone 90→45 220ms sine 0.18 + noise lowpass 300Hz 160ms 0.12 |
| `slash` | 회전 베기 | noise bandpass 2500→800 130ms 0.09 + tone 1200→600 80ms triangle 0.07 |
| `boom` | 포탄 | tone 110→38 350ms sine 0.20 + noise lowpass 500→120Hz 300ms 0.15 |
| `hit` | 타격 | tone 220→80 90ms square 0.09 + noise 60ms 0.08 |
| `pop` | 별가루 팝 | tone 900→1600 90ms sine 0.08 + tone 1320 60ms sine 0.05 (delay 0.06) |
| `thump` | 발사·충격파 | tone 140→60 160ms triangle 0.12 |

기존 `capture`·`move`·`check`·`select`는 `off` 모드·2D용으로 유지. 피크 게인 ≤ 0.22, 지속 고음 금지(6세 귀 보호).

### 5-7. 모션 모드 (`#bMotion` · 저장 `motion`)
- 값: `'normal'`(기본) · `'fast'` · `'off'`. `loadData`가 셋 외의 값은 `'normal'`로 정리.
- 버튼 라벨: `⚡ 기본` / `⚡ 빠름` / `⚡ 끔`(44px 이상 칩, `aria-label="공격 모션: 기본|빠름|끔"`). 누를 때마다 순환 + 토스트(`⚡ 공격 모션: 빠름 — 톡톡 빨라요!` 등) + 저장.
- `fast`: 모든 타임라인·카메라·히트스톱 ×0.55(히트스톱 0.5), 일반 이동 ×0.65. 총 잡기 340~520ms.
- `off`: 레거시 `playMoveAnim` 그대로(0.27/0.42s, 카메라·VFX·새 사운드 0, `sfx('move'/'capture')`만).
- 수업·CPU·2P 모두 적용(수업에서도 잡기 연출이 보인다).

---

## 6. 2D 폴백 렌더러 `R2D` + 3D↔2D 토글 (신규 · 정본)

### 6-1. 트리거
- **자동 폴백**: 부팅 시 3D 초기화를 `init3D()`로 감싸고 `new THREE.WebGLRenderer(...)`가 throw하거나 `getContext()`가 없으면 → `viewMode='2d'` 강제, 3D 씬/판/기물 생성 생략, `#c2d` 표시, 로비는 그대로, `#hView`는 `🗺️ 2D` 표시 + 3D 전환 시도 시 토스트 `이 기기는 3D를 켤 수 없어 2D로 보여 줘요`. **콘솔·페이지 에러 0**으로 부팅 완료되어야 한다.
- **수동 토글**: 로비 상단 `#hView` 칩(`🧊 3D` ↔ `🗺️ 2D`, `#hSound` 옆, 최소 44px). 누르면 `data.viewMode` 토글·저장·토스트, 현재 화면 재렌더(로비에서는 즉시, 게임 중이면 그 자리에서 전환 — `setView(mode)`가 두 렌더러를 오가며 `rebuildView`+`renderNow`). 2D에서 3D로 켤 때 WebGL이 없으면 토스트 후 2D 유지. `#bCam`은 2D에서 숨김.
- 기본 `viewMode = '3d'`.

### 6-2. 그리기 (`#c2d`, Canvas2D, devicePixelRatio ≤ 2)
- 안전 영역: `hudReserve()`의 top/bot과 좌우 12px 안에 판을 최대 크기로 맞춤(종횡비 유지, 가운데). `flip`이면 `ctx`를 판 중심으로 180° 회전.
- 보드: 오프스크린 캔버스에 1회 캐시 — 체스 1024²(밝음 `#EFDCB8`/어둠 `#7E4F2B` 8×8 + 금 테두리 + 좌표), 장기 1024×1133(목재 `#C99055` + 격자 9×10 + 궁성 대각선 + 楚河漢界 + 對).
- 표식: 마지막 수(파란 반투명 사각), 선택 링(금색), 이동 점(금색 원)/잡기 표시(빨간 링), 힌트(초록 링+화살표) — 기존 `OV` 상태를 그대로 읽어 그린다.
- 기물: 기존 webp 26장을 `<img>`로 미리 받아 `drawImage`(칸의 0.84배, 가운데). 로드 전·실패 시 글자 폴백(체스 `♔♕♖♗♘♙/♚♛♜♝♞♟`, 장기 `JCH` 한자 + 진영색 원). 빌보드 아님 — 2D 판.
- 애니메이션(2D 단순): 일반 이동 180ms 선형 슬라이드, 잡기 200ms 슬라이드 + 피격자 160ms 페이드아웃(✦ 반짝 1회). 카메라·VFX·새 사운드 없음(`sfx('move'/'capture')`만, `data.sound` 존중).
- 피킹: `screenToCell` 2D 경로 — 같은 변환의 역행렬로 칸 계산(최소 44px 스냅 동일), `cellScreen`도 2D 투영. 포인터 핸들러(`pointerdown/move/up`, `wheel`은 무시, `flip`는 180° 회전 상태 유지)를 `#c2d`에도 연결.
- 렌더 루프: 2D에서는 `frame`이 3D `renderer.render` 대신 `R2D.draw()` 호출(또는 필요 시만 rAF). `metrics()`는 2D에서 `{calls:0, triangles:0, fit:fitStats, view:'2d', motion}` 반환(throw 금지). `billboardPieces`·`updatePedestals`·아이콘/로비/수업/HUD/저장/`verifyLessons`/`janggiEngine` 등 기존 핸들은 2D에서도 모두 동작.
- 2D 모드는 **로비 기물 webp 26장을 그대로 재사용**하므로 새 자산 0.

---

## 7. 저장 스키마 · 기존 기능 보존

### 7-1. 저장 (`shBoardBattle_v2` — 키·기존 필드 의미 변경 금지)
- `defaultData()`에 추가: `motion: 'normal'`, `camPreset: 'quarter'`, `viewMode: '3d'`.
- `loadData()`에서 허용 값만 채택, 없으면 기본값(`motion ∈ {normal,fast,off}`, `camPreset ∈ {quarter,duel}`, `viewMode ∈ {3d,2d}`). 기존 `coins`·`wins`·`sound`·`stars`·`save` 로드·저장 로직 그대로.
- 옛 저장 JSON(새 필드 없음)으로 새로고침해도 진도·코인·별·이어하기가 그대로여야 한다.

### 7-2. 100% 보존 체크리스트
- [ ] 체스·장기 엔진·AI·수업 54개(89단계) 값·동작 무변경 (`verifyLessons()` errors `[]`)
- [ ] 한국 장기 象 用자 행마·강 건너기, 궁성 대각선·빅장·포의 다리 — `tools/test-task001.py` exit 0
- [ ] 로비: 2.5D 아크릴 스탠드 기물 14종(`<img class="pc">`)·`[data-act]` 8버튼·진도/별/코인·소리·설치 버튼·`#hView` 추가 외 DOM 구조 동일, 1024×768 한 화면
- [ ] 배우기·CPU 3단계·2P·무르기·힌트·시점 돌리기·이어하기 저장·결과/보상·코인·별
- [ ] `__shBoardBattleV2` 기존 getter/method 전부 유지(이름·반환형). `pieceFacing`은 3D 의미로 확장(§10)
- [ ] `sw.js` 오프라인 5대 규칙(S1·S2·S3a·S3b·3초 타임아웃·redirect 래핑) 유지, `CACHE_NAME`만 v3-0
- [ ] 외부 요청 0(CDN·폰트·이미지 URL 0) — 헤드리스에서 요청 URL 전부 same-origin 확인
- [ ] `assets/pieces/*.webp` 26장 바이트 무변경 · `three.min.js` 무변경

---

## 8. `window.__shBoardBattleV2` 확장 (정본 이름)

기존 항목 전부 유지 + 아래 추가(이름 고정):

```js
appVersion: '3-0',
get viewMode() { return R2D.active ? '2d' : '3d'; },
get camPreset() { return view.preset; },              // 'quarter' | 'duel'
get motionMode() { return data.motion; },             // 'normal' | 'fast' | 'off'
setView(mode),                                        // '3d' | '2d' → {mode, ok, reason?}
setCamPreset(p),                                      // 'quarter' | 'duel' → {preset, rad, pol}
motion: {
  get mode(), setMode(m), cycleMode(),                // → 새 모드 문자열
  get state(),                                        // {active, kind, piece, phase, elapsed, total, mode}
  get stats(),                                        // {particles, ringVisible, starsVisible, light, demoActive}
  demo(game, type)                                    // 임시 공격자/피격자로 capture 타임라인 1회 재생(상태 무변경) → {total, attacker, victim}
},
battle3d: {
  info()   // [{game, side, type, tris, minY, maxY, height, radius, flat:false}] × 26
  board()  // {slabs, gridBars, topCalls, pickY, top}
},
pieceFacing()  // 3D: [{key, root, rootVisible, yaw, facingDot}] — facingDot = 기물 정면 · 상대 진영 방향 (모두 ≥ 0.99)
```

- `metrics()` 반환에 `viewMode`, `motionMode`, `battle: B3D.stats` 필드 추가(기존 `calls`·`triangles`·`geometries`·`textures`·`fit`·`pieces`·`outputEncoding`·`toneMapping` 유지). 2D에서는 `calls: 0, triangles: 0`.
- `demo(game, type)`: 실제 `G.st`/`GRID`를 건드리지 않고 **임시 그룹**에 공격자(그 타입)·피격자(반대 진영 같은 타입 또는 폰)를 판 중앙 빈 칸에 띄워 `B3D.capture` 타임라인만 재생, 끝나면 제거. 스크린샷 촬영용. 재생 중 `motion.state.active === true`, `demoActive === true`.
- `tapCell(r,c)`·`cellScreen(r,c)`은 2D에서도 동작.

---

## 9. 검증 (필수 — CLAUDE.md §5 절차, REPORT.md에 실측값)

실행 명령 예(저장소 밖 `_verify` 폴더에 스크린샷·결과 저장):
```
node --check sw.js
python -I tools/test-task004.py . ../_verify/sh-board-battle-task004/out
CHROME_PATH=… python -I tools/test-task001.py . ../_verify/sh-board-battle-task004/t001   # 회귀
```

### 9-1. 정적 확인
- [ ] `node --check sw.js`, `CACHE_NAME === 'sh-board-battle-v3-0'`, `PRECACHE` 33항목 유지, `sw.js` diff가 `CACHE_NAME` 한 줄뿐
- [ ] `index.html`에 `<meta name="app-version" content="3-0">`, `#bMotion`·`#bCam`·`#hView`·`#c2d` 존재, 외부 `http://`·`https://` 스크립트/링크/폰트 0
- [ ] 3D 모드에서 기물이 `PlaneGeometry` 빌보드가 아님: `battle3d.info()` 26종 모두 `flat:false`, `height ≥ 0.22`(장기)·`≥ 0.56`(체스), `tris` 예산 이하
- [ ] 보호 파일 `git diff --name-only` 0건 (`assets/`·`three.min.js`·`manifest`·`tools/test-task001.py` 등)

### 9-2. Playwright 실측 (폰 390×844 · 태블릿 1024×768 · 1280×800)
- [ ] 전 시나리오 `console.error`·`pageerror` **0건**, 모든 요청 same-origin
- [ ] **시작 화면(3D)**: 체스 2P 시작·장기 2P 시작 — 스크린샷 직접 확인(기물이 입체로 서 있고 종이 평면 0, 원판 받침대 0). `battle3d.info()`·`pieceFacing().facingDot ≥ 0.99` 전부
- [ ] **기물 갤러리**: `focusCell`로 각 타입 확대 스크린샷 13장(체스 6·장기 7 — 초/한 둘 다 구분 확인)
- [ ] **드로우콜·삼각형**: 체스 시작·장기 시작·공격 중 `metrics()` — `calls ≤ 95`, `triangles ≤ 170,000`, 기물 지오메트리 26벌. 기준값(구현 전 측정)과 비교 표
- [ ] **실제 잡기 — 체스(2P)**: `1. e2→e4`(r6c4→r4c4) · `d7→d5`(r1c3→r3c3) · `e4xd5`(r4c4→r3c3) 탭 5번. `motion.state` 폴링으로 `phase`가 `windup→strike→impact→launch→settle` 순서 관찰, 총 시간 600~950ms(normal), 종료 후 `busy=false`, `pieces` 31개, 피격자 `GRID`·씬 제거, `stats` 전부 0, `view`(az/pol/rad/target) 공격 전과 동일(허용 오차 1e-3), 타격 프레임 스크린샷(`impact` 진입 직후)
- [ ] **실제 잡기 — 장기(2P)**: `楚卒 (3,0)→(4,0)` · `漢卒 (6,0)→(5,0)` · `楚卒 (4,0)→(5,0)` 잡기. 위와 동일 확인 + 총 시간 600~900ms
- [ ] **13종 고유 모션**: `motion.demo(game, type)`로 체스 6 + 장기 7 = 13회 재생 — 각 `total`이 §5-3/5-4 표 ±10% 안, `phase` 순서, 종료 후 `stats` 0·`demoActive=false`·씬에 임시 기물 잔여 0. 각 모션 **임팩트 프레임 스크린샷 13장** 직접 확인(동작이 이름과 맞는지: 예 포는 포탄이 날아가 착탄, 마는 꺾인 도약, 왕은 내려찍기)
- [ ] **모션 모드**: `#bMotion` 3회 클릭 순환 `normal→fast→off→normal`, 라벨·토스트·저장(`motion` 필드) 확인, 새로고침 후 유지. 같은 `demo('chess','n')` 총 시간 `fast ≤ 0.60 × normal`; `off`에서는 새 잡기(위 체스 시나리오)가 레거시(≤ 500ms, 카메라 `view` 변동 0, VFX 0, `sfx`는 capture만 — `B3D.stats.legacyCalls`로 확인 가능하게 기록)
- [ ] **카메라**: `#bCam`으로 `quarter↔duel` — 각각 `fit.inside === true` (390×844·1024×768·1280×800 6회), 라벨·저장 확인. 2P `#bFlip` 뒤에도 fit inside
- [ ] **피킹 정확도**: `cellScreen(r,c)`를 폰 390×844에서 탭 → `selected`/이동 결과가 그 칸과 일치 — 체스 64칸·장기 90칸 전수(또는 대표 30칸, 기물 있는 칸·빈 칸·기물 꼭대기 3px 위(높은 기물) 포함) ≥ 99%. 기물 머리 부분(왕 높이 상단)을 탭해도 그 기물 칸이 선택됨. 최소 터치 보정: 칸 중심에서 20px 떨어진 탭도 그 칸으로 스냅
- [ ] **2D 자동 폴백**: `add_init_script`로 `HTMLCanvasElement.prototype.getContext`가 `webgl/webgl2/experimental-webgl`이면 `null` 반환 → 앱이 에러 0으로 로비 열림, `viewMode==='2d'`, `#c2d` 표시, `#hView` `🗺️ 2D`. 체스 2P·장기 2P 진입 → 기물 webp 그려짐(스크린샷), 위 체스·장기 잡기 시나리오 동작(간단 슬라이드+페이드), 무르기·힌트·flip·수업 풀이·`verifyLessons`·CPU 1수 동작, `metrics()` throw 없음
- [ ] **2D↔3D 토글**: WebGL 되는 환경에서 `#hView` 클릭 → 2D → 3D 복귀, 같은 판 상태 유지(기물 수·차례·historyLen 동일), 저장 `viewMode` 유지
- [ ] **수업·CPU 회귀**: 체스·장기 수업 각 1개 풀이(`solved`), CPU 쉬움 1수 응수, 저장/이어하기, `tools/test-task001.py` exit 0(콘솔·페이지 에러 0, `offlineReload` true)
- [ ] **저장 보존**: `shBoardBattle_v2`에 coins 137·wins 4·stars 2개 심고 새로고침 → 그대로 + 새 필드 기본값(`normal`/`quarter`/`3d`)
- [ ] **오프라인**: 로컬 하위 경로 `/sh-board-battle/` 서버 → SW `activated`, 캐시 `['sh-board-battle-v3-0']` 33항목 → 오프라인 새로고침 → 로비 정상 → 체스 2P 진입 → 3D 기물·공격 모션 재생(오프라인에서 절차적 텍스처·기하 정상), 에러 0. `?test=1` 오프라인도 통과
- [ ] **성능 참고치**: 공격 중 120프레임 평균 프레임 간격(헤드리스 Chromium) 기록 — 22ms 이하 목표. 실기기(갤럭시 탭) 미확인으로 REPORT에 명시
- [ ] **스크린샷 직접 확인 목록**(저장소 밖, REPORT에 경로): 로비(회귀) · 체스 시작 3D · 장기 시작 3D · 기물 갤러리 13장 · 임팩트 13장 · 2P flip · 마주보기 프리셋 · 2D 체스·장기 · 오프라인 3D

### 9-3. REPORT.md · PROPOSALS.md (CLAUDE.md §3 형식)
- 요약 3~5줄 / TASK 004 번호 항목별 대응표 / 검증 표(실측값: calls·triangles·타임라인 ms·fit NDC·에러 0·기물 tris) / 변경 파일·커밋 해시 / 스크린샷 경로 / 미확인·한계(실기기 60fps 미확인 등) / 한 실장이 할 일
- `PROPOSALS.md` 갱신(예: 체스 프로모션 선택 UI, 공격 모션 커스터마이즈, 팀별 승리 세리머니, 로비 3D 쇼케이스 등)

---

## 10. 금지 사항 (추가)
- 위 §2-3 보호 파일 수정, 규칙 엔진·수업 데이터 값 변경, 로비 DOM/CSS 변경
- `main` push·force push·브랜치 삭제(자동워커가 `claude/task-<해시>` 브랜치만 올린다. 커밋 메시지 `TASK 004: …`)
- 외부 CDN·웹폰트·외부 이미지·신규 바이너리 자산 추가
- 기물을 평면·납작 원판·단순 상자로 퇴화, 기존 webp 스탠드를 3D 모드에 남기기
- 유혈·참수·공포 표현, 과도한 고음·큰 소리
- 검증용 대용량 파일·스크린샷 커밋(단 `tools/test-task004.py`는 허용)
- 3D 애니메이션 때문에 `G.busy` 해제를 테스트가 기다리지 못하게 만드는 무한/장시간 대기(총 잡기 ≤ 950ms normal)

---

## 11. 한눈에 보는 완료 정의 (Definition of Done)

1. 체스 6종·장기 7종×2진영이 **진짜 입체 3D 기물**(병합 지오메트리 26벌, 기물당 1 드로우콜)로 서 있고, 종이 빌보드·원판 받침대는 3D 모드에서 0개다.
2. 잡는 수마다 기물 고유 공격 모션 13종이 §5 타임라인대로 재생되고, 피격자는 날아가 별가루로 팝하며, 카메라가 줌인 후 정확히 복귀한다. `기본/빠름/끔` 토글이 저장된다.
3. Web Audio 새 효과음 9종, VFX 풀, 히트스톱, 임팩트 조명이 동작하고 유휴 시 전부 0이다.
4. 3D↔2D 토글과 WebGL 미지원 자동 2D 폴백이 동작한다.
5. 드로우콜 ≤ 95 · 삼각형 ≤ 170k · 콘솔·페이지 에러 0 · 세 뷰포트 fit.inside · 오프라인 3D 플레이 통과 · `tools/test-task001.py` exit 0 · 수업 54/89 errors `[]` · 저장 보존.
6. `sw.js` `sh-board-battle-v3-0`, `README.md`·`REPORT.md`·`PROPOSALS.md`·`tools/test-task004.py` 완료.

---

## 부록 A — 결정이 필요하면 `PROPOSALS.md`에만 (구현은 정본대로)

- 기물 색·장식의 미세 조정(예: 흑 진영을 순흑 대신 짙은 남보라로 할지)은 정본 색값 범위 안에서 클로드 재량.
- 체스 타일 좌표 문자(abcdefgh)를 스트립 텍스처로 할지 UV 조정으로 할지(§3-4)는 클로드 재량.
- 궁성 대각선 강조·강 테두리 두께 등은 시각 검수 후 REPORT 기록.
- 이번 범위 밖 아이디어(로비 3D 미리보기, 기물 커스터마이즈, 승리 세리머니 등)는 `PROPOSALS.md`에만.
