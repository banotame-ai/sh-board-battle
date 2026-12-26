# REPORT — TASK 005 3D 입체 받침 + 영웅 아크릴 스탠드 (`sh-board-battle-v3-1`)

## 1. 요약
- 3D 판의 체스·장기 기물 모두 **입체 받침(lit) 위에 영웅 아크릴 스탠드(unlit)**가 서도록 바꿨어요. 스탠드는 기존 webp 26장의 알파 실루엣(α ≥ 128)을 런타임에 추적해 `ExtrudeGeometry`로 압출한 판이에요(두께 0.046·베벨 0.008). 앞면은 정방향, 뒷면은 좌우 반전 UV라 양쪽 모두 바르게 보이고, 옆·베벨에는 흰 컷면과 위쪽 하이라이트를 굽고, 실루엣 모양 그대로 그림자가 져요. 26벌 모두 `fallback:false`예요.
- 받침: 체스는 공통 받침(topY 0.34 · 상아/흑요석+금테 · 백 사파이어/흑 자수정 팀 링 · **경로로 그린 배지 아이콘 6종** 메달리온 앞·뒤), 장기는 팔각 받침(R 0.40 · th 0.22 · 옻칠+금테 · 초 청/한 홍 팀 링 · **한자 메달리온** 앞·뒤)이에요. 13종 공격 모션·VFX·SFX·카메라·피킹·2D·저장·규칙·수업은 코드와 값을 바꾸지 않았어요(B3D 변경 0).
- 검증: 신규 `tools/test-task005.py` **139/139 PASS**, `tools/test-task001.py` exit 0. 4 뷰포트에서 콘솔·페이지 에러 0, 드로우콜 137/135(공격 중 최대 152), 삼각형 153,782/131,904(공격 중 최대 158,538), 겹침 0이에요.
- TASK 항목은 모두 됐어요. 다만 정본과 다르게 한 곳이 4개 있어요(§6 "정본과 다른 점"). ① 체스 스탠드는 165k 삼각형 예산을 맞추려고 RDP ε를 1.5보다 크게 올렸어요(키당 ≤ 1,000 tris). ② GPU에 올리는 스탠드 텍스처는 숨은 RGB만 흰색으로 채운 사본이에요. ③ 캡 판정 조건을 하나 더 추가했어요. ④ 홈을 0.5mm 올렸어요. **텍스처 ≤ 16장 예산은 영웅 webp 텍스처까지 세면 넘어요**(21/38).

