# TASK.md — TASK 005. 3D 기물 위 영웅 캐릭터 아크릴 스탠드 교체 (`sh-board-battle-v3-1`)

> **한 실장 작성·확정 (2026-12-26 17:34 KST)** — `banotame-ai/sh-board-battle` `main`의 `TASK.md`로 커밋·푸시했다. 기존 `TASK.md`(TASK 004, v3-0)는 **`TASK-004-done.md`로 보존**했다(`TASK-002-done.md`·`TASK-003-done.md`·`TASK-prev-v2.md`는 그대로).
> **발주**: 한 실장(Pickle) · **대상**: `banotame-ai/sh-board-battle` (GitHub Pages `https://banotame-ai.github.io/sh-board-battle/`) · **검수**: 한 실장
> **기준 상태**: TASK 004 머지 후 `main` — **`cd2e25c` · `sw.js` `CACHE_NAME = 'sh-board-battle-v3-0'` · `PRECACHE` 33항목 · `index.html` 5,229줄 / 305,623 B · `three.min.js` r128 로컬 번들 603,445 B · 기물 webp 26장 1,094,126 B · 수업 54개(89단계)**
> `CLAUDE.md`의 규칙(특히 §2 Git — `main` checkout/merge/push 금지, §6 금지 사항)은 그대로 유효하다. **단, 이 문서의 드로우콜 예산(§8)은 `CLAUDE.md` §4의 "드로우콜 100 이하"를 이번 작업 한정으로 대체한다**(이유는 §8). 둘이 다르면 **이 문서가 우선**한다.
> 이 문서의 **수치·치수·UV 규칙·타임라인·예산·테스트 훅 이름·id는 정본(fixed spec)**이다. 임의로 바꾸지 말고, 더 좋은 생각은 `PROPOSALS.md`에만 적어라.

---

## 왜 — 창한님(보스) 지시 (2026-12-26 17:12 KST)

> "영웅 보드게임에서 3D 말 위 영웅 캐릭터 교체하는 거지. 진행해 버려."

(한 실장 질문: "v3-0에서 체스·장기 기물이 클래식 3D 말로 바뀌었어요. 앞으로 어떻게 할까요?" → 보스 선택: **"3D 입체 기물 위에 귀여운 영웅 캐릭터 피규어로 교체"**)

요구를 네 줄로:
1. **v3-0의 입체 기물은 받침이 되고, 그 위에 기존 영웅 캐릭터가 선다.** 체스는 상아·흑요석+금테 받침, 장기는 팔각 옻칠 원목+한자 각인 받침 → 그 위에 **고해상도 양면 입체 영웅 아크릴 스탠드**(테두리 베벨·하이라이트·그림자).
2. **조잡한 도형 금지** (`/workspace/work/GAME-STANDARDS.md` §1): 동그라미·네모·구·박스 조합으로 캐릭터를 만들지 않는다. 캐릭터는 **기존 고화질 영웅 일러스트 26장(`assets/pieces/*.webp`)을 그대로** 쓴다. 배지·한자는 정돈된 엠블럼이되 캐릭터 대용으로 쓰지 않는다.
3. **가독성**: 멀리 있는 줄·가까운 줄 어느 쪽에서도 **아군/적군 색상 링**과 **체스 기물 배지 / 장기 한자 각인**이 보인다.
4. **기존 전부 유지**: 13종 공격 모션·VFX·Web Audio·모션 토글(기본/빠름/끔)·카메라 프리셋·3D↔2D 토글·2D 폴백·오프라인 100%·저장(`shBoardBattle_v2`)·규칙 엔진·수업 54개·CPU/2P·로비.

---

## 0. 발주 전 실측 (기준 `cd2e25c`) — 코드에서 전수 확인한 사실

### 0-A. 기존 2D 영웅 캐릭터 일러스트 자산 — **전수 확인 완료**

| 항목 | 실측 |
|---|---|
| 자산 | `assets/pieces/*.webp` **26장** — 체스 12(`chess_{w,b}_{p,n,b,r,q,k}`) + 장기 14(`janggi_{c,h}_{k,r,p,m,e,g,z}`) |
| 형식 | **384×384 RGBA WebP**(투명 배경 + 흰색 아크릴 다이컷 테두리). 합 1,094,126 B(29–60 KB/장) |
| 인라인·기타 캐릭터 자산 | **없음** — `index.html`에 `<svg>` 0개, `data:image` 0개. 캐릭터 `<img>`는 로비 DOM의 webp 14장뿐. 다른 png/jpg/svg 없음(`icon-*.png`·`apple-touch-icon.png`·`lobby-hero.jpg` 제외) |
| 화풍 | 밝은 카툰·애니메이션풍(백: 병사·기사·마법사·성탑·여왕·왕 / 흑: 오크·다크엘프 군단 / 초: 항우 군 / 한: 유방 군) — 6세 눈높이 통과, **추가 제작 불필요** |
| 실루엣 구조 | 26장 모두 **불투명 영역 1덩어리**(끊어진 섬 0) + 작은 구멍 0~6개(합 30개, 넓이 19~1,433 px²). 가장자리 1px 고리는 거의 흰색(평균 RGB 246,250,253) — 아크릴 컷면으로 그대로 쓸 수 있다 |
| 불투명 비율 | 24~52%(나머지 투명), 알파 ≥ 128 윤곽이 곧 다이컷 실루엣 |
| 중심 | 내용 중심 x ≈ 191.5±1 px(이미지 가운데). 아래 끝 371~375행, 위 끝 40~43행 |

**→ 결론: 고품질 영웅 일러스트 26장이 이미 있다. 새 일러스트 제작 없이(새 바이너리 자산 0개) 이번 발주를 진행한다.**

### 0-B. v3-0 3D 기물 구조와 13종 공격 모션 연동 지점 (`index.html`, 기준 `cd2e25c`)

| 지점 | 지금 코드 | v3-1에서 |
|---|---|---|
| 기물 1개 | `makePieceObj(game,t,side)`(1620행) = `Group` + `body` Mesh(공유 병합 지오메트리 `chessGeo`/`janggiGeo` 26벌) + 투명 프록시 원기둥 | `Group` + **`base`(입체 받침) Mesh** + **`hero`(영웅 아크릴 스탠드) Mesh** + 프록시. 기존 `userData` 키 그대로 + `base`,`hero` 추가 |
| 체스 조형 | `chessGeo`(1388행): `chBase`(1383행, 2단 라테 원판+금링+보석) + 타입별 라테 몸통(p 0.56 · n 0.88 · b 0.86 · r 0.74 · q 1.02 · k 1.12 높이, `CH_DIM` 1343행) | **공통 받침 1종**(§4-1): `chBase` + 짧은 기둥 + 무대 원판(topY 0.34) + 금테·팀링·배지 메달리온 2개·홈 |
| 장기 조형 | `janggiGeo`(1546행): 팔각 두께 패(Extrude, `JG_DIM` 1344행 R 0.31~0.36·th 0.14~0.20) + 상판 한자 아틀라스(`janggiAtlas` 1447행, 4×4 256² 타일) + 종류별 장식 | **팔각 받침 1종**(§4-2): R 0.40·th 0.22 + 금테 + 팀링 + **한자 메달리온 2개**(아틀라스 타일 0~13 수정) + 홈. 종류별 장식은 3D에서 뺀다(영웅이 종류를 나타냄) |
| 재질 | `pieceMatChess`(1477행, vertexColors, roughness .40, metalness .22) · `janggiMat`(1479행, map=한자 아틀라스 + vertexColors) | 받침: `pieceMatChess`(map=배지 아틀라스 추가) · `janggiMat`(아틀라스 수정) / 영웅: **별도 unlit `MeshBasicMaterial`**(키별 26개, `map`=webp, vertexColors, `toneMapped:false`) |
| 방향 | `pieceYaw`(1347행): 백·한=`π`, 흑·초=`0` (로컬 +Z = 상대 진영) | **그대로**(빌보드 안 함 — 진영 정렬) |
| 높이 | `pieceHeight`(1611행) = 병합 지오메트리 `max.y` | **받침+스탠드 전체 높이**(체스 1.06~1.15 · 장기 0.92~1.01) |
| 피킹 | `proxyGeo`(1613행): `CylinderGeometry(max(0.40, cell×0.44), h+0.18, 12)` · `screenToCell`(3578행) · `pieceScreenDist`(3574행, `userData.h`) | 프록시 높이·`userData.h`가 새 전체 높이를 쓴다. 나머지 로직 그대로 |
| 공격 모션 | `MOTION_SPEC`(3670행) · `B3D`(3699행) · `capture`(3873행) — `pose(obj,x,y,z,o)`(3856행)가 **Group의 position/quaternion/scale**을 직접 만진다 | **코드 변경 0** — `hero`가 Group의 자식이라 그대로 따라 움직인다. 타임라인 값·`scaleT`·VFX·카메라 그대로 |
| 데모·갤러리 | `B3D.runDemo`(4088행) · `focusCell` 핸들 | 그대로(임시 기물도 `makePieceObj`라 영웅 포함) |
| 보드 높이·피팅 | `BOARD.chess.top 1.45` · `BOARD.janggi.top 1.25`(1811행~) · `fitCamera`(1854행) | **값 그대로** — 새 기물 최고점(체스 1.154 · 장기 1.014)이 두 값 아래라 피팅·rad 변화 0 |
| 렌더 루프 | `frame`(3486행) → `billboardPieces()`(no-op) → `draw3D()` | 그대로(빌보드 없음) |
| 2D 폴백 | `R2D`(4126행) — webp 26장을 `drawImage` | **변경 0** |
| 핸들 | `window.__shBoardBattleV2`(5009행) · `battle3d`(5072행) · `metrics`(5096행) · `assets`(5108행) · `pieceFacing`(5112행) · `geoInfo`(5125행) | 기존 이름 전부 유지 + §7 새 훅 |

