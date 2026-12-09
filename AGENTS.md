# AGENTS.md — Operating Constitution for *Vulgar Tongue*

Read [INTENT.md](INTENT.md), [docs/METHODOLOGY.md](docs/METHODOLOGY.md), [docs/TAXONOMY.md](docs/TAXONOMY.md), and [schemas/entry.schema.json](schemas/entry.schema.json) before modifying code, skills, schemas, or dictionary entries.

`AGENTS.md` (with `CLAUDE.md` symlinked to it) is the single operating specification across all coding and lexicographical agents (Claude Code, Google Antigravity, Gemini CLI, OpenAI Codex, Cursor, and batch API pipelines). Keep this directory 100% self-contained so it can be moved or published anywhere standalone.

---

## 1. Rights-Safe Parametric Clean Room (Non-Negotiable)

1. **Zero Web Search While Drafting or Auditing Entries:** Agents and scripts MUST NEVER run web searches (`search_web`, `curl`, browser scraping) or consult copyrighted slang/general dictionaries (*Urban Dictionary*, *Green's Dictionary of Slang*, *OED*, *Merriam-Webster*, *Wiktionary* `CC BY-SA`, etc.) when writing or reviewing word entries.
2. **Pure Parametric Synthesis:** Rely strictly on clean-room parametric linguistic knowledge inside models—writing original prose, original illustrative sentences, and original cross-linguistic comparisons—so the entire corpus remains unconditionally **`CC0-1.0` Public Domain** without copyright landmines.
3. **Honest Epistemic Humility Over Hallucinated Citations:** Never fabricate exact manuscript shelfmarks, page numbers, or pre-1929 edition dates from memory. State century-level attestations and competing etymological hypotheses candidly; attach `pd_witness_ids` only when verified against an actual local public-domain text.

---

## 2. Unhobbled Writing Craft & Positive Prompting

1. **Do Not Hobble Writer Models:** Never stuff writer skills or prompts with long negative *"do not use word X"* lists, rigid sentence-count straightjackets, or bureaucratic boilerplate matrices. Give the writer model room to breathe, observe, and be genuinely funny and culturally fluent—anchored by positive craft principles and the gold exemplars (`examples/`). Enforce structural invariants and prose-cliché hygiene deterministically in `src/vulgartongue/validate.py`.
2. **Voice Standard:**
   - **Open & Contextual Vernacular (`open`, `contextual_reclaimed`):** Warm, sharp, observant human prose in the lineage of Francis Grose, H. L. Mencken, Eric Partridge, and George Carlin—capturing how taboo words carry affection, awe, camaraderie, comic invention, and solidarity alongside anger.
   - **Gated Slurs (`gated_slur`):** Sober, unblinking historical and sociolinguistic clarity (`docs/EDITORIAL_SLURS_NOTE.md`). Never bowdlerize headwords with asterisks (`k*ke`, `f**k`), never write shock-value synthetic slurs in `examples`, and never frame dehumanizing abuse as playful banter.
3. **Methodology Lives Once:** Project-wide methodology, licensing, and slur-documentation rationale live in `docs/METHODOLOGY.md` and `docs/EDITORIAL_SLURS_NOTE.md`—never repeated as prose boilerplate inside individual word JSONs.

---

## 3. Model-Agnostic Skills, Cross-Family Review & Telemetry

1. **Portable Skills First:** Authoring and auditing instructions live in `.agents/skills/` (`.claude/skills` symlinked):
   - `.agents/skills/write-entry/SKILL.md` — Model-agnostic writer skill (usable interactively by any coding agent OR compiled directly into system prompts by `python3 -m vulgartongue draft`).
   - `.agents/skills/audit-entry/SKILL.md` — Cold-eyed linguistic, phonetic, etymological, cliché, and tier-safety audit skill.
2. **Cross-Family Critic Rule:** An entry drafted by one model family (`anthropic`, `google`, `deepseek`, `openai`, `mistral`, `meta`, `xai`, `qwen`) must be audited by a **distinct** model family (or signed off by a human editor) before promotion into canonical `entries/`.
3. **Provenance, Token & Spend Accounting:**
   - Every generated entry records crisp machine-readable `provenance` (`methodology_version`, `evidence_mode`, `generation` model/provider/prompt-hash/thinking-mode/token-counts, and `audits[]`).
   - Every paid API invocation estimates or caps spend (`--max-usd`) and appends full request/token/cost telemetry to `data/spend.jsonl` (gitignored raw logs; clean provenance summary on the entry). Keep reasoning/thinking disabled by default on prose drafting unless explicitly benchmarking.

---

## 4. Three-Tier Output Segregation & Repository Map

Entries are segregated on disk, in corpus downloads, and in the static web reader by `safety.access_tier`:

```text
Vulgar Tongue/
├── INTENT.md                       # Philosophical charter
├── AGENTS.md (CLAUDE.md ->)        # Single agent & pipeline constitution
├── LICENSE                         # CC0-1.0 Public Domain dedication
├── CITATION.cff                    # Academic citation metadata
├── .agents/skills/ (.claude/ ->)   # Portable model-agnostic skills (write-entry, audit-entry)
├── docs/
│   ├── METHODOLOGY.md              # Clean-room methodology, telemetry, & researcher guide
│   ├── TAXONOMY.md                 # 2-axis taxonomy + linguistic metadata vocabulary
│   └── EDITORIAL_SLURS_NOTE.md     # Canonical /editorial/why-we-document-slurs policy
├── data/
│   ├── languages.json              # Canonical BCP-47 / ISO-639-3 / family / script registry
│   └── spend.jsonl                 # Gitignored API token & USD spend ledger
├── schemas/
│   └── entry.schema.json           # Canonical v2.1.0 extensible JSON Schema
├── examples/                       # Gold-standard voice & tier exemplars (open, contextual, gated)
├── drafts/                         # Unreviewed or benchmark candidate outputs (segregated by run)
├── entries/                        # Canonical validated & cross-audited dictionary entries:
│   ├── open/<lang>/<slug>.json         # Tier 1: General profanity, slang, oaths, roasts
│   ├── contextual/<lang>/<slug>.json   # Tier 2: Reclaimed / dual-life insider-vs-slur terms
│   └── gated/<lang>/<slug>.json        # Tier 3: Dehumanizing slurs (click-through gated)
├── src/vulgartongue/               # Pure Python 3.12+ stdlib CLI, validator, providers, exporter (+ legacy site.py)
├── web/                            # Foulmouth, the public website: Astro static site that reads entries/ at build time
├── tests/                          # Deterministic schema, provider-payload, and site/export unit tests
└── dist/                           # Gitignored compiled outputs:
    ├── corpus/                     # Researcher JSONL splits, metadata.csv, datapackage.json (published as GitHub release files, not on the website)
    └── site/                       # Legacy stdlib site output (site.py), kept until web/ matches it
```

The public website (**Foulmouth**, source at https://github.com/bebhuvan/foulmouth) is built by the Astro project in `web/` (DECISIONS.md #1–#2). It reads `entries/` and `data/languages.json` read-only at build time; the Python pipeline remains the single source of data. See `README.md` for how to run and deploy it.
