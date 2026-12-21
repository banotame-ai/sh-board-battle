#!/usr/bin/env python3
"""TASK 001 검증 — 장기 상(象) 규칙 (한국 장기 기준)

한국 장기에서 상(象)은 '쓸 용(用) 자'로 뛴다: 직선 한 칸 + 같은 방향 대각선 두 칸.
그리고 강(楚河漢界)을 건널 수 있으며 상대 진영까지 간다.
(강 건너기 금지는 중국 샹치 규칙이므로 적용하지 않는다.)

확인 항목
  1) verifyLessons() 오류 0
  2) 수업 jg-w0-03 문구: '쓸 용(用) 자', 강 건너기 가능 — '강을 건너지' 문구 없음
  3) 상 합법 수 전수: 모두 用자 행마(3,2)/(2,3) + 초·한 모두 강 건너는 수 존재 + jgAttacked 일관성
  4) 무작위 대국 300판: 상 수가 모두 用자 행마이고 강 건너기 수가 실제로 생성됨
  5) CPU 초급·중급·고급: 강 건너 차(車) 미끼를 잡는 수 확인
  6) 폰(390×844)·태블릿(1280×800) 실플레이: 콘솔·페이지 에러 0, 무르기·힌트·저장/이어하기, 스크린샷
  7) PWA 오프라인 reload 뒤에도 같은 규칙 동작

실행:
  python3 tools/test-task001.py [repo_root] [out_dir]
"""
import sys, os, json, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(HERE)
OUT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(os.path.dirname(HERE), 'previews', 'sh-board-battle-v2')
EXE = os.environ.get('CHROME_PATH', '/workspace/.cache/chromium/chrome-headless-shell-linux64/chrome-headless-shell')
PREFIX = '/sh-board-battle'
os.makedirs(OUT, exist_ok=True)

MIME = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.png': 'image/png', '.jpg': 'image/jpeg',
        '.webmanifest': 'application/manifest+json', '.json': 'application/json'}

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
        return super().guess_type(path)

class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True
    allow_reuse_address = True

httpd = Srv(('127.0.0.1', 0), functools.partial(Handler, directory=ROOT))
port = httpd.server_address[1]
threading.Thread(target=httpd.serve_forever, daemon=True).start()
URL0 = f'http://127.0.0.1:{port}{PREFIX}/'

ENGINE_JS = r"""
() => {
  const A = window.__shBoardBattleV2;
  const { jgNewState, jgClone, jgGen, jgLegal, jgMake, jgUnmake, jgAttacked, jgMoveCells, jgFindBest } = A.janggiEngine;
  const isYong = (r, c, r2, c2) => { const dr = Math.abs(r2 - r), dc = Math.abs(c2 - c); return (dr === 3 && dc === 2) || (dr === 2 && dc === 3); };
  const out = {};
  out.lessons = A.verifyLessons();
  const ex = { total: 0, badShape: 0, cross: 0, crossFrom: [], attackMiss: 0 };
  for (const stm of [1, -1]) for (let sq = 0; sq < 90; sq++) {
    if (sq === 3 || sq === 86) continue;
    const b = new Array(90).fill(0); b[3] = 1; b[86] = -1;
    b[sq] = 6 * stm; const st = { b, stm };
    for (const mv of jgLegal(st)) if ((mv & 127) === sq) {
      const [r, c, r2, c2] = jgMoveCells(mv); ex.total++;
      if (!isYong(r, c, r2, c2)) ex.badShape++;
      const crossed = stm > 0 ? r2 >= 5 : r2 <= 4;
      if (crossed) { ex.cross++; if (ex.crossFrom.length < 6) ex.crossFrom.push((stm > 0 ? '초 ' : '한 ') + r + ',' + c + '→' + r2 + ',' + c2); }
      if (!jgAttacked(b, r2, c2, stm)) ex.attackMiss++;
    }
  }
  out.exhaustive = ex;
  const b2 = new Array(90).fill(0); b2[3] = 1; b2[86] = -1; b2[4 * 9 + 2] = 6;
  out.from42 = jgLegal({ b: b2, stm: 1 }).filter(mv => (mv & 127) === 4 * 9 + 2).map(mv => jgMoveCells(mv).slice(2).join(','));
  const rnd = { positions: 0, eMoves: 0, badShape: 0, cross: 0, attackMiss: 0 };
  for (let g = 0; g < 300; g++) {
    const st = jgNewState();
    for (let p = 0; p < 160; p++) {
      const legal = jgLegal(st); if (!legal.length) break;
      rnd.positions++;
      for (const mv of jgGen(st)) if (Math.abs(st.b[mv & 127]) === 6) {
        const [r, c, r2, c2] = jgMoveCells(mv); rnd.eMoves++;
        if (!isYong(r, c, r2, c2)) rnd.badShape++;
        if (st.stm > 0 ? r2 >= 5 : r2 <= 4) rnd.cross++;
        if (!jgAttacked(st.b, r2, c2, st.stm)) rnd.attackMiss++;
      }
      jgMake(st, legal[(Math.random() * legal.length) | 0]);
    }
  }
  out.random = rnd;
  const ai = {};
  for (const diff of ['easy', 'normal', 'hard']) {
    let moves = 0, eMoves = 0, eCross = 0;
    const bait = side => {
      const b = new Array(90).fill(0); b[3] = 1; b[86] = -1;
      if (side > 0) { b[4 * 9 + 2] = 6; b[7 * 9 + 0] = -3; b[7 * 9 + 4] = -3; b[6 * 9 + 6] = -3; }
      else { b[5 * 9 + 2] = -6; b[2 * 9 + 0] = 3; b[2 * 9 + 4] = 3; b[3 * 9 + 6] = 3; }
      return { b, stm: side };
    };
    for (const side of [1, -1]) for (let k = 0; k < (diff === 'hard' ? 2 : 8); k++) {
      const st = bait(side); const mv = jgFindBest(st, diff); if (mv == null) continue;
      moves++;
      if (Math.abs(st.b[mv & 127]) === 6) { eMoves++; const r2 = ((mv >> 7) / 9) | 0; if (side > 0 ? r2 >= 5 : r2 <= 4) eCross++; }
    }
    let ccE = 0, ccCross = 0;
    for (let g = 0; g < (diff === 'hard' ? 1 : 3); g++) {
      const st = jgNewState();
      for (let p = 0; p < (diff === 'hard' ? 24 : 60); p++) {
        const mv = jgFindBest(jgClone(st), diff); if (mv == null) break;
        if (Math.abs(st.b[mv & 127]) === 6) { ccE++; const r2 = ((mv >> 7) / 9) | 0; if (st.stm > 0 ? r2 >= 5 : r2 <= 4) ccCross++; }
        jgMake(st, mv);
      }
    }
    ai[diff] = { baitMoves: moves, baitElephant: eMoves, baitCross: eCross, selfplayElephant: ccE, selfplayCross: ccCross };
  }
  out.ai = ai;
  return out;
}
"""

