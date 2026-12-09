# Decisions

Numbered and append-only. Each says what was decided, why, and what was rejected. Read it before
changing how things work, and add a new entry rather than editing an old one when a decision
changes.

## 1. The public site is called Foul Mouth, and lives in `web/` inside this repo

December 2026. The dictionary project and its files keep the working name _Vulgar Tongue_, and the
Python package stays `vulgartongue`. The public website is **Foul Mouth**. The name appears in one
place in the site code (`web/src/site.ts`), so a later rename is a one-line change.

The site is built in `web/` inside this repository, not in a separate "Foul Mouth site" folder.
The entries it shows live here (`entries/`, `data/languages.json`). One repository means one history,
one `verify` command, one CI run, and no second copy of the data that can drift out of step.

Rejected: a separate folder or repository for the site. It would have to copy or fetch the
entries on every build, and two repositories can disagree about which entries are published.

## 2. The site is built with Astro (static), replacing the presentation half of `site.py`

`AGENTS.md` described the site builder as pure Python stdlib (`src/vulgartongue/site.py`). That
changes on purpose: the website is now an Astro project in `web/`, static output only (no server,
no SSR adapter), TypeScript in strict mode. Astro is the owner's default for sites, gives reusable
components for the design system, and ships no JavaScript unless a page asks for it.

The Python pipeline stays the single source of data: drafting, auditing, validation and the
researcher corpus export are unchanged. Astro reads the validated entry files at build time and
never writes to them.

`site.py` is not deleted yet. It goes once the Astro site matches it feature for feature, including
the corpus downloads and the JSON API.

Rejected:

- Keep extending `site.py`. It is one 1,600-line file of HTML in Python strings. The approved
  design needs reusable parts (headword, mood band, gate) and a CSS design system, which a
  component framework handles more legibly.
- Hugo. Fast and dependency-light, but its templates are another language to learn, and its type
  checking of data is weaker than TypeScript's.

## 3. The site checks the fields it uses, once, where it reads them

`web/src/lexicon/load.ts` reads every file under `entries/` and checks it against a schema of the
fields the pages use (`web/src/lexicon/entry.ts`, written with the zod copy Astro already ships, so
no new dependency). A file that fails stops the build with its path and the problem. The Python
validator (`schemas/entry.schema.json`, `python -m vulgartongue validate`) stays the full contract
and runs first in `verify`.

## 4. Moods are worked out from register tags, not stored

The design colours words by five moods (heat, warmth, shock, body, shrug). The entries don't store
moods; they store register tags per sense. `web/src/lexicon/moods.ts` maps them:

| Tag                                                               | Mood   |
| ----------------------------------------------------------------- | ------ |
| hostile                                                           | heat   |
| warm_affectionate, solidarity_banter, reclaimed_insider, humorous | warmth |
| exclamatory_awe_or_pain                                           | shock  |
| literal, erotic                                                   | body   |
| emphatic_intensifier, dismissive_apathy, self_deprecating         | shrug  |
| historical_archaic, dehumanizing_slur                             | none   |

A sense's mood is its first tag that has one (writers list the main register first). The band is
sized by how many senses carry each mood. The headword's two plates are the two strongest moods,
the paler on plate A (up-left) and the deeper on plate B (down-right). Gated slurs get no moods.
On _fuck_ this reproduces the mock's sense colours exactly. The mock's plates (shrug and heat) were
chosen by eye; the data gives shrug and body, and the data wins.

Rejected: adding a `moods` field to the schema. It would duplicate what the tags already say, and
the brief rules out schema changes in this phase.

## 5. "Who can hear it?" is read from the taboo score

The mock's signal bars (friends, workmates, gran, boss, daytime TV) were sketch values. The site
derives them from `classification.taboo_score` with one fixed table (`web/src/lexicon/hearing.ts`),
and the card says so ("A rough guide, read from the taboo score"). It is shown only for open
entries: for reclaimed words and slurs, who is speaking matters more than who hears.

## 6. Fonts come from Fontsource packages, and each page declares only the faces it needs

