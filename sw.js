const CACHE_NAME = "sash-checker-v1";
const CORE_ASSETS = ["./", "./index.html", "./manifest.json", "./icons/icon-192.png", "./icons/icon-512.png"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(CORE_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

// ネットワーク優先：オンライン時は常に最新を取得し、オフライン時だけキャッシュにフォールバックする
self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  // 画面（HTML）はブラウザの一時保存（GitHub Pagesは10分）を使わず、毎回サーバーに最新か確認する。
  // これをしないと、更新直後に開いたとき古い画面が出る
  const request = event.request.mode === "navigate"
    ? new Request(event.request.url, { cache: "no-cache", credentials: "same-origin" })
    : event.request;
  event.respondWith(
    fetch(request)
      .then((response) => {
        const copy = response.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy));
        return response;
      })
      .catch(() => caches.match(event.request))
  );
});