### 0-C. v3-0 기준값 (Chromium 1024×768 실측 — `metrics()`)

| 항목 | 체스 2P 시작 | 장기 2P 시작 |
|---|---|---|
| 드로우콜(그림자 포함) `calls` | **73** | **71** |
| 삼각형 `triangles` | **71,478** | **36,520** |
| `geometries` / `textures` | 33 / 8 | 59 / 11 |
| `fit` | ndc x [−0.94, 0.94] · y [−0.80, 0.83] · rad 12.14 · inside true | ndc x [−0.92, 0.92] · y [−0.82, 0.85] · rad 12.27 · inside true |
| `pieceFacing`(32개) | facingDot 최소 1.0 | 1.0 |
| 셀 폭 화면 px (`cellScreen` 인접 거리, 가까운 줄/먼 줄) | 폰 40/34 · 1024×768 100/68 · 1280×800 108/72 | 폰 41/36 · 1024×768 102/66 · 1280×800 108/69 |

---

## 0-1. 이번에 바뀌는 것 한눈에 (v3-0 → v3-1)

| 항목 | v3-0 (현재) | v3-1 (이번) |
|---|---|---|
| SW 캐시 | `sh-board-battle-v3-0` | **`sh-board-battle-v3-1`** (`PRECACHE` 33항목 그대로, 새 파일 0) |
| 앱 버전 표기 | meta `3-0` · 핸들 `appVersion '3-0'` | meta **`3-1`** · `appVersion: '3-1'` · `body[data-app-ver="3-1"]` · 로비 하단 문구 끝 `· v3.1` · README |
| 게임 기물 | 입체 체스 말(6종×2)·팔각 옻칠 말(7종×2) | **입체 받침 + 영웅 아크릴 스탠드** — 받침은 체스·장기 각 공통 1종(진영 색만 다름), 스탠드는 26벌(기존 webp 26장) |
| 체스 받침 | 타입별 라테 말(높이 0.56~1.12) | 공통 받침: `chBase` + 기둥 + 무대 원판 **topY 0.34** + 금테 + 팀링 + **기물 배지 메달리온 2개**(top 앞·뒤) + 스탠드 홈 |
| 장기 받침 | 종류별 팔각 패(R 0.31~0.36, th 0.14~0.20) + 종류별 장식 | 공통 팔각 받침 **R 0.40 · th 0.22** + 금테 + 팀링 + **한자 메달리온 2개**(r 0.168, \|cz\| 0.198) + 스탠드 홈 |
| 영웅 스탠드 | 없음(종이 빌보드는 v2.5 유산, 3D에서 미사용) | **알파 실루엣을 압출한 양면 아크릴 판**(두께 0.046·베벨 0.008·베이크 하이라이트·실루엣 그대로 그림자) 26벌 공유 지오메트리 |
| 가독성 | 한자 하나가 상판 전체 | 아군/적군 **팀 컬러 링**(체스 백 사파이어·흑 자수정 / 장기 초 청·한 홍) + **체스 6종 배지 아이콘** / **장기 한자 메달리온**(앞·뒤 양면, 어느 쪽에서 봐도 바르게·크게) |
| 드로우콜(그림자 포함) | 73 / 71 (공격 중 최대 86) | **≈137 / 135 (공격 중 최대 ≈150)** — 기물마다 `hero` 메시 1개(+메인 1·+그림자 1). 예산 §8 |
| 삼각형 | 71,478 / 36,520 | ≈110,000~145,000 — 예산 ≤ 165,000 (§8) |
| 텍스처 | 8 / 11 | +체스 배지 아틀라스 1장(1024²) → ≤ 16 |
| 유지(변경 0) | — | 13종 공격 모션 타임라인·VFX·Web Audio 9종·모션 토글·카메라 프리셋·피킹 로직·2D 폴백·3D↔2D·오프라인 5규칙·저장 키·규칙 엔진·수업 54·CPU/2P·로비 DOM·`__shBoardBattleV2` 기존 이름 |

---

## 1. 채택한 방식 — 왜 '실루엣 압출 양면 아크릴 스탠드'인가 (정본 — 다시 논의하지 말 것)

| 후보 | 장점 | 단점 | 결정 |
|---|---|---|---|
| **A. 입체 받침 + 알파 실루엣 압출 양면 아크릴 스탠드** | 기존 일러스트를 그대로 쓰면서 **진짜 아크릴 판 두께·베벨·하이라이트·실루엣 그림자**가 생긴다. 그림 색 100% 보존. 13종 모션이 Group 강체로 그대로 동작 | 알파 윤곽 추출(런타임 Canvas) + `ExtrudeGeometry` 필요, 기물마다 메시 1개 추가(드로우콜 +64) | **채택** |
| B. 카메라를 향하는 빌보드 평면(v2.5 방식) | 구현 쉬움 | v3-0에서 보스가 "종이처럼 볼품없다"고 한 그 방식. 두께·베벨·측면 없음. `spin` 모션과 충돌 | 기각 |
| C. 3D 피규어 모델링(구·박스 조합 또는 26종 모델 파일) | 진짜 입체 | 조합 도형은 GAME-STANDARDS §1 위반, 3D 모델 26종은 만들 수 없음(외부 자산·용량) | 기각 |
| D. 일러스트를 lit `MeshStandardMaterial`로 받침과 한 메시에 | 드로우콜 v3-0와 동일 | 세로 판이 키 라이트와 각도가 어긋나 어둡고 칙칙해짐(승인 색 손상), ACES로 색 틀어짐 | 기각 |

**한 줄:** 받침 = 진짜 3D(lit). 영웅 = 승인 일러스트를 알파 실루엣대로 잘라 두께·베벨을 준 **아크릴 판(unlit)**. 둘은 같은 기물 `Group`의 자식이라 이동·공격·회전이 그대로 따라온다.

---

## 2. 파일 구조 · 보호 파일

### 2-1. 변경·신규 파일 (이 목록 외는 건드리지 않는다)

