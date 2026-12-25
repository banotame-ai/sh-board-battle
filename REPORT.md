# REPORT — TASK 004 진짜 3D 체스·장기 기물 + 기물별 공격 모션 (`sh-board-battle-v3-0`)

## 1. 요약
- 체스 6종·장기 7종 × 2진영을 **진짜 입체 기물**(공유 병합 지오메트리 26벌, 기물당 메시 1개)로 바꿨어요. 3D 모드에서 빌보드 평면·Instanced 받침대는 0개예요. 체스 판은 타일 슬래브 64칸(병합 2메시), 장기 판은 입체 격자선 23개(병합 1메시)로 만들었어요.
- 잡는 수마다 **B3D 전투 연출**(windup→strike→impact→launch→settle)을 13종 고유 모션 표대로 재생해요. 파티클·충격링·별가루·포탄·임팩트 조명이 들어가고, 효과음은 WebAudio 9종이에요. 카메라는 줌인했다가 원래 자리로 정확히 돌아와요. `⚡ 기본/빠름/끔`(저장 `motion`), `📷 쿼터뷰/마주보기`(저장 `camPreset`), `🧊 3D ↔ 🗺️ 2D`(저장 `viewMode`) 버튼을 넣었고, WebGL이 안 되는 기기에서는 자동으로 2D로 바뀌어요.
- 터치 피킹 v2를 넣었어요(프록시 원기둥 레이캐스트 → 판 평면 → 스냅). 규칙 엔진·AI·수업 54개·로비·저장 키는 값을 하나도 바꾸지 않았어요.
- 검증: 신규 `tools/test-task004.py` **97/97 PASS**. 기존 `tools/test-task001.py` exit 0(콘솔·페이지 에러 0). 보호 파일 변경 0. TASK 항목은 **헤드리스 프레임 시간 참고치(≤22ms)** 하나만 빼고 모두 됐어요(§6 참고).

