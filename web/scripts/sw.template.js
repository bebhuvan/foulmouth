// Foul Mouth offline worker. Small on purpose: cache the shell, keep pages people read, and show
// an offline page listing them. Filled in by scripts/sw.mjs at build time.
const VERSION = "__VERSION__";
const SHELL = __SHELL__;
const SHELL_CACHE = `shell-${VERSION}`;
const PAGES = "pages-v1";
const ASSETS = "assets-v1";

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(SHELL_CACHE)
      .then((c) => c.addAll(SHELL))
      .then(() => self.skipWaiting()),
  );
});

// Pages saved under an older version still point at that version's hashed CSS and scripts, so
// those move to the long-lived assets cache before the old shell is deleted. Otherwise a saved
// page would open offline without its styles.
async function retire(name) {
  const old = await caches.open(name);
  const assets = await caches.open(ASSETS);
  for (const req of await old.keys()) {
    if (new URL(req.url).pathname.startsWith("/_astro/")) {
      const res = await old.match(req);
      if (res) await assets.put(req, res);
    }
  }
  await caches.delete(name);
}

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((k) => k.startsWith("shell-") && k !== SHELL_CACHE).map(retire)),
      )
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return;

  // Pages: always try the network first so readers see the latest text; keep a copy for offline.
  if (req.mode === "navigate") {
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(PAGES).then((c) => c.put(req, copy));
          }
          return res;
        })
        .catch(
          async () =>
            (await caches.match(req)) ?? (await caches.match("/offline/")) ?? Response.error(),
        ),
    );
    return;
  }

  // Hashed files never change, so the cache answers first.
  if (url.pathname.startsWith("/_astro/") || url.pathname.startsWith("/fonts/")) {
    event.respondWith(
      caches.match(req).then(
        (hit) =>
          hit ??
          fetch(req).then((res) => {
            if (res.ok) {
              const copy = res.clone();
              caches.open(ASSETS).then((c) => c.put(req, copy));
            }
            return res;
          }),
      ),
    );
  }
});