| 파일 | 변경 내용 |
|---|---|
| `index.html` | **주 변경 대상** (§2-2, §3~§7) |
| `sw.js` | **`CACHE_NAME` 한 줄만**: `'sh-board-battle-v3-0'` → `'sh-board-battle-v3-1'`. `PRECACHE` 33항목·로직 그대로. `node --check sw.js` 통과 |
| `README.md` | 버전 3-1·캐시 이름·기능 설명(영웅 아크릴 스탠드·배지·한자 메달리온) 갱신 |
| `REPORT.md` · `PROPOSALS.md` | CLAUDE.md §3 형식으로 새로 작성 |
| `tools/test-task005.py` | **신규 허용**(이 파일 1개만). 이번 TASK Playwright E2E 검증 스크립트. 스크린샷·결과 JSON은 저장소 밖 |

### 2-2. `index.html` 수정 위치 (줄 번호는 기준 `cd2e25c`)

| 위치(기준 줄) | 작업 |
|---|---|
| 7행 `<meta name="app-version" content="3-0">` | `content="3-1"` |
| 1135~1325행 (`2.5 2.5D 일러스트 …` ~ `preloadPieceAssets()` 1325행) | 그대로 둔다(v2.5 유산·롤백 대비). `ensurePieceTex`(1153행) 콜백에 **영웅 지오메트리 빌드 훅** 추가 |
| 1328~1660행 (`3.5 기물 3D 조형` ~ `pieceGeoInfo`) | **v3-1 섹션으로 교체·추가**: §3 영웅 스탠드(윤곽 추출·압출·UV·베이크 음영), §4 받침(체스·장기)·아틀라스(배지·한자)·메달리온, `makePieceObj`(1620행) 개편, `pieceHeight`(1611행)·`proxyGeo`(1613행)·`pieceGeoInfo`(1636행) 갱신 |
| 1811~1830행 `BOARD` | 값 변경 없음(확장 필드만 허용). `top` 1.45 / 1.25 그대로 |
| 3556행 `setPieceFacing` | 장기 한자 uvA/uvB 교체(`setJanggiGlyphFlip`)는 더 이상 필요 없다 — **no-op로 남긴다**(§4-5) |
| 3574~3606행 피킹 | 로직 그대로 (`userData.h`가 새 높이) |
| 3670~4110행 `MOTION_SPEC`·`B3D` | **값 변경 0** |
| 4126~4370행 `R2D`·`setViewMode`·`playMoveAnim2D` | **변경 0** |
| 5009~5150행 `__shBoardBattleV2` | §7 핸들 확장(기존 이름 전부 유지), `appVersion: '3-1'` |
| `renderLobby()`(757행) | `#lobbyFoot` 문구 끝에 ` · v3.1` **한 번만** 붙인다(중복 금지, DOM 요소·CSS 추가 금지) |
| 부팅 직후 | `document.body.dataset.appVer = '3-1'` |

### 2-3. 보호 파일 (한 글자도 변경 금지)

- `assets/pieces/*.webp` (26장, 1,094,126 B, 바이트 동일) · `three.min.js` · `manifest.webmanifest` · `icon-192.png` · `icon-512.png` · `apple-touch-icon.png` · `lobby-hero.jpg` · `.nojekyll`
- `tools/test-task001.py` · `tools/test-task004.py`(v3-0 전용 — 고치지 말고 v3-1에서는 다시 돌리지 않는다) · `tools/setup-windows.ps1` · `tools/watch-tasks.ps1`
- `CLAUDE.md` · `TASK-002-done.md` · `TASK-003-done.md` · `TASK-004-done.md` · `TASK-prev-v2.md` · `TASK.md`(한 실장이 교체)
- `index.html` 안에서 **값 변경 금지**: 체스·장기 규칙 엔진(`CH_*`·`JG_*`), AI, `CH_LESSONS`/`JG_LESSONS` 54수업, `GAMEINFO`, `SAVE_KEY='shBoardBattle_v2'`·`OLD_KEY`, `MOTION_SPEC`·`MOVE_SPEC`·`B3D` 타임라인·VFX·SFX, `CAM_PRESETS`, 로비 DOM(`#lobby` 내부·`[data-act]` 8버튼·`<img class="pc">`) 및 로비 CSS(`#lobby` 스코프), `#gTop`/`#gBar`/`#lessonPanel` DOM, `manifest` 링크, SW 등록 코드, PWA 설치 버튼 블록

---

## 3. 정본 명세 ① — 영웅 아크릴 스탠드 (26벌 · 공유 지오메트리)

### 3-1. 실루엣 윤곽 추출 (텍스처 로드 직후 1회, 키마다)

1. `ensurePieceTex(key, cb)`(1153행)의 콜백에서 `tex.image`(384×384)를 오프스크린 `<canvas>` 384²에 `drawImage` → `getImageData` → **알파 ≥ 128을 불투명**으로 이진화. (`!WEBGL_OK`이면 이 빌드는 건너뛴다.)
2. **경계 추적**: 불투명 픽셀의 픽셀 테두리(모서리)를 따라 닫힌 고리들을 만든다(`(x,y)→(x+1,y)` 방향 간선을 모아 따라가기). 고리마다 부호 있는 넓이(신발끈 공식).
3. **가장 큰 고리 = 외곽**, 나머지 중 **|넓이| ≥ 16 px²인 것만 구멍**으로 채택(1~10 px² 잡음 고리는 버린다). 26장 실측: 구멍 0~6개, 모두 외곽 안에 닫혀 있다.
4. **단순화**: 고리마다 Ramer–Douglas–Peucker(ε = **1.5 px**) → 외곽+구멍 합계 **≤ 180점**이 되도록 필요하면 ε을 0.25px씩 올린다. (실측: ε=1.5에서 61~199점 → `janggi_c_r`만 199라 한 번 더 줄임)
5. 좌표 변환(`W` = §3-4 평면 한 변): `s = W / 384`, `x = (px − 192) · s`, **`y = (botRow − py) · s`**(`botRow` = 불투명 최하 행 371~375) → 실루엣 **최저점(발)이 y = 0**, 좌우는 이미지 중앙(x=0) 기준.
6. **실패 폴백**: 캔버스가 오염(taint)됐거나 예외가 나면 그 키만 `fallback:true`로 **둥근 사각 판**(정사각 변 0.92·W, 모서리 r 0.10, 같은 두께·베벨)을 만들고 그 재질에만 `alphaTest: 0.5`를 준다. 26장 모두 본 추출이 성공해야 한다(`heroInfo()`의 `fallback:false` 26/26).

### 3-2. 압출(베벨) 지오메트리 — 키마다 **공유 1벌** (`cachedGeo('hero_' + key, …)`, clone·dispose 금지)

- `THREE.Shape`: 외곽 고리 → `Vector2(x,y)`; 구멍은 `THREE.Path`로 `shape.holes.push(...)`.
- `new THREE.ExtrudeGeometry(shape, { depth: 0.030, steps: 1, bevelEnabled: true, bevelThickness: 0.008, bevelSize: 0.008, bevelSegments: 2, curveSegments: 1 })` → 만든 뒤 `geo.translate(0, 0, −0.015)` → **z 범위 ±0.023(전체 두께 0.046)**.
- 위치·노멀은 ExtrudeGeometry 결과를 그대로 쓰고 **uv·color 속성만 덮어쓴다**:

| 정점 분류 | 판정 | UV | 정점 색 |
|---|---|---|---|
| 앞면 캡 (`normal.z > +0.85`) | 로컬 +Z = 상대 진영을 보는 면 | `u = x/W + 0.5`, `v = v0 + y/W` (`v0 = 1 − botRow/384`) | (1,1,1) |
| 뒷면 캡 (`normal.z < −0.85`) | 양면 인쇄의 뒷면 | **`u = 0.5 − x/W`**(좌우 반전), `v = v0 + y/W` | (1,1,1) |
| 베벨·옆면(그 외) | 아크릴 컷면 | 그 키의 **흰 테두리 텍셀 1개** UV(3×3 이웃이 모두 불투명이고 밝기 ≥ 235인 가장자리 픽셀의 uv) | **베이크 하이라이트** `k` |

