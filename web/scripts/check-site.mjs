// Checks the built site (dist/) against the build brief's hard rules and budgets. Run after
// `pnpm build`; exits non-zero and lists every failure. The rule functions are pure so the unit
// tests can exercise them; the bottom of the file walks dist/ and applies them.
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

export const BUDGET = {
  entryHtmlCssGzip: 30 * 1024,
  homeJsGzip: 5 * 1024,
};

/** Scripts an entry page may carry: structured data and the service-worker registration. */
export const ENTRY_SCRIPTS_ALLOWED = [
  '<script type="application/ld+json">',
  '<script src="/register-sw.js" defer>',
];

const gz = (text) => gzipSync(text, { level: 9 }).length;

export function scriptTags(html) {
  return html.match(/<script\b[^>]*>/g) ?? [];
}

/** Inline scripts other than JSON-LD would need a CSP hash; the site has none. */
export function inlineScripts(html) {
  return [...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/g)]
    .filter(
      ([, attrs, body]) =>
        !/\bsrc=/.test(attrs) && !/application\/ld\+json/.test(attrs) && body.trim(),
    )
    .map(([tag]) => tag.slice(0, 80));
}

export function stylesheets(html) {
  return [...html.matchAll(/<link rel="stylesheet" href="([^"]+)"/g)].map((m) => m[1]);
}

export function localRefs(html) {
  return [...html.matchAll(/\s(?:href|src)="(\/[^"#?]*)/g)]
    .map((m) => m[1])
    .filter((u) => !u.startsWith("//"));
}

export function badSchemes(html) {
  return [...html.matchAll(/\shref="([a-z][a-z0-9+.-]*):/gi)]
    .map((m) => m[1].toLowerCase())
    .filter((s) => s !== "http" && s !== "https" && s !== "mailto");
}

export function titleOf(html) {
  return html.match(/<title>([^<]*)<\/title>/)?.[1];
}

/** The path of a page's social card image, from its og:image address. */
export function ogImageOf(html) {
  const url = html.match(/<meta property="og:image" content="([^"]+)"/)?.[1];
  return url ? new URL(url).pathname : undefined;
}

export function canonicalOf(html) {
  return html.match(/<link rel="canonical" href="([^"]+)"/)?.[1];
}

export function descriptionOf(html) {
  return html.match(/<meta name="description" content="([^"]*)"/)?.[1];
}

function decode(text) {
  return text
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&amp;/g, "&");
}

/** Visible text of a fragment: tags, attributes, scripts and styles removed. */
export function textOf(fragment) {
  return decode(
    fragment
      .replace(/<script\b[\s\S]*?<\/script>/g, " ")
      .replace(/<style\b[\s\S]*?<\/style>/g, " ")
      .replace(/<[^>]+>/g, " "),
  )
    .replace(/\s+/g, " ")
    .trim();
}

function mentions(text, word) {
  const escaped = word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return new RegExp(`(^|[^\\p{L}\\p{M}\\p{N}])${escaped}($|[^\\p{L}\\p{M}\\p{N}])`, "iu").test(
    text,
  );
}

/**
 * The slur rules (brief, gated pages): the gate comes before the word, no plates or mood colour,
 * no examples or field guide content, ever.
 */
export function gatedProblems(html, entry) {
  const problems = [];
  const main = html.slice(html.indexOf("<main"), html.indexOf("</main>"));
  const gateEnd = main.indexOf('id="entry"');
  if (gateEnd < 0) return ["no #entry section"];
  if (!/<article\b[^>]*\bid="entry"[^>]*\bhidden\b/.test(main))
    problems.push("the entry is not marked hidden, so it shows if the CSS fails to load");
  if (mentions(textOf(main.slice(0, gateEnd)), entry.headword.lemma))
    problems.push("the word is visible before the gate is opened");
  // Plates are the overprint classes the Headword component uses: over, pa-<mood>, pb-<mood>.
  if (/class="[^"]*\b(over|pa-[a-z]+|pb-[a-z]+)\b/.test(main)) problems.push("has headword plates");
  if (/class="[^"]*\bm-(heat|warmth|shock|body|shrug)\b/.test(main))
    problems.push("uses mood colour");
  if (/class="ring"/.test(main)) problems.push("has a mood band");
  if (/<blockquote/.test(main)) problems.push("has a quotation block");
  const body = textOf(main);
  for (const sense of entry.senses ?? [])
    for (const ex of sense.examples ?? [])
      if (ex.text.trim().length > 3 && body.includes(ex.text.trim()))
        problems.push(`shows an example: ${ex.text.slice(0, 40)}`);
  return problems;
}