## 2. 요청 대응표
| TASK.md 항목 | 결과 | 상태 |
|---|---|---|
| §0-1 SW 캐시 `sh-board-battle-v3-1`(PRECACHE 33, 새 파일 0) | `sw.js` diff = `CACHE_NAME` 한 줄. 오프라인 캐시 `{sh-board-battle-v3-1: 33}` 확인 | 완료 |
| §0-1/§2-2 버전 표기 | meta `3-1`, `appVersion '3-1'`, `body[data-app-ver="3-1"]`, `#lobbyFoot` 끝에 ` · v3.1` 한 번(로비 재진입해도 중복 0), README | 완료 |
| §3-1 실루엣 윤곽 추출 | 오프스크린 384² → α≥128 → 픽셀 테두리 간선 추적(갈림길은 왼쪽 회전 우선 = 8-연결) → 가장 큰 고리 = 외곽, \|넓이\| ≥ 16 = 구멍 → RDP ε 1.5(+0.25씩) ≤ 180점 → `x=(px−192)s`, `y=(botEdge−py)s`. 오염·예외 시 둥근 사각 폴백 + `alphaTest 0.5` | 완료 (26/26 본 추출, 폴백 0) |
| §3-2 압출·UV·정점색·베이크 하이라이트·재질·그림자 | `ExtrudeGeometry(depth .030, bevel .008×2, curveSegments 1)` + `translate(0,0,−.015)` → z ±0.023. 앞 캡 `u=x/W+.5`, 뒤 캡 `u=.5−x/W`, 옆면은 흰 테두리 텍셀 + `k=clamp(.55+.55·N·L+.35·(N·H)^8, .48, 1)`(진영 yaw로 돌린 월드 노멀, 실측 k 0.55~1.0, 캡 1.0). `MeshBasicMaterial(vertexColors, toneMapped:false)` 키마다 1개, `castShadow`, `position.y = topY − 0.006`, 회전 0 | 완료 (§6 ②③ 참고) |
| §3-3 양면·방향(빌보드 금지) | `pieceYaw` 그대로, 빌보드 없음. facingDot 최소 1.0(4 뷰포트) | 완료 |
| §3-4 키별 W·높이 표 | W 표 그대로. 전체 높이 26개가 표와 ±0.005 이내(최대 체스 1.154 · 장기 1.014). 실루엣 폭 최대 체스 0.745 · 장기 0.811 < 칸 폭 | 완료 |
| §4-1 체스 받침 | `chBase` + 기둥 라테(정본 점 9개) + 무대 금테·중간 금띠·팀 링(0x3F7BFF/0xA45CFF)·배지 메달리온 2(r .126, z ±.158, y .3415)·홈(.54×.010×.056). 받침 1,400 tris/키 | 완료 |
| §4-2 장기 받침 | `octPrismGeo(.40, .22, .018)` 옻칠×진영색 + 윗면 금테 + 팀 링(0x3B7BFF/0xFF5A45, y .105) + 한자 메달리온 2(r .168, z ±.198, y .2215) + 홈. 종류별 장식은 3D에서 뺐어요(함수는 남겨 둠). 받침 520 tris/키 | 완료 |
| §4-3 체스 배지 아틀라스 | 1024² 4×4, 타일 `(흑?6:0)+pnbrqk`. 금테 r112~128 · 에나멜 r0~112 · r104 반짝임 선 · 아이콘 `#FFF6DC` + 진한 외곽선. 아이콘은 **Path2D 경로만** 사용(병사·말머리(`knightHeadShape` 재사용)·주교관+홈·성가퀴 3·5뿔 왕관·십자 왕관), 폰트·이모지 0 | 완료 (6종 구분 육안 확인) |
| §4-4 한자 아틀라스 수정 | 타일 0~13을 팀 링 r104~128 + 금선 r100~104 + 크림 원반 + 900 160px 명조로 다시 그렸어요. 하이라이트·그림자·12px 외곽선 포함. 타일 14·15는 그대로 | 완료 |
| §4-5 메달리온 UV 방향 | +Z 정방향, −Z 180°. 2P flip에서도 앞에 보이는 메달리온이 바르게 서요(flip 스크린샷 확인). `setJanggiGlyphFlip`은 no-op | 완료 |
| §4-6 `mergeFigUV` · 재질 · 반환 계약 · `pieceHeight` · `TRIS_BUDGET` | `mergeFigUV(parts)`(단색 칸 중심 / `own` 원판 UV → 칸 / `flip`). `pieceMatChess.map = badgeAtlas()`(첫 체스 받침을 만들 때 1회). userData `{isPiece,t,side,key,faction,face:hero,body:base,base,hero,proxy,yaw,h,game}`. `TRIS_BUDGET` 체스 4,100 · 장기 3,400 | 완료 |
| §5-1 공격 모션 13종 | B3D·MOTION_SPEC 코드 변경 0. 데모 13회 total = 표 값 그대로(p 640 … k 890), 단계 순서 OK, 잔여 0, 임팩트 13컷 | 완료 |
| §5-2~5-7 VFX·SFX·모션 토글·MOVE·피킹·카메라·2D·로비·저장 | 모두 변경 0, 회귀 통과(§3) | 완료 |
| §6 저장 보존 | 옛 JSON(coins 137·wins 4·stars 2·motion fast) → 그대로 + 새 필드 기본값 | 완료 |
| §7 핸들 확장 | `assets`(heroBuilt/heroFailed/heroSkipped/ready), `battle3d.heroInfo/overlap/readability/atlas`, `sceneCheck` 확장, `info`/`geoInfo` 필드 추가. 기존 이름 모두 유지 | 완료 |
| §8 성능 예산 | 드로우콜 137/135/공격 152(≤145/145/165), 삼각형 최대 158,538(≤165k), 스탠드 ≤ 2,600·받침 ≤ 1,500/800, 공유 52벌. **텍스처 ≤ 16은 영웅 webp를 세면 초과**(§6) | 부분 (텍스처 항목) |
| §9 검증·REPORT·PROPOSALS | 아래 §3 | 완료 |