- **베이크 하이라이트(필수)**: 옆면·베벨 정점 색 = `k·(1,1,1)`(선형 회색, **캡은 반드시 1.0 유지**).
  - `Nw = rotateY(normal, pieceYaw(game, side))` (진영 yaw로 **월드 기준** 노멀 — 어느 진영이든 같은 방향의 빛을 받게)
  - `L = normalize(0.35, 0.79, 0.49)` (씬의 keyLight (4.6,10.5,6.4) 방향) · `H = normalize(L + (0,0,1))`
  - `k = clamp(0.55 + 0.55·max(0, Nw·L) + 0.35·pow(max(0, Nw·H), 8), 0.48, 1.0)`
  - 결과: 위쪽 베벨 ≈ 1.0(흰 하이라이트), 앞면 수직 컷면 ≈ 0.90, 아래쪽 베벨 ≈ 0.55(옅은 회색). **위 베벨에 빛이 흐르는 하이라이트**가 만들어진다. 별도 조명·셰이더 추가 금지, 1.0 초과 금지(clamp).
- **재질(키마다 1개, 26개)**: `new THREE.MeshBasicMaterial({ map: pieceTexCache[key], vertexColors: true, toneMapped: false, side: THREE.FrontSide })` — 승인 일러스트 색이 조명·톤매핑에 바뀌지 않는다. `transparent` 금지(폴백만 `alphaTest: 0.5`).
- **그림자**: `hero.castShadow = true; hero.receiveShadow = false;` — 지오메트리가 이미 실루엣이므로 **기본 depth 재질로 충분**(`customDepthMaterial` 불필요). 그림자는 영웅 실루엣 + 구멍이 그대로 진다.
- **메시**: `hero = new THREE.Mesh(heroGeo(key), heroMat(key))`; `hero.name = 'hero'`; `hero.position.y = baseTopY − 0.006`(홈에 6mm 묻힘); **회전 0**(로컬 +Z = 기물 정면 — Group의 yaw가 돌려 준다). `renderOrder` 손대지 않는다(불투명).
- 텍스처는 **원본 webp 384² 그대로** 쓴다(재가공·업스케일 금지 — 태블릿 2× DPR에서도 스탠드 화면 크기(≈95px→190px)보다 커서 충분).

### 3-3. 양면·방향 규칙 (정본)

- **빌보드(카메라 향하기) 금지.** v3-0의 `pieceYaw`(진영 방향 정렬)를 그대로 쓴다 — 13종 모션의 `spin`(2π 회전)·`tilt`·피격 회전이 Group 강체로 정확히 동작하고, 2P `↺ 시점`·드래그 회전에서 아크릴 **두께(0.046)** 가 실제로 보인다.
- 뒷면 캡은 UV를 좌우 반전했으므로 **어느 쪽에서 봐도 영웅 그림이 바르게 선다**(가까운 줄 = 뒷면, 먼 줄 = 앞면).
- `pieceFacing()`의 `facingDot` 의미(정면·상대 진영 방향) 유지.

### 3-4. 키별 스탠드 크기 표 (정본 — 월드 단위)

| 게임 | 타입 | `W`(평면 한 변) | 실루엣 실측(폭·높이, `W` 기준) | 전체 높이(발→머리) |
|---|---|---|---|---|
| 체스 | `p` 병사 | **0.84** | 백 0.51·0.735 / 흑 0.60·0.722 | 1.069 / 1.056 |
| 체스 | `n` 기사 | **0.90** | 백 0.52·0.785 / 흑 0.61·0.776 | 1.119 / 1.110 |
| 체스 | `b` 마법사 | **0.90** | 백 0.58·0.764 / 흑 0.70·0.766 | 1.098 / 1.100 |
| 체스 | `r` 성탑 | **0.88** | 백 0.48·0.768 / 흑 0.51·0.770 | 1.102 / 1.104 |
| 체스 | `q` 여왕 | **0.92** | 백 0.745·0.800 / 흑 0.59·0.803 | 1.134 / 1.137 |
| 체스 | `k` 왕 | **0.94** | 백 0.50·0.808 / 흑 0.64·0.820 | 1.142 / **1.154** |
| 장기 | `k` 대장군 | **0.92** | 초 0.61·0.800 / 한 0.52·0.793 | **1.014** / 1.007 |
| 장기 | `r` 차 | **0.90** | 초 0.785·0.787 / 한 0.63·0.783 | 1.002 / 0.997 |
| 장기 | `p` 포 | **0.88** | 초 0.66·0.768 / 한 0.811·0.706 | 0.982 / 0.920 |
| 장기 | `m` 마 | **0.88** | 초 0.65·0.768 / 한 0.53·0.768 | 0.982 / 0.982 |
| 장기 | `e` 상 | **0.88** | 초 0.73·0.765 / 한 0.50·0.765 | 0.979 / 0.979 |
| 장기 | `g` 사 | **0.84** | 초 0.72·0.728 / 한 0.38·0.735 | 0.942 / 0.949 |
| 장기 | `z` 졸·병 | **0.82** | 초 0.60·0.717 / 한 0.39·0.711 | 0.931 / 0.925 |

- 실루엣 **bbox 폭이 칸 폭보다 반드시 작아야** 한다(겹침 0): 체스 최대 0.745 < 1.0 ✓ · 장기 최대 0.811 < 0.9 ✓. 표 값(`W`)을 바꾸지 말 것.
- 전체 높이 최대 = 체스 1.154 · 장기 1.014 — `BOARD.chess.top 1.45` · `BOARD.janggi.top 1.25` 아래 ✓.
- 스탠드 지오메트리 삼각형 예산: **키마다 ≤ 2,600 tris**(점 ≤ 180 → 14×점 수 ≈ 0.9~2.5k).

---

## 4. 정본 명세 ② — 입체 받침 (체스·장기) · 배지·한자

### 4-1. 체스 받침 (공통 1종 × 진영 색 2)

기존 `chBase(f, P, R_type, rb)`(1383행)를 **그대로** 쓰고(2단 라테 원판·금링·앞뒤 보석), 그 위에 짧은 기둥+무대 원판을 얹는다. 색은 v3-0 `CH3`(1333행) 그대로: 백(상아 0xF3E9D2 / 그림자 0xD8C7A2 / 금 0xF3C75A·0xA97A28 / 사파이어 0x2F66D8 / 보석 0x7FB2FF), 흑(흑요석 0x342C40 / 0x231D2B / 고금 0xD4A84C·0x8A6526 / 자수정 0x8A4FD8 / 0xD07CFF).

| 부품 | 정본 치수·색 |
|---|---|
| 베이스 | `chBase` 그대로 — `R_type` = `CH_DIM[t].R`(p 0.30·n 0.34·b 0.30·r 0.33·q 0.36·k 0.37), `rb` = `CH_DIM[t].rb` |
| 기둥(라테, `P.body`) | `[[rb, 0.085], [rb+0.030, 0.108], [0.185, 0.150], [0.170, 0.200], [0.205, 0.232], [0.275, 0.244], [0.290, 0.252], [0.290, 0.338], [0.001, 0.340]]` (라테 14각) |
| 무대 윗면 | **y = 0.340** (`CH_PED.topY`), 반지름 **0.290** (`CH_PED.discR`) |
| 무대 금테 | `ringGeo(0.290, 0.016, 5, 36)` · `P.gold` · y 0.336 · rx π/2 |
| 중간 금띠 | `ringGeo(0.190, 0.012, 4, 20)` · `P.gold` · y 0.150 · rx π/2 |
| **팀 컬러 링** | `ringGeo(R_type − 0.012, 0.022, 5, 28)` · **백 0x3F7BFF(사파이어) / 흑 0xA45CFF(자수정)** · y 0.090 · rx π/2 — 받침에서 가장 밝은 색 |
| **배지 메달리온** | 원반 2개 `CircleGeometry(0.126, 24)` → `rotateX(−π/2)` · **y = topY + 0.0015** · 로컬 **z = +0.158(앞) / −0.158(뒤)** · UV = 체스 배지 아틀라스 타일(§4-3) · 정점 색 (1,1,1) |
| 스탠드 홈 | `box` 가로 0.54 × 높이 0.010 × 두께 0.056 · 색 0x1A1410 · 중심 **y = topY − 0.005**(윗면이 무대 윗면과 같은 높이) · z 0 — 영웅 발이 0.006 묻힌다(§3-2) |