/**
 * Slur headwords that appear in a page that is not an entry (and so has no gate): docs, listings,
 * agent files. Matches whole words only, ignoring tags and attributes.
 */
export function ungatedSlurs(html, words) {
  const text = textOf(html);
  return [...words].filter((w) => mentions(text, w));
}

export function duplicates(map) {
  return [...map]
    .filter(([, pages]) => pages.length > 1)
    .map(([key, pages]) => `${key} (${pages.slice(0, 3).join(", ")})`);
}

/**
 * The one outside script allowed: Cloudflare Web Analytics, by exact address (DECISIONS #19), plus
 * the versioned copies Cloudflare actually loads (beacon.min.js/v…, so the source ending in "/").
 */
export const BEACON = "https://static.cloudflareinsights.com/beacon.min.js";
const BEACON_SOURCES = new Set([BEACON, `${BEACON}/`]);

/** CSP sanity: scripts only from this origin and the analytics beacon; no inline or eval. */
export function cspProblems(headersText) {
  const problems = [];
  const csps = [...headersText.matchAll(/Content-Security-Policy:\s*(.+)/g)].map((m) => m[1]);
  if (csps.length === 0) return ["no Content-Security-Policy in _headers"];
  for (const csp of csps) {
    const script = csp.match(/script-src([^;]*)/)?.[1] ?? "";
    if (!script.includes("'self'")) problems.push("script-src without 'self'");
    // The beacon is allowed only by its full address; any other outside source fails.
    const outside = script
      .split(/\s+/)
      .filter((source) => !BEACON_SOURCES.has(source))
      .join(" ");
    if (/'unsafe-inline'|'unsafe-eval'|\*|https?:/.test(outside))
      problems.push(`loose script-src: ${script.trim()}`);
    if (!/default-src 'none'|default-src 'self'/.test(csp))
      problems.push("default-src is not 'none' or 'self'");
    if (!csp.includes("frame-ancestors 'none'")) problems.push("frame-ancestors not 'none'");
    if (!csp.includes("object-src 'none'") && !csp.includes("default-src 'none'"))
      problems.push("object-src open");
  }
  for (const h of [
    "Strict-Transport-Security",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
  ])
    if (!headersText.includes(`${h}:`)) problems.push(`missing ${h}`);
  return problems;
}

function* htmlFiles(dir) {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) {
      if (name !== "pagefind" && name !== "_astro" && name !== "fonts") yield* htmlFiles(path);
    } else if (name.endsWith(".html")) yield path;
  }
}

