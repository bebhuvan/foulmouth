// Opens built pages in headless Chrome at phone width and fails if any is wider than the screen
// (the brief: mobile from 360px). Also checks that a slur page's gate opens and closes. Uses Chrome's DevTools protocol over the WebSocket built into
// Node, so it needs no package; it needs a Chrome or Chromium binary (CHROME_PATH, or one on PATH).
// Checks the key pages plus every 60th entry, so the sample is the same on every run.
import { spawn, execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { extname, join } from "node:path";
import { fileURLToPath } from "node:url";

const WIDTHS = [360, 375];
const EVERY = 60;
const KEY_PAGES = [
  "/",
  "/languages/",
  "/en/",
  "/moods/heat/",
  "/browse/latn/",
  "/why-slurs/",
  "/method/",
  "/data/",
  "/search/",
  "/offline/",
  "/404.html",
];

const dist = fileURLToPath(new URL("../dist/", import.meta.url));
const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css",
  ".js": "text/javascript",
  ".woff2": "font/woff2",
  ".png": "image/png",
};

function chrome() {
  const candidates = [
    process.env.CHROME_PATH,
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
  ];
  for (const c of candidates) {
    if (!c) continue;
    try {
      execFileSync(c, ["--version"], { stdio: "ignore" });
      return c;
    } catch {
      // not this one; try the next name
    }
  }
  throw new Error("check-layout needs Chrome or Chromium: set CHROME_PATH");
}

function entryPages() {
  const pages = [];
  for (const lang of readdirSync(dist).sort()) {
    const dir = join(dist, lang);
    if (!statSync(dir).isDirectory() || !existsSync(join(dir, "index.html"))) continue;
    for (const slug of readdirSync(dir).sort()) {
      const file = join(dir, slug, "index.html");
      if (
        existsSync(file) &&
        readFileSync(file, "utf8").includes('type="application/json" href="/api/entries/')
      )
        pages.push(`/${lang}/${slug}/`);
    }
  }
  return pages.filter((_, i) => i % EVERY === 0);
}

function gatedPage() {
  for (const lang of readdirSync(dist).sort()) {
    const dir = join(dist, lang);
    if (!statSync(dir).isDirectory()) continue;
    for (const slug of readdirSync(dir).sort()) {
      const file = join(dir, slug, "index.html");
      if (existsSync(file) && readFileSync(file, "utf8").includes('<body class="gated"'))
        return `/${lang}/${slug}/`;
    }
  }
  throw new Error("no slur page found to test the gate");
}

function serve() {
  const server = createServer((req, res) => {
    const path = decodeURIComponent(new URL(req.url ?? "/", "http://x").pathname);
    let file = join(dist, path);
    if (!file.startsWith(dist) || !existsSync(file)) return void res.writeHead(404).end();
    if (statSync(file).isDirectory()) file = join(file, "index.html");
    if (!existsSync(file)) return void res.writeHead(404).end();
    res.writeHead(200, { "content-type": TYPES[extname(file)] ?? "application/octet-stream" });
    res.end(readFileSync(file));
  });
  return new Promise((resolve) => server.listen(0, "127.0.0.1", () => resolve(server)));
}

async function devtools(proc) {
  let buffer = "";
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("Chrome did not start")), 20000);
    proc.stderr.on("data", (chunk) => {
      buffer += chunk;
      const match = buffer.match(/DevTools listening on (ws:\/\/\S+)/);
      if (match) {
        clearTimeout(timer);
        resolve(match[1]);
      }
    });
  });
}

function connect(url) {
  const ws = new WebSocket(url);
  let id = 0;
  const pending = new Map();
  const waiters = [];
  ws.onmessage = (msg) => {
    const data = JSON.parse(String(msg.data));
    if (data.id && pending.has(data.id)) {
      const { resolve, reject } = pending.get(data.id);
      pending.delete(data.id);
      if (data.error) reject(new Error(data.error.message));
      else resolve(data.result);
    } else if (data.method) {
      for (const w of waiters.splice(0)) w(data);
    }
  };
  const send = (method, params = {}, sessionId) =>
    new Promise((resolve, reject) => {
      id += 1;
      pending.set(id, { resolve, reject });
      ws.send(JSON.stringify({ id, method, params, sessionId }));
    });
  const next = (method) =>
    new Promise((resolve) => {
      const wait = (event) => (event.method === method ? resolve(event) : waiters.push(wait));
      waiters.push(wait);
    });
  return new Promise(
    (resolve) => (ws.onopen = () => resolve({ send, next, close: () => ws.close() })),
  );
}

async function main() {
  if (!existsSync(join(dist, "index.html")))
    throw new Error("dist/ is missing: run pnpm build first");
  const server = await serve();
  const origin = `http://127.0.0.1:${server.address().port}`;
  const proc = spawn(
    chrome(),
    ["--headless=new", "--no-sandbox", "--disable-gpu", "--remote-debugging-port=0", "about:blank"],
    {
      stdio: ["ignore", "ignore", "pipe"],
    },
  );
  const failures = [];
  const pages = [...KEY_PAGES, ...entryPages()];
  try {
    const cdp = await connect(await devtools(proc));
    const { targetId } = await cdp.send("Target.createTarget", { url: "about:blank" });
    const { sessionId } = await cdp.send("Target.attachToTarget", { targetId, flatten: true });
    await cdp.send("Page.enable", {}, sessionId);
    for (const width of WIDTHS) {
      await cdp.send(
        "Emulation.setDeviceMetricsOverride",
        { width, height: 800, deviceScaleFactor: 1, mobile: true },
        sessionId,
      );
      for (const page of pages) {
        const loaded = cdp.next("Page.loadEventFired");
        await cdp.send("Page.navigate", { url: origin + page }, sessionId);
        await loaded;
        const { result } = await cdp.send(
          "Runtime.evaluate",
          {
            expression: "document.fonts.ready.then(() => document.documentElement.scrollWidth)",
            awaitPromise: true,
          },
          sessionId,
        );
        if (result.value > width) failures.push(`${page} is ${result.value}px wide at ${width}px`);
      }
    }

    // The slur gate, in a real browser: closed on arrival, open after "Show the entry" (#entry).
    const state = async (url) => {
      const loaded = cdp.next("Page.loadEventFired");
      await cdp.send("Page.navigate", { url }, sessionId);
      await loaded;
      const { result } = await cdp.send(
        "Runtime.evaluate",
        {
          expression:
            "[getComputedStyle(document.getElementById('entry')).display, getComputedStyle(document.querySelector('.gate')).display].join(' ')",
        },
        sessionId,
      );
      return String(result.value);
    };
    const slurPage = gatedPage();
    const closed = await state(`${origin}${slurPage}`);
    const opened = await state(`${origin}${slurPage}?open#entry`);
    if (!closed.startsWith("none ") || closed.endsWith(" none"))
      failures.push(
        `${slurPage}: gate should show and the entry stay hidden on arrival (entry, gate: ${closed})`,
      );
    if (opened.startsWith("none ") || !opened.endsWith(" none"))
      failures.push(
        `${slurPage}#entry: the entry should show and the gate hide (entry, gate: ${opened})`,
      );
    cdp.close();
  } finally {
    proc.kill();
    server.close();
  }
  console.log(
    `check-layout: ${pages.length} pages at ${WIDTHS.join(" and ")}px, and the slur gate`,
  );
  if (failures.length) {
    console.error(`${failures.length} problems:`);
    for (const f of failures) console.error(`  ${f}`);
    process.exit(1);
  }
}

await main();