- `CH_PED = { topY: 0.34, discR: 0.29, slot: { len: 0.54, w: 0.056, h: 0.010 }, badge: { r: 0.126, cz: 0.158, y: 0.3415 } }`
- 받침 지오메트리는 **(타입×진영) 12벌**(배지 타일이 타입·진영마다 다르므로). 기둥 시작 반지름 `rb`가 타입마다 달라 형태도 미세하게 다르다 — 허용.
- 받침 삼각형 예산: 키마다 **≤ 1,500 tris** (계산: 베이스 316 + 기둥 224 + 금테 360 + 금띠 160 + 팀링 280 + 메달 48 + 홈 12 ≈ 1,400).

### 4-2. 장기 받침 (공통 1종 × 진영 색 2 · 한자 타일만 타입별)

| 부품 | 정본 치수·색 |
|---|---|
| 팔각 몸체 | `octPrismGeo(R, th, 0.018)` — **R = 0.40, th = 0.22**(모든 타입 공통 · v3-0 `JG_DIM`의 타입별 R/th는 3D에서 쓰지 않음) · 윗면·옆면·베벨 모두 **옻칠 타일(14)** × 진영 색(초 0x1F3F9E / 한 0xA8231C) |
| 상판 높이 | **y = 0.220** (`JG_BASE.topY`) |
| 윗면 금테 | `octRing(0.388, 0.014, 0.212, 0xF2C455)` — 기존 `octRing`과 같은 방식(`ringGeo(R, tube, 3, 8)` + `rx π/2, ry π/8`) |
| **팀 컬러 링** | `ringGeo(0.394, 0.022, 5, 32)` · **초 0x3B7BFF(청) / 한 0xFF5A45(홍)** · y 0.105 · rx π/2 (바깥 반지름 0.416) |
| **한자 메달리온** | 원반 2개 `CircleGeometry(0.168, 24)` → `rotateX(−π/2)` · **y = topY + 0.0015** · 로컬 **z = +0.198(앞) / −0.198(뒤)** · UV = 한자 아틀라스 타일(§4-4, 타입·진영별) · 정점 색 (1,1,1) |
| 스탠드 홈 | `box` 가로 0.54 × 높이 0.010 × 두께 0.056 · 색 0x0D0806 · 중심 **y = topY − 0.005** · z 0 |
| 종류별 장식 | **3D에서 뺀다** — v3-0의 꼭지·바퀴·포신·말머리·상아·방패·구는 영웅 일러스트가 대신한다(스탠드·한자와 겹침 방지). 관련 함수(`mHeadShape` 등)는 롤백 대비 그대로 둔다 |

- `JG_BASE = { R: 0.40, th: 0.22, bevel: 0.018, topY: 0.22, medal: { r: 0.168, cz: 0.198, y: 0.2215 }, slot: { len: 0.54, w: 0.056, h: 0.010 } }`
- 검산: 메달리온 바깥 |z| = 0.198 + 0.168 = **0.366 <** 팔각 내접 반지름 0.40·cos22.5° = 0.3696 ✓ / 안쪽 |z| = 0.030 > 홈 반폭 0.028 ✓ / 인접 기물 받침 간격 0.90 − 0.80 = 0.10(팀링 바깥 반지름 0.416까지 재면 0.90 − 0.832 = 0.068) ✓ — 겹침 0
- 받침 지오메트리 **14벌**(타입×진영). 삼각형 예산: 키마다 **≤ 800 tris**.

### 4-3. 체스 기물 배지 아틀라스 (신규 · 런타임 절차 CanvasTexture 1024×1024, 4×4 타일 256px)

- 타일 번호: **`tile = (side === 'b' ? 6 : 0) + ['p','n','b','r','q','k'].indexOf(t)`** (12개 사용, 12~15 비움). `badgeAtlasTex` 1장만 만든다(처음 체스 받침을 만들 때).
- 원판 지오메트리(`CircleGeometry`)의 UV가 타일 **내접원**(반지름 128px)에 매핑되므로 **보이는 부분은 타일 안의 원(r ≤ 128px)** 뿐이다. 타일 설계(정본):
  - r 112~128px: **금테** — 방사형 금 그라데이션(0xF6D77A → 0xC8963A → 0x8A6526)
  - r 0~112px: **진영 에나멜** — 백 `#4A86FF → #1F4BB8`, 흑 `#B074FF → #55279E`(위 밝고 아래 어두운 방사형) · r 104에 얇은 밝은 선(가장자리 반짝임)
  - 가운데 **기물 아이콘** — 색 `#FFF6DC`, 옅은 진한 외곽선 `rgba(10,20,60,.55)`(2~3px). 아이콘 높이 **≈ 0.55 × 지름**(최대 140px), 정 가운데. **유니코드 기호(♞ 등)·이모지·폰트에 의존 금지** — Canvas2D 경로(직선·베지어)로 그린다:
    - `p` 병사: 작은 원 머리 + 사다리꼴 몸통 + 가로 받침
    - `n` 기사: 말머리 옆 실루엣(기존 `knightHeadShape`(1361행) 곡선을 변환해 재사용 가능)
    - `b` 마법사: 물방울 주교관 + 대각 홈(배경색으로 파인 선) + 꼭지 구 + 받침
    - `r` 성탑: 성벽 사각형 + 성가퀴 3개 + 받침
    - `q` 여왕: 5뿔 왕관(뿔 끝 구 5개) + 띠 + 받침
    - `k` 왕: 왕관 띠 + 십자 꼭지 + 받침
  - 6종 아이콘이 **한눈에 구분**되어야 한다(갤러리 스크린샷 육안 확인).
- 이 아틀라스는 **`pieceMatChess`의 `map`**으로 쓴다(§4-6). 배지 메달리온 외의 받침 정점 UV는 **흰 타일 한 곳**(예: 타일 15 가운데 `#FFFFFF`)으로 보내 정점 색만으로 색을 낸다(v3-0 vertex color 색값 그대로 나오게).

### 4-4. 장기 한자 아틀라스 수정 (`janggiAtlas()` 1447행 · 4×4 1024², 256px 타일)

- 타일 0~13 = `JT_ORDER`(`['k','r','p','m','e','g','z']`, 1342행) 순서로 초 7 + 한 7. 글자는 기존 `JCH`(1291행) 그대로(`c: 楚 士 車 包 馬 象 卒`, `h: 漢 士 車 包 馬 象 兵`). 타일 14 = 옻칠 바탕(기존 그대로 — 받침 윗면·옆면·베벨용), 타일 15 = 단색 흰(금·청동 장식용, 기존 그대로).
- **타일 0~13의 그림을 메달리온용으로 다시 그린다**(원판 UV가 타일 내접원 r=128px에 매핑됨):
  - r 104~128px: 팀 링(초 `#3B7BFF`, 한 `#FF5A45`) + 그 안쪽 얇은 금선(r 100~104, `#F2C455`)
  - r 0~100px: 크림 원반 — 방사형 그라데이션 `#FBF0D6 → #E2C896 → #B68E58`(v3-0 `hanjaTopMat` 값)
  - 한자: **900 160px** 명조 계열(기존 폰트 스택 `"Noto Serif CJK KR","Noto Serif KR","Batang","Nanum Myeongjo",serif`), 가운데 정렬(+6px 아래 보정), 색 = 진영 진한 색(초 `#1F3F9E`, 한 `#A8231C`) + 밝은 하이라이트(rgba(255,248,228,.75), −1.5,−2) + 어두운 그림자(rgba(50,25,10,.45), +2,+2.5) + 12px 진한 외곽선(rgba(25,10,4,.92)) — v3-0 `hanjaTopMat` 기법 그대로
  - 글자 가시 높이 ≈ **0.60 × 메달리온 지름** → 월드 0.20
- `setJanggiGlyphFlip`·uvA/uvB 교체는 **no-op**으로 남긴다(메달리온 2개가 앞·뒤 각각 바르게 그려져 반전이 필요 없음).

### 4-5. 메달리온 UV 방향 규칙 (정본 — 체스 배지·장기 한자 공통)

