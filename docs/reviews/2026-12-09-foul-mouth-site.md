# Review: Foul Mouth website (web/), pre-launch

Reviewed up to: `b2d1253` (commits `fca40b9..b2d1253`). While the review ran, the builder committed
`5e4d495` (small label and search-result fixes) and had uncommitted edits to `_headers`,
`check-site.mjs` and `DECISIONS.md` #19 (the Cloudflare analytics beacon). The built pages I tested
came from the working tree at about 09:54 on 9 December, so they include `5e4d495`. None of the
findings below depend on those later edits.
Reviewer model: Claude Opus 5.5 (fresh-eyes subagent, did not write this code)
Gates: `pnpm verify` passed: Python tests OK (14), validator 6,811 entries OK, `astro check`
0 errors, vitest 32/32, build 6,983 pages, `check-site` (315 gated entries, largest entry 17.9 KB
gzipped, home JS 0.8 KB), html-validate passed, `pnpm audit` found no known vulnerabilities. I ran it
once. The builder ran it at the same time and wrote to the same log file, so the log I kept is the
builder's later run of the same command. Both finished with exit 0.

## In plain words

The slur pages themselves are well built. The gate works without JavaScript. No gated page carries
plates, mood colour, examples, a ladder or a field guide (I checked all 315). Search never shows a
slur's text. The security headers are strict, and no entry text goes in as raw HTML.

The slur safety leaks are around the pages, not on them:
- The `/method/` page prints two unreclaimed slurs with no gate, and every footer links to it.
- Each slur page links its raw JSON file, which holds the word and, for 25 slurs, example
  sentences. Meanwhile `llms.txt` tells AI agents that slur entries have no examples.
- Every slur's URL contains the word, so the address bar shows it before the gate is opened. No
  decision was ever recorded about that.

The biggest bug a reader would notice: on phones, most entry pages are wider than the screen
(*fuck* is 615px wide on a 375px phone), because the "Turn it up" ladder does not shrink. Before
deploying, also fix the build so it fails when `SITE_URL` is missing. Today a build without it
silently points every canonical link, the sitemap and `robots.txt` at `localhost`.

## Findings

### 1. [high] `/method/` prints two unreclaimed slurs openly, on an indexed page linked from every footer
- Where: `web/src/pages/method.astro:4` renders `docs/METHODOLOGY.md:42`. `web/src/pages/llms-full.txt.ts` includes the same file.
- Failure: a reader clicks "Method" in any footer. The tier table names two slurs as examples
  (an antisemitic slur and its Russian counterpart), with no gate and no warning. The page is in the
  sitemap and indexable. These are the very words the brief says may only appear after a gate.
- Verified: I scanned the built pages' visible text for every gated headword (315).
  `method/index.html` and `llms-full.txt` each contain 2 gated headwords. No other page that isn't
  an entry (home, languages, moods, browse, data, why-slurs, llms.txt) contains any.
- Rule: brief, "Gated slur pages … a grey gate saying who the word targets before the word is
  shown"; slurs note, "No surprise encounters in casual browsing".
