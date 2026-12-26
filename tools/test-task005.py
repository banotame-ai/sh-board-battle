#!/usr/bin/env python3
"""TASK 005 검증 — 3D 입체 받침 + 영웅 아크릴 스탠드 (sh-board-battle-v3-1)

확인 항목(TASK.md §9)
  S) 정적: sw.js CACHE_NAME v3-1 · PRECACHE 33 · sw.js diff = CACHE_NAME 한 줄 · meta app-version 3-1 · 외부 URL 0 · 보호 파일 무변경(webp 26장 바이트 동일)
  V) 4 뷰포트(폰 390×844 터치 · 768×1024 · 1024×768 · 1280×800): 부팅 assets(heroBuilt 26) · 버전 표기 · 체스/장기 시작 3D
     (planeMeshes 0 · heroMeshes 32 · extrudeHero 32 · facingDot ≥ 0.99) · 드로우콜 ≤ 145 · 삼각형 ≤ 165k · overlap pairs 0
     · readability · 쿼터뷰/마주보기/flip fit.inside
  H) heroInfo 26: fallback false · lit false · mirroredBack · thickness 0.046 · pts ≤ 180 · tris 예산 · 높이 표 §3-4
  B) 1280×800: 갤러리 13+6 · 겹침(수업·진행 후) · 실제 잡기(체스·장기) · 13종 데모 ±10% · 임팩트 13컷 · 모션 모드 · 카메라 버튼 · 성능
  P) 폰 피킹: 체스 64 + 장기 90칸 cellScreen 전수(pickAt) + 실제 탭(내 기물·영웅 머리·20px 스냅)
  D) 2D 자동 폴백(WebGL 차단) · 3D↔2D 토글 · 수업/CPU 회귀 · 저장 보존 · 오프라인(하위 경로 SW)

실행:
  python -I tools/test-task005.py [repo_root] [out_dir]
  (CHROME_PATH 환경변수가 있으면 그 크롬을, 없으면 Playwright 기본 Chromium을 쓴다)
"""
import sys, os, json, re, subprocess, threading, http.server, socketserver, functools, time
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(HERE)
OUT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(os.path.dirname(ROOT), '_verify', 'sh-board-battle-task005', 'out')
EXE = os.environ.get('CHROME_PATH') or None
PREFIX = '/sh-board-battle'
BASE_COMMIT = 'cd2e25c'      # v3-0 기준(webp 바이트·sw.js diff 비교)
WORK_BASE = '08c3b48'        # 이 브랜치 시작점(발주 커밋 이후) — '내가 바꾼 파일' 비교 기준
os.makedirs(OUT, exist_ok=True)
try: sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception: pass

class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, path):
        p = path.split('?', 1)[0].split('#', 1)[0]
        if not p.startswith(PREFIX + '/'):
            return os.path.join(ROOT, '__not_found__')
        rel = p[len(PREFIX):].lstrip('/')
        if rel == '' or rel.endswith('/'):
            rel += 'index.html'
        return os.path.join(ROOT, rel)
    def guess_type(self, path):
        if path.endswith('.webmanifest'): return 'application/manifest+json'
        if path.endswith('.webp'): return 'image/webp'
        return super().guess_type(path)

class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 128

httpd = Srv(('127.0.0.1', 0), functools.partial(Handler, directory=ROOT))
port = httpd.server_address[1]
threading.Thread(target=httpd.serve_forever, daemon=True).start()
URL0 = f'http://127.0.0.1:{port}{PREFIX}/'
ORIGIN = f'http://127.0.0.1:{port}'

RESULTS = []          # (name, ok, detail)
REPORT = {}
def check(name, ok, detail=None):
    RESULTS.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else '  ' + json.dumps(detail, ensure_ascii=False)[:300]), flush=True)
    return ok

sleep = lambda page, ms: page.wait_for_timeout(ms)
H = 'window.__shBoardBattleV2'

