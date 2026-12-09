# Decisions

Numbered and append-only. Each says what was decided, why, and what was rejected. Read it before
changing how things work, and add a new entry rather than editing an old one when a decision
changes.

## 1. The public site is called Foul Mouth, and lives in `web/` inside this repo

December 2026. The dictionary project and its files keep the working name *Vulgar Tongue*, and the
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

| Tag | Mood |
|---|---|
| hostile | heat |
| warm_affectionate, solidarity_banter, reclaimed_insider, humorous | warmth |
| exclamatory_awe_or_pain | shock |
| literal, erotic | body |
| emphatic_intensifier, dismissive_apathy, self_deprecating | shrug |
| historical_archaic, dehumanizing_slur | none |

A sense's mood is its first tag that has one (writers list the main register first). The band is
sized by how many senses carry each mood. The headword's two plates are the two strongest moods,
the paler on plate A (up-left) and the deeper on plate B (down-right). Gated slurs get no moods.
On *fuck* this reproduces the mock's sense colours exactly. The mock's plates (shrug and heat) were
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