- Fix: in METHODOLOGY.md, describe the gated tier without naming words (e.g. "racial, ethnic, caste
  and religious hate slurs"). Have `check-site.mjs` scan every page that isn't an entry for gated
  headwords.
- Resolution: Fixed. The tier table names no words; check-site scans prose pages and llms files for slur headwords (DECISIONS #21).

### 2. [high] The JSON API serves slur examples and the word with no gate, linked from the slur page's footer; llms.txt says those examples don't exist
- Where: `web/src/pages/api/entries/[file].json.ts:13-17` (the file is served exactly as stored);
  `web/src/pages/[lang]/[slug]/index.astro:56-62` (footer "JSON" link, visible before the gate);
  `web/src/layouts/Base.astro:50` (`rel="alternate"`); `web/src/lexicon/about.ts:41` ("Slur entries
  … carry no example sentences").
- Failure: on `/en/gyp/` the footer, outside the gate, offers "JSON". One click shows the raw entry
  with the headword and two example sentences of the slur in use. 25 gated entries publish examples
  this way. An agent that trusts `llms.txt` repeats the false claim that there are none. DECISIONS #8
  says gated pages "never show examples … even where the data holds them". The site then publishes
  them one click away, and the same examples ship in `vulgar-tongue-gated.jsonl.gz` and the full
  corpus.
- Verified: a Python scan of `dist/api/entries/*.json` found 25 files with tier `gated_slur` and
  non-empty `senses[].examples`. `en_gyp.json` has examples on senses 3 and 5. The footer HTML of
  `dist/en/gyp/index.html` contains `href="/api/entries/en_gyp.json"`.
- Rule: slurs note, "zero synthetic shock examples"; brief, "no examples"; owner standard, "a doc
  that disagrees with the code is a bug".
- Fix (owner's call; this is a data question as much as a site one): either strip examples from
  gated entries in the data (the Python validator could forbid them, which is what the policy
  says), or strip them in the API and corpus export for gated entries. Correct the `llms.txt` line
  either way. Consider leaving the JSON link out of the footer on gated pages (keep
  `rel="alternate"`).
- Resolution: Fixed in part. The JSON link moved inside the opened entry; llms.txt states how many slur entries still hold examples in the raw data. Removing those examples from the entries is an editorial task for the owner.

### 3. [high] Most entry pages are wider than a phone screen (the "Turn it up" ladder)
- Where: `web/src/components/OpenEntry.astro:116-133` (the ladder) with `web/src/styles/site.css:1434-1436`
  (`.ebody { grid-template-columns: 1fr }` on phones). `1fr` can't shrink below its content's
  minimum width, and rung words such as "un-fucking-believable" never wrap.
- Failure: on a 375px phone, `/en/fuck/` lays out at 615px wide. The page zooms out or scrolls
  sideways, and the reading text shrinks.
- Verified: in the in-app browser at 375×800, served with `scripts/serve.mjs`, `innerWidth` read 615
  on `/en/fuck/`, 475 on `/ar-eg/yikhrib_beitak/` and 484 on `/de-ch/gopferdammi/`. In a random
  sample of 8 ladder pages, 6 overflowed (409, 399, 413, 412, 409 and 503px). The home page and the
  slur page stayed at the screen width. The `.ebody` grid column measured 563px. With
  `minmax(0,1fr)` the rungs themselves still overflow (`.ladder` 422/343px). 5,388 entry pages have
  a ladder. Lighthouse does not flag this, which is why DECISIONS #17 shows 100s.
- Rule: brief, Mobile, "no horizontal scroll at 320px".
- Fix: use `minmax(0,1fr)` for `.ebody` on phones, let `.rung .x` wrap (`overflow-wrap:anywhere`),
  and stack or scroll the ladder below about 480px. Add a check that loads a few ladder pages at
  320px and fails on `scrollWidth > innerWidth` (needs a headless browser; otherwise do it by hand
  in the release checklist).
- Resolution: Fixed (minmax grids, ladder column count as a CSS variable, wrapping plates, breakable code and citation URLs). check-layout runs on every verify.

### 4. [medium] A build without `SITE_URL` silently publishes `localhost` everywhere
- Where: `web/astro.config.mjs:7`, plus fallbacks repeated in `Cite.astro:9`, `[slug]/index.astro:39`,
  `llms.txt.ts`, `robots.txt.ts`, `index.astro`, `data.astro`.
- Failure: someone runs `pnpm build` and uploads `dist/` (README Deploy steps 1–2; step 1 is easy to
  miss). Every canonical link, `og:url`, `og:image`, hreflang link, JSON-LD `@id`, citation URL,
  `sitemap-index.xml`, `robots.txt` and `llms.txt` points at `http://localhost:4321`. Search engines
  get canonicals to a host they can't reach. `check-site` passes.
- Verified: the current `dist/robots.txt` reads `Sitemap: http://localhost:4321/sitemap-index.xml`,
  and the canonical of `dist/en/beaner/` is `http://localhost:4321/en/beaner/`.
- Rule: owner standard, "Bad data stops the run … never published as a guess".
- Fix: fail `astro build` when `SITE_URL` is unset, unless an explicit `LOCAL=1` or dev flag is set
  (and set that flag in CI). Have `check-site` fail if any canonical starts with
  `http://localhost` while a production flag is set.
- Resolution: Fixed. astro build stops without SITE_URL; verify passes a local address explicitly.

### 5. [medium] The slur's URL spells out the word before the gate is opened (no decision recorded)
- Where: `web/src/lexicon/routes.ts:4-26` (slug = romanized headword); links from
  `SlurList.astro:23`, search results, the sitemap.
- Failure: a reader on `/en/` taps "A racial slur". The status bar on hover, then the address bar,
  shows the word in the URL (`/en/beaner/`) while the page is still showing the gate. The same holds
  for shared links, browser history and autocomplete. DECISIONS #7 and #8 accept that the tab title
  and the social preview name the word. The URL is never discussed, though it is the more prominent
  leak on a phone.
- Verified: in `dist/`, all 315 links into gated pages come from language pages and use the
  word-bearing slug. I opened `/en/beaner/` in the browser; the address bar shows the slug while
  `#entry` is hidden.
- Rule: brief, gate "before the word is shown"; decide SEO for slurs "deliberately and record it".
- Fix: owner decision. Either record that URLs name the word (and why: findability), or give gated
  entries a neutral slug (e.g. `/en/slur-<hash>/` or `/slurs/<id>/`), keeping the JSON file names.
- Resolution: Left for the owner; reasoning recorded in DECISIONS #21.

### 6. [medium] The footer "cite" link on slur pages closes the opened entry and lands on nothing
- Where: `web/src/pages/[lang]/[slug]/index.astro:58` (`href="#cite"`), with `#cite` inside the
  gated article (`GatedEntry.astro:197`) and `site.css:1739` (`.gated-entry:not(:target){display:none}`).
- Failure: a reader opens the gate (`#entry`) and taps "cite" in the footer. The hash becomes
  `#cite`, the article is no longer the target, so the entry disappears and the gate comes back.
  From the closed gate, "cite" goes nowhere. This happens on all 315 slur pages.
- Verified: in the browser, `/en/beaner/` computed `#entry` display `none` → `block` after
  `#entry` → `none` (gate `grid`) after `#cite`.
- Fix: on gated pages, point the footer link at `#entry`, or drop it. Alternatively show the
  article with `.gated-entry:target, .gated-entry:has(:target)`.
- Resolution: Fixed. Slur pages no longer have a footer cite link; the citation sits inside the opened entry.

### 7. [medium] The search boxes have no visible keyboard focus
- Where: `web/src/styles/site.css:157` (`.find input { outline: none }`) and `:780` (`.bigfind input`).
  These selectors beat the global `:focus-visible` rule at line 101, and nothing else (no
  `:focus-within`) marks focus.
- Failure: a keyboard user tabs into the header search (on every page) or the home or search page
  box and sees no focus indicator. That fails WCAG 2.4.7.
- Verified: in the browser, after focusing `.find input`, computed `outline-style` read `none`, and
  the `.find` border stayed ink-black, the same as unfocused.
- Rule: brief, accessibility, "visible focus".
- Fix: `.find:focus-within, .bigfind:focus-within { outline: 3px solid var(--shock); outline-offset: 2px }`.
- Resolution: Fixed. Search boxes show a focus ring on the whole box (:focus-within).

### 8. [medium] The CI check for "no plates on slur pages" can never fire
- Where: `web/scripts/check-site.mjs:107` tests `class="[^"]*\bplate`. The site's plate classes are
  `over pa-<mood> pb-<mood>` (`Headword.astro:18-20`). The unit test
  (`tests/check-site.test.ts:38-42`) uses an invented `class="plate a"`, so it passes against
  markup the site never produces.
- Failure: a regression in `Headword.astro` that gave gated words plates would still pass `verify`.
  The mood-colour check (`m-…`) doesn't catch `pa-heat` either.
- Verified: by reading the code. `grep` of all 315 gated pages for `over|pa-|pb-|m-<mood>` finds
  none today, so there is no live leak; the guard is the problem.
- Rule: brief, Quality gate, "gated pages never render plates"; skill, "tests that would still pass
  if the code were wrong".
- Fix: test for `\b(over|pa-|pb-)` and `data-w=` in the gated main. Use the real Headword output in
  the fixture.
- Resolution: Fixed. The check looks for the real classes (over, pa-*, pb-*); the test uses real markup.

### 9. [medium] Offline after a deploy, saved slur pages open with no gate (and every saved page loses its CSS)
- Where: `web/scripts/sw.template.js:17-30` deletes old `shell-*` caches. The single hashed CSS
  file lives only in the shell cache, so the runtime `ASSETS` cache never stores it
  (`caches.match` hits the shell first). `pages-v1` keeps old HTML forever.
- Failure: a reader saves pages, the site redeploys with a CSS change, and the reader visits once
  online (the new worker activates and drops the old CSS). Offline later, every saved page renders
  unstyled. On a saved slur page, `.gated-entry:not(:target)` no longer applies, so the word, harm
  text and everything else show at once.
- Verified: by reading the code only (I did not simulate a deploy). Unverified in a browser.
- Fix: put shell files into a cache that outlives one version (or copy the old CSS forward). Or, on
  activate, delete the `pages-v1` entries that reference the old CSS. Also cap `pages-v1` (it grows
  without limit and stores `/search/?q=…` variants).
- Resolution: Fixed. The worker moves an old version's hashed CSS and scripts to the long-lived cache before deleting it; the gated entry is also hidden in the HTML, so it fails closed without CSS.

### 10. [medium] Brief tap-target rule not met on listings and the header search
- Where: `site.css:1626-1636` (`.listing li` 6px padding, inline links); `.find` 40px high
  (`site.css:147`); `.mark` (logo link).
- Failure: on a 375px phone, the A–Z, mood and language lists (thousands of links) have tap boxes
  17–20px tall. The header search box is 40px (36px input) and the logo link 26px. The brief asks
  for 44px. (WCAG 2.2's 24px rule is probably met through spacing, since list items sit about 33px
  apart.)
- Verified: in the browser on `/en/` at 375px, `.listing a` heights ranged 17–20px, `.find` 40px,
  `.find input` 36px, `.mark` 26px. `.nav a` was 44px.
- Rule: brief, Mobile, "44px tap targets".
- Fix: make `.listing a` `display:block; min-height:44px`, or pad the `li`. Set the header search
  and the logo to 44px.
- Resolution: Mostly fixed: header search, logo, pager, buttons and list rows are 44px. Breadcrumb links (31px) and variety links (26px) stay above WCAG's 24px; recorded in DECISIONS #21.

### 11. [medium] Published docs contradict the site on slur handling
- Where: `docs/METHODOLOGY.md:42` (rendered at `/method/` and in `llms-full.txt`) says gated
  entries have "scrubbed social/meta previews" and links to `/editorial/why-we-document-slurs`.
  `docs/EDITORIAL_SLURS_NOTE.md:3` gives the same wrong canonical URI. `DECISIONS.md` #8 says 23
  gated entries carry examples; the built data has 25.
- Failure: the site deliberately names the word in `og:title`, `<title>` and the description
  (DECISIONS #7–8). The public method page promises the opposite, and cites a URL that doesn't
  exist (the policy lives at `/why-slurs/`).
- Verified: `dist/en/beaner/index.html` has `og:title` "beaner: a racial slur (English) · Foul
  Mouth". `dist/editorial/` does not exist.
- Fix: update both docs to match DECISIONS #7–8 and `/why-slurs/`. Drop the hard-coded count from
  #8, or append a dated correction.
- Resolution: Fixed. METHODOLOGY describes the real previews and links /why-slurs/; /editorial/why-we-document-slurs redirects there. DECISIONS #21 notes the example count changes.

### 12. [low] Invalid or duplicate hreflang values
- Where: `web/src/pages/[lang]/[slug]/index.astro:11-29`.
- Failure: pages emit hreflang values Google doesn't accept: `en-US-x-aave` on 4 pages,
  `en-GB-scotland` on 6, `en-GB-wales` on 7. Four pages (`ru/akhuet`, `ru/okhuyet`,
  `en-gb/bloody`, `en-gb/infix_bloody`) list the same hreflang twice with different URLs. Search
  engines then ignore the whole hreflang set for those pages.
- Verified: a Python scan of all 6,832 entry pages found 59 with hreflang and 4 with a duplicate
  language.
- Fix: map tags to language-region (drop `x-` and variant subtags, or skip those pages). Emit only
  one URL per hreflang value (skip same-variety duplicates).
- Resolution: Fixed. hreflang uses language-region only, drops shared values, and a page left out of its own set gets none.

### 13. [low] JSON-LD puts CreativeWork properties on DefinedTerm
- Where: `web/src/lexicon/describe.ts:62-82`.
- Failure: `license`, `isAccessibleForFree` and `dateModified` are not DefinedTerm properties
  (DefinedTerm is not a CreativeWork). Schema validators warn, and Google ignores them. The
  DefinedTermSet carries the licence correctly.
- Verified: by reading schema.org definitions from memory, and the emitted JSON-LD on
  `dist/en/fuck/`. Unverified with Google's Rich Results test.
- Fix: keep the licence on the DefinedTermSet and DataDownload. Drop the rest from the term, or add
  a `mainEntityOfPage` WebPage that carries them.
- Resolution: Fixed. Licence and dates moved to a mainEntityOfPage WebPage and the DataDownload.

### 14. [low] Open entries with a slur sense show it in full colour with examples
- Where: data, plus `web/src/lexicon/moods.ts:26-32` (`dehumanizing_slur` is skipped, so a sense
  tagged `hostile, dehumanizing_slur` is coloured heat).
- Failure: `en:baboon`, `hi:harami` and `ru:blyad` are `open`, but each has a sense tagged
  `dehumanizing_slur`. `ru:blyad`'s slur sense is shown with 2 examples, coloured heat. Separately,
  231 open or reclaimed pages mention gated headwords in their prose (cross-references such as the
  reclaimed *fag*). That is probably fine lexicographically, but nobody has decided it.
- Verified: a Python scan of `entries/` and of the built `dist/` text.
- Fix: owner and editorial decision. At least have the Python validator or the site flag open
  entries carrying `dehumanizing_slur`, and drop examples on such senses.
- Resolution: Left for the owner (editorial).

### 15. [low] `scripts/serve.mjs` crashes on a malformed URL
- Where: `web/scripts/serve.mjs:69` (`decodeURIComponent` throws, uncaught).
- Failure: `GET /%E0%A4%A` kills the local server (`URIError: URI malformed`). Path traversal is
  otherwise blocked. `/..%2F..%2Fetc%2Fpasswd` resolves inside `dist/`, and the server binds to
  127.0.0.1 only. Local tool, so low.
- Verified: curl returned no response, and the server log shows the stack trace and exit.
- Fix: wrap the decode in try/catch and return 400.
- Resolution: Fixed. A malformed address is a 404.

### 16. [low] Offline page lists non-entry pages as entries
- Where: `web/src/pages/offline.astro:39-41`. The regex `^/[a-z0-9-]+/[^/]+/$` also matches
  `/browse/latn/` and similar.
- Failure: "Latin script: A–Z" shows up as a saved entry. Saved slur pages are listed by their full
  title (which names the word) on a page that has no gate. Acceptable, since the reader opened them,
  but worth knowing on shared devices.
- Verified: by reading the code.
- Fix: list only paths whose first segment is a language (e.g. exclude `/browse/`, or emit a list of
  language codes into the worker).
- Resolution: Fixed. Only pages with an entry's JSON link are listed, and saved slur pages are listed by kind, not by word.

### 17. [low] Dead code and unused options
- Where: `moods.ts:72` `plateClasses` (no callers); the `Base.astro` `ogImage` prop (never passed);
  `routes.ts:32` `moodPath`'s `page` parameter (never used; pagination builds its own URLs).
- Verified: `grep` across `src`, `tests` and `scripts`.
- Fix: delete them.
- Resolution: Fixed. All three removed.

### 18. [low] Brief items not done and not recorded as deviations
- Critical CSS is not inlined (`astro.config.mjs:13` `inlineStylesheets: "never"`), and DECISIONS
  says nothing about it. Harmless in practice: the whole CSS is 5.8 KB gzipped and LCP measured
  0.8 s.
- The gated description is cut before "No examples of use." (e.g. `/en/beaner/` ends "…why it
  is…"), because `clip()` is applied after the fixed sentence. Put the fixed text first, or shorten
  the target list.
- Fix: one DECISIONS line for the CSS. Reorder the description.
- Resolution: Critical CSS: not inlined, reason recorded in DECISIONS #21. The description clipping is left as it is: the harm and the people targeted come first and survive the cut.

## Not a finding, noted for the owner

- Uncommitted at review time: Cloudflare Web Analytics (DECISIONS #19, the owner asked for it). The
  CSP allows the beacon by exact file, and that looks right. Once Cloudflare auto-inserts it, the
  "zero JS on entry pages" budget and `check-site`'s script allow-list no longer describe what
  visitors get, because the edge injects it after the build. Worth a line in DECISIONS #13 or #16.
- There is no GitHub remote, so there is no off-machine copy yet (owner standard, Git).
- Checked and fine:
  - No `set:html` or `innerHTML` with entry text (the only one is JSON-LD, which escapes `<`).
  - Link schemes are checked.
  - The CSP and headers match the brief, and the search page's Wasm permission works under the real
    headers (searched "beaner": one result, titled by target, no excerpt).
  - CI has read-only permissions, actions are pinned by SHA, the lockfile is frozen.
  - `pnpm-workspace.yaml` blocks install scripts and enforces a 7-day minimum release age; all
    versions are exact.
  - The gate works without JavaScript.
  - No horizontal overflow on the home page or the slur page at 320px.