function main() {
  const dist = fileURLToPath(new URL("../dist/", import.meta.url));
  if (!existsSync(join(dist, "index.html")))
    throw new Error("dist/ is missing: run pnpm build first");
  const failures = [];
  const fail = (page, msg) => failures.push(`${page}: ${msg}`);

  const existing = (url) => {
    const path = join(dist, decodeURIComponent(url));
    return existsSync(path) && (statSync(path).isFile() || existsSync(join(path, "index.html")));
  };
  const cssBytes = new Map();
  const cssGzip = (href) => {
    if (!cssBytes.has(href)) cssBytes.set(href, gz(readFileSync(join(dist, href))));
    return cssBytes.get(href);
  };
  const checkedLinks = new Map();
  const titles = new Map();
  const canonicals = new Map();
  const descriptions = new Map();
  let pages = 0;
  let entries = 0;
  let gated = 0;
  let largest = 0;
  const slurWords = new Set();
  const otherWords = new Set();
  const otherPages = [];

  for (const file of htmlFiles(dist)) {
    pages += 1;
    const page = `/${relative(dist, file)}`.replace(/index\.html$/, "");
    const html = readFileSync(file, "utf8");

    for (const tag of inlineScripts(html)) fail(page, `inline script needs a CSP hash: ${tag}`);
    for (const s of badSchemes(html)) fail(page, `link with scheme ${s}:`);
    for (const ref of localRefs(html)) {
      if (!checkedLinks.has(ref)) checkedLinks.set(ref, existing(ref));
      if (!checkedLinks.get(ref)) fail(page, `broken link ${ref}`);
    }

    const noindex = html.includes('<meta name="robots" content="noindex');
    if (!noindex && page !== "/404.html") {
      const add = (map, key) => map.set(key, [...(map.get(key) ?? []), page]);
      const title = titleOf(html);
      const canonical = canonicalOf(html);
      const description = descriptionOf(html);
      if (!title) fail(page, "no title");
      else add(titles, title);
      if (!canonical) fail(page, "no canonical link");
      else add(canonicals, canonical);
      if (!description) fail(page, "no description");
      else add(descriptions, description);
    }

    const json = html.match(
      /<link rel="alternate" type="application\/json" href="(\/api\/entries\/[^"]+)"/,
    )?.[1];
    if (!json) {
      // Word lists carry other entries' headwords, and multi-word ones ("shut your trap") contain
      // words that are also slurs; prose pages (docs, home, data, search) should name none.
      if (!html.includes('class="listing"')) otherPages.push([page, html]);
      continue;
    }
    entries += 1;
    const size = gz(html) + stylesheets(html).reduce((n, href) => n + cssGzip(href), 0);
    largest = Math.max(largest, size);
    if (size > BUDGET.entryHtmlCssGzip)
      fail(page, `HTML+CSS is ${size} bytes gzipped, over ${BUDGET.entryHtmlCssGzip}`);
    for (const tag of scriptTags(html))
      if (!ENTRY_SCRIPTS_ALLOWED.includes(tag))
        fail(page, `script not allowed on entry pages: ${tag}`);
    const entry = JSON.parse(readFileSync(join(dist, json), "utf8"));
    const card = ogImageOf(html);
    if (!card?.startsWith("/og/") || card === "/og/default.png")
      fail(page, `has no card of its own (og:image ${card ?? "missing"})`);
    else if (!existsSync(join(dist, card))) fail(page, `card ${card} was not made`);
    if (entry.safety.access_tier !== "gated_slur")
      otherWords.add(entry.headword.lemma.toLowerCase());
    if (entry.safety.access_tier === "gated_slur") {
      gated += 1;
      slurWords.add(entry.headword.lemma);
      for (const p of gatedProblems(html, entry)) fail(page, p);
      const title = titleOf(html) ?? "";
      if (!/\bslur\b/.test(title)) fail(page, "slur page title does not say slur");
    }
  }

  // A slur spelled like an ordinary entry ("bender", "trap") is that entry's word on listing pages.
  const slurOnly = new Set([...slurWords].filter((w) => !otherWords.has(w.toLowerCase())));
  for (const [page, text] of [
    ...otherPages,
    ["/llms.txt", readFileSync(join(dist, "llms.txt"), "utf8")],
    ["/llms-full.txt", readFileSync(join(dist, "llms-full.txt"), "utf8")],
  ])
    for (const word of ungatedSlurs(text, slurOnly))
      fail(page, `prints the slur "${word}" with no gate`);

  for (const d of duplicates(titles)) failures.push(`duplicate title: ${d}`);
  for (const d of duplicates(canonicals)) failures.push(`duplicate canonical: ${d}`);
  for (const d of duplicates(descriptions)) failures.push(`duplicate description: ${d}`);

  const home = readFileSync(join(dist, "index.html"), "utf8");
  const homeJs = scriptTags(home)
    .map((tag) => tag.match(/src="([^"]+)"/)?.[1])
    .filter(Boolean)
    .reduce((n, src) => n + gz(readFileSync(join(dist, src))), 0);
  if (homeJs > BUDGET.homeJsGzip)
    failures.push(`home page JavaScript is ${homeJs} bytes gzipped, over ${BUDGET.homeJsGzip}`);

  for (const p of cspProblems(readFileSync(join(dist, "_headers"), "utf8")))
    failures.push(`_headers: ${p}`);

  console.log(
    `check-site: ${pages} pages, ${entries} entries (${gated} gated), ${checkedLinks.size} distinct links; ` +
      `largest entry ${(largest / 1024).toFixed(1)} KB gzipped, home JS ${(homeJs / 1024).toFixed(1)} KB`,
  );
  if (failures.length) {
    console.error(`${failures.length} problems:`);
    for (const f of failures.slice(0, 200)) console.error(`  ${f}`);
    if (failures.length > 200) console.error(`  … and ${failures.length - 200} more`);
    process.exit(1);
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) main();
