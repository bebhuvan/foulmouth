// Opens built pages in headless Chrome at phone width and fails if any is wider than the screen
// (the brief: mobile from 360px). Also checks that a slur page's gate opens and closes. Chrome is
// driven by scripts/chrome.mjs.
// Checks the key pages plus every 60th entry, so the sample is the same on every run.
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { newTab, openChrome } from "./chrome.mjs";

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

async function main() {
  if (!existsSync(join(dist, "index.html")))
    throw new Error("dist/ is missing: run pnpm build first");
  const failures = [];
  const pages = [...KEY_PAGES, ...entryPages()];
  const { cdp, origin, close } = await openChrome(dist);
  try {
    const sessionId = await newTab(cdp);
    for (const width of WIDTHS) {
      await cdp.send(
        "Emulation.setDeviceMetricsOverride",
        { width, height: 800, deviceScaleFactor: 1, mobile: true },
        sessionId,
      );
      for (const page of pages) {
        const loaded = cdp.next("Page.loadEventFired", sessionId);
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
      const loaded = cdp.next("Page.loadEventFired", sessionId);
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
  } finally {
    close();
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