Anybody, Newsreader and a Noto face for each non-Latin script in the corpus come from the
`@fontsource-variable/*` npm packages (all SIL Open Font License). `web/scripts/fonts.mjs` copies the
files into `public/fonts/` with a content hash in each name, so they can be cached forever.
`web/src/middleware.ts` looks at the characters on each finished page and adds only the
`@font-face` rules whose characters appear there; for the large Chinese, Japanese and Korean fonts
it also trims each rule's character list to the page's own characters. A Latin page declares only
Anybody and Newsreader; a Tamil page adds Tamil. Only the Anybody Latin file is preloaded.

Anybody has no Cyrillic or Greek. **Noto Sans Display** stands in for both: it has a width axis down
to 62.5%, so condensed headwords in Cyrillic still look like the Latin ones.

Rejected: subsetting fonts ourselves with fonttools (needs source fonts in the repo and a Python
dependency), and importing Fontsource's CSS whole (every page would carry every script's rules).

## 7. The slur gate is a link, not a script

A gated entry opens on a grey gate saying who the word targets. "Show the entry" is a plain link to
`#entry`, and CSS shows the entry only when it is the link's target. It works with JavaScript off,
and the word is never hidden by script alone. The citation line and the footer's entry id sit inside
the gated part, so the word is not printed under the gate. (The browser tab title still names the
word; see 8.)

## 8. Gated slurs are indexable, harm first

People search for a slur they have been called. They should find an explanation, not a hate site.
Gated pages are indexed; the title says what it is (`beaner: a racial slur (English)`), and the
description leads with who it targets and the harm, never with an example. Gated pages never show
examples, escalation ladders, field guides, plates or mood colours, even where the data holds them
(23 gated entries carry examples).

## 9. URLs

`/{lang}/{slug}/` per entry, where both parts follow the same rule as `slugify_entry_id` in
`src/vulgartongue/paths.py` (`fr-CA:tabarnak` → `/fr-ca/tabarnak/`). The JSON copy keeps the old
shape, `/api/entries/{lang}_{slug}.json`. The build fails if two entries would share a URL.

## 10. Tooling versions

Node 26 and pnpm 11, pinned in `web/mise.toml` and `packageManager`. pnpm only installs releases at
least 7 days old (`minimumReleaseAge: 10080`), with exact versions and no install scripts. TypeScript
is pinned to 6.0.3, not 7: Astro's checker and typescript-eslint do not support TypeScript 7 yet.

Dependencies (all widely used and maintained):

- `astro`: the site generator (2).
- `@astrojs/sitemap`: writes the sitemap; small, from the Astro team.
- `pagefind`: builds a static search index; the index loads only when someone searches.
- `@fontsource-variable/*` (16 font packages): the self-hosted fonts (6). Files only, no code.
- Dev only: `typescript`, `@astrojs/check` (type checking), `eslint`, `typescript-eslint`,
  `eslint-plugin-astro` (lint), `prettier`, `prettier-plugin-astro` (format), `vitest` (tests),
  `html-validate` (HTML checks on the built site).

## 11. Research downloads are gzipped, and the build stops before they outgrow the host

The corpus files on `/data/` are gzipped (`web/scripts/corpus.mjs`) because Cloudflare serves at
most 25 MiB per file. The full JSONL is about 21 MB gzipped at 6,700 entries, so it will pass the
limit somewhere around 8,000 entries. The build then fails with a clear message rather than
publishing a broken download. The fix at that point is the owner's call: split the file by tier or
language, or host the downloads elsewhere (Cloudflare R2, Zenodo, GitHub releases).

## 12. Content-Security-Policy: scripts strict, styles allow inline

`web/public/_headers` allows scripts only from the site itself (`script-src 'self'`, no inline
script at all; Astro is told never to inline scripts). Styles allow `'unsafe-inline'`, for two
reasons: each page carries its own `@font-face` rules inline (6), and a few elements set their size
or proportion in a `style` attribute (mood band shares, headword sizes). Inline styles cannot run
code, so the risk is small. Search adds `'wasm-unsafe-eval'` on `/search/` and `/pagefind/` only,
because Pagefind runs WebAssembly.