- 원판 지오메트리: `new THREE.CircleGeometry(r, 24)` → `rotateX(−π/2)`(기본 UV가 원의 외접 정사각형 [0,1]² → 타일 내접원에 그대로 맞는다).
- **로컬 +Z 쪽 메달리온(z = +cz)**: 타일 UV **정방향**(기본 uv를 타일 칸으로 이동).
- **로컬 −Z 쪽 메달리온(z = −cz)**: 타일 안에서 UV를 **180° 돌린다**(u → 1−u, v → 1−v).
- 이유: 백·한(yaw π)은 로컬 −Z가 화면 쪽, 흑·초(yaw 0)는 로컬 +Z가 화면 쪽 — 두 면 모두 화면에서 글씨·아이콘이 **바르게 선다**. 2P `flip`(카메라 180°)에서도 상대 메달리온이 이미 바르게 그려져 있으므로 UV 교체가 필요 없다.

### 4-6. 병합과 받침 재질

- 받침 지오메트리 = **정점 색 + UV를 함께 병합**하는 새 병합 빌더 `mergeFigUV(parts)` 하나를 쓴다(기존 `mergeFig`(1119행)·`mergeJanggi`(1499행)와 같은 방식). 각 파트: `{ geo, matrix, color(정점 색), uv: { tile } | { tile, flip:true } | 'own' }` — `'own'`은 그 지오메트리 자체 UV(원판)를 타일 칸으로 옮긴다.
- 재질:
  - 체스: `pieceMatChess = MeshStandardMaterial({ map: badgeAtlas(), vertexColors: true, roughness: 0.40, metalness: 0.22, envMapIntensity: 1.05 })` (기존 수치 그대로 + map 추가)
  - 장기: `janggiMat()` 기존 그대로(`map: janggiAtlas()`, `vertexColors: true`, roughness 0.46, metalness 0.12, envMapIntensity 0.9)
- `makePieceObj(game, t, side)` 반환 계약 유지:
  `grp.userData = { isPiece:true, t, side, key, faction, face: hero, body: base, base, hero, proxy, yaw, h, game }` — 기존 키(`face`,`body`)를 빼지 않는다. `h = pieceHeight(game,t,side)` = **전체 높이**.
- `pieceHeight(game, t, side)`: 받침 bbox.max.y(체스 0.3415 · 장기 0.2215)와 `heroTopY = baseTopY − 0.006 + contentH` 중 큰 값(표 §3-4의 "전체 높이").
- `TRIS_BUDGET`(1345행)은 v3-1 예산으로 교체: **받침+스탠드 합 체스 ≤ 4,100 · 장기 ≤ 3,400 tris/키**.

---

## 5. 정본 명세 ③ — 기존 연동 100% 유지 (변경 금지 목록)

### 5-1. 공격 모션 13종 (`MOTION_SPEC`·`B3D.capture` — v3-0 `TASK-004-done.md` §5 정본 그대로)

- 타임라인 값(W·S·H·L·R·T)·`style`·`lift`·`peak`·`fly`·`sparks`·`light`·`shake` **한 숫자도 바꾸지 않는다**. `fast` 배율(×0.55, 총 340~520ms)·`off` 레거시 경로 그대로.
- 단계 순서 `windup → strike → impact → launch → settle`, 히트스톱, 카메라 인/복귀(az·pol·rad·target 1e-3 복원), 피격자 발사·별가루·제거 그대로.
- 영웅은 `Group`의 자식이라 `pose()`(위치·진영 yaw+spin·틸트·scale)를 자동으로 따라간다 — **B3D 코드는 손대지 않는 것이 원칙**. 손댈 필요가 있으면 REPORT에 이유를 적는다.
- 참고: 스탠드가 세로로 길어(≈1.15) 기사 `flip`(앞돌기) 순간 윗점이 y≈2.3까지 오른다 — 공격 카메라 범위 안이며 정상이다(임팩트 프레임 스크린샷으로 확인).

### 5-2. VFX 풀(48 스파크·링 2·별 8·포탄 1·PointLight 1) · WebAudio 9종(`place/hop/dash/slam/slash/boom/hit/pop/thump`) · 모션 모드 `#bMotion`(normal→fast→off, 저장 `motion`) — **변경 0**

### 5-3. 일반 이동(`MOVE_SPEC`)·캐슬링 300ms 슬라이드·승급(`B3D.promo`) — **변경 0**

### 5-4. 터치 피킹 v2 (`screenToCell` 3578행) — 로직 변경 0
- 프록시 원기둥(`proxyGeo` 1613행) 높이 = `h + 0.18`(새 전체 높이 기준), 반지름 `max(0.40, cell×0.44)` 그대로(체스 0.44 · 장기 0.40 = 받침 R 0.40).
- `pieceScreenDist`(3574행)는 `userData.h`(=새 전체 높이)까지의 축 거리 — 영웅 머리를 눌러도 그 기물이 잡힌다. `pieceTopScreen(r,c)` 핸들도 새 높이를 돌려준다.

### 5-5. 카메라·피팅 — `CAM_PRESETS`·`fitCamera`·`BOARD.top` 값 변경 0
- 새 기물 최고점(1.154 / 1.014) < `top`(1.45 / 1.25)이므로 시작 화면 피팅 수치(rad·ndc)는 v3-0과 같아야 한다. 4 뷰포트 × 2 프리셋 × 2P flip 모두 `fit.inside === true`.

### 5-6. 2D 폴백 `R2D` · 3D↔2D 토글 `#hView`/`setViewMode` — **변경 0** (2D는 webp 26장을 그대로 그림)

### 5-7. 로비 · 저장 · 수업 54 · CPU 3단계 · 2P · 무르기 · 힌트 · 결과/보상 — **변경 0** (로비는 `#lobbyFoot` 문구 끝 `· v3.1`만)

---

## 6. 저장 스키마 · 100% 보존 체크리스트

- `shBoardBattle_v2` 키·필드(`v, coins, wins, sound, stars, save, motion, camPreset, viewMode`) **변경 0**. v3-1에서 새로 저장하는 값 없음.
- [ ] 체스·장기 엔진·AI·수업 54개(89단계) 값·동작 무변경 (`verifyLessons()` errors `[]`)
- [ ] 한국 장기 象 用자·강 건너기, 궁성 대각선·빅장·포의 다리 — `tools/test-task001.py` exit 0
- [ ] 로비: webp 14장 `<img class="pc">`·`[data-act]` 8버튼·진도/별/코인·소리·설치 버튼·1024×768 한 화면(스크롤 0) 그대로
- [ ] 배우기·CPU 3단계·2P·무르기·힌트·시점 돌리기·이어하기·결과/보상·코인·별
- [ ] `__shBoardBattleV2` 기존 getter/method 전부 유지(이름·반환형)
- [ ] `sw.js` 오프라인 규칙 유지, `CACHE_NAME`만 v3-1 · `PRECACHE` 33항목
- [ ] 외부 요청 0 · `assets/pieces/*.webp` 26장 바이트 무변경 · `three.min.js` 무변경

---

## 7. `window.__shBoardBattleV2` 확장 (정본 이름)

기존 항목 전부 유지 + 아래 추가·확장(이름 고정):