## 2. 요청 대응표
| TASK.md 항목 | 결과 | 상태 |
|---|---|---|
| §0 기준 드로우콜 측정(구현 전) | 기준 `6d271bd` 실측(그림자 패스 포함) 체스 **74 calls / 143,012 tris**, 장기 **106 / 144,548**. 메인 패스만 보면 체스 39 / 71,652, 장기 71 / 73,188 | 완료 |
| §0-1 SW 캐시·앱 버전 | `sw.js`는 `CACHE_NAME = 'sh-board-battle-v3-0'` 한 줄만 바꿨어요(PRECACHE 33항목 그대로). `<meta name="app-version" content="3-0">`, 핸들 `appVersion: '3-0'`, README 표기 | 완료 |
| §1-2 렌더링 구조(Group + 공유 지오메트리 26벌, 재질 2종) | `chessGeo`/`janggiGeo` 캐시 26벌, `pieceMatChess`·`janggiMat`(4×4 한자 아틀라스 1024²). 기물 = `Group` + body Mesh 1개 + 보이지 않는 피킹 프록시. clone·dispose 없음 | 완료 |
| §1-3 성능 예산 | 드로우콜: 체스 시작 **73**, 장기 시작 **71**, 공격 중 최대 **86**(체스 왕)/**84**(장기 포), 모두 ≤95. 삼각형: 체스 71,478 / 장기 36,520 / 공격 중 75,050, 모두 ≤170k. 기물 tris 합(체스 32개) 33,800 ≤ 50,000 | 완료 |
| §1-3 프레임 시간(헤드리스 참고치 ≤22ms) | 헤드리스 Chromium(소프트웨어 GL)에서 공격 중 120프레임 평균 **215.8ms**(최대 250ms). 목표에 못 미치는 **참고치**이고 실기기 값은 미확인이에요. 적응 품질(선택 항목)은 구현하지 않았어요 → PROPOSALS | 부분 |
| §2 파일 범위·보호 파일 | `index.html`·`sw.js`(1줄)·`README.md`·`REPORT.md`·`PROPOSALS.md`·`tools/test-task004.py`만 바꿨어요. `git diff 4d47abc -- <보호 파일 전부>` 결과 0줄 | 완료 |
| §3-1 체스 6종 조형 | 회전체(Lathe)+압출 실루엣, 상아/흑요석 + 금장. tris: p 872 · n 1408 · b 1024 · r 996 · q 1740 · k 1328(예산 안, `flat:false`) | 완료 |
| §3-2 장기 7종 조형 | 팔각 두께 패(ExtrudeGeometry) + 한자 각인 아틀라스 + 종류별 장식. tris: k 1036 · r 636 · p 572 · m 624 · e 468 · g 344 · z 392 | 완료 |
| §3-3 조명·재질 | 기존 sRGB+ACES, 3점 조명, PMREM, 2048 그림자 유지. 재질 수치는 정본 그대로 | 완료 |
| §3-4 보드 입체화 | 체스 타일 슬래브 64칸(밝음/어둠 병합 2메시). 좌표 문자는 **프레임 안쪽 CanvasTexture 스트립** 방식을 골랐어요(UV 조정보다 글자가 선명하고 타일 텍스처를 건드리지 않아서). 장기는 격자선 23개를 병합 1메시로 | 완료 |
| §4-1 카메라 프리셋 | `CAM_PRESETS` quarter(기본)/duel, `#bCam` 라벨·토스트·저장. 3뷰포트 × 2프리셋 × flip 모두 `fit.inside` true(폰 NDC x ±0.94) | 완료 |
| §4-2 터치 피킹 v2 | 프록시 레이캐스트 + 판 평면 + 22px 스냅. 화면상 거리가 가장 가까운 후보를 골라요. 폰 실측: 체스 칸 64/64, 장기 90/90, 기물 꼭대기 탭 32/32, 왕 머리 탭 OK | 완료 |
| §5-1~5-4 B3D 디렉터 + 13종 모션 | 모션 표(W,S,I,H,L,R,T) 그대로. 데모 13종 총 시간 = 표 값(±0%), 단계 순서 OK, 끝나면 VFX·데모 객체 0. 실제 잡기 실측: 체스 e4xd5 834ms, 장기 卒x兵 608ms | 완료 |
| §5-5 VFX 풀 | Points 48 + 링 2 + 별 8 + 포탄 1 + PointLight 1 고정 풀. 쉬는 동안 전부 0인 것을 확인했어요 | 완료 |
| §5-6 WebAudio 9종 | `noise()` 합성 + place/hop/dash/slam/slash/boom/hit/pop/thump, `data.sound` 존중. §0-1 요약표엔 `trail`, §5-6 정본표엔 `thump`라서 **정본표(§5-6)를 따랐어요** | 완료 |
| §5-7 모션 모드 | `#bMotion` normal→fast→off 순환, 토스트·저장·새로고침 유지. fast 13종 340~491ms(fast 기사 448 ≤ 0.6×820). off는 기존 0.42s hop 레거시(애니 시계 420ms, 카메라 변화 0) | 완료 |
| §5 일반 이동 리듬 | MOVE_SPEC 220~320ms, 캐슬링 300ms 슬라이드, 승진 연출 | 완료 |
| §6 R2D 2D 폴백 + 토글 | `#c2d` Canvas2D(dpr ≤2). 일러스트 기물을 쓰고, 못 읽으면 글자로 대신 그려요. `webgl→null` 강제 환경에서 에러 0으로 부팅 · 잡기 · 무르기 · 힌트 · flip 피킹 · 수업 · CPU 모두 통과. 게임 중 3D↔2D 전환해도 판 상태 유지 | 완료 |
| §7 저장 스키마·보존 | `motion`·`camPreset`·`viewMode`는 로드할 때 기본값으로 병합해요(허용값 검증). 옛 JSON(coins 137·wins 4·stars) 그대로 보존. 키·기존 필드 변경 0 | 완료 |
| §8 핸들 확장 | metrics(calls/triangles/viewMode/motion/battle/webgl/frameMs), view, pieceFacing, geoInfo, appVersion, viewMode/camPreset/motionMode/webgl, setView, setCamPreset, motion{mode,setMode,cycleMode,state,stats,demo,spec,reset}, battle3d, pickAt, pieceTopScreen. 기존 이름 전부 유지 | 완료 |
| §9 검증 | 아래 §3 | 완료 |
| §11 DoD 1~6 | 1~6 충족(프레임 시간 참고치는 위 '부분' 참고) | 완료 |

## 3. 검증 표
| 항목 | 결과 |
|---|---|
| JS 구문 | 인라인 스크립트 `new Function` 파싱 오류 0, `node --check sw.js` OK |
| 폰 390×844 · 태블릿 1024×768 · 1280×800 콘솔/페이지 에러 | 전체 시나리오(3D·2D 폴백·오프라인 포함) `console.error` **0** · `pageerror` **0** |
| 외부 요청 | 0(모든 요청 same-origin) |
| 드로우콜(그림자 포함) | 기준 74/106 → 이번 **73 / 71**(체스/장기 시작), 공격 중 최대 86 |
| 삼각형 | 기준 143,012/144,548 → 이번 **71,478 / 36,520** |
| facingDot(정면 보기) | 세 뷰포트 × 체스·장기 32개 모두 1.0 |
| 실플레이 | 셀 탭 이동 → 잡기 연출 → 무르기 → 힌트 → 수업 풀이(체스·장기) → CPU 쉬움 응수 → 저장/이어하기 통과 |
| 수업 엔진 전수 | `verifyLessons` 54수업 89단계 errors `[]`(3D·2D 둘 다) |
| 기존 저장 보존 | 옛 `shBoardBattle_v2` JSON을 심고 새로고침 → coins 137 · wins 4 · stars 그대로, 새 필드 기본값 |
| PWA 오프라인 | 하위 경로 `/sh-board-battle/`: SW activated · 캐시 `sh-board-battle-v3-0` 33항목 · 오프라인 재접속 시 로비 기물 14 · 체스 3D(73 calls) · 공격 모션 재생 · 쿼리(`?test=1`) 오프라인 OK |
| 회귀 | `tools/test-task001.py` exit 0, consoleErrors/pageErrors `[]` |
| 스크린샷 직접 확인 | 로비, 체스·장기 시작 3D(3뷰포트), 갤러리 13장, 임팩트 13장(타격 프레임: 줌인·충격링·별·피격자 날아감), 실제 잡기, 2P flip, 마주보기, 2D 체스·장기·폴백 로비, 오프라인 3D — 겹침·잘림·검은 화면 없음 |

실행한 명령:
```
python -I tools/test-task004.py . ../_verify/sh-board-battle-task004/out      # 97/97 PASS
CHROME_PATH=<playwright chromium> python -I tools/test-task001.py . ../_verify/sh-board-battle-task004/t001   # exit 0
node --check sw.js
git diff --stat 4d47abc HEAD -- <보호 파일 전부>                                # 0줄
```

## 4. 변경 파일 · 커밋
| 파일 | 변경 |
|---|---|
| `index.html` | 수정(+1,476/−92줄, 310,851 B): 3D 기물·보드·카메라·피킹 v2·B3D·VFX·SFX·R2D·토글·핸들 |
| `sw.js` | `CACHE_NAME` → `sh-board-battle-v3-0` 한 줄 |
| `README.md` | v3 소개·캐시 표기 |
| `tools/test-task004.py` | 신규 E2E 검증 스크립트 |
| `REPORT.md` · `PROPOSALS.md` | 새로 작성 |

- `7d9e8b3` TASK 004: 진짜 3D 체스·장기 기물 + 기물별 공격 모션 13종 + 2D 폴백 (sh-board-battle-v3-0)
- (이 보고서 커밋) TASK 004: REPORT·PROPOSALS 작성

## 5. 스크린샷 경로 (저장소에 커밋하지 않음)
`D:\pickle-junior\_verify\sh-board-battle-task004\out\` — `{phone,tab1024,tablet}-{chess,janggi}-start-3d.png`, `*-2p-flip.png`, `*-duel.png`, `gallery-{chess,janggi}-*.png`(13), `impact-{chess,janggi}-*.png`(13), `impact-real-{chess,janggi}.png`, `fallback2d-*.png`, `offline-3d-chess.png`, `*-lobby.png`, 상세 결과 `report-task004.json`.

## 6. 설계 결정 · 미확인 · 한계
- **실기기(갤럭시 탭) 60fps는 미확인이에요.** 헤드리스 프레임 간격 215ms는 소프트웨어 렌더링 값이라 실제 GPU 성능을 보여 주지 못해요. 드로우콜·삼각형이 기준보다 줄었다(장기 tris −75%)는 점까지만 확인했어요.
- 적응 품질(`setPixelRatio(1.25)`, 선택 항목)은 구현하지 않았어요.
- 헤드리스에서는 프레임이 느려서 실시간 tween을 쓰고, 단계를 건너뛰어도 **타격 프레임은 반드시 거치도록** 했어요. 임팩트 스크린샷은 '타격 프레임을 그린 직후 rAF를 잠시 멈추는' 테스트 전용 방법으로 찍었어요(앱 코드는 그대로).
- fast 모드 공식대로면 졸 잡기가 328ms라서 하한을 **340ms**로 고정했어요(정본 범위 340~520ms에 맞추려고).
- `off` 레거시의 시간 판정은 벽시계(헤드리스 1.8s) 대신 애니메이션 시계(420ms)로 했어요.
- 장기 장식은 기물 로컬 '먼 쪽'에 두고, 2P 시점을 돌리면 한자 UV(uvA/uvB)를 바꿔 글자가 늘 바로 보이게 했어요.
- 원래 있던 버그를 함께 고쳤어요: `ovLast`/`ovHint`를 인자 4개로 부르면 NaN 좌표가 되던 문제(이제 객체와 인자 4개 둘 다 받아요).
- 원래부터 그랬던 동작: 장기로 바꿔도 체스 기물 루트는 숨긴 채 남아 있어요(sceneCheck 64개). 렌더링에는 영향 없어요.
- duel 프리셋(pol 1.20)은 정본 식 그대로라 쿼터뷰보다 위에서 내려다보는 시점이에요. 시각 검수상 문제는 없어요.

## 7. 남은 결정 사항 (한 실장)
- 브랜치 `claude/task-4d47abc` push(자동워커)와 `main` 머지·배포 — 저는 push하지 않았어요.
- 실기기(갤럭시 탭 크롬 설치 앱)에서 공격 모션 프레임·효과음 크기를 직접 확인해 주세요.
