/* ⚔️ 영웅 보드대전 v2: 중세 체스 & 초한대전 장기 — Service Worker
   - 화면(HTML)은 network-first + 3초 타임아웃: 인터넷이 되면 항상 최신 index.html을 받고,
     3초 안에 안 오거나 실패하면 캐시된 화면으로 연다. 캐시도 없으면 밝은 HTML 안내 카드.
   - three.min.js · 이미지 · 아이콘 · 매니페스트는 stale-while-revalidate: 캐시로 바로 보여 주고 뒤에서 최신으로 바꿔 둔다.
   - 프리캐시는 항목별(개별 격리) — 파일 하나가 실패해도 나머지는 담긴다.
   - 모든 캐시 조회는 ignoreSearch(?test=1 등 쿼리가 붙어도 열림), redirected 응답은 clean Response로 풀어 저장·응답.
   - 버전을 올리면(CACHE_NAME) activate에서 옛 캐시를 지운다.
   - 설치 즉시 skipWaiting + clients.claim. */
'use strict';

const CACHE_NAME = 'sh-board-battle-v3-1';
const HTML_TIMEOUT_MS = 3000;
const PIECE_ASSETS = [
  // 체스 12종 (백: 인간·엘프 / 흑: 오크·다크엘프)
  'chess_w_p', 'chess_w_n', 'chess_w_b', 'chess_w_r', 'chess_w_q', 'chess_w_k',
  'chess_b_p', 'chess_b_n', 'chess_b_b', 'chess_b_r', 'chess_b_q', 'chess_b_k',
  // 장기 14종 (초: 항우 / 한: 유방)
  'janggi_c_k', 'janggi_c_r', 'janggi_c_p', 'janggi_c_m', 'janggi_c_e', 'janggi_c_g', 'janggi_c_z',
  'janggi_h_k', 'janggi_h_r', 'janggi_h_p', 'janggi_h_m', 'janggi_h_e', 'janggi_h_g', 'janggi_h_z'
].map((k) => './assets/pieces/' + k + '.webp');
// './index.html'은 넣지 않는다 — 폴더 URL './'이 같은 화면을 담는다(redirect 위험 제거).
const PRECACHE = [
  './',
  './manifest.webmanifest',
  './lobby-hero.jpg',
  './icon-192.png',
  './icon-512.png',
  './apple-touch-icon.png',
  './three.min.js'
].concat(PIECE_ASSETS);

/* redirected: true 응답은 내비게이션에 돌려주면 거부될 수 있으므로 깨끗한 Response로 다시 만든다. */
function unredirect(response) {
  if (!response || !response.redirected) return Promise.resolve(response);
  return response.blob().then((body) => new Response(body, {
    status: response.status,
    statusText: response.statusText,
    headers: response.headers
  }));
}

function isCacheable(response) {
  return !!response && response.ok && (response.type === 'basic' || response.type === 'default');
}

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => Promise.allSettled(PRECACHE.map((url) =>
      fetch(new Request(url, { cache: 'reload' }))
        .then((response) => {
          if (!response || !response.ok) throw new Error('precache ' + url + ' → ' + (response && response.status));
          return unredirect(response);
        })
        .then((clean) => cache.put(url, clean))
    ))).then((results) => {
      const ok = results.filter((r) => r.status === 'fulfilled').length;
      if (ok === 0) throw new Error('precache: 0/' + PRECACHE.length + ' — 다음 방문에 다시 시도');
      return self.skipWaiting();
    })
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

function isHTMLRequest(request, url) {
  if (request.mode === 'navigate') return true;
  if (request.destination === 'document') return true;
  const path = url.pathname;
  return path.endsWith('/') || path.endsWith('/index.html') || path.endsWith('.html');
}

