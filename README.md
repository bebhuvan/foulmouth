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

You need [mise](https://mise.jdx.dev) (it installs the pinned Node and pnpm versions).

```bash
cd web
mise install
pnpm install --frozen-lockfile
pnpm build      # builds every page into web/dist/
pnpm preview    # serves web/dist/ at http://localhost:4321
```

`pnpm dev` runs a live-reloading server instead.

## Check everything

```bash
cd web
pnpm verify
```

## Deploy

Not deployed yet. The target is Cloudflare static hosting; set `SITE_URL` to the real address
before building for production, because canonical links and the sitemap use it.