Rejected: hashing every inline style. The font rules differ on every page, so each of 6,800 pages
would need its own header.

## 13. Entry pages carry one small script: the offline worker's registration

The brief says no JavaScript on entry pages except the gate. Every page, entries included, loads
`/register-sw.js` (about 300 bytes, deferred), because offline reading only works if the worker is
registered from wherever someone lands. The gate itself uses no script (7). `check-site.mjs` fails
the build if an entry page carries any other script.

## 14. One social card for now; per-entry cards later

Every page uses one card (`web/public/og/default.png`, from `web/brand/`). Generating a card per
entry (6,800 images) needs either a headless browser in the build or an image library as a new
dependency, and slows every build. Deferred until the owner wants it.

## 15. Slurs are left out of A–Z and mood lists, and listed by who they target

Browse-by-letter and mood pages list open and reclaimed words only. Each language page lists its
slurs separately, labelled by kind and target, never mixed in with jokes and oaths. Slurs stay
findable through search and their language page, and are indexed (8).

## 16. The built site is checked against the brief on every verify

`web/scripts/check-site.mjs` reads every built page and fails on:

- a slur page that shows the word before the gate, plates, mood colour, a quotation block, or an example sentence from the data;
- any entry page over 30 KB of HTML and CSS gzipped, or carrying a script other than JSON-LD and the worker registration;
- home page JavaScript over 5 KB gzipped;
- a broken internal link, a link with a scheme other than http, https or mailto, or an inline script;
- a duplicate or missing title, description or canonical link;
- a loose Content-Security-Policy or a missing security header.

HTML validity (`html-validate`) is checked on a fixed sample of 18 page types. Inline `style`
attributes and trailing spaces are allowed (12); ids may start with a digit, as HTML allows.

Two entries can share a headword and variety (an infix use filed separately, or a duplicate
waiting to be merged, such as `ru:akhuet` and `ru:okhuyet`). Their titles add the entry id so each
page keeps a unique title.

## 17. Lighthouse is measured by hand, not in CI

The byte budgets above run in CI. Lighthouse scores and Core Web Vitals depend on the machine
running them, so they are measured by hand before a release (README) rather than failing CI at
random. Measured 9 December 2026 (mobile profile, local server with the real headers):

| Page                     | Performance | Accessibility | Best practices | SEO | LCP   | CLS   |
| ------------------------ | ----------- | ------------- | -------------- | --- | ----- | ----- |
| Home                     | 100         | 100           | 100            | 100 | 0.8 s | 0.002 |
| `/en/fuck/`              | 100         | 100           | 100            | 100 | 0.8 s | 0     |
| `/en/beaner/` (slur)     | 100         | 100           | 100            | 100 | 0.8 s | 0     |
| `/ja/kuso/`              | 99          | 100           | 100            | 100 | 0.8 s | 0     |
| `/hi/saala/`             | 100         | 100           | 100            | 100 | 0.8 s | 0     |
| `/ar-eg/yikhrib_beitak/` | 100         | 100           | 100            | 100 | 0.8 s | 0.012 |

The brief asks for CLS 0. The two non-zero pages shift by about a pixel when a second font fills in
characters the first lacks (Arabic, IPA symbols, accented Latin). Both are far under the 0.1 that
counts as good. The fallback fonts carry metrics measured against the real fonts, which is what
brought every other page to 0.

The design's shock blue was nudged from `#2f6bff` to `#4478ff`. Black label text on the old blue
was 4.1:1, under the 4.5:1 that WCAG AA needs for small text, and white text fails as well
(4.497:1). Headword plates keep the original deep blue.

## 18. Tool versions for CI and the Python checks

