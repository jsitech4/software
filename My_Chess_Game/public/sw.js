const CACHE = "grandmasters-arena-v37";
const ASSETS = [
  "/",
  "/index.html",
  "/app.js?v=27",
  "/style.css?v=2",
  "/import-feedback.css?v=1",
  "/game-alert.css?v=1",
  "/piece-polish.css?v=1",
  "/piece-sets.css?v=1",
  "/board-themes.css?v=1",
  "/standard-ui.css?v=1",
  "/game-menu.css?v=1",
  "/game-review.css?v=1",
  "/layout-compact.css?v=3",
  "/play-feedback.css?v=1",
  "/responsive.css?v=2",
  "/tournament-theme.css?v=2",
  "/training.js?v=7",
  "/engine.js",
  "/vendor/chess.js",
  "/config.json",
  "/piece-center.css?v=7",
  "/training-arena.css?v=1",
  "/training-session.css?v=2",
  "/training-dialog.css?v=2",
  "/training-main-controls.css?v=3",
  "/training-mastery.css?v=4",
  "/training-progress.css?v=1",
  "/grandmaster-challenge.css?v=4",
  "/accessibility.css?v=1",
  "/manifest.webmanifest",
];
async function cacheFirst(request) {
  const cached = await caches.match(request);
  if (cached) return cached;
  const response = await fetch(request);
  const cache = await caches.open(CACHE);
  cache.put(request, response.clone());
  return response;
}
async function networkFirst(request) {
  try {
    const response = await fetch(request);
    const cache = await caches.open(CACHE);
    cache.put(request, response.clone());
    return response;
  } catch {
    return (await caches.match(request)) || caches.match("/index.html");
  }
}
self.addEventListener("install", (event) =>
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(ASSETS)).then(() => self.skipWaiting()),
  ),
);
self.addEventListener("activate", (event) =>
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key))))
      .then(() => self.clients.claim()),
  ),
);
self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET" || new URL(event.request.url).origin !== location.origin)
    return;
  const request = event.request;
  const path = new URL(request.url).pathname;
  const fresh = request.mode === "navigate" || /\.(?:js|css|html)$/.test(path);
  event.respondWith(fresh ? networkFirst(request) : cacheFirst(request));
});
