// Makes each entry's social card: photographs dist/og-card/{lang}/{slug}/ (built from
// src/pages/og-card/) at 1200×630 into dist/og/{lang}/{slug}.png, then deletes the source pages so
// they are never published (DECISIONS #26).
// A card is redrawn only when its page changes: pictures are kept in web/.og-cache/ under a hash
// of the card's HTML, which names its stylesheet by content hash and carries its font rules.
// A slur's card must not contain the word; the run stops if one does.
import { createHash } from "node:crypto";
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { cpus } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { ungatedSlurs } from "./check-site.mjs";
import { newTab, openChrome } from "./chrome.mjs";

const web = fileURLToPath(new URL("..", import.meta.url));
const dist = join(web, "dist");
const source = join(dist, "og-card");
const out = join(dist, "og");
const cache = join(web, ".og-cache");
const TABS = Math.max(2, Math.min(8, cpus().length - 1));

// Shrinks the headword until its letters fit: no wider than the card, one line up to 200px or two
// lines up to 250px high, so the meaning and mood band below keep their room. It measures
// the text itself, because the colour plates deliberately sit a few pixels outside the word.
export const FIT = `document.fonts.ready.then(() => {
  const w = document.querySelector(".w");
  if (!w) return 0;
  const range = document.createRange();
  range.selectNodeContents(w);
  const fits = () => {
    const rects = [...range.getClientRects()];
    const lines = new Set(rects.map((r) => Math.round(r.top))).size;
    const right = Math.max(...rects.map((r) => r.right));
    const left = Math.min(...rects.map((r) => r.left));
    const box = w.getBoundingClientRect();
    const high = Math.max(...rects.map((r) => r.bottom)) - Math.min(...rects.map((r) => r.top));
    return lines <= 2 && high <= (lines === 1 ? 300 : 250) && right <= box.right + 1 && left >= box.left - 1;
  };
  let size = 200;
  w.style.fontSize = size + "px";
  while (size > 48 && !fits()) {
    size -= 4;
    w.style.fontSize = size + "px";
  }
  return size;
})`;

function cards() {
  const list = [];
  for (const lang of readdirSync(source).sort())
    for (const slug of readdirSync(join(source, lang)).sort())
      list.push({ lang, slug, html: readFileSync(join(source, lang, slug, "index.html"), "utf8") });
  return list;
}

/** Stops the run if a slur's card shows the word. */
function checkSlurCard(card) {
  const jsonPath = /<meta name="og-entry" content="([^"]+)"/.exec(card.html)?.[1];
  if (!jsonPath) throw new Error(`${card.lang}/${card.slug}: card has no og-entry`);
  const entry = JSON.parse(readFileSync(join(dist, jsonPath), "utf8"));
  if (entry.safety.access_tier !== "gated_slur") return;
  const shown = ungatedSlurs(card.html, new Set([entry.headword.lemma]));
  if (shown.length > 0) throw new Error(`${card.lang}/${card.slug}: slur card shows the word`);
}

async function draw(cdp, origin, todo) {
  const sessionId = await newTab(cdp);
  await cdp.send(
    "Emulation.setDeviceMetricsOverride",
    { width: 1200, height: 630, deviceScaleFactor: 1, mobile: false },
    sessionId,
  );
  for (let card = todo.pop(); card; card = todo.pop()) {
    const loaded = cdp.next("Page.loadEventFired", sessionId);
    await cdp.send(
      "Page.navigate",
      { url: `${origin}/og-card/${card.lang}/${card.slug}/` },
      sessionId,
    );
    await loaded;
    await cdp.send("Runtime.evaluate", { expression: FIT, awaitPromise: true }, sessionId);
    const { data } = await cdp.send(
      "Page.captureScreenshot",
      { format: "png", clip: { x: 0, y: 0, width: 1200, height: 630, scale: 1 } },
      sessionId,
    );
    writeFileSync(join(cache, `${card.hash}.png`), Buffer.from(data, "base64"));
  }
}

async function main() {
  if (!existsSync(source)) throw new Error("dist/og-card/ is missing: run astro build first");
  mkdirSync(cache, { recursive: true });
  const all = cards();
  for (const card of all) {
    checkSlurCard(card);
    card.hash = createHash("sha256").update(card.html).digest("hex").slice(0, 32);
  }
  const todo = all.filter((c) => !existsSync(join(cache, `${c.hash}.png`)));
  const toDraw = todo.length;
  const started = Date.now();
  if (todo.length > 0) {
    const { cdp, origin, close } = await openChrome(dist);
    try {
      await Promise.all(Array.from({ length: TABS }, () => draw(cdp, origin, todo)));
    } finally {
      close();
    }
  }
  const missing = all.filter((c) => !existsSync(join(cache, `${c.hash}.png`))).length;
  if (missing !== 0) throw new Error(`${missing} cards were not drawn`);

  const used = new Set();
  for (const card of all) {
    mkdirSync(join(out, card.lang), { recursive: true });
    copyFileSync(join(cache, `${card.hash}.png`), join(out, card.lang, `${card.slug}.png`));
    used.add(`${card.hash}.png`);
  }
  // Pictures of cards that no longer exist would only grow the cache.
  for (const file of readdirSync(cache)) if (!used.has(file)) rmSync(join(cache, file));
  rmSync(source, { recursive: true });
  const seconds = Math.round((Date.now() - started) / 1000);
  console.log(
    `og: ${all.length} cards, ${all.length - toDraw} from cache, ${toDraw} drawn in ${seconds}s`,
  );
}

if (process.argv[1] === fileURLToPath(import.meta.url)) await main();