`web/mise.toml` also pins Python 3.14.10 and gitleaks 8.30.1, so CI runs the same Python tests,
validator and secret scan as a local `pnpm verify`. CI (`.github/workflows/verify.yml`) uses two
third-party actions, each pinned to a commit: `actions/checkout` and `jdx/mise-action`. It can only
read the repository. A pre-commit hook (`.githooks/pre-commit`) runs gitleaks, format and lint.

## 19. Cloudflare Web Analytics' beacon is allowed

The owner asked for Cloudflare Web Analytics, December 2026. It is the one outside script the site
allows. The Content-Security-Policy permits exactly
`https://static.cloudflareinsights.com/beacon.min.js` (the file, not the whole host) and lets it
report to `'self'` (when Cloudflare inserts the beacon itself) or `https://cloudflareinsights.com`
(if the snippet is ever added by hand), as Cloudflare's own documentation lists. `check-site.mjs`
accepts that one address and still fails any other outside script source.

The beacon is not in the built pages. Turn it on when the site is deployed, with Cloudflare
inserting it (`cf rum site-info create --auto-install`), so no site token is kept in this
repository. Cloudflare describes it as cookieless, collecting page timings without tracking
visitors across sites, which fits the aim of holding as little personal data as possible (DPDP).

## 20. Cloudflare work goes through the `cf` CLI

Deploys, analytics setup and other Cloudflare tasks use Cloudflare's `cf` CLI (general release
1.0.0, December 2026), not Wrangler or the dashboard, so each step can be written down as a
command. The site deploys as prebuilt static assets: `cf deploy web/dist`. Cloudflare's static
assets honour `web/public/_headers`. Find a command with `cf cli search "<task>"`, keeping queries
free of account names, domains and ids.

## 21. What the first independent review changed, and what it left to the owner

An independent review (`docs/reviews/2026-12-09-foul-mouth-site.md`) found three serious problems,
all fixed:

- `docs/METHODOLOGY.md` named two slurs as examples in its tier table, and the site publishes it
  at `/method/` with no gate. The table now describes the tier without naming words.
  `check-site` scans every prose page and both `llms` files for slur headwords. It skips word
  lists, where multi-word entries ("shut your trap") contain words that are also slurs.
- A slur page's footer linked the raw JSON outside the gate. The link now sits inside the opened
  entry. The JSON and research downloads stay the raw entries, which is what researchers need, and
  `llms.txt` now says plainly that some slur entries still hold example sentences there, awaiting
  editorial removal. (DECISIONS #8 gave 23; the count changes as entries are added, so llms.txt
  computes it.)
- Most entry pages were wider than a phone screen: phone grids used `1fr` (which lets the widest
  item set the width), the ladder's column count was an inline style that beat the phone rule, and
  headword plates could not wrap. Fixed, and `check-layout` now loads a fixed sample of pages in
  headless Chrome at 360 and 375 px on every verify.

Also changed:

- A build without `SITE_URL` stops instead of writing `localhost` into canonical links.
- The slur entry is marked `hidden` in the HTML as well as by CSS, so it fails closed if the
  stylesheet does not load. The offline worker keeps an older version's CSS when it updates, so
  saved pages keep their styles.
- Search boxes show a focus ring. Header search, logo, pager, list rows and buttons are 44px tap
  targets. Two kinds of link stay smaller but above WCAG's 24px: breadcrumb links (31px) and a
  language's varieties on `/languages/` (26px, one per line).

Left as they are:

