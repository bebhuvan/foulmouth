// Headless Chrome for the build's own checks and pictures, driven over the DevTools protocol with
// the WebSocket built into Node, so it needs no package. Needs a Chrome or Chromium binary
// (CHROME_PATH, or one on PATH). Used by check-layout.mjs and og.mjs.
import { spawn, execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { existsSync, readFileSync, statSync } from "node:fs";
import { extname, join } from "node:path";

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

function serve(dist) {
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
  // An event from one tab only: several tabs may load pages at the same time.
  const next = (method, sessionId) =>
    new Promise((resolve) => {
      const wait = (event) =>
        event.method === method && event.sessionId === sessionId
          ? resolve(event)
          : waiters.push(wait);
      waiters.push(wait);
    });
  return new Promise(
    (resolve) => (ws.onopen = () => resolve({ send, next, close: () => ws.close() })),
  );
}

/**
 * Serves `dist` on a free local port and starts Chrome. Returns the DevTools connection, the site's
 * origin, and `close()`, which stops both.
 */
export async function openChrome(dist) {
  const server = await serve(dist);
  const origin = `http://127.0.0.1:${server.address().port}`;
  const proc = spawn(
    chrome(),
    ["--headless=new", "--no-sandbox", "--disable-gpu", "--remote-debugging-port=0", "about:blank"],
    { stdio: ["ignore", "ignore", "pipe"] },
  );
  try {
    const cdp = await connect(await devtools(proc));
    return {
      cdp,
      origin,
      close: () => {
        cdp.close();
        proc.kill();
        server.close();
      },
    };
  } catch (error) {
    proc.kill();
    server.close();
    throw error;
  }
}

/** A new tab attached for commands, with page events on. */
export async function newTab(cdp) {
  const { targetId } = await cdp.send("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await cdp.send("Target.attachToTarget", { targetId, flatten: true });
  await cdp.send("Page.enable", {}, sessionId);
  return sessionId;
}