## 3. 검증 표 (실측)
실행 명령:
```
node --check sw.js                                                                   # OK
python -I tools/test-task005.py . ../_verify/sh-board-battle-task005/out             # 139/139 PASS, exit 0
CHROME_PATH=<playwright chromium-1260 chrome.exe> python -I tools/test-task001.py . ../_verify/sh-board-battle-task005/t001   # exit 0, pageErrors []
```
(Chromium 헤드리스 + SwiftShader WebGL, Windows 11)

| 항목 | 결과 |
|---|---|
| 콘솔 `console.error` · `pageerror` | **0 / 0** — 전 시나리오(4 뷰포트·전투·피킹·토글·2D 폴백 2종·회귀·오프라인). 외부 요청 0 |
| 부팅 assets | 4 뷰포트 모두 `loaded 26 · heroBuilt 26 · heroFailed 0 · ready true` |
| 정적 | `CACHE_NAME v3-1`, PRECACHE 33, sw.js diff 한 줄, meta 3-1, 외부 URL 0, 변경 파일 = index.html·sw.js·README.md·tools/test-task005.py(+REPORT·PROPOSALS), 보호 파일 변경 0, **webp 26장 SHA-1 = `cd2e25c`와 동일**(1,094,126 B) |
| 장면 구성 | 체스·장기 × 4 뷰포트: `planeMeshes 0 · instancedPedestals 0 · baseMeshes 32 · heroMeshes 32 · visible 32 · extrudeHero 32 · fallbackHero 0` |
| 드로우콜(그림자 포함) | 체스 시작 **137** · 장기 시작 **135** · 공격 중 최대 체스(왕) **148** · 장기(포) **152** |
| 삼각형 | 체스 시작 **153,782** · 장기 시작 **131,904** · 공격 중 최대 체스 **158,538** · 장기 136,776 (예산 165,000) |
| 키별 tris | 받침 체스 1,400 · 장기 520 / 스탠드 체스 728~992(점 61~83) · 장기 812~2,096(점 68~173) / 합 체스 2,128~2,392 · 장기 1,332~2,616 |
| textures / geometries | 체스 21 / 51 · 장기(체스 뒤) 38 / 95 — 체스 21 = 영웅 텍스처 12 + 나머지 9 |
| fit (quarter, ndc x) | 폰 ±0.94 · 768×1024 ±0.94 · 1024×768 체스 ±0.94 / 장기 ±0.92(rad 12.14 / 12.27 — v3-0과 같음) · 1280×800 ±0.82 / ±0.77. 4 뷰포트 × quarter·duel·flip 2종 모두 `inside true` |
| 겹침 `overlap()` | 시작: 체스 pairs 0 · worstGap **0.2462** / 장기 pairs 0 · **0.068**. 수업 ch-w1-01·w3-01·w5-01·jg-w1-01·w3-01·w5-01, 체스 5수·장기 4수 진행 후 모두 pairs 0 |
| 가독성 `readability()` (먼 줄 최소 px) | 1024×768: 체스 배지 **17.6** · 아이콘 **9.68** / 장기 메달 **22.58** · 한자 **13.55** — 1280×800: 18.81 · 10.35 / 23.67 · 14.2 (모두 합격선 이상). 참고: 768×1024 16.12·8.87 / 21.44·12.86, 폰 8.88·4.88 / 11.94·7.16 |
| 실제 잡기(2P 탭) | 체스 e4xd5: 단계 순서 OK, wall **732ms**, 31개, VFX 0, view 복원 1e-3 / 장기 卒x兵: **688ms**, 같은 항목 OK |
| 13종 데모 | total = 표(체스 p640 n820 b780 r800 q850 k900 · 장기 z600 g710 e850 m790 p860 r780 k890), 순서·잔여 0, 임팩트 13컷 |
| 모션 모드 | normal→fast→off→normal 라벨·토스트·저장·새로고침 유지, fast 13종 340~491ms(≤ 0.60×), off 레거시 OK |
| 카메라 `#bCam` | quarter↔duel 라벨·저장·토스트·inside |
| 피킹(폰 390×844 터치) | 체스 64/64 · 장기 90/90, 영웅 머리(새 h) 32/32, 실제 탭 내 기물 선택 전부, 왕 머리 탭, 20px 스냅 OK |
| 2D 폴백(WebGL 차단) | 폰·태블릿: 에러 0, `viewMode 2d`, 잡기·무르기·힌트·flip·수업·CPU·`verifyLessons` 54/89 errors [], metrics throw 없음 |
| 3D↔2D 토글 | 판 상태(기물 수·차례·historyLen) 유지, 저장 viewMode |
| 수업·CPU·저장 | 3D 수업 체스·장기 풀이, CPU 쉬움 응수, 저장/이어하기, `verifyLessons()` 54수업 89단계 errors [] |
| 저장 보존 | `shBoardBattle_v2` 옛 JSON(coins 137·wins 4·stars {ch-w0-01:3, jg-w0-03:2}·motion fast) → 그대로, cam quarter·view 3d 기본값 |
| PWA 오프라인 | 하위 경로 `/sh-board-battle/` SW activated·controlled, 캐시 `sh-board-battle-v3-1` 33항목 → 오프라인 새로고침·`?test=1` 모두 로비 14장·체스 3D·스탠드 32(heroBuilt 26 — 오프라인에서도 런타임 윤곽·압출)·공격 모션, 에러 0 |
| 프레임 시간 | 헤드리스 SwiftShader 공격 중 120프레임 평균 250ms(소프트웨어 GL — 참고치일 뿐) |
| 스크린샷 육안 확인 | 4 뷰포트 체스·장기 시작, 갤러리(체스 백·흑 12 + 장기 한 7 + 초 대장군), 임팩트 13, 실제 잡기 2, flip, 마주보기, 2D(체스·장기), 오프라인, 로비 — 영웅이 받침 위에 서 있고, 얼굴이 가리지 않고, 베벨 하이라이트와 실루엣 그림자가 보여요. 배지 6종이 서로 구분돼요 |