- Critical CSS is not inlined. The one stylesheet is about 6 KB gzipped and cached once for all
  6,800 pages; inlining it would add it to every page. LCP is already 0.8 s (#17).
- Slur pages have the word in their URL (`/en/beaner/`). People search for the word they were
  called and should land on the explanation (#8), and every other entry follows the same URL rule
  (#9). An opaque URL scheme for slurs is possible later; the owner decides.
- Three open entries have a sense tagged `dehumanizing_slur` and show it with examples, and
  some open and reclaimed entries mention slurs in their prose. Those are editorial questions about
  the entries, not the site.

## 22. The full corpus lives on GitHub, not on the website (replaces #11)

The bulk downloads (JSONL splits, metadata CSV, datapackage.json) passed Cloudflare's 25 MiB
per-file limit at about 8,000 entries. The owner decided they don't need to be on Cloudflare: they
are published as GitHub release files, where a file may be up to 2 GiB, by the
`release-data` workflow, run by hand. `/data/` links the latest release and the repository itself,
where every entry is already one JSON file. The website keeps only each entry's own small JSON
(`/api/entries/`).

The build no longer exports the corpus, which also makes it faster. `SOURCE_REPO` in
`web/src/site.ts` holds the repository address; a build for a real address stops without it.
Rejected: splitting the files by tier or language to stay under the limit (only delays it), and
Cloudflare R2 or Zenodo (another account and upload step; GitHub is where the code already lives).

## 23. The site is called Foulmouth, and its source is github.com/bebhuvan/foulmouth

The owner named the GitHub repository `foulmouth` and asked for a recommendation on the site's
name. One word, **Foulmouth**, so the name, the repository and the future web address are spelled
the same way, and it reads as a word ("foulmouthed"). It replaces "Foul Mouth" (#1) in
`web/src/site.ts`, the web manifest and the share card; the Python package stays `vulgartongue`.

The one repository holds everything: entries, pipeline and site. It is public, because the corpus
is published as its release files (#22). The footer of every page links it ("Source on GitHub"), and
`/data/` links its releases.

## 24. Live on foulmouth.org as an assets-only Cloudflare Worker

The owner bought foulmouth.org (registered with Cloudflare) and asked to take the site live. It is
deployed with `cf deploy dist` as a Worker named `foulmouth` that has no code, only the built files,
on the custom domains `foulmouth.org` and `www.foulmouth.org`. `web/cloudflare.config.ts` sets the
name, domains, the 404 page and trailing-slash handling. It is a plain object: the `cf` npm package
only adds types to it, and `cf migrate` would also have added Wrangler as a dependency, so neither is
installed. The account is on Workers Paid, which allows 100,000 files per version; the first deploy
had 26,823 (about three per entry: page, JSON, search fragment), room for roughly 30,000 entries.

Both hostnames serve the same pages; canonical links all point to `https://foulmouth.org`, so
search engines treat the apex as the one address. A redirect from `www` can be added later.
Web Analytics is on for the zone, beacon inserted by Cloudflare (#19).

## 25. The analytics beacon is allowed with its versioned paths

On the live site the CSP blocked Cloudflare's beacon: Cloudflare inserts it as
`https://static.cloudflareinsights.com/beacon.min.js/v<version>`, and a CSP source without a trailing
slash matches one exact file. `script-src` now lists `…/beacon.min.js` and `…/beacon.min.js/` (any
path under it), still nothing else from that host. `check-site` accepts exactly those two (#19).

## 26. Every entry has its own social card (replaces #14)

The owner asked for a share card per word. `src/pages/og-card/` lays out each entry's card at
1200×630 with the site's own fonts, plates and mood band; `scripts/og.mjs` photographs them in
headless Chrome (the same no-package driver as `check-layout`, now in `scripts/chrome.mjs`) into
`dist/og/{lang}/{slug}.png`, then deletes the source pages so they are never published. The
headword is shrunk until its letters fit: one line, or two for phrases, and a word is never broken
in the middle.

A slur's card never shows the word, because a link preview is seen before anyone chooses to open
the gate: it says what kind of slur it is, in which language, and who it targets, in the plain style
of slur pages. `og.mjs` stops the build if a slur card contains the word, and `check-site` fails an
entry page whose card is missing.

Visitors download nothing extra: only apps that preview a shared link fetch the image. Drawing all
cards takes minutes, so pictures are cached in `web/.og-cache/` by a hash of each card's HTML (which
names the stylesheet by content hash and holds the page's font rules) and only changed cards are
redrawn; CI keeps the cache between runs with `actions/cache`. Rejected: an image library such as
Satori or resvg (a new dependency, and weak on Indic and Arabic shaping), and drawing cards on
request in a Worker (server code and per-view cost).
