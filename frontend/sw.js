// Service worker mínimo: guarda a interface em cache para abrir rápido no coletor.
// As leituras e a conclusão sempre passam pelo servidor (regra validada no back-end).
const CACHE = "conferaja-v1";
const ARQUIVOS = ["/", "/index.html", "/app.js", "/styles.css", "/manifest.json"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ARQUIVOS)));
});

self.addEventListener("fetch", (e) => {
  if (e.request.url.includes("/api/")) return;
  e.respondWith(caches.match(e.request).then((r) => r || fetch(e.request)));
});
