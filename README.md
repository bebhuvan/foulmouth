# Vulgar Tongue · Foulmouth

An open, multilingual dictionary of swearing, slang and slurs, written clean-room and dedicated to
the public domain (CC0). _Vulgar Tongue_ is the project's working name; the public website is
**Foulmouth**. Read [INTENT.md](INTENT.md) for why it exists and [AGENTS.md](AGENTS.md) for how
entries are written and checked.

## What's here

- `entries/`: the dictionary, one JSON file per word, in three tiers (open, reclaimed, gated slurs).
- `src/vulgartongue/`: the Python pipeline that drafts, audits, validates and exports entries.
- `web/`: the Foulmouth website, an Astro static site built from `entries/`.
- `DECISIONS.md`: why things are the way they are.

## Run the website locally

You need [mise](https://mise.jdx.dev). It installs the pinned Node, pnpm, Python and gitleaks.

```bash
cd web
mise install
pnpm install --frozen-lockfile
SITE_URL=http://localhost:4321 pnpm build   # every page and social card into web/dist/
pnpm preview    # serves web/dist/ at http://localhost:4321
```

`pnpm serve` serves `web/dist/` at http://localhost:4340 with the security headers Cloudflare will
send (`web/public/_headers`). Use it to check the Content-Security-Policy, the offline worker and
Lighthouse; `pnpm preview` ignores those headers.

A build needs `SITE_URL`, the address the site will be served from, and a public one also needs
`SOURCE_REPO` (below). Without it the build stops,
because every canonical link, the sitemap and `llms.txt` are written with it.

The build also draws each entry's social card in headless Chrome (Chrome or Chromium must be
installed, or `CHROME_PATH` set). The first build draws all of them and takes several minutes;
later builds redraw only cards whose entry changed, from the cache in `web/.og-cache/` (DECISIONS.md
#26).

`pnpm dev` runs a live-reloading server. Run a build once first, so the fonts exist.

Turn on the pre-commit hook once per clone. It blocks commits that contain a secret or break
formatting or lint:

```bash
git config core.hooksPath .githooks
```

## Check everything

```bash
cd web
pnpm verify
```

This runs, in order:

- the Python tests and the entry validator;
- formatting, lint, type checks and unit tests;
- a full build;
- `check-site` (slur-page rules, size budgets, links, titles, security headers);
- HTML validation on sample pages;
- `check-layout` (headless Chrome at 360 and 375 px; fails if a page is wider than the screen; needs
  Chrome or Chromium, or `CHROME_PATH`);
- `pnpm audit`.

CI (`.github/workflows/verify.yml`) runs the same thing on every push, plus a secret scan.

Before a release, measure Lighthouse on the home page, an English entry, a non-Latin entry and a
slur entry against `pnpm serve` (mobile profile). The last results are in DECISIONS.md #17.

## Deploy

Live at <https://foulmouth.org> (and `www.`), served by a Cloudflare Worker named `foulmouth` that
holds only static files. Cloudflare work is done with Cloudflare's `cf` CLI (DECISIONS.md #20);
install it from your system's packages (on Omarchy/Arch: `cloudflare-cli`) and sign in with
`cf auth login`. The Worker's name, domains and 404 handling are in `web/cloudflare.config.ts`
(DECISIONS.md #24). To publish a new version:

1. Build with the real address, which canonical links, the sitemap, JSON-LD and `llms.txt` use:

   ```bash
   cd web
   SITE_URL=https://foulmouth.org pnpm build
   ```

2. Check a dry run, then deploy. Cloudflare applies `web/public/_headers` as is.

   ```bash
   cf deploy dist --dry-run
   cf deploy dist
   ```

3. Check `/robots.txt`, `/sitemap-index.xml`, `/llms.txt`, a search, and one slur page on the
   live site.

Web Analytics is already on for the domain, with Cloudflare inserting the beacon (DECISIONS.md
#19); it was set up once with `cf rum site-info create --auto-install --zone-tag <zone id>`.

The full corpus is not on the website. It is published as GitHub release files by the
`release-data` workflow (run it from the Actions tab after entries change); `pnpm corpus` builds the
same files locally into `web/release/`. `SOURCE_REPO` in `web/src/site.ts` must hold the GitHub
address before a public build, so `/data/` can link there (DECISIONS.md #22).

The older Python site builder (`src/vulgartongue/site.py`) stays until this site matches it in
full.