## 4. 변경 파일 · 커밋
| 파일 | 변경 |
|---|---|
| `index.html` | v3-1 섹션 신규(윤곽 추출·압출 스탠드·배지 아틀라스·`mergeFigUV`·받침 2종·`makePieceObj`/`pieceHeight`/`pieceGeoInfo` 개편), 한자 아틀라스 타일 0~13 다시 그림, `ensurePieceTex`에 스탠드 빌드 훅, `TRIS_BUDGET`, `setJanggiGlyphFlip` no-op, 버전 표기, 핸들 확장 |
| `sw.js` | `CACHE_NAME` 한 줄 → `sh-board-battle-v3-1` |
| `README.md` | 버전 3-1, 캐시 이름, 영웅 스탠드·배지·한자 메달리온 설명 |
| `tools/test-task005.py` | 신규 E2E(139 체크) |
| `REPORT.md` · `PROPOSALS.md` | 새로 작성 |

- `51b0db6` TASK 005: 3D 입체 받침 + 영웅 아크릴 스탠드(알파 실루엣 압출 양면) · 체스 배지/장기 한자 메달리온 · 팀 링 (sh-board-battle-v3-1)
- (이 문서 커밋) TASK 005: REPORT·PROPOSALS 작성

## 5. 스크린샷 경로 (저장소 밖, 커밋 안 함)
`D:\pickle-junior\_verify\sh-board-battle-task005\out\`
- `{phone,portrait,tab1024,tablet}-{chess,janggi}-start-3d.png`, `*-lobby.png`, `*-chess-{quarter,duel}.png`, `*-{chess,janggi}-2p-flip.png`
- `gallery-chess-w-{p,n,b,r,q,k}.png`, `gallery-chess-b-*.png`, `gallery-janggi-h-{k,r,p,m,e,g,z}.png`, `gallery-janggi-c-k.png`
- `impact-{chess,janggi}-*.png`(13), `impact-real-{chess,janggi}.png`, `chess-after-moves.png`, `janggi-after-moves.png`
- `toggle-chess-2d.png`, `fallback2d-*.png`, `offline-3d-chess.png`, `offline-test1-3d-chess.png`, `report-task005.json`
- 회귀: `..\t001\`

## 6. 미확인·한계 · 정본과 다른 점
**정본과 다르게 한 곳(이유 포함)**
1. **체스 스탠드 RDP ε 상향**: 정본대로 ε 1.5·≤180점으로 하면 체스 시작 장면이 **188,702 tris**가 돼서 §8 예산 165k를 넘어요(정본의 예상치 110~145k는 받침 1,400 × 32 × 그림자 2패스를 빠뜨린 값이에요). 받침 치수·링 분할은 정본 그대로 두고, 스탠드에 키당 삼각형 상한(`HERO_TRIS_CAP` 체스 1,000 · 장기 2,600)을 추가했어요. 같은 "ε +0.25씩" 규칙을 상한까지 반복해요. 그래서 체스 ε는 1.5~4.25(점 61~83)이고, 장기는 정본 그대로 ε 1.5(c_r만 1.75)예요. 실루엣 바깥 2~3px 텍셀은 흰색이라 가장자리 차이는 육안으로 보이지 않았어요(갤러리 4.2 클로즈업 확인).
2. **GPU용 스탠드 텍스처 사본**: 원본 webp는 완전 투명 픽셀(α<128) 아래에 **회색 블록 RGB**(압축 잔여)를 숨기고 있어요. 스탠드가 불투명이라 밉맵이 이 회색을 흰 다이컷 테두리로 번지게 했어요(첫 스크린샷에서 회색 얼룩 확인). 그래서 윤곽 추출 캔버스에서 **α ≥ 128 픽셀은 원본 RGB 그대로**, α < 128 픽셀만 아크릴 흰색(246,250,253)으로 채운 384² `CanvasTexture`를 스탠드 `map`으로 써요. 보이는 그림 픽셀·해상도는 같고, webp 파일·2D 폴백·로비는 원본 그대로예요. 수정 뒤 얼룩이 사라진 걸 확인했어요.
3. **캡 판정**: `normal.z > ±0.85`만으로 판정하면 첫 베벨 띠(normal.z ≈ ±0.92)까지 캡 UV를 받아 실루엣 밖 텍셀을 찍어요. 그래서 "세 점이 캡 평면(|z| = 0.023) 위"라는 조건을 함께 걸었어요.
4. **스탠드 홈 +0.5mm**: 장기 팔각 윗면과 홈 윗면이 같은 평면이라 z-파이팅이 생겨서 홈을 0.0005 올렸어요(`SLOT_LIFT`).
5. **텍스처 ≤ 16장**: 정본 §3-2가 키마다 webp `map`을 요구하므로, 보이는 게임의 영웅 텍스처(체스 12 · 장기 14)가 GPU 텍스처로 더해져요. `renderer.info.memory.textures`는 체스 21(영웅 12 + 나머지 9), 장기(체스를 먼저 띄운 뒤) 38이에요. 영웅 텍스처를 빼면 예산 안이지만, 지표 그대로는 **초과**예요.

**미확인**
- 실기기(갤럭시 탭) 프레임·발열·체감 — 헤드리스 SwiftShader 250ms는 소프트웨어 렌더링 값이라 판단 근거가 아니에요.
- 폰 세로(390×844)의 한자·배지 판독 — 메달 8.9~14px라 글자 판독은 보장 못 해요(TASK 부록 A대로 팀 링·진영 색으로 구분).
- 한자 폰트: 스크린샷에서는 명조 계열로 보이지만, 폰트 스택 중 실제로 어느 폰트가 쓰였는지는 확인하지 않았어요. 갤럭시 탭에서 어떤 폰트로 그려질지도 미확인이에요(스택에 있는 폰트가 하나도 없으면 serif로 대체돼요).
- `file://`로 열면 캔버스 오염으로 26장 모두 둥근 사각 폴백이 될 수 있어요(경로는 구현했지만 http에서만 검증). 배포 주소는 https라 해당 없어요.

## 7. 남은 결정 사항 (한 실장)
- 브랜치 `claude/task-cbc4d89` push(자동워커)와 `main` 머지·배포 검수. 저는 push하지 않았어요.
- §6의 1(체스 ε 상향)과 5(텍스처 예산 해석)를 정본 개정으로 받아들일지 결정해 주세요. 대안은 PROPOSALS 1번이에요.