```js
appVersion: '3-1',                         // 기존 키 값만 3-1로
get assets() { return { total: 26, loaded, failed, heroBuilt, heroFailed, textures: 26, ready: (loaded+failed>=total) && (heroBuilt+heroFailed>=total) }; },
battle3d: {
  // info() — 26종: 기존 키(game,side,type,tris,budget,minY,maxY,height,radius,flat,isPlane) +
  //   baseTopY, standeeTopY, contentW, contentH, planeW, thickness:0.046, pts, holes, baseTris, heroTris, fallback:false
  heroInfo(),   // 26개: [{ key, game, side, type, planeW, contentW, contentH, thickness:0.046, depth:0.030, bevel:0.008,
                //           pts, holes, tris, baseTris, baseTopY, standeeTopY, h, fallback, lit:false,
                //           mirroredBack:true, capColorWhite:true, texture:'<webp>',
                //           emblem:{ kind:'badge'|'hanja', tile, r:0.126|0.168, cz:0.158|0.198, text? } }]
  overlap(),    // 현재 게임 보이는 기물 쌍마다 2D 발자국 = ① 영웅 실루엣 AABB(x: ±contentW/2, z: ±0.023) ② 받침 원판(반지름: 체스 CH_DIM.R+0.010 · 장기 0.416)
                // 4가지 교차(영웅AABB–영웅AABB, 영웅AABB–받침Disc 양방향, 받침Disc–받침Disc)를 검사 →
                // { game, pieces, checked, pairs, worstGap, list:[{a,b,gap}] }   (pairs === 0 이면 통과 · worstGap = 가장 좁은 여유, 월드 단위)
  readability(),// 현재 뷰포트·카메라 기준 화면 px: { game, vw, vh, preset, medal:{minPx,maxPx}, glyph:{minPx,maxPx},
                //   perPiece:[{ key, r, c, px, glyphPx }] }  — 메달리온 지름·글자(아이콘) 높이
  atlas(),      // { badge:{w,h,tile,cols:4,rows:4,used:12}, hanja:{w,h,tile:256,cols:4,rows:4,used:16} }
  sceneCheck(), // 기존 + { baseMeshes, heroMeshes, visibleHeroMeshes, extrudeHero, fallbackHero, planeMeshes:0, instancedPedestals:0 }
  board(),      // 기존 그대로
}
```

- `readability()` 계산(정본): 기물마다 메달리온 중심 월드점 `c`와 반지름 `r` → `px = |worldToScreen(c + (r,0,0)) − worldToScreen(c − (r,0,0))|`; `glyphPx = px × (배지 0.55 · 한자 0.60)`. 가장 먼 줄(체스 row 0 · 장기 row 0)이 최소가 된다.
- `metrics()`는 v3-0 필드 그대로(`calls, triangles, geometries, textures, fit, pieces, outputEncoding, toneMapping, viewMode, view, motion, battle, webgl, frameMs, frameN`).
- `geoInfo()`: `piece3d:<game>_<side>_<type>` 항목에 `baseTris`·`heroTris`·`pts`·`holes`·`fallback` 추가(기존 키 유지).
- `pieceFacing()` 기존 그대로(`facingDot ≥ 0.99`).

---

## 8. 성능 예산 (v3-1 · **합격 기준**)

| 지표 | 예산 | v3-0 실측 | 비고 |
|---|---|---|---|
| 드로우콜(그림자 패스 포함) | 체스 시작 **≤ 145** · 장기 시작 **≤ 145** · 공격 중 최대 **≤ 165** | 73 / 71 / 86 | 기물마다 `hero` 1메시 = 메인 +1·그림자 +1 (32×2 = +64) — 예상 137 / 135 / 150 |
| 메인 패스 드로우콜(`calls` − 그림자 패스) | ≤ 85 | v3-0 미측정(합계 73/71) | 받침 32 + 영웅 32 + 판·오버레이 ≈ 8 + VFX ≤ 6 |
| 삼각형(그림자 포함) | **≤ 165,000** | 71,478 / 36,520 | 예상 체스 ≈ 110k~145k · 장기 ≈ 80k~100k |
| 스탠드 지오메트리 | 키마다 ≤ 2,600 tris · 점 ≤ 180 | — | 26벌 공유 |
| 받침 지오메트리 | 체스 ≤ 1,500 · 장기 ≤ 800 tris/키 | — | 26벌 공유 |
| 텍스처 | ≤ 16장(각 ≤ 1024²) | 8 / 11 | +체스 배지 아틀라스 1장 |
| 지오메트리 공유 | 스탠드 26벌 + 받침 26벌 고정, clone·dispose 금지 | 33 / 59 | `heroInfo()`·`geoInfo()` |
| 프레임 시간 | 헤드리스 참고치만 기록(실기기 미확인) | 215ms(소프트웨어 GL) | REPORT에 한계 명시 |

- **CLAUDE.md §4의 "드로우콜 100 이하"를 이번 작업 한정으로 위 예산으로 대체한다** — 이유: 승인 일러스트 색을 지키려면 영웅은 unlit 재질이어야 하고 받침은 lit 재질이어야 해서 메시가 기물당 1개 늘어난다(+64콜). 태블릿 GPU에서 137콜·12만 삼각형은 부담스러운 수치가 아니다(실기기 측정은 REPORT에 미확인으로 적는다).
- `renderer.setPixelRatio(min(dpr,2))`, 2048 그림자, PMREM, 톤매핑, VFX 고정 풀 — **그대로**.

---

## 9. 검증 (필수 — CLAUDE.md §5 절차, REPORT.md에 실측값)

```
node --check sw.js
python -I tools/test-task005.py . ../_verify/sh-board-battle-task005/out                 # 신규 E2E
CHROME_PATH=… python -I tools/test-task001.py . ../_verify/sh-board-battle-task005/t001   # 회귀(exit 0)
```

### 9-1. 정적 확인
- [ ] `node --check sw.js`, `CACHE_NAME === 'sh-board-battle-v3-1'`, `PRECACHE` 33항목 유지, `sw.js` diff = `CACHE_NAME` 한 줄뿐
- [ ] `<meta name="app-version" content="3-1">`, `appVersion === '3-1'`, `document.body.dataset.appVer === '3-1'`, 로비 `#lobbyFoot`에 `v3.1`(한 번만)
- [ ] 외부 `http(s)://` 스크립트·링크·폰트·이미지 0 · 깨진 이미지 0
- [ ] 보호 파일 `git diff cd2e25c HEAD --name-only` 0건 (§2-3 전부) — `assets/pieces/*.webp` 26장 바이트 동일
- [ ] 3D 모드 기물이 평면 빌보드가 아님: `sceneCheck().planeMeshes === 0` · `heroMeshes === 32`(보이는 게임) · `extrudeHero === 32` · `fallbackHero === 0` · `heroInfo()` 26개 모두 `fallback:false, lit:false, mirroredBack:true, thickness:0.046, pts ≤ 180`