/* 캐시가 완전히 비었을 때(첫 방문 전 오프라인 등) 보여 주는 밝은 안내 카드 — 외부 요청 0건. */
const OFFLINE_HTML = '<!doctype html><html lang="ko"><head><meta charset="utf-8">' +
  '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">' +
  '<meta name="theme-color" content="#122033"><title>오프라인 · 영웅 보드대전</title><style>' +
  '*{box-sizing:border-box;margin:0}' +
  'html,body{height:100%}' +
  'body{min-height:100vh;display:flex;align-items:center;justify-content:center;padding:24px;' +
  'padding-bottom:calc(24px + env(safe-area-inset-bottom));' +
  'background:radial-gradient(ellipse at 50% 20%,#1d3150 0%,#122033 45%,#0f1a2c 100%);' +
  'color:#f5eedd;font-family:system-ui,-apple-system,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;text-align:center}' +
  '.card{width:100%;max-width:440px;padding:36px 28px 32px;border-radius:28px;' +
  'background:linear-gradient(180deg,rgba(255,255,255,.10),rgba(255,255,255,.04));' +
  'border:2px solid rgba(255,217,138,.55);box-shadow:0 18px 48px rgba(0,0,0,.45),inset 0 1px 0 rgba(255,255,255,.18)}' +
  '.icon{font-size:88px;line-height:1;margin-bottom:12px;filter:drop-shadow(0 6px 10px rgba(0,0,0,.45))}' +
  'h1{font-size:30px;font-weight:800;color:#ffd98a;margin-bottom:12px;letter-spacing:-.5px}' +
  'p{font-size:20px;line-height:1.55;color:#f5eedd;margin-bottom:26px;word-break:keep-all}' +
  'button{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-width:220px;min-height:60px;' +
  'padding:0 30px;border:0;border-radius:999px;background:linear-gradient(180deg,#ffd98a,#e0a541);color:#1b1206;' +
  'font:inherit;font-size:24px;font-weight:800;cursor:pointer;box-shadow:0 6px 0 #9a6a1f,0 10px 22px rgba(0,0,0,.35)}' +
  'button:active{transform:translateY(4px);box-shadow:0 2px 0 #9a6a1f,0 6px 14px rgba(0,0,0,.35)}' +
  '.tip{margin-top:22px;margin-bottom:0;font-size:15px;color:rgba(245,238,221,.72)}' +
  '</style></head><body><main class="card" role="alert">' +
  '<div class="icon" aria-hidden="true">♞⚔️</div>' +
  '<h1>오프라인 상태예요</h1>' +
  '<p>인터넷에 연결한 뒤<br>다시 시도해 주세요</p>' +
  '<button id="retryBtn" type="button" onclick="location.reload()">🔄 다시 시도</button>' +
  '<p class="tip">한 번 열어 두면 다음부터는 인터넷 없이도 놀 수 있어요</p>' +
  '</main></body></html>';

function offlinePage() {
  return new Response(OFFLINE_HTML, {
    status: 200,
    headers: {
      'Content-Type': 'text/html; charset=utf-8',
      'Cache-Control': 'no-store'
    }
  });
}

function htmlFromCache(request) {
  return caches.match(request, { ignoreSearch: true })
    .then((hit) => hit || caches.match('./index.html', { ignoreSearch: true }))
    .then((hit) => hit || caches.match('./', { ignoreSearch: true }))
    .then((hit) => (hit ? unredirect(hit) : offlinePage()))
    .catch(() => offlinePage());
}

function handleHTML(request) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), HTML_TIMEOUT_MS);
  return fetch(request, { cache: 'no-store', signal: controller.signal })
    .then((response) => {
      clearTimeout(timer);
      return unredirect(response).then((clean) => {
        if (isCacheable(clean)) {
          const copy = clean.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(request, copy)).catch(() => {});
        }
        return clean;
      });
    })
    .catch(() => {
      clearTimeout(timer);
      controller.abort();
      return htmlFromCache(request);
    });
}

function handleAsset(request) {
  return caches.match(request, { ignoreSearch: true }).then((cached) => {
    const network = fetch(request)
      .then((response) => unredirect(response))
      .then((response) => {
        if (isCacheable(response)) {
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(request, copy)).catch(() => {});
        }
        return response;
      })
      .catch(() => null);
    if (cached) return unredirect(cached);
    return network.then((response) => response || caches.match(request, { ignoreSearch: true })
      .then((hit) => (hit ? unredirect(hit) : new Response('', { status: 504, statusText: 'Offline' }))));
  });
}

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;
  let url;
  try { url = new URL(request.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;

  event.respondWith(isHTMLRequest(request, url) ? handleHTML(request) : handleAsset(request));
});
