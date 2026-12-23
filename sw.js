/* ⚔️ 영웅 보드대전 v2: 중세 체스 & 초한대전 장기 — Service Worker
   - 화면(HTML)은 network-first: 인터넷이 되면 항상 최신 index.html을 받아온다.
   - three.min.js · 이미지 · 아이콘 · 매니페스트는 stale-while-revalidate: 캐시로 바로 보여 주고 뒤에서 최신으로 바꿔 둔다.
   - 버전을 올리면(CACHE_NAME) activate에서 옛 캐시를 지운다.
   - 설치 즉시 skipWaiting + clients.claim. */
'use strict';

const CACHE_NAME = 'sh-board-battle-v2-5';
const PIECE_ASSETS = [
  // 체스 12종 (백: 인간·엘프 / 흑: 오크·다크엘프)
  'chess_w_p', 'chess_w_n', 'chess_w_b', 'chess_w_r', 'chess_w_q', 'chess_w_k',
  'chess_b_p', 'chess_b_n', 'chess_b_b', 'chess_b_r', 'chess_b_q', 'chess_b_k',
  // 장기 14종 (초: 항우 / 한: 유방)
  'janggi_c_k', 'janggi_c_r', 'janggi_c_p', 'janggi_c_m', 'janggi_c_e', 'janggi_c_g', 'janggi_c_z',
  'janggi_h_k', 'janggi_h_r', 'janggi_h_p', 'janggi_h_m', 'janggi_h_e', 'janggi_h_g', 'janggi_h_z'
].map((k) => './assets/pieces/' + k + '.webp');
const PRECACHE = [
  './',
  './index.html',
  './manifest.webmanifest',
  './lobby-hero.jpg',
  './icon-192.png',
  './icon-512.png',
  './apple-touch-icon.png',
  './three.min.js'
].concat(PIECE_ASSETS);

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(PRECACHE))
      .then(() => self.skipWaiting())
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

function isCacheable(response) {
  return !!response && response.ok && (response.type === 'basic' || response.type === 'default');
}

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;
  let url;
  try { url = new URL(request.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;

  // 화면(HTML)은 network-first — 최신 index.html을 받고, 실패하면 캐시로 연다.
  if (isHTMLRequest(request, url)) {
    event.respondWith(
      fetch(request, { cache: 'no-store' })
        .then((response) => {
          if (isCacheable(response)) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(request, copy)).catch(() => {});
          }
          return response;
        })
        .catch(() => caches.match(request)
          .then((hit) => hit || caches.match('./index.html'))
          .then((hit) => hit || caches.match('./'))
          .then((hit) => hit || new Response('오프라인 상태예요. 인터넷에 연결한 뒤 다시 열어 주세요.', {
            status: 503,
            headers: { 'Content-Type': 'text/plain; charset=utf-8' }
          })))
    );
    return;
  }

  // three.min.js · 이미지 · 아이콘 · 매니페스트 등은 stale-while-revalidate.
  event.respondWith(
    caches.match(request).then((cached) => {
      const network = fetch(request)
        .then((response) => {
          if (isCacheable(response)) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(request, copy)).catch(() => {});
          }
          return response;
        })
        .catch(() => null);
      if (cached) return cached;
      return network.then((response) => response || caches.match(request)
        .then((hit) => hit || new Response('', { status: 504, statusText: 'Offline' })));
    })
  );
});