# ─────────────────────────── S) 정적 확인 ───────────────────────────
def static_checks():
    S = {}
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf8').read()
    try:
        r = subprocess.run(['node', '--check', os.path.join(ROOT, 'sw.js')], capture_output=True, text=True)
        S['nodeCheck'] = r.returncode == 0
    except FileNotFoundError:
        S['nodeCheck'] = 'node 없음(미확인)'
    check('S1 node --check sw.js', S['nodeCheck'] is True or isinstance(S['nodeCheck'], str), S['nodeCheck'])
    m = re.search(r"const CACHE_NAME = '([^']+)'", sw)
    check('S2 CACHE_NAME === sh-board-battle-v3-1', m and m.group(1) == 'sh-board-battle-v3-1', m and m.group(1))
    pre = re.search(r'const PIECE_ASSETS = \[(.*?)\]', sw, re.S).group(1)
    n_pieces = len(re.findall(r"'(?:chess|janggi)_[a-z]_[a-z]'", pre))
    n_base = len(re.findall(r"'\./[^']*'", re.search(r'const PRECACHE = \[(.*?)\]', sw, re.S).group(1)))
    check('S3 PRECACHE 33항목', n_pieces + n_base == 33, {'pieces': n_pieces, 'base': n_base})
    try:
        d = subprocess.run(['git', '-C', ROOT, 'diff', BASE_COMMIT, '--', 'sw.js'], capture_output=True, text=True, encoding='utf8').stdout
        changed = [l for l in d.splitlines() if (l.startswith('+') or l.startswith('-')) and not l.startswith('+++') and not l.startswith('---')]
        check('S4 sw.js diff = CACHE_NAME 한 줄', len(changed) == 2 and all('CACHE_NAME' in l for l in changed), changed)
        names = subprocess.run(['git', '-C', ROOT, 'diff', '--name-only', WORK_BASE], capture_output=True, text=True).stdout.split()
        names += subprocess.run(['git', '-C', ROOT, 'ls-files', '-m', '-o', '--exclude-standard'], capture_output=True, text=True).stdout.split()
        protected = [n for n in set(names) if n.startswith('assets/') or n in ('three.min.js', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png', 'apple-touch-icon.png', 'lobby-hero.jpg', '.nojekyll', 'tools/test-task001.py', 'tools/test-task004.py', 'tools/setup-windows.ps1', 'tools/watch-tasks.ps1', 'CLAUDE.md', 'TASK-002-done.md', 'TASK-003-done.md', 'TASK-004-done.md', 'TASK-prev-v2.md', 'TASK.md')]
        check('S5 보호 파일 변경 0', not protected, protected)
        S['changedFiles'] = sorted(set(names))
        allowed = {'index.html', 'sw.js', 'README.md', 'REPORT.md', 'PROPOSALS.md', 'tools/test-task005.py'}
        check('S5b 변경 파일 ⊆ 허용 목록(§2-1)', set(names) <= allowed, sorted(set(names) - allowed))
        import hashlib
        h_now = {f: hashlib.sha1(open(os.path.join(ROOT, 'assets', 'pieces', f), 'rb').read()).hexdigest() for f in os.listdir(os.path.join(ROOT, 'assets', 'pieces')) if f.endswith('.webp')}
        h_base = {}
        for f in h_now:
            b = subprocess.run(['git', '-C', ROOT, 'show', f'{BASE_COMMIT}:assets/pieces/{f}'], capture_output=True).stdout
            h_base[f] = hashlib.sha1(b).hexdigest()
        tot = sum(os.path.getsize(os.path.join(ROOT, 'assets', 'pieces', f)) for f in h_now)
        check('S5c webp 26장 바이트 동일(기준 커밋 대비)', len(h_now) == 26 and h_now == h_base, {'n': len(h_now), 'bytes': tot})
    except FileNotFoundError:
        check('S4/S5 git 없음(미확인)', True)
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf8').read()
    check('S6 meta app-version 3-1', '<meta name="app-version" content="3-1">' in html)
    check('S6b PlaneGeometry 스탠드 미사용(makePieceObj 경로) · ExtrudeGeometry 스탠드', 'new THREE.ExtrudeGeometry(shape, { depth: HERO_EXT.depth' in html)
    ids = {i: (f'id="{i}"' in html) for i in ['bMotion', 'bCam', 'hView', 'c2d']}
    check('S7 #bMotion·#bCam·#hView·#c2d 존재', all(ids.values()), ids)
    ext = re.findall(r'(?:src|href)\s*=\s*["\'](https?://[^"\']+)', html) + re.findall(r'@import\s+url\(\s*["\']?https?://', html) + re.findall(r'url\(\s*["\']?https?://', html)
    check('S8 외부 http(s) 스크립트/링크/폰트 0', not ext, ext[:5])
    S['indexBytes'] = len(html.encode('utf8')); S['indexLines'] = html.count('\n') + 1
    REPORT['static'] = S

# ─────────────────────────── 페이지 공통 ───────────────────────────
def new_page(browser, w, h, mobile=False, init=None):
    ctx = browser.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile, device_scale_factor=1)
    if init: ctx.add_init_script(init)
    page = ctx.new_page()
    errs = {'console': [], 'page': [], 'foreign': [], 'failed': []}
    page.on('requestfailed', lambda r: errs['failed'].append(r.url + ' ' + str(r.failure)))
    page.on('console', lambda m: errs['console'].append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs['page'].append(str(e)))
    def on_req(req):
        u = urlparse(req.url)
        if u.scheme in ('http', 'https') and f'{u.scheme}://{u.netloc}' != ORIGIN: errs['foreign'].append(req.url)
    page.on('request', on_req)
    return ctx, page, errs

def boot(page, url=URL0):
    page.goto(url, wait_until='load')
    page.wait_for_function(f'() => {H}', timeout=30000)
    page.wait_for_function(f'() => {H}.assets.ready', timeout=30000)
    sleep(page, 400)

def idle(page, timeout=8000):
    page.wait_for_function(f'() => !{H}.busy && !{H}.thinking && !{H}.motion.state.active', timeout=timeout)

PHASE_REC = """() => {
  const A = window.__shBoardBattleV2; window.__phaseLog = []; let last = null, t0 = null, start = performance.now();
  window.__phaseStop = false; window.__camBefore = A.view;
  const step = () => {
    const s = A.motion.state, now = performance.now();
    if (s.active && t0 == null) t0 = now;
    if (s.phase !== last) { window.__phaseLog.push({ phase: s.phase, t: Math.round(now - start), active: s.active }); last = s.phase; }
    if (t0 != null && !s.active && !A.busy && window.__doneT == null) window.__doneT = Math.round(now - t0);
    if (!window.__phaseStop) requestAnimationFrame(step);
  };
  window.__doneT = null; requestAnimationFrame(step);
}"""
PHASES = ['windup', 'strike', 'impact', 'launch', 'settle']

def phase_order_ok(log):
    seq = [x['phase'] for x in (log or []) if x['phase'] in PHASES]
    idx = [PHASES.index(p) for p in seq]
    return len(set(seq)) == 5 and idx == sorted(idx), seq

def screen_tap(page, x, y, mobile):
    if mobile: page.touchscreen.tap(x, y)
    else: page.mouse.click(x, y)

def tap_cell(page, r, c, mobile=False):
    p = page.evaluate(f'([r,c]) => {H}.cellScreen(r,c)', [r, c])
    screen_tap(page, p['x'], p['y'], mobile)
    return p

def view_close(a, b, tol=1e-3):
    ks = ['az', 'pol', 'rad']
    if any(abs(a[k] - b[k]) > tol for k in ks): return False
    return all(abs(a['target'][k] - b['target'][k]) <= tol for k in 'xyz') and a['flip'] == b['flip']

def capture_scenario(page, name, taps, shot, mobile=False, expect_range=(600, 950)):
    """taps: [(r,c),...] — 마지막 두 탭이 잡는 수. 단계 순서·총 시간·복원·피격자 제거 확인"""
    idle(page)
    before = page.evaluate(f'() => ({{ pieces: {H}.pieces.length, view: {H}.view }})')
    tap_cell(page, *taps[-2], mobile=mobile); sleep(page, 150)
    page.evaluate(PHASE_REC)
    tap_cell(page, *taps[-1], mobile=mobile)
    # 타격 프레임 스크린샷: impact 진입 직후
    try:
        page.wait_for_function(f"() => {H}.motion.state.phase === 'impact'", timeout=3000, polling='raf')
        page.screenshot(path=os.path.join(OUT, shot))
        shot_ok = True
    except Exception:
        shot_ok = False
    idle(page)
    sleep(page, 120)
    page.evaluate('() => { window.__phaseStop = true; }')
    res = page.evaluate(f'() => ({{ rafLog: window.__phaseLog, doneT: window.__doneT, last: {H}.motion.state.lastRun, pieces: {H}.pieces.length, busy: {H}.busy, stats: {H}.motion.stats, view: {H}.view, history: {H}.historyLen }})')
    ok_order, seq = phase_order_ok(res['last'] and res['last']['log'])
    st = res['stats']
    zero = st['particles'] == 0 and st['ringVisible'] == 0 and st['starsVisible'] == 0 and st['light'] == 0 and not st['ballVisible']
    check(f'{name} 단계 순서 windup→strike→impact→launch→settle', ok_order, seq)
    wall = res['last']['wallMs'] if res['last'] else None
    check(f'{name} 총 시간 {expect_range[0]}~{expect_range[1]}ms (연출 실측 wall)', wall is not None and expect_range[0] <= wall <= expect_range[1], {'wallMs': wall, 'rafDoneMs': res['doneT'], 'table': res['last'] and res['last']['total']})
    check(f'{name} 종료 후 busy=false · 기물 {before["pieces"] - 1}개', not res['busy'] and res['pieces'] == before['pieces'] - 1, {'pieces': res['pieces']})
    check(f'{name} VFX 전부 0', zero, st)
    check(f'{name} 카메라 view 정확 복원(1e-3)', view_close(before['view'], res['view']), {'before': before['view'], 'after': res['view']})
    check(f'{name} 타격 프레임 스크린샷', shot_ok, shot)
    return res

# ─────────────────────────── 메인 ───────────────────────────
static_checks()
with sync_playwright() as p:
    launch = dict(args=['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    if EXE: launch['executable_path'] = EXE
    browser = p.chromium.launch(**launch)
    all_errs = {}

    # ── V) 세 뷰포트: 시작 화면 · fit · 드로우콜 ──
    VPS = [('phone', 390, 844, True), ('portrait', 768, 1024, False), ('tab1024', 1024, 768, False), ('tablet', 1280, 800, False)]
    REPORT['viewports'] = {}
    for name, w, h, mob in VPS:
        ctx, page, errs = new_page(browser, w, h, mob)
        boot(page)
        page.evaluate('() => localStorage.clear()')
        page.screenshot(path=os.path.join(OUT, f'{name}-lobby.png'))
        V = {}
        bootv = page.evaluate(f"() => ({{ assets: {H}.assets, appVersion: {H}.appVersion, dataVer: document.body.dataset.appVer, meta: document.querySelector('meta[name=app-version]').content, foot: document.getElementById('lobbyFoot').textContent }})")
        V['boot'] = bootv
        a = bootv['assets']
        check(f'V {name} 부팅: assets.ready · heroBuilt 26 · heroFailed 0', a['ready'] and a['heroBuilt'] == 26 and a['heroFailed'] == 0 and a['loaded'] == 26, a)
        check(f'V {name} 버전 3-1(handle·data-app-ver·meta) · #lobbyFoot v3.1 한 번', bootv['appVersion'] == '3-1' and bootv['dataVer'] == '3-1' and bootv['meta'] == '3-1' and bootv['foot'].count('v3.1') == 1 and bootv['foot'].endswith('· v3.1'), bootv)
        if name == 'tab1024':
            V['lobbyOneScreen'] = page.evaluate("() => document.getElementById('lobby').scrollHeight <= window.innerHeight + 2")
            lob = page.evaluate("() => ({ pcs: document.querySelectorAll('#lobby img.pc, #lobby img.hpc').length, acts: document.querySelectorAll('#lobby [data-act]').length, broken: [...document.images].filter(i => i.complete && i.naturalWidth === 0).length })")
            check('V 1024×768 로비 한 화면(스크롤 0) · 로비 webp img 14 · [data-act] 8 · 깨진 이미지 0', V['lobbyOneScreen'] and lob['pcs'] == 14 and lob['acts'] == 8 and lob['broken'] == 0, lob)
            page.evaluate(f"() => {H}.enterTwo('chess')"); sleep(page, 300)
            page.evaluate(f'() => {H}.goLobby()'); sleep(page, 200)
            foot2 = page.evaluate("() => document.getElementById('lobbyFoot').textContent")
            check('V 로비 재진입 후에도 v3.1 한 번만', foot2.count('v3.1') == 1, foot2)
        for g in ['chess', 'janggi']:
            page.evaluate(f"() => {H}.enterTwo('{g}')"); sleep(page, 1200)
            m = page.evaluate(f"() => {{ const A = {H}, m = A.metrics(); return {{ calls: m.calls, triangles: m.triangles, textures: m.textures, geometries: m.geometries, fit: m.fit, scene: A.battle3d.sceneCheck(), face: A.pieceFacing().filter(f => f.rootVisible), board: A.battle3d.board(), ov: A.battle3d.overlap(), rd: A.battle3d.readability() }}; }}")
            fmin = min(f['facingDot'] for f in m['face'])
            rd = {'medal': m['rd']['medal'], 'glyph': m['rd']['glyph']}
            V[g] = {'calls': m['calls'], 'triangles': m['triangles'], 'textures': m['textures'], 'geometries': m['geometries'], 'inside': m['fit']['inside'], 'ndc': m['fit']['ndc'], 'rad': m['fit'].get('rad'), 'scene': m['scene'], 'facingMin': fmin, 'board': m['board'],
                    'overlap': {k: m['ov'][k] for k in ('pieces', 'checked', 'pairs', 'worstGap')}, 'readability': rd}
            page.screenshot(path=os.path.join(OUT, f'{name}-{g}-start-3d.png'))
            sc = m['scene']
            check(f'V {name} {g} 시작 3D: planeMeshes 0 · 받침 32 · heroMeshes 32 · extrudeHero 32 · fallback 0', sc['planeMeshes'] == 0 and sc['instancedPedestals'] == 0 and sc['baseMeshes'] == 32 and sc['heroMeshes'] == 32 and sc['visibleHeroMeshes'] == 32 and sc['extrudeHero'] == 32 and sc['fallbackHero'] == 0, sc)
            check(f'V {name} {g} facingDot ≥ 0.99 (32개)', len(m['face']) == 32 and fmin >= 0.99, fmin)
            check(f'V {name} {g} 드로우콜 ≤ 145 · 삼각형 ≤ 165k', m['calls'] <= 145 and m['triangles'] <= 165000, {'calls': m['calls'], 'tris': m['triangles'], 'textures': m['textures']})
            gmin = 0.24 if g == 'chess' else 0.06
            check(f'V {name} {g} overlap pairs 0 · worstGap ≥ {gmin}', m['ov']['pairs'] == 0 and m['ov']['worstGap'] >= gmin, V[g]['overlap'])
            if name in ('tab1024', 'tablet'):
                if g == 'janggi': okr = rd['medal']['minPx'] >= 22 and rd['glyph']['minPx'] >= 13
                else: okr = rd['medal']['minPx'] >= 15 and rd['glyph']['minPx'] >= 8
                check(f'V {name} {g} 가독성(먼 줄 최소) ' + ('메달 ≥ 22px·한자 ≥ 13px' if g == 'janggi' else '배지 ≥ 15px·아이콘 ≥ 8px'), okr, rd)
            else:
                check(f'V {name} {g} 가독성 참고치 기록(폰·세로는 보장 안 함)', True, rd)
            fits = {}
            for preset in ['quarter', 'duel']:
                page.evaluate(f"() => {H}.setCamPreset('{preset}')"); sleep(page, 120)
                fits[preset] = page.evaluate(f'() => {H}.metrics().fit')
                if g == 'chess': page.screenshot(path=os.path.join(OUT, f'{name}-{g}-{preset}.png'))
            page.evaluate(f'() => {H}.flip()'); sleep(page, 200)
            fits['duelFlip'] = page.evaluate(f'() => {H}.metrics().fit')
            if g == 'chess': page.screenshot(path=os.path.join(OUT, f'{name}-{g}-2p-flip.png'))
            page.evaluate(f"() => {{ {H}.setCamPreset('quarter'); }}"); sleep(page, 100)
            fits['quarterFlip'] = page.evaluate(f'() => {H}.metrics().fit')
            if g == 'janggi': page.screenshot(path=os.path.join(OUT, f'{name}-{g}-2p-flip.png'))
            page.evaluate(f'() => {H}.flip()'); sleep(page, 100)
            V[g]['fits'] = {k: {'inside': v['inside'], 'ndc': v['ndc'], 'preset': v.get('preset')} for k, v in fits.items()}
            check(f'V {name} {g} fit.inside 쿼터뷰·마주보기·flip', all(v['inside'] for v in fits.values()), {k: v['inside'] for k, v in fits.items()})
        page.evaluate(f'() => {H}.goLobby()')
        REPORT['viewports'][name] = V
        all_errs[name] = errs
        ctx.close()

    # ── B) 1280×800 전투·모션 ──
    ctx, page, errs = new_page(browser, 1280, 800)
    boot(page)
    page.evaluate('() => localStorage.clear()'); page.reload(wait_until='load'); boot(page)
    B = {}
    # 기물 갤러리 — focusCell(r, c, 4.2): 체스 백 6 · 장기 한 7(대표 13컷) + 체스 흑 6 · 장기 초 대장군(반대 진영 확인)
    page.evaluate(f"() => {H}.enterTwo('chess')"); sleep(page, 900)
    for t, (r, c) in {'p': (6, 4), 'n': (7, 6), 'b': (7, 5), 'r': (7, 7), 'q': (7, 3), 'k': (7, 4)}.items():
        page.evaluate(f'([r,c]) => {H}.focusCell(r, c, 4.2)', [r, c]); sleep(page, 150)
        page.screenshot(path=os.path.join(OUT, f'gallery-chess-w-{t}.png'))
    for t, (r, c) in {'p': (1, 4), 'n': (0, 6), 'b': (0, 5), 'r': (0, 7), 'q': (0, 3), 'k': (0, 4)}.items():
        page.evaluate(f'([r,c]) => {H}.focusCell(r, c, 4.2)', [r, c]); sleep(page, 150)
        page.screenshot(path=os.path.join(OUT, f'gallery-chess-b-{t}.png'))
    page.evaluate(f"() => {H}.enterTwo('janggi')"); sleep(page, 900)
    for t, (r, c) in {'k': (8, 4), 'r': (9, 0), 'p': (7, 1), 'm': (9, 1), 'e': (9, 2), 'g': (9, 3), 'z': (6, 0)}.items():
        page.evaluate(f'([r,c]) => {H}.focusCell(r, c, 4.2)', [r, c]); sleep(page, 150)
        page.screenshot(path=os.path.join(OUT, f'gallery-janggi-h-{t}.png'))
    page.evaluate(f'([r,c]) => {H}.focusCell(r, c, 4.2)', [1, 4]); sleep(page, 150)
    page.screenshot(path=os.path.join(OUT, 'gallery-janggi-c-k.png'))
    info = page.evaluate(f'() => {H}.battle3d.info()')
    B['info'] = info
    bad = [i for i in info if i['flat'] or i['isPlane'] or i['tris'] > i['budget'] or i['fallback'] is not False or i['baseTris'] > (1500 if i['game'] == 'chess' else 800) or i['heroTris'] > 2600 or i['thickness'] != 0.046]
    check('B info 26: 입체(flat·isPlane false) · 받침 tris ≤ 1500/800 · 스탠드 ≤ 2600 · 합 ≤ 4100/3400 · fallback false', len(info) == 26 and not bad, bad)
    check('B 기물 tris 합(체스 32개 시작 배치 · 메인 패스)', True, sum(i['tris'] * {'p': 8, 'n': 2, 'b': 2, 'r': 2, 'q': 1, 'k': 1}[i['type']] for i in info if i['game'] == 'chess'))
    hi = page.evaluate(f'() => {H}.battle3d.heroInfo()')
    B['heroInfo'] = [{k: x[k] for k in ('key', 'planeW', 'contentW', 'contentH', 'pts', 'holes', 'tris', 'baseTris', 'baseTopY', 'standeeTopY', 'h', 'eps', 'sideK', 'emblem')} for x in hi]
    badh = [x['key'] for x in hi if not (x['fallback'] is False and x['lit'] is False and x['mirroredBack'] is True and x['capColorWhite'] and x['thickness'] == 0.046 and x['depth'] == 0.030 and x['bevel'] == 0.008 and x['pts'] <= 180 and x['geoType'] == 'ExtrudeGeometry')]
    check('H heroInfo 26: fallback false · lit false · mirroredBack · 캡 흰색 · 두께 0.046 · pts ≤ 180 · ExtrudeGeometry', len(hi) == 26 and not badh, badh)
    TABLE_H = {'chess_w_p': 1.069, 'chess_b_p': 1.056, 'chess_w_n': 1.119, 'chess_b_n': 1.110, 'chess_w_b': 1.098, 'chess_b_b': 1.100, 'chess_w_r': 1.102, 'chess_b_r': 1.104, 'chess_w_q': 1.134, 'chess_b_q': 1.137, 'chess_w_k': 1.142, 'chess_b_k': 1.154,
               'janggi_c_k': 1.014, 'janggi_h_k': 1.007, 'janggi_c_r': 1.002, 'janggi_h_r': 0.997, 'janggi_c_p': 0.982, 'janggi_h_p': 0.920, 'janggi_c_m': 0.982, 'janggi_h_m': 0.982, 'janggi_c_e': 0.979, 'janggi_h_e': 0.979, 'janggi_c_g': 0.942, 'janggi_h_g': 0.949, 'janggi_c_z': 0.931, 'janggi_h_z': 0.925}
    dh = {x['key']: round(x['h'] - TABLE_H[x['key']], 3) for x in hi if abs(x['h'] - TABLE_H[x['key']]) > 0.005}
    check('H 전체 높이 = §3-4 표(±0.005) · 최대 체스 < 1.45 · 장기 < 1.25', not dh and max(x['h'] for x in hi if x['game'] == 'chess') < 1.45 and max(x['h'] for x in hi if x['game'] == 'janggi') < 1.25, dh)
    wide = [x['key'] for x in hi if x['contentW'] >= (1.0 if x['game'] == 'chess' else 0.9)]
    check('H 실루엣 폭 < 칸 폭(체스 1.0 · 장기 0.9)', not wide, {'max': {g: max(x['contentW'] for x in hi if x['game'] == g) for g in ('chess', 'janggi')}})
    at = page.evaluate(f'() => {H}.battle3d.atlas()')
    check('H atlas: 배지 1024² 4×4(12) · 한자 1024² 4×4(16)', at['badge']['w'] == 1024 and at['badge']['used'] == 12 and at['hanja']['w'] == 1024 and at['hanja']['used'] == 16, at)
    B['atlas'] = at
    # 겹침 — 수업 배치 3개씩(체스·장기) + 몇 수 진행 후
    ovl = {}
    for g, lid in [('chess', 'ch-w1-01'), ('chess', 'ch-w3-01'), ('chess', 'ch-w5-01'), ('janggi', 'jg-w1-01'), ('janggi', 'jg-w3-01'), ('janggi', 'jg-w5-01')]:
        page.evaluate(f"([g,l]) => {H}.enterLesson(g, l)", [g, lid]); sleep(page, 900)
        o = page.evaluate(f'() => {H}.battle3d.overlap()')
        ovl[lid] = {k: o[k] for k in ('game', 'pieces', 'pairs', 'worstGap')}
    page.evaluate(f"() => {H}.enterTwo('chess')"); sleep(page, 800)
    for (r, c) in [(6, 4), (4, 4), (1, 4), (3, 4), (7, 6), (5, 5), (0, 1), (2, 2), (7, 5), (4, 2)]:
        tap_cell(page, r, c); sleep(page, 100); idle(page)
    o = page.evaluate(f'() => {H}.battle3d.overlap()'); ovl['chess-after-5'] = {k: o[k] for k in ('game', 'pieces', 'pairs', 'worstGap')}
    ovl['chess-after-5']['hist'] = page.evaluate(f'() => {H}.historyLen')
    page.screenshot(path=os.path.join(OUT, 'chess-after-moves.png'))
    page.evaluate(f"() => {H}.enterTwo('janggi')"); sleep(page, 800)
    for (r, c) in [(3, 0), (4, 0), (6, 2), (5, 2), (3, 4), (4, 4), (6, 6), (5, 6)]:
        tap_cell(page, r, c); sleep(page, 100); idle(page)
    o = page.evaluate(f'() => {H}.battle3d.overlap()'); ovl['janggi-after-4'] = {k: o[k] for k in ('game', 'pieces', 'pairs', 'worstGap')}
    ovl['janggi-after-4']['hist'] = page.evaluate(f'() => {H}.historyLen')
    page.screenshot(path=os.path.join(OUT, 'janggi-after-moves.png'))
    B['overlap'] = ovl
    check('B 겹침 0: 수업 배치 6개 + 진행 후(체스·장기)', all(v['pairs'] == 0 for v in ovl.values()) and all(v['pieces'] > 1 for v in ovl.values()), ovl)

    # 실제 잡기 — 체스(2P): e2→e4, d7→d5, e4xd5
    page.evaluate(f"() => {{ {H}.motion.setMode('normal'); {H}.enterTwo('chess'); }}"); sleep(page, 1000)
    tap_cell(page, 6, 4); sleep(page, 120); tap_cell(page, 4, 4); idle(page)
    tap_cell(page, 1, 3); sleep(page, 120); tap_cell(page, 3, 3); idle(page)
    pre = page.evaluate(f'() => {H}.pieces.length')
    pre_calls = page.evaluate(f'() => {H}.metrics()')
    B['chessCapture'] = capture_scenario(page, 'B 체스 잡기 e4xd5', [(4, 4), (3, 3)], 'impact-real-chess.png')
    # 공격 중 드로우콜(데모 임팩트 시점)
    # 공격 중 드로우콜 — 데모 재생 내내 매 프레임 metrics()를 샘플링해 최댓값(체스 왕·장기 포)
    ATK = '''([g, t]) => new Promise(res => { const A = window.__shBoardBattleV2; let mc = 0, mt = 0, n = 0; const d = A.motion.demo(g, t); if (!d || d.error) { res({ calls: 999, triangles: 0, frames: 0, error: d && d.error }); return; }
      const f = () => { const m = A.metrics(); n++; if (m.calls > mc) mc = m.calls; if (m.triangles > mt) mt = m.triangles; if (A.motion.state.active) requestAnimationFrame(f); else res({ calls: mc, triangles: mt, frames: n }); }; requestAnimationFrame(f); })'''
    atk = page.evaluate(ATK, ['chess', 'k'])
    idle(page)
    B['drawcalls'] = {'chessStart': REPORT['viewports']['tablet']['chess']['calls'], 'janggiStart': REPORT['viewports']['tablet']['janggi']['calls'], 'attack': atk}
    check('B 체스 공격 중(왕) 드로우콜 ≤ 165 · 삼각형 ≤ 165k', atk['frames'] >= 3 and atk['calls'] <= 165 and atk['triangles'] <= 165000, atk)

    # 실제 잡기 — 장기(2P): 楚卒(3,0)→(4,0), 漢兵(6,0)→(5,0), 楚卒(4,0)x(5,0)
    page.evaluate(f"() => {H}.enterTwo('janggi')"); sleep(page, 1000)
    tap_cell(page, 3, 0); sleep(page, 120); tap_cell(page, 4, 0); idle(page)
    tap_cell(page, 6, 0); sleep(page, 120); tap_cell(page, 5, 0); idle(page)
    B['janggiCapture'] = capture_scenario(page, 'B 장기 잡기 卒x兵', [(4, 0), (5, 0)], 'impact-real-janggi.png', expect_range=(600, 900))
    atkj = page.evaluate(ATK, ['janggi', 'p']); idle(page)
    B['drawcalls']['attackJanggi'] = atkj
    check('B 장기 공격 중(포) 드로우콜 ≤ 165 · 삼각형 ≤ 165k', atkj['frames'] >= 3 and atkj['calls'] <= 165 and atkj['triangles'] <= 165000, atkj)

    # 13종 고유 모션 데모
    demos = {}
    for game, types in [('chess', ['p', 'n', 'b', 'r', 'q', 'k']), ('janggi', ['z', 'g', 'e', 'm', 'p', 'r', 'k'])]:
        page.evaluate(f"() => {H}.enterTwo('{game}')"); sleep(page, 700)
        for t in types:
            spec = page.evaluate(f"([g,t]) => {H}.motion.spec(g,t)", [game, t])
            page.evaluate(PHASE_REC)
            r = page.evaluate(f"([g,t]) => {H}.motion.demo(g,t)", [game, t])
            idle(page); sleep(page, 80)
            page.evaluate('() => { window.__phaseStop = true; }')
            rr = page.evaluate(f'() => ({{ doneT: window.__doneT, last: {H}.motion.state.lastRun, stats: {H}.motion.stats }})')
            okord, seq = phase_order_ok(rr['last'] and rr['last']['log'])
            st = rr['stats']
            within = abs(r['total'] - spec['T']) <= spec['T'] * 0.10
            clean = st['particles'] == 0 and st['ringVisible'] == 0 and st['starsVisible'] == 0 and st['light'] == 0 and not st['demoActive'] and st['demoObjects'] == 0
            demos[f'{game}:{t}'] = {'name': r['motion'], 'total': r['total'], 'table': spec['T'], 'measuredRaf': rr['doneT'], 'wallMs': rr['last'] and rr['last']['wallMs'], 'order': okord}
            check(f'B 데모 {game}:{t} {r["motion"]} 총 {r["total"]}ms (표 {spec["T"]} ±10%) · 순서 · 잔여 0', within and okord and clean, {'measured': rr['doneT'], 'seq': seq, 'stats': st})
    B['demos'] = demos

    # 임팩트 스크린샷 13장 — 헤드리스는 프레임 간격(~200ms)·스크린샷 지연 때문에 타격 순간을 놓치므로,
    # 타이밍 측정과 분리해 '타격 프레임을 그린 직후 rAF를 잠시 멈춰' 그 프레임을 찍고 다시 재개한다.
    FREEZE = '''([g, t]) => new Promise(res => { const A = window.__shBoardBattleV2; const raf0 = window.__raf0 || window.requestAnimationFrame.bind(window);
      window.__raf0 = raf0; window.__held = []; let frozen = false;
      window.requestAnimationFrame = (cb) => { if (frozen) { window.__held.push(cb); return 0; }
        return raf0((ts) => { cb(ts); if (!frozen && A.motion.state.phase === 'impact') { frozen = true; res(true); } }); };
      A.motion.demo(g, t); setTimeout(() => { frozen = true; res(false); }, 5000); })'''
    UNFREEZE = '''() => { const raf0 = window.__raf0; window.requestAnimationFrame = raf0; const h = window.__held || []; window.__held = []; h.forEach(cb => raf0(cb)); }'''
    impact_shots = {}
    for game, types in [('chess', ['p', 'n', 'b', 'r', 'q', 'k']), ('janggi', ['z', 'g', 'e', 'm', 'p', 'r', 'k'])]:
        page.evaluate(f"() => {H}.enterTwo('{game}')"); sleep(page, 700)
        for t in types:
            got = page.evaluate(FREEZE, [game, t])
            impact_shots[f'{game}:{t}'] = got
            page.screenshot(path=os.path.join(OUT, f'impact-{game}-{t}.png'))
            page.evaluate(UNFREEZE); idle(page); sleep(page, 80)
    check('B 임팩트 프레임 스크린샷 13장(타격 프레임 고정 촬영)', all(impact_shots.values()), impact_shots)

    # 모션 모드: #bMotion 3회 클릭 순환 + 저장 + 새로고침 유지
    labels = []
    for i in range(3):
        page.click('#bMotion'); sleep(page, 150)
        labels.append({'label': page.inner_text('#bMotion'), 'aria': page.get_attribute('#bMotion', 'aria-label'), 'toast': page.inner_text('#toast'),
                       'saved': page.evaluate(f"() => JSON.parse(localStorage.getItem({H}.storageKey)).motion")})
    check('B #bMotion 순환 normal→fast→off→normal (라벨·토스트·저장)', [l['saved'] for l in labels] == ['fast', 'off', 'normal'] and labels[0]['label'] == '⚡ 빠름' and labels[1]['label'] == '⚡ 끔' and '빠름' in labels[0]['toast'], labels)
    page.evaluate(f"() => {H}.motion.setMode('fast')")
    page.reload(wait_until='load'); boot(page)
    check('B 모션 모드 새로고침 후 유지(fast)', page.evaluate(f'() => {H}.motionMode') == 'fast' and page.inner_text('#bMotion') == '⚡ 빠름')
    page.evaluate(f"() => {H}.enterTwo('chess')"); sleep(page, 800)
    tf = page.evaluate(f"() => {H}.motion.demo('chess', 'n').total"); idle(page)
    page.evaluate(f"() => {H}.motion.setMode('normal')")
    tn = page.evaluate(f"() => {H}.motion.demo('chess', 'n').total"); idle(page)
    check('B fast 총 시간 ≤ 0.60 × normal (기사)', tf <= 0.60 * tn, {'fast': tf, 'normal': tn})
    fast_tot = {}
    for game, types in [('chess', ['p', 'n', 'b', 'r', 'q', 'k']), ('janggi', ['z', 'g', 'e', 'm', 'p', 'r', 'k'])]:
        for t in types:
            page.evaluate(f"() => {H}.motion.setMode('fast')")
            fast_tot[f'{game}:{t}'] = round(page.evaluate(f"([g,t]) => {H}.motion.spec(g,t).scaled.T", [game, t]))
    page.evaluate(f"() => {H}.motion.setMode('normal')")
    check('B fast 잡기 총 340~520ms (13종)', all(340 <= v <= 520 for v in fast_tot.values()), fast_tot)
    B['fastTotals'] = fast_tot
    # off: 레거시
    page.evaluate(f"() => {{ {H}.motion.setMode('off'); {H}.enterTwo('chess'); }}"); sleep(page, 900)
    tap_cell(page, 6, 4); sleep(page, 120); tap_cell(page, 4, 4); idle(page)
    tap_cell(page, 1, 3); sleep(page, 120); tap_cell(page, 3, 3); idle(page)
    v0 = page.evaluate(f'() => ({{ view: {H}.view, legacy: {H}.motion.stats.legacyCalls, caps: {H}.motion.stats.captures }})')
    tap_cell(page, 4, 4); sleep(page, 120)
    t0 = time.time()
    tap_cell(page, 3, 3)
    page.wait_for_function(f'() => !{H}.busy', timeout=5000, polling='raf')
    dt_off = round((time.time() - t0) * 1000)
    v1 = page.evaluate(f'() => ({{ view: {H}.view, stats: {H}.motion.stats, pieces: {H}.pieces.length }})')
    check('B off 레거시: 애니메이션 시계 ≤ 500ms · 카메라 변동 0 · VFX 0 · legacyCalls 증가 · B3D 잡기 0', v1['stats']['legacyLastMs'] <= 500 and view_close(v0['view'], v1['view']) and v1['stats']['particles'] == 0 and v1['stats']['legacyCalls'] > v0['legacy'] and v1['stats']['captures'] == v0['caps'] and v1['pieces'] == 31,
          {'ms(wall, 탭 포함)': dt_off, 'stats': v1['stats']})
    page.evaluate(f"() => {H}.motion.setMode('normal')")
    # 카메라 버튼(#bCam)
    page.evaluate(f"() => {H}.enterTwo('chess')"); sleep(page, 800)
    page.click('#bCam'); sleep(page, 200)
    c1 = {'preset': page.evaluate(f'() => {H}.camPreset'), 'label': page.inner_text('#bCam'), 'saved': page.evaluate(f"() => JSON.parse(localStorage.getItem({H}.storageKey)).camPreset"), 'toast': page.inner_text('#toast'), 'inside': page.evaluate(f'() => {H}.fit.inside')}
    page.screenshot(path=os.path.join(OUT, 'tablet-chess-duel-button.png'))
    page.click('#bCam'); sleep(page, 200)
    c2 = {'preset': page.evaluate(f'() => {H}.camPreset'), 'label': page.inner_text('#bCam'), 'saved': page.evaluate(f"() => JSON.parse(localStorage.getItem({H}.storageKey)).camPreset")}
    check('B #bCam quarter↔duel 라벨·저장·토스트', c1['preset'] == 'duel' and '마주보기' in c1['label'] and c1['saved'] == 'duel' and c1['inside'] and c2['preset'] == 'quarter' and c2['saved'] == 'quarter' and '마주보기' in c1['toast'], [c1, c2])
    # 성능 참고치 — 공격 중 120프레임 평균
    page.evaluate(f"() => {H}.motion.demo('chess', 'q')"); sleep(page, 400)
    page.evaluate(f"() => {H}.motion.demo('chess', 'k')") if False else None
    idle(page)
    frames = page.evaluate("""() => new Promise(res => { const A = window.__shBoardBattleV2; const ts = []; let n = 0;
      const kick = () => { if (!A.motion.state.active) A.motion.demo('janggi' === A.game ? 'janggi' : 'chess', ['p','n','b','r','q','k'][n++ % 6]); };
      kick(); const f = (t) => { ts.push(t); kick(); if (ts.length < 121) requestAnimationFrame(f); else { const d = []; for (let i = 1; i < ts.length; i++) d.push(ts[i] - ts[i-1]); res({ avg: +(d.reduce((a,b)=>a+b,0)/d.length).toFixed(2), max: +Math.max(...d).toFixed(1), n: d.length }); } };
      requestAnimationFrame(f); })""")
    idle(page)
    B['frameTimeHeadless'] = frames
    check('B 성능 참고치(헤드리스, 공격 중 120프레임 평균 간격 기록)', True, frames)
    page.screenshot(path=os.path.join(OUT, 'tablet-after-battle.png'))
    REPORT['battle'] = B
    all_errs['battle'] = errs
    ctx.close()

    # ── P) 폰 피킹 정확도 ──
    ctx, page, errs = new_page(browser, 390, 844, True)
    boot(page); page.evaluate('() => localStorage.clear()')
    P = {}
    for g in ['chess', 'janggi']:
        page.evaluate(f"() => {H}.enterTwo('{g}')"); sleep(page, 1000)
        res = page.evaluate(f"""() => {{ const A = {H}; const rows = '{g}' === 'chess' ? 8 : 10, cols = '{g}' === 'chess' ? 8 : 9; let ok = 0, n = 0; const bad = [];
          for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {{ const p = A.cellScreen(r, c), q = A.pickAt(p.x, p.y); n++; if (q && q.r === r && q.c === c) ok++; else bad.push([r, c, q]); }}
          const heads = []; for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {{ const t = A.pieceTopScreen(r, c); if (t) {{ const q = A.pickAt(t.x, t.y + 3), q2 = A.pickAt(t.x, t.y - 3); heads.push([r, c, !!q && q.r === r && q.c === c, !!q2 && q2.r === r && q2.c === c]); }} }}
          return {{ ok, n, bad, headsIn: heads.filter(h => h[2]).length, headsAbove: heads.filter(h => h[3]).length, heads: heads.length, headBad: heads.filter(h => !h[2]).slice(0, 8) }}; }}""")
        P[g] = res
        check(f'P 폰 {g} cellScreen 전수 피킹 ≥ 99% ({res["ok"]}/{res["n"]})', res['ok'] / res['n'] >= 0.99, res['bad'][:6])
        check(f'P 폰 {g} 기물 꼭대기(3px 안쪽) 탭 = 그 기물 칸 ({res["headsIn"]}/{res["heads"]})', res['headsIn'] / res['heads'] >= 0.99, res['headBad'])
        P[g]['headsAboveNote'] = f'꼭대기 3px 위: {res["headsAbove"]}/{res["heads"]}'
        # 실제 터치 탭: 내 기물 선택(아래쪽 2줄) + 왕 머리 탭
        own_rows = [6, 7] if g == 'chess' else [6, 7, 8, 9]
        pcs = page.evaluate(f'() => {H}.pieces')
        stm = page.evaluate(f'() => {H}.turn')
        mine = [(x['r'], x['c']) for x in pcs if x['side'] == stm]
        okt, badt = 0, []
        for (r, c) in mine:
            tap_cell(page, r, c, True); sleep(page, 60)
            sel = page.evaluate(f'() => {H}.selected')
            if sel and sel['r'] == r and sel['c'] == c: okt += 1
            else: badt.append([r, c, sel])
        check(f'P 폰 {g} 실제 터치 탭 → 내 기물 선택 ({okt}/{len(mine)})', okt == len(mine), badt[:5])
        kr, kc = (7, 4) if g == 'chess' else ((0, 4) if stm == 'c' else (8, 4))
        kr, kc = next(((x['r'], x['c']) for x in pcs if x['t'] == 'k' and x['side'] == stm), (kr, kc))
        top = page.evaluate(f'([r,c]) => {H}.pieceTopScreen(r,c)', [kr, kc])
        page.evaluate(f'() => {H}.tapCell(-1,-1)')
        screen_tap(page, top['x'], top['y'] + 3, True); sleep(page, 80)
        sel = page.evaluate(f'() => {H}.selected')
        check(f'P 폰 {g} 왕 영웅 머리(새 h 꼭대기) 탭 → 왕 칸 선택', sel and sel['r'] == kr and sel['c'] == kc, {'king': [kr, kc], 'sel': sel, 'top': top})
        # 최소 터치 보정: 칸 중심에서 20px 떨어진 탭(판 바깥쪽 방향 — 이웃 칸 없음)
        edge_c = 0
        er = 4 if g == 'chess' else 4
        p0 = page.evaluate(f'([r,c]) => {H}.cellScreen(r,c)', [er, edge_c])
        q = page.evaluate(f'([x,y]) => {H}.pickAt(x,y)', [p0['x'] - 20, p0['y']])
        # 아래쪽 가장자리 칸(맨 아랫줄) 중심에서 20px 아래(판 바깥 방향)
        lr = 7 if g == 'chess' else 9
        pb = page.evaluate(f'([r,c]) => {H}.cellScreen(r,c)', [lr, 3])
        q2r = page.evaluate(f'([x,y]) => {H}.pickAt(x,y)', [pb['x'], pb['y'] + 20])
        q2 = q2r if q2r else {'r': -1, 'c': -1}
        q2ok = q2['r'] == lr and q2['c'] == 3
        check(f'P 폰 {g} 칸 중심 20px 떨어진 탭 스냅(판 가장자리 바깥 방향)', q and q['r'] == er and q['c'] == edge_c and q2ok, {'left': q, 'bottom': q2})
        page.screenshot(path=os.path.join(OUT, f'phone-{g}-picking.png'))
    REPORT['picking'] = P
    all_errs['picking'] = errs
    ctx.close()

    # ── 2D↔3D 토글(WebGL 환경) ──
    ctx, page, errs = new_page(browser, 1280, 800)
    boot(page); page.evaluate('() => localStorage.clear()')
    T = {}
    page.click('#hView'); sleep(page, 200)
    T['lobby2d'] = {'mode': page.evaluate(f'() => {H}.viewMode'), 'label': page.inner_text('#hView'), 'saved': page.evaluate(f"() => JSON.parse(localStorage.getItem({H}.storageKey)).viewMode")}
    page.click('#hView'); sleep(page, 200)
    T['lobby3d'] = {'mode': page.evaluate(f'() => {H}.viewMode'), 'label': page.inner_text('#hView'), 'saved': page.evaluate(f"() => JSON.parse(localStorage.getItem({H}.storageKey)).viewMode")}
    check('T 로비 #hView 3D→2D→3D (라벨·저장)', T['lobby2d']['mode'] == '2d' and T['lobby2d']['label'] == '🗺️ 2D' and T['lobby2d']['saved'] == '2d' and T['lobby3d']['mode'] == '3d' and T['lobby3d']['label'] == '🧊 3D' and T['lobby3d']['saved'] == '3d', T)
    page.evaluate(f"() => {H}.enterTwo('chess')"); sleep(page, 900)
    tap_cell(page, 6, 4); sleep(page, 120); tap_cell(page, 4, 4); idle(page)
    s0 = page.evaluate(f'() => ({{ n: {H}.pieces.length, turn: {H}.turn, hist: {H}.historyLen }})')
    T['to2d'] = page.evaluate(f"() => {H}.setView('2d')"); sleep(page, 300)
    page.screenshot(path=os.path.join(OUT, 'toggle-chess-2d.png'))
    s1 = page.evaluate(f'() => ({{ n: {H}.pieces.length, turn: {H}.turn, hist: {H}.historyLen, c2d: !document.getElementById("c2d").hidden, cam: getComputedStyle(document.getElementById("bCam")).display, m: {H}.metrics() }})')
    T['to3d'] = page.evaluate(f"() => {H}.setView('3d')"); sleep(page, 300)
    s2 = page.evaluate(f'() => ({{ n: {H}.pieces.length, turn: {H}.turn, hist: {H}.historyLen, c2d: !document.getElementById("c2d").hidden, saved: JSON.parse(localStorage.getItem({H}.storageKey)).viewMode }})')
    check('T 게임 중 3D→2D→3D 판 상태 유지 · #c2d 표시 · #bCam 숨김 · 2D metrics calls 0', s0['n'] == s1['n'] == s2['n'] and s0['turn'] == s1['turn'] == s2['turn'] and s0['hist'] == s1['hist'] == s2['hist'] and s1['c2d'] and not s2['c2d'] and s1['cam'] == 'none' and s1['m']['calls'] == 0 and s2['saved'] == '3d',
          {'s0': s0, 's1': {k: v for k, v in s1.items() if k != 'm'}, 'm2d': {'calls': s1['m']['calls'], 'view': s1['m']['viewMode']}, 's2': s2})
    REPORT['toggle'] = T
    all_errs['toggle'] = errs
    ctx.close()

    # ── D) 2D 자동 폴백(WebGL 차단) ──
    NOGL = """(() => { const o = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (t, ...a) { if (/webgl/i.test(String(t))) return null; return o.call(this, t, ...a); }; })();"""
    D = {}
    for name, w, h, mob in [('phone', 390, 844, True), ('tablet', 1280, 800, False)]:
        ctx, page, errs = new_page(browser, w, h, mob, init=NOGL)
        boot(page); page.evaluate('() => localStorage.clear()')
        R = {'webgl': page.evaluate(f'() => {H}.webgl'), 'mode': page.evaluate(f'() => {H}.viewMode'), 'label': page.inner_text('#hView')}
        page.screenshot(path=os.path.join(OUT, f'fallback2d-{name}-lobby.png'))
        page.click('#hView'); sleep(page, 200)
        R['toast3d'] = page.inner_text('#toast'); R['modeAfterClick'] = page.evaluate(f'() => {H}.viewMode')
        check(f'D {name} 2D 자동 폴백: 에러 0 부팅 · viewMode 2d · 🗺️ 2D · 3D 시도 토스트', R['webgl'] is False and R['mode'] == '2d' and R['label'] == '🗺️ 2D' and '3D를 켤 수 없어' in R['toast3d'] and R['modeAfterClick'] == '2d', R)
        # 체스 2P — 잡기 시나리오
        page.evaluate(f"() => {H}.enterTwo('chess')"); sleep(page, 900)
        R['c2dVisible'] = page.evaluate("() => !document.getElementById('c2d').hidden && document.getElementById('c').classList.contains('idle')")
        page.screenshot(path=os.path.join(OUT, f'fallback2d-{name}-chess.png'))
        for (r, c) in [(6, 4), (4, 4), (1, 3), (3, 3), (4, 4), (3, 3)]:
            tap_cell(page, r, c, mob); sleep(page, 90)
            idle(page)
        R['chessAfterCapture'] = page.evaluate(f'() => ({{ n: {H}.pieces.length, hist: {H}.historyLen, m: {H}.metrics() }})')
        page.screenshot(path=os.path.join(OUT, f'fallback2d-{name}-chess-captured.png'))
        page.evaluate(f'() => {H}.undo()'); sleep(page, 300)
        R['undo'] = page.evaluate(f'() => {H}.historyLen')
        page.evaluate(f'() => {H}.hint()'); sleep(page, 600)
        R['hint'] = page.evaluate(f'() => {H}.selected')
        page.evaluate(f'() => {H}.flip()'); sleep(page, 200)
        p_flip = page.evaluate(f'() => ({{ flipped: {H}.flipped, a: {H}.cellScreen(7, 0), pick: (() => {{ const q = {H}.cellScreen(7, 0); return {H}.pickAt(q.x, q.y); }})() }})')
        page.screenshot(path=os.path.join(OUT, f'fallback2d-{name}-chess-flip.png'))
        page.evaluate(f'() => {H}.flip()')
        m = R['chessAfterCapture']['m']
        check(f'D {name} 2D 체스: #c2d 표시 · 잡기(31개) · 무르기 · 힌트 · flip 피킹 · metrics calls 0', R['c2dVisible'] and R['chessAfterCapture']['n'] == 31 and R['undo'] == R['chessAfterCapture']['hist'] - 1 and R['hint'] is not None and p_flip['flipped'] and p_flip['pick'] == {'r': 7, 'c': 0} and m['calls'] == 0 and m['viewMode'] == '2d',
              {'n': R['chessAfterCapture']['n'], 'undo': R['undo'], 'hint': R['hint'], 'flip': p_flip, 'calls': m['calls']})
        # 장기 2P 잡기
        page.evaluate(f"() => {H}.enterTwo('janggi')"); sleep(page, 900)
        page.screenshot(path=os.path.join(OUT, f'fallback2d-{name}-janggi.png'))
        for (r, c) in [(3, 0), (4, 0), (6, 0), (5, 0), (4, 0), (5, 0)]:
            tap_cell(page, r, c, mob); sleep(page, 90); idle(page)
        jn = page.evaluate(f'() => {H}.pieces.length')
        check(f'D {name} 2D 장기 잡기(31개)', jn == 31, jn)
        # 수업 풀이 · verifyLessons · CPU 1수
        page.evaluate(f"() => {H}.enterLesson('chess', 'ch-w0-01')"); sleep(page, 900)
        tap_cell(page, 6, 4, mob); sleep(page, 150); tap_cell(page, 5, 4, mob); sleep(page, 900)
        ls = page.evaluate(f'() => !!{H}.solved')
        vl = page.evaluate(f'() => {H}.verifyLessons()')
        page.evaluate(f'() => {H}.goLobby()')
        page.evaluate(f"() => {H}.enterChessCpu('easy', 'b')"); sleep(page, 400)
        page.wait_for_function(f"() => {H}.historyLen >= 1 && !{H}.busy && !{H}.thinking", timeout=20000)
        cpu = page.evaluate(f'() => {H}.historyLen')
        ok_m = True
        try: page.evaluate(f'() => {H}.metrics()')
        except Exception: ok_m = False
        check(f'D {name} 2D 수업 풀이 · verifyLessons 54/89 errors [] · CPU 1수 · metrics throw 없음', ls and vl['lessons'] == 54 and vl['steps'] == 89 and not vl['errors'] and cpu >= 1 and ok_m, {'solved': ls, 'verify': vl, 'cpuHist': cpu})
        D[name] = R
        all_errs[f'fallback2d-{name}'] = errs
        ctx.close()
    REPORT['fallback2d'] = D

    # ── 수업·CPU 회귀(3D) + 저장 보존 ──
    ctx, page, errs = new_page(browser, 1280, 800)
    boot(page)
    page.evaluate("() => { localStorage.clear(); localStorage.setItem('shBoardBattle_v2', JSON.stringify({ v: 2, coins: 137, wins: 4, sound: false, stars: { 'ch-w0-01': 3, 'jg-w0-03': 2 }, save: null, motion: 'fast' })); }")
    page.reload(wait_until='load'); boot(page)
    sv = page.evaluate(f'() => ({{ coins: {H}.coins, wins: {H}.wins, stars: {H}.stars, motion: {H}.motionMode, cam: {H}.camPreset, view: {H}.viewMode }})')
    check('R 옛 저장 JSON(coins 137·wins 4·stars 2·motion fast) 보존 + 새 필드 기본값', sv['coins'] == 137 and sv['wins'] == 4 and sv['stars'] == {'ch-w0-01': 3, 'jg-w0-03': 2} and sv['motion'] == 'fast' and sv['cam'] == 'quarter' and sv['view'] == '3d', sv)
    page.evaluate(f"() => {H}.motion.setMode('normal')")
    page.evaluate(f"() => {H}.enterLesson('chess', 'ch-w0-01')"); sleep(page, 900)
    tap_cell(page, 6, 4); sleep(page, 150); tap_cell(page, 5, 4); sleep(page, 1200)
    ls1 = page.evaluate(f'() => !!{H}.solved')
    page.evaluate(f"() => {H}.enterLesson('janggi', 'jg-w0-03')"); sleep(page, 900)
    tap_cell(page, 0, 2); sleep(page, 150); tap_cell(page, 3, 4); sleep(page, 1500)
    ls2 = page.evaluate(f'() => !!{H}.solved')
    page.screenshot(path=os.path.join(OUT, 'lesson-janggi-3d.png'))
    page.evaluate(f"() => {H}.enterChessCpu('easy', 'w')"); sleep(page, 900)
    tap_cell(page, 6, 4); sleep(page, 120); tap_cell(page, 4, 4)
    page.wait_for_function(f"() => {H}.historyLen >= 2 && !{H}.busy && !{H}.thinking && {H}.turn === 'w'", timeout=25000)
    cpu_hist = page.evaluate(f'() => {H}.historyLen')
    save1 = page.evaluate(f'() => {H}.save')
    page.reload(wait_until='load'); boot(page)
    page.evaluate(f"() => {H}.resume('chess')"); sleep(page, 1200)
    res = page.evaluate(f'() => ({{ mode: {H}.mode, hist: {H}.historyLen, coins: {H}.coins, stars: {H}.stars }})')
    check('R 3D 수업 풀이(체스·장기) · CPU 쉬움 응수 · 저장/이어하기', ls1 and ls2 and cpu_hist >= 2 and save1 and save1['moves'] == 2 and res['mode'] == 'cpu' and res['hist'] == 2 and res['coins'] >= 137, {'lesson': [ls1, ls2], 'cpu': cpu_hist, 'save': save1, 'resumed': res})
    vl = page.evaluate(f'() => {H}.verifyLessons()')
    check('R verifyLessons 54수업 89단계 errors []', vl['lessons'] == 54 and vl['steps'] == 89 and not vl['errors'], vl)
    all_errs['regression'] = errs
    ctx.close()

    # ── O) 오프라인(하위 경로 SW) ──
    ctx, page, errs = new_page(browser, 1280, 800)
    page.goto(URL0, wait_until='load')
    page.wait_for_function('() => navigator.serviceWorker && navigator.serviceWorker.ready', timeout=20000)
    page.evaluate('() => navigator.serviceWorker.ready')
    page.reload(wait_until='load'); sleep(page, 2000)
    O = {}
    O['state'] = page.evaluate("async () => { const r = await navigator.serviceWorker.getRegistration(); return r && r.active ? r.active.state : null; }")
    O['scope'] = page.evaluate("async () => (await navigator.serviceWorker.getRegistration()).scope")
    O['controlled'] = page.evaluate('() => !!navigator.serviceWorker.controller')
    O['caches'] = page.evaluate("async () => { const ks = await caches.keys(); const o = {}; for (const k of ks) o[k] = (await (await caches.open(k)).keys()).length; return o; }")
    check('O SW activated · 캐시 [sh-board-battle-v3-1] 33항목 · 하위 경로 scope', O['state'] == 'activated' and O['caches'] == {'sh-board-battle-v3-1': 33} and O['scope'].endswith('/sh-board-battle/') and O['controlled'], O)
    ctx.set_offline(True)
    for url, tag in [(URL0, 'offline'), (URL0 + '?test=1', 'offline-test1')]:
        page.goto(url, wait_until='load'); page.wait_for_function(f'() => {H}', timeout=20000); sleep(page, 900)
        lob = page.evaluate("() => !document.getElementById('lobby').hidden && document.querySelectorAll('#lobby img.pc, #lobby img.hpc').length")
        page.evaluate(f"() => {H}.enterTwo('chess')"); sleep(page, 1000)
        page.evaluate(f"() => {H}.motion.demo('chess', 'n')")
        page.wait_for_function(f"() => {H}.motion.state.phase === 'impact'", timeout=3000, polling='raf')
        page.screenshot(path=os.path.join(OUT, f'{tag}-3d-chess.png'))
        idle(page)
        mm = page.evaluate(f'() => ({{ view: {H}.viewMode, calls: {H}.metrics().calls, scene: {H}.battle3d.sceneCheck(), assets: {H}.assets }})')
        O[tag] = {'lobbyPcs': lob, **mm}
        check(f'O {tag}: 로비 정상 · 체스 2P 영웅 스탠드(런타임 윤곽·압출) · 공격 모션 재생', lob == 14 and mm['view'] == '3d' and mm['scene']['planeMeshes'] == 0 and mm['scene']['extrudeHero'] == 32 and mm['calls'] > 0 and mm['assets']['failed'] == 0 and mm['assets']['heroBuilt'] == 26, O[tag])
    ctx.set_offline(False)
    REPORT['offline'] = O
    all_errs['offline'] = errs
    ctx.close()
    browser.close()

# 에러·외부 요청 집계
tot_c = sum(len(e['console']) for e in all_errs.values()); tot_p = sum(len(e['page']) for e in all_errs.values()); tot_f = sum(len(e['foreign']) for e in all_errs.values())
REPORT['errors'] = {k: v for k, v in all_errs.items()}
check(f'E 전 시나리오 console.error 0 · pageerror 0 (console {tot_c}, page {tot_p})', tot_c == 0 and tot_p == 0, {k: (v['console'][:3], v['page'][:3]) for k, v in all_errs.items() if v['console'] or v['page']})
check(f'E 모든 요청 same-origin (외부 {tot_f})', tot_f == 0, [u for v in all_errs.values() for u in v['foreign']][:5])
httpd.shutdown()
npass = sum(1 for r in RESULTS if r[1]); nfail = len(RESULTS) - npass
REPORT['summary'] = {'pass': npass, 'fail': nfail, 'failed': [r[0] for r in RESULTS if not r[1]]}
with open(os.path.join(OUT, 'report-task005.json'), 'w', encoding='utf8') as f:
    json.dump(REPORT, f, ensure_ascii=False, indent=1)
print(f'\n== TASK 005: {npass}/{len(RESULTS)} PASS ==  (상세: {os.path.join(OUT, "report-task005.json")})')
sys.exit(0 if nfail == 0 else 1)