### 9-2. Playwright 실측 — **4 뷰포트**: 폰 `390×844`(터치) · 태블릿 세로 `768×1024` · 태블릿 가로 `1024×768` · `1280×800`
- [ ] 전 시나리오 `console.error`·`pageerror` **0건**, 모든 요청 same-origin
- [ ] **부팅**: `assets.ready && assets.heroBuilt === 26 && assets.heroFailed === 0` — 로비 즉시 표시(회귀: 1024×768 한 화면, `#lobbyFoot`에 `v3.1`)
- [ ] **시작 화면 3D**: 체스 2P·장기 2P — 4 뷰포트 스크린샷. 영웅이 받침 위에 서 있고, 베벨 테두리에 하이라이트가 보이고, 그림자가 판에 진다. 육안으로 영웅 얼굴이 받침·다른 기물에 가리지 않음
- [ ] **기물 갤러리**: `focusCell(r, c, 4.2)`로 13종 클로즈업(체스 6 = 백·흑, 장기 7 = 초·한 — 대표 13컷 + 반대 진영 확인용 6컷) — 아크릴 두께·베벨·배지 아이콘 6종·한자 메달리온 확인
- [ ] **겹침 0**: `battle3d.overlap()` — 체스·장기 시작 위치에서 `pairs === 0`(체스 `worstGap ≥ 0.24` · 장기 `worstGap ≥ 0.06`, 실측 예상 0.25 / 0.07), 수업 배치 3개(체스·장기)와 몇 수 진행 후에도 `pairs === 0`. 공격 모션 중 접촉은 연출이므로 제외
- [ ] **가독성**: `battle3d.readability()` — 1024×768·1280×800에서 **장기 메달리온 최소 지름 ≥ 22px · 한자 최소 높이 ≥ 13px**, **체스 배지 최소 지름 ≥ 15px · 아이콘 최소 ≥ 8px**(최소 = 가장 먼 줄). 폰·태블릿 세로 실측값도 REPORT에 참고로 기록(폰은 작은 값 허용 — 같은 줄은 색 링·진영 색으로 구분)
- [ ] **실제 잡기 — 체스(2P)**: `e2→e4`(r6c4→r4c4) · `d7→d5`(r1c3→r3c3) · `e4xd5`(r4c4→r3c3) 탭. `phase` 순서, 총 600~950ms(normal), 종료 후 `busy=false`·`pieces` 31·피격자 씬·`GRID` 제거·`stats` 0·`view` 복원(1e-3) — **타격 프레임 스크린샷**(임팩트 순간)
- [ ] **실제 잡기 — 장기(2P)**: `楚卒 (3,0)→(4,0)` · `漢卒 (6,0)→(5,0)` · `楚卒 (4,0)→(5,0)` — 위와 동일, 총 600~900ms
- [ ] **13종 데모 회귀**: `motion.demo(game, type)` 13회 — `total`이 v3-0 표 ±10%(타임라인 불변 증명), `phase` 순서, 종료 후 `stats` 0·`demoActive=false`·임시 기물 잔여 0, **임팩트 프레임 스크린샷 13장**(영웅이 실제로 공격 동작을 취하는지 육안 확인)
- [ ] **모션 모드**: `#bMotion` 3회 순환 `normal→fast→off→normal`, 라벨·토스트·저장·새로고침 유지. `fast ≤ 0.60 × normal`(같은 데모). `off` 레거시(애니 시계 ≤ 500ms·`view` 변동 0·VFX 0·`legacyCalls` 증가)
- [ ] **카메라**: `#bCam`으로 `quarter↔duel` — 4 뷰포트 × 2 프리셋 `fit.inside === true`, 2P flip 후에도 inside, 라벨·저장
- [ ] **피킹**: 폰 390×844 — 체스 64칸·장기 90칸 `cellScreen` 전수 `pickAt` 일치 ≥ 99%; 영웅 머리(새 `h`) 탭 → 그 기물 선택; 칸 중심 20px 떨어진 탭 스냅
- [ ] **2D 자동 폴백**: `getContext('webgl') → null` → 에러 0 부팅, `viewMode '2d'`, webp 그림(스크린샷), 잡기·무르기·힌트·flip·수업·CPU·`verifyLessons` 동작, `metrics()` throw 없음
- [ ] **3D↔2D 토글**: `#hView` → 2D → 3D 복귀, 판 상태(기물 수·차례·historyLen) 유지, 저장 `viewMode`. 2D 스크린샷(체스·장기)
- [ ] **수업·CPU 회귀**: 체스·장기 수업 각 1개 풀이, CPU 쉬움 1수 응수, 저장/이어하기, `verifyLessons()` errors `[]`, `tools/test-task001.py` exit 0
- [ ] **저장 보존**: 옛 `shBoardBattle_v2` JSON(coins 137·wins 4·stars 2개·motion `fast`) 심고 새로고침 → 그대로 + 새 필드 기본값
- [ ] **오프라인**: 하위 경로 `/sh-board-battle/` → SW activated · 캐시 `sh-board-battle-v3-1` 33항목 → 오프라인 새로고침 → 로비 → 체스 2P → 영웅 스탠드 표시(런타임 윤곽·압출 정상)·잡기 모션·`?test=1` 오프라인, 에러 0(스크린샷)
- [ ] **성능**: 체스 시작·장기 시작·공격 중 최대 `calls`·`triangles`, `textures`, `geometries`, `frameMs` 참고치 기록 → §8 예산 대조
- [ ] **스크린샷 직접 확인 목록**(저장소 밖, REPORT에 경로): 4 뷰포트 × (체스 3D 시작 · 장기 3D 시작) · 갤러리 13종+ · **공격 줌인 임팩트** 13종 · 실제 잡기 타격(체스·장기) · 2P flip · 마주보기 · **2D 모드**(체스·장기) · 오프라인 3D · 로비

### 9-3. `REPORT.md` · `PROPOSALS.md` (CLAUDE.md §3 형식)
- 요약 3~5줄 / TASK 005 번호 항목별 대응표 / 검증 표(실측: calls·triangles·overlap·readability px·윤곽 점·tris·타임라인 ms·fit NDC·에러 0) / 변경 파일·커밋 해시 / 스크린샷 경로 / 미확인·한계(실기기 fps·폰 한자 판독 등) / 한 실장이 할 일
- `PROPOSALS.md` 갱신(예: 스탠드 유리 광택 스트릭, 플레이어 향하기 모드 토글, 승리 세리머니, 폰 전용 확대 보기 등)

---

## 10. 금지 사항 (추가)
- §2-3 보호 파일 수정, 규칙 엔진·수업·모션·VFX·사운드·로비 DOM/CSS 값 변경
- `main` push·force push·브랜치 삭제 (자동워커가 `claude/task-<해시>`만 올린다. 커밋 메시지 `TASK 005: …`)
- 외부 CDN·웹폰트·외부 이미지·신규 바이너리 자산 추가(새 파일 0 — 아틀라스·윤곽은 런타임 절차 생성)
- 영웅을 동그라미·네모·구·박스 조합 도형이나 이모지·글자로 대신하기, 기존 webp 대신 다른 그림 쓰기
- 받침을 없애고 평면만 남기기, 빌보드(카메라 향하기)로 되돌리기, `ExtrudeGeometry` 대신 `PlaneGeometry` 스탠드로 되돌리기
- 메달리온·배지를 글자 폰트(유니코드 ♞ 등)에 의존해 그리기
- 캡 정점 색을 1.0이 아니게 해 일러스트 색을 바꾸기, 영웅에 lit 재질·톤매핑 적용
- 검증용 대용량 파일·스크린샷 커밋(단 `tools/test-task005.py`는 허용)
- 총 잡기 시간을 950ms(normal) 넘게 늘리기

---

## 11. 한눈에 보는 완료 정의 (Definition of Done)

1. 체스·장기 모든 기물이 **입체 받침 + 양면 영웅 아크릴 스탠드**로 서 있다 — 기존 webp 26장 그대로, 알파 실루엣 압출(두께 0.046·베벨 0.008), 위 베벨 하이라이트, 실루엣 그림자, 양면 모두 바르게 보임. `PlaneGeometry`·폴백 0.
2. 받침: 체스 공통 받침(topY 0.34·상아/흑요석+금테·팀링·배지 메달리온), 장기 팔각 받침(R 0.40·th 0.22·옻칠+금테·팀링·한자 메달리온). 아군/적군 색 링이 뚜렷하다.
3. 가독성: 태블릿에서 장기 한자 ≥ 13px·메달리온 ≥ 22px, 체스 배지 ≥ 15px·아이콘 ≥ 8px(먼 줄 최소). 겹침 0.
4. 13종 공격 모션·VFX·WebAudio·모션 토글·카메라·피킹·2D 폴백·3D↔2D·오프라인·저장·규칙·수업 54·로비 전부 v3-0 그대로 동작한다.
5. 드로우콜 ≤ 145/145/165 · 삼각형 ≤ 165,000 · 콘솔·페이지 에러 0 · 4 뷰포트 fit.inside · `tools/test-task001.py` exit 0 · `verifyLessons()` errors `[]` · 저장 보존.
6. `sw.js` `sh-board-battle-v3-1`, meta/handle `3-1`, README·`REPORT.md`·`PROPOSALS.md`·`tools/test-task005.py` 완료.

---

## 부록 A — 재량·미확인 (구현은 정본대로, 판단은 `PROPOSALS.md`에)

- 배지 아이콘의 세부 곡선·비율(6종이 구분되는 선에서)은 클로드 재량. `knightHeadShape`를 재활용해도 좋다.
- 아틀라스 타일 안의 금테 두께·그라데이션 미세값은 육안 검수 후 REPORT에 기록.
- 받침 기둥 라테 곡선의 미세 조정(형태가 무너지지 않는 선)은 클로드 재량.
- 폰 세로(390×844)에서 한자·배지 판독은 셀 폭(40px) 한계로 보장하지 않는다 — 색 링·진영 색으로 구분. 확대 보기는 `PROPOSALS.md`.
- 실기기(갤럭시 탭) 프레임·체감은 미확인 — REPORT에 한계로 적는다.
