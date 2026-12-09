// Serves dist/ the way Cloudflare will: with the headers from public/_headers and compressed
// responses. For local checks only (CSP, Lighthouse); `astro preview` ignores _headers.
// Usage: node scripts/serve.mjs [port]
import { createServer } from "node:http";
import { existsSync, readFileSync, statSync } from "node:fs";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";
import { brotliCompressSync, gzipSync } from "node:zlib";

const dist = fileURLToPath(new URL("../dist/", import.meta.url));
const port = Number(process.argv[2] ?? 4340);

const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".txt": "text/plain; charset=utf-8",
  ".xml": "application/xml",
  ".woff2": "font/woff2",
  ".png": "image/png",
  ".webmanifest": "application/manifest+json",
  ".gz": "application/gzip",
  ".wasm": "application/wasm",
};

/** Parses _headers into [pattern, [["set"|"unset", name, value]]] in file order. */
export function parseHeaders(text) {
  const rules = [];
  let current;
  for (const line of text.split("\n")) {
    if (!line.trim() || line.trim().startsWith("#")) continue;
    if (!/^\s/.test(line)) {
      current = [line.trim(), []];
      rules.push(current);
      continue;
    }
    const t = line.trim();
    if (t.startsWith("!")) current?.[1].push(["unset", t.slice(1).trim().toLowerCase()]);
    else {
      const i = t.indexOf(":");
      current?.[1].push(["set", t.slice(0, i).trim().toLowerCase(), t.slice(i + 1).trim()]);
    }
  }
  return rules;
}

export function headersFor(rules, path) {
  const out = new Map();
  for (const [pattern, ops] of rules) {
    const re = new RegExp(
      `^${pattern.replace(/[.+?^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*")}$`,
    );
    if (!re.test(path)) continue;
    for (const [op, name, value] of ops) {
      if (op === "unset") out.delete(name);
      else out.set(name, out.has(name) ? `${out.get(name)}, ${value}` : value);
    }
  }
  return out;
}

const rules = parseHeaders(readFileSync(join(dist, "_headers"), "utf8"));

function resolve(urlPath) {
  let decoded;
  try {
    decoded = decodeURIComponent(urlPath);
  } catch {
    return undefined; // a malformed address such as /%E0%A4%A is simply not found
  }
  const clean = normalize(decoded).replace(/^(\.\.[/\\])+/, "");
  let file = join(dist, clean);
  if (!file.startsWith(dist)) return undefined;
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, "index.html");
  return existsSync(file) ? file : undefined;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  createServer((req, res) => {
    const path = new URL(req.url ?? "/", "http://x").pathname;
    const file = resolve(path);
    const status = file ? 200 : 404;
    const target = file ?? join(dist, "404.html");
    let body = readFileSync(target);
    const type = TYPES[extname(target)] ?? "application/octet-stream";
    const headers = Object.fromEntries(headersFor(rules, path));
    headers["content-type"] = type;
    const accept = String(req.headers["accept-encoding"] ?? "");
    if (/text|json|javascript|xml|manifest|wasm/.test(type) && body.length > 1024) {
      if (accept.includes("br")) {
        body = brotliCompressSync(body);
        headers["content-encoding"] = "br";
      } else if (accept.includes("gzip")) {
        body = gzipSync(body);
        headers["content-encoding"] = "gzip";
      }
    }
    res.writeHead(status, headers);
    res.end(body);
  }).listen(port, "127.0.0.1", () =>
    console.log(`serving dist/ with _headers at http://127.0.0.1:${port}`),
  );
}