sleep = lambda page, ms: page.wait_for_timeout(ms)

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=EXE, args=['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
        '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    report = {}
    for vp in [{'name': 'phone', 'w': 390, 'h': 844, 'mobile': True}, {'name': 'tablet', 'w': 1280, 'h': 800, 'mobile': False}]:
        ctx = browser.new_context(viewport={'width': vp['w'], 'height': vp['h']}, is_mobile=vp['mobile'], has_touch=vp['mobile'], device_scale_factor=1)
        page = ctx.new_page()
        cErr, pErr = [], []
        page.on('console', lambda m: cErr.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: pErr.append(str(e)))
        page.goto(URL0, wait_until='load')
        page.wait_for_function('() => window.__shBoardBattleV2', timeout=30000)
        sleep(page, 900)
        page.screenshot(path=os.path.join(OUT, f'task001-{vp["name"]}-lobby.png'))
        R = {}
        if vp['name'] == 'tablet':
            R['engine'] = page.evaluate(ENGINE_JS)
        S = R['scenario'] = {}
        page.evaluate("() => { localStorage.clear(); window.__shBoardBattleV2.enterJanggiCpu('normal', 'c'); }")
        sleep(page, 1500)
        page.wait_for_function("() => { const a = window.__shBoardBattleV2; return !a.thinking && !a.busy && a.turn === 'c'; }", timeout=25000)
        crossSeen, played = 0, 0
        for i in range(8):
            cells = page.evaluate('() => window.__shBoardBattleV2.legalCells()')
            pcs = page.evaluate('() => window.__shBoardBattleV2.pieces')
            if not cells:
                break
            def at(r, c):
                return next((pc for pc in pcs if pc['r'] == r and pc['c'] == c), None)
            pick = None
            for s in cells:
                parts = s.replace('*', '').split(',')
                a, b = int(parts[0]), int(parts[1])
                pc = at(a, b)
                if pc and pc['t'] == 'e':
                    pick = s; break
            if pick is None:
                for s in cells:
                    parts = s.replace('*', '').split(',')
                    a, b, c2 = int(parts[0]), int(parts[1]), int(parts[3])
                    pc = at(a, b)
                    if pc and pc['t'] == 'z' and c2 > a:
                        pick = s; break
            if pick is None:
                pick = cells[0]
            r1, c1, r2, c2 = [int(x) for x in pick.replace('*', '').split(',')]
            page.evaluate('([a,b]) => window.__shBoardBattleV2.tapCell(a,b)', [r1, c1]); sleep(page, 150)
            page.evaluate('([a,b]) => window.__shBoardBattleV2.tapCell(a,b)', [r2, c2]); played += 1; sleep(page, 300)
            try:
                page.wait_for_function("() => { const a = window.__shBoardBattleV2; return !a.thinking && !a.busy && a.turn === 'c'; }", timeout=25000)
            except Exception:
                break
            now = page.evaluate('() => window.__shBoardBattleV2.pieces')
            crossSeen += sum(1 for pc in now if pc['t'] == 'e' and ((pc['r'] > 4) if pc['side'] == 'c' else (pc['r'] < 5)))
        S['playerMoves'] = played
        S['historyLen'] = page.evaluate('() => window.__shBoardBattleV2.historyLen')
        S['elephantsAcrossRiverSeen'] = crossSeen
        S['elephants'] = [f"{pc['side']}({pc['r']},{pc['c']})" for pc in page.evaluate('() => window.__shBoardBattleV2.pieces') if pc['t'] == 'e']
        page.screenshot(path=os.path.join(OUT, f'task001-{vp["name"]}-janggi-cpu.png'))
        h_before = S['historyLen']
        page.evaluate('() => window.__shBoardBattleV2.undo()'); sleep(page, 700)
        S['undo'] = {'before': h_before, 'after': page.evaluate('() => window.__shBoardBattleV2.historyLen')}
        page.evaluate('() => window.__shBoardBattleV2.hint()'); sleep(page, 700)
        S['hintSelected'] = page.evaluate('() => window.__shBoardBattleV2.selected')
        S['save'] = page.evaluate('() => window.__shBoardBattleV2.save')
        page.reload(wait_until='load'); page.wait_for_function('() => window.__shBoardBattleV2', timeout=30000); sleep(page, 700)
        page.evaluate("() => window.__shBoardBattleV2.resume('janggi')"); sleep(page, 1400)
        S['resumed'] = page.evaluate("() => ({mode: window.__shBoardBattleV2.mode, game: window.__shBoardBattleV2.game, hist: window.__shBoardBattleV2.historyLen})")
        page.evaluate("() => window.__shBoardBattleV2.enterLesson('janggi', 'jg-w0-03')"); sleep(page, 1300)
        S['lesson'] = page.evaluate("() => { const t = document.body.innerText; return { yong: t.includes('쓸 용'), noRiverBan: !t.includes('강을 건너지'), hasTitle: t.includes('상(象)은 쓸 용 자 점프') }; }")
        page.screenshot(path=os.path.join(OUT, f'task001-{vp["name"]}-lesson-elephant.png'))
        # 수업 풀이: 상(0,2) → (3,4)
        page.evaluate('() => window.__shBoardBattleV2.tapCell(0,2)'); sleep(page, 200)
        page.evaluate('() => window.__shBoardBattleV2.tapCell(3,4)'); sleep(page, 1600)
        S['lessonSolved'] = page.evaluate('() => !!window.__shBoardBattleV2.solved')
        R['metrics'] = page.evaluate("() => { const m = window.__shBoardBattleV2.metrics(); return { calls: m.calls, fit: m.fit }; }")
        R['consoleErrors'] = cErr; R['pageErrors'] = pErr
        report[vp['name']] = R
        ctx.close()

    # PWA 오프라인 (하위 경로)
    ctx = browser.new_context(viewport={'width': 1280, 'height': 800})
    page = ctx.new_page()
    pErr = []
    page.on('pageerror', lambda e: pErr.append(str(e)))
    page.goto(URL0, wait_until='load')
    page.wait_for_function("() => navigator.serviceWorker && navigator.serviceWorker.ready", timeout=20000)
    page.evaluate('() => navigator.serviceWorker.ready')
    page.reload(wait_until='load'); sleep(page, 1800)
    P = {}
    P['scope'] = page.evaluate("async () => (await navigator.serviceWorker.getRegistration()).scope")
    P['controlled'] = page.evaluate('() => !!navigator.serviceWorker.controller')
    P['caches'] = page.evaluate("async () => { const ks = await caches.keys(); const o = {}; for (const k of ks) o[k] = (await (await caches.open(k)).keys()).length; return o; }")
    ctx.set_offline(True)
    page.reload(wait_until='load'); sleep(page, 1500)
    P['offlineReload'] = page.evaluate('() => !!window.__shBoardBattleV2 && !!window.__shBoardBattleV2.janggiEngine')
    P['offlineRule'] = page.evaluate(r"""() => {
      const A = window.__shBoardBattleV2; const { jgLegal, jgMoveCells } = A.janggiEngine;
      const b = new Array(90).fill(0); b[3] = 1; b[86] = -1; b[4 * 9 + 2] = 6;
      return { from42: jgLegal({ b, stm: 1 }).filter(mv => (mv & 127) === 4 * 9 + 2).map(mv => jgMoveCells(mv).slice(2).join(',')) };
    }""")
    P['pageErrors'] = pErr
    ctx.set_offline(False)
    report['pwa'] = P
    ctx.close()
    browser.close()
httpd.shutdown()
print(json.dumps(report, ensure_ascii=False, indent=1))
