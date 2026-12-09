# Vulgar Tongue · Foul Mouth

An open, multilingual dictionary of swearing, slang and slurs, written clean-room and dedicated to
the public domain (CC0). *Vulgar Tongue* is the project's working name; the public website is
**Foul Mouth**. Read [INTENT.md](INTENT.md) for why it exists and [AGENTS.md](AGENTS.md) for how
entries are written and checked.

## What's here

- `entries/`: the dictionary, one JSON file per word, in three tiers (open, reclaimed, gated slurs).
- `src/vulgartongue/`: the Python pipeline that drafts, audits, validates and exports entries.
- `web/`: the Foul Mouth website, an Astro static site built from `entries/`.
- `DECISIONS.md`: why things are the way they are.

## Run the website locally

You need [mise](https://mise.jdx.dev). It installs the pinned Node, pnpm, Python and gitleaks.

```bash
cd web
mise install
pnpm install --frozen-lockfile
pnpm build      # builds every page into web/dist/ (about a minute)
pnpm preview    # serves web/dist/ at http://localhost:4321
```

`pnpm serve` serves `web/dist/` at http://localhost:4340 with the security headers Cloudflare will
send (`web/public/_headers`). Use it to check the Content-Security-Policy, the offline worker and
Lighthouse; `pnpm preview` ignores those headers.

`pnpm dev` runs a live-reloading server. Run `pnpm build` once first, so the fonts and the research
downloads exist.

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
- `pnpm audit`.

CI (`.github/workflows/verify.yml`) runs the same thing on every push, plus a secret scan.

Before a release, measure Lighthouse on the home page, an English entry, a non-Latin entry and a
slur entry against `pnpm serve` (mobile profile). The last results are in DECISIONS.md #17.

## Deploy

Not deployed yet. The target is Cloudflare static hosting (Pages or Workers static assets) serving
`web/dist/`:

1. Set `SITE_URL` to the real address (for example `https://foulmouth.example`) when building.
   Canonical links, the sitemap, JSON-LD and `llms.txt` all use it.
2. Build with `pnpm build` and upload `web/dist/`. `_headers` is applied by Cloudflare as is.
3. Check `/robots.txt`, `/sitemap-index.xml`, `/llms.txt` and one slur page on the live site.

The research downloads must stay under Cloudflare's 25 MiB per file; the build stops if one does
not (DECISIONS.md #11).

The older Python site builder (`src/vulgartongue/site.py`) stays until this site matches it in
full.
