// TASK 001 검증: 상(象) 강 건너기 금지 — 규칙/AI/UI/PWA
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = process.argv[2];
const OUT = process.argv[3];
const BASE = '/sh-board-battle/';
fs.mkdirSync(OUT, { recursive: true });
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.png': 'image/png', '.jpg': 'image/jpeg', '.webmanifest': 'application/manifest+json', '.json': 'application/json' };
let serverUp = true;
const srv = http.createServer((req, res) => {
  if (!serverUp) { req.socket.destroy(); return; }
  let u = decodeURIComponent(req.url.split('?')[0]);
  if (!u.startsWith(BASE)) { res.writeHead(404); return res.end(); }
  u = u.slice(BASE.length) || 'index.html';
  const f = path.join(ROOT, u);
  fs.readFile(f, (e, d) => { if (e) { res.writeHead(404); return res.end(); } res.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); res.end(d); });
}).listen(8765);
const URL0 = 'http://localhost:8765' + BASE;
const log = (...a) => console.log(...a);
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const report = {};

  // ───────── 1) 규칙 엔진·수업·AI (태블릿 컨텍스트에서) ─────────
  for (const vp of [{ name: 'phone', w: 390, h: 844, mobile: true }, { name: 'tablet', w: 1280, h: 800, mobile: false }]) {
    const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h }, isMobile: vp.mobile, hasTouch: vp.mobile, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    const cErr = [], pErr = [];
    page.on('console', m => { if (m.type() === 'error') cErr.push(m.text()); });
    page.on('pageerror', e => pErr.push(String(e)));
    await page.goto(URL0, { waitUntil: 'load' });
    await page.waitForFunction(() => window.__shBoardBattleV2);
    await sleep(800);
    await page.screenshot({ path: path.join(OUT, `${vp.name}-lobby.png`) });
    const R = {};

    if (vp.name === 'tablet') {
      R.verify = await page.evaluate(() => window.__shBoardBattleV2.verifyLessons());
      // 상 합법 수 전수 나열
      R.enum = await page.evaluate(() => { const { jgNewState, jgClone, jgGen, jgLegal, jgMake, jgUnmake, jgAttacked, jgMoveCells, jgFindBest, jgOwnHalf, jgElephantOk } = window.__shBoardBattleV2.janggiEngine;
        const res = { exhaustive: { c: 0, h: 0, cross: 0 }, start: { c: [], h: [], cross: 0 }, random: { positions: 0, eMoves: 0, cross: 0 }, attackMismatch: 0 };
        const fmt = mv => jgMoveCells(mv).join(',');
        // (a) 초기 배치: 양쪽 상의 합법 수 목록
        for (const stm of [1, -1]) {
          const st = jgNewState(); st.stm = stm;
          for (const mv of jgLegal(st)) if (Math.abs(st.b[mv & 127]) === 6) {
            const tr = (mv >> 7) / 9 | 0; res.start[stm > 0 ? 'c' : 'h'].push(fmt(mv));
            if (!jgOwnHalf(stm, tr)) res.start.cross++;
          }
        }
        // (b) 빈 판: 상을 90칸 어디에나 놓고(왕 2개만) 모든 합법 수 — 강 넘는 수 0이어야
        for (const stm of [1, -1]) for (let sq = 0; sq < 90; sq++) {
          const b = new Array(90).fill(0); b[3] = 1; b[86] = -1; // 왕 (0,3) / (9,5) — 빅장 아님
          if (b[sq]) continue;
          b[sq] = 6 * stm; const st = { b, stm };
          for (const mv of jgLegal(st)) if ((mv & 127) === sq) {
            res.exhaustive[stm > 0 ? 'c' : 'h']++;
            if (!jgOwnHalf(stm, (mv >> 7) / 9 | 0)) res.exhaustive.cross++;
          }
        }
        // (c) 무작위 대국 400판 — 매 국면 상의 합법 수 + 공격판정(jgAttacked) 일관성
        for (let g = 0; g < 400; g++) {
          const st = jgNewState();
          for (let ply = 0; ply < 160; ply++) {
            const legal = jgLegal(st); if (!legal.length) break;
            res.random.positions++;
            for (const mv of jgGen(st)) if (Math.abs(st.b[mv & 127]) === 6) {
              res.random.eMoves++;
              if (!jgOwnHalf(st.stm, (mv >> 7) / 9 | 0)) res.random.cross++;
            }
            // 상이 강 건너 칸을 "공격"한다고 판정되면 불일치
            // 이 편의 상만 공격자로 남기고 나머지 기물은 '막는 돌'(99)로 바꾼 보드
            const onlyE = st.b.map(p => p === 6 * st.stm ? p : (p ? 99 : 0));
            const lo = st.stm > 0 ? 45 : 0;
            for (let sq = lo; sq < lo + 45; sq++) if (jgAttacked(onlyE, sq / 9 | 0, sq % 9, st.stm)) res.attackMismatch++;
            jgMake(st, legal[(Math.random() * legal.length) | 0]);
          }
        }
        return res;
      });
      // AI 3단계: 상이 강을 넘으면 큰 이득인 미끼 국면 + CPU 자가대국
      R.ai = await page.evaluate(() => { const { jgNewState, jgClone, jgGen, jgLegal, jgMake, jgUnmake, jgAttacked, jgMoveCells, jgFindBest, jgOwnHalf, jgElephantOk } = window.__shBoardBattleV2.janggiEngine;
        const out = {};
        for (const diff of ['easy', 'normal', 'hard']) {
          let eMoves = 0, cross = 0, moves = 0;
          // 미끼 국면: 초 상 (4,2) — 강 건너 (7,0)/(7,4)에 한 차(車) 미끼. 한 왕 (8,4)는 피해서 배치
          const bait = (side) => {
            const b = new Array(90).fill(0);
            if (side > 0) { b[3] = 1; b[86] = -1; b[4 * 9 + 2] = 6; b[7 * 9 + 0] = -3; b[7 * 9 + 4] = -3; b[6 * 9 + 6] = -3; }
            else { b[3] = 1; b[86] = -1; b[5 * 9 + 2] = -6; b[2 * 9 + 0] = 3; b[2 * 9 + 4] = 3; b[3 * 9 + 6] = 3; }
            return { b, stm: side };
          };
          for (const side of [1, -1]) for (let k = 0; k < (diff === 'hard' ? 2 : 8); k++) {
            const st = bait(side); const mv = jgFindBest(st, diff);
            moves++;
            if (mv != null && Math.abs(st.b[mv & 127]) === 6) { eMoves++; if (!jgOwnHalf(side, (mv >> 7) / 9 | 0)) cross++; }
          }
          // CPU vs CPU
          const games = diff === 'hard' ? 1 : 3, plies = diff === 'hard' ? 24 : 60;
          for (let g = 0; g < games; g++) {
            const st = jgNewState();
            for (let p = 0; p < plies; p++) {
              const mv = jgFindBest(jgClone(st), diff); if (mv == null) break;
              moves++;
              if (Math.abs(st.b[mv & 127]) === 6) { eMoves++; if (!jgOwnHalf(st.stm, (mv >> 7) / 9 | 0)) cross++; }
              jgMake(st, mv);
            }
          }
          out[diff] = { cpuMoves: moves, elephantMoves: eMoves, crossRiver: cross };
        }
        return out;
      });
    }

    // ───────── 2) 장기 CPU 대전 실플레이 시나리오 ─────────
    const S = R.scenario = {};
    await page.evaluate(() => { localStorage.clear(); window.__shBoardBattleV2.enterJanggiCpu('normal', 'c'); });
    await sleep(1500);
    const H = '__shBoardBattleV2';
    const waitIdle = () => page.waitForFunction(() => { const a = window.__shBoardBattleV2; return !a.thinking && !a.busy && a.turn === 'c'; }, null, { timeout: 20000 });
    await waitIdle();
    // 우리(초) 상을 앞으로 내보내는 수 위주로 진행: (0,2)->(3,4)? 졸(3,4)있음 → (0,2)->(3,0)? 졸 막힘 여부는 엔진에 맡김
    let crossSeen = 0, played = 0;
    for (let i = 0; i < 6; i++) {
      const cells = await page.evaluate(() => window.__shBoardBattleV2.legalCells());
      const pcs = await page.evaluate(() => window.__shBoardBattleV2.pieces);
      const at = (r, c) => pcs.find(p => p.r === r && p.c === c);
      let pick = cells.find(s => { const [a, b] = s.split(',').map(Number); const p = at(a, b); return p && p.t === 'e'; })
              || cells.find(s => { const [a, b, c2] = s.split(',').map(Number); const p = at(a, b); return p && p.t === 'z' && c2 > a; }) || cells[0];
      const [r1, c1, r2, c2] = pick.replace('*', '').split(',').map(Number);
      await page.evaluate(([a, b]) => window.__shBoardBattleV2.tapCell(a, b), [r1, c1]);
      await sleep(150);
      await page.evaluate(([a, b]) => window.__shBoardBattleV2.tapCell(a, b), [r2, c2]);
      played++;
      await sleep(300);
      await waitIdle();
      const now = await page.evaluate(() => window.__shBoardBattleV2.pieces);
      crossSeen += now.filter(p => p.t === 'e' && (p.side === 'c' ? p.r > 4 : p.r < 5)).length;
    }
    S.playerMoves = played;
    S.historyLen = await page.evaluate(() => window.__shBoardBattleV2.historyLen);
    S.elephantsAcrossRiverSeen = crossSeen;
    S.elephants = (await page.evaluate(() => window.__shBoardBattleV2.pieces)).filter(p => p.t === 'e').map(p => `${p.side}(${p.r},${p.c})`);
    await page.screenshot({ path: path.join(OUT, `${vp.name}-janggi-cpu.png`) });
    // 무르기
    const hBefore = S.historyLen;
    await page.evaluate(() => window.__shBoardBattleV2.undo()); await sleep(600);
    S.undo = { before: hBefore, after: await page.evaluate(() => window.__shBoardBattleV2.historyLen) };
    // 힌트
    await page.evaluate(() => window.__shBoardBattleV2.hint()); await sleep(600);
    S.hintSelected = await page.evaluate(() => window.__shBoardBattleV2.selected);
    // 저장/이어하기
    S.save = await page.evaluate(() => window.__shBoardBattleV2.save);
    await page.reload({ waitUntil: 'load' }); await page.waitForFunction(() => window.__shBoardBattleV2); await sleep(600);
    await page.evaluate(() => window.__shBoardBattleV2.resume('janggi')); await sleep(1200);
    S.resumed = await page.evaluate(() => ({ mode: window.__shBoardBattleV2.mode, game: window.__shBoardBattleV2.game, hist: window.__shBoardBattleV2.historyLen }));
    // 상 수업 화면
    await page.evaluate(() => window.__shBoardBattleV2.enterLesson('janggi', 'jg-w0-03')); await sleep(1200);
    S.lessonText = await page.evaluate(() => document.body.innerText.includes('강을 건너지 않아요'));
    await page.screenshot({ path: path.join(OUT, `${vp.name}-lesson-elephant.png`) });
    R.metrics = await page.evaluate(() => { const m = window.__shBoardBattleV2.metrics(); return { calls: m.calls, fit: m.fit }; });
    R.consoleErrors = cErr; R.pageErrors = pErr;
    report[vp.name] = R;
    await ctx.close();
  }

  // ───────── 3) PWA 오프라인 (하위 경로) ─────────
  {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const page = await ctx.newPage();
    const pErr = []; page.on('pageerror', e => pErr.push(String(e)));
    await page.goto(URL0, { waitUntil: 'load' });
    await page.waitForFunction(() => navigator.serviceWorker && navigator.serviceWorker.controller || navigator.serviceWorker.ready.then(() => true), null, { timeout: 15000 });
    await page.evaluate(() => navigator.serviceWorker.ready);
    await page.reload({ waitUntil: 'load' }); await sleep(1500);
    const P = {};
    P.scope = await page.evaluate(async () => (await navigator.serviceWorker.getRegistration()).scope);
    P.controlled = await page.evaluate(() => !!navigator.serviceWorker.controller);
    P.caches = await page.evaluate(async () => { const ks = await caches.keys(); const o = {}; for (const k of ks) o[k] = (await (await caches.open(k)).keys()).length; return o; });
    await ctx.setOffline(true); serverUp = false;
    await page.reload({ waitUntil: 'load' }); await sleep(1200);
    P.offlineReload = await page.evaluate(() => !!window.__shBoardBattleV2 && typeof window.__shBoardBattleV2.janggiEngine.jgElephantOk === 'function');
    P.offlineRule = await page.evaluate(() => { const { jgNewState, jgClone, jgGen, jgLegal, jgMake, jgUnmake, jgAttacked, jgMoveCells, jgFindBest, jgOwnHalf, jgElephantOk } = window.__shBoardBattleV2.janggiEngine; const st = jgNewState(); return jgLegal(st).filter(mv => Math.abs(st.b[mv & 127]) === 6 && !jgOwnHalf(1, (mv >> 7) / 9 | 0)).length; });
    P.pageErrors = pErr;
    await ctx.setOffline(false); serverUp = true;
    report.pwa = P;
    await ctx.close();
  }

  await browser.close(); srv.close();
  log(JSON.stringify(report, null, 1));
})().catch(e => { console.error(e); process.exit(1); });
