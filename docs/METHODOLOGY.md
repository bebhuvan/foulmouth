# Methodology, Provenance & Researcher Corpus Guide (`v1.0`)

**Canonical URI:** `/methodology`  
**Referenced by entry field:** `provenance.methodology_version = "1.0"`

This document serves as the single methodological record for **Vulgar Tongue** so individual lexical entries stay crisp, readable, and free of repeated boilerplate.

---

## 1. Clean-Room Parametric Lexicography (Rights-Safe `CC0-1.0`)

Traditional slang and taboo dictionaries are locked behind restrictive commercial copyrights or copyleft share-alike licenses (`CC BY-SA` / `GPL`), while crowd-sourced sites mix unverified definitions with copyrighted pop-culture paste-ins.

*Vulgar Tongue* avoids every copyright landmine by design:

1. **Zero Web Search & Zero Dictionary Scraping:** Neither human editors, interactive coding agents, nor automated API pipelines perform web searches or consult copyrighted lexicons (*Urban Dictionary*, *Green's Dictionary of Slang*, *OED*, *Wiktionary*, commercial bilingual dictionaries) during entry drafting or review.
2. **Parametric Linguistic Synthesis:** Entries are drafted from the internalized cross-linguistic competence of frontier language models (`evidence_mode: "clean_room_parametric"`) or direct human authorship (`"human_editorial"`), anchored by original hand-crafted voice exemplars. Every illustrative sentence is freshly composed to show tone and pragmatic register in natural speech.
3. **Optional Local Public-Domain Grounding:** Where historical print milestones out of copyright (such as Francis Grose's 1785 *Classical Dictionary of the Vulgar Tongue* or Yule & Burnell's 1886 *Hobson-Jobson*) are verified directly against local texts, they are cited via structured keys (`pd_witness_ids`), never guessed from memory.
4. **Unconditional Public Domain (`CC0-1.0`):** Because no third-party copyrighted prose or restricted database is ingested, every entry, schema, metadata table, and compiled release is dedicated to the global public domain under `CC0-1.0`.

---

## 2. Model-Agnostic Generation & Cross-Family Verification

To avoid single-model blind spots, safety-filter distortions, or stylistic monoculture, *Vulgar Tongue* separates **authoring skills** from **model providers**:

1. **Portable Agent Skills (`.agents/skills/`):** Drafting (`write-entry`) and auditing (`audit-entry`) instructions are written as plain Markdown skills paired with JSON Schema (`schemas/entry.schema.json`) and four gold exemplars (`examples/`). The exact same skill runs inside interactive agent harnesses (Claude Code, Antigravity, Gemini CLI, Codex) or via the pure-Python multi-provider runner (`python3 -m vulgartongue`).
2. **Unhobbled Positive Prompting:** Prompts teach craft through concrete examples and structural clarity rather than negative *"do not use word X"* checklists. Deterministic validation (`vulgartongue validate`) catches schema errors, script/romanization mismatches, bowdlerized asterisks, and synthetic prose clichés after generation.
3. **Cross-Family Audit Law:** Before any AI-drafted entry enters canonical `entries/`, it must pass deterministic validation **plus** an independent audit (`audit-entry`) run on a **different model family** (e.g., Anthropic audited by Gemini or DeepSeek, and vice versa) checking etymological plausibility, phonetic/IPA accuracy, native-speaker register ring, and tier assignment.
4. **Category-Aware Provider Routing:** Commercial model APIs vary in how they treat scholarly lexicography—most handle everyday profanity cleanly while a subset misfire on sober historical slur documentation. Our benchmark harness tests each model empirically across all three access tiers so providers are routed only where they write accurately without bowdlerizing or refusing.

---

## 3. Three-Tier Access & Output Segregation

Not all taboo words carry the same social weight or ethical stakes. Every entry is classified into one of three deterministic `safety.access_tier` buckets, which govern **disk path**, **web UI presentation**, and **researcher download splits**:

| `access_tier` | Canonical Disk Path | Web Reader Behavior | Corpus Split File | What Belongs Here |
| :--- | :--- | :--- | :--- | :--- |
| **`open`** | `entries/open/<lang>/` | Open view, eligible for discovery & search previews; warm vernacular voice. | `vulgar-tongue-open.jsonl` | Everyday obscenities, vulgarities, slang, religious oaths, minced oaths, disease curses, creative roasts (*fuck*, *bhenchod*, *tabarnak*, *tering*). |
| **`contextual_reclaimed`** | `entries/contextual/<lang>/` | Inline speaker-context banner noting asymmetrical insider pride vs. out-group slur harm; idioms & subcultural craft included. | `vulgar-tongue-contextual.jsonl` | Dual-life words reclaimed by targeted communities while remaining slurs in hostile outsider speech (*queer*, *dyke*, *bitch*, *maricón*). |
| **`gated_slur`** | `entries/gated/<lang>/` | Explicit click-through warning gate; search and social previews name the harm and the people targeted, never an example; excluded from random discovery; sober scholarly register; linked to the slurs policy (`/why-slurs/`). | `vulgar-tongue-gated.jsonl` | Primarily dehumanizing group epithets: racial, ethnic, caste, religious, sexuality and disability hate slurs. Documentation pages name them only behind the gate. Never synthetic abusive example sentences. |

A combined archive (`vulgar-tongue-full.jsonl`) and flat tabular index (`vulgar-tongue-metadata.csv` + Frictionless `datapackage.json`) are compiled alongside the three tier splits on every build (`python3 -m vulgartongue build`).

---

## 4. Linguistic Metadata & Provenance Telemetry

Every entry carries machine-queryable metadata designed for corpus linguists, typologists, lexicographers, and NLP researchers:

- **Typological Joining (`data/languages.json`):** Entries store validated `bcp47` (`en`, `fr-CA`, `hi`, `yue`, `ar-LB`, `es-AR`) and `iso639_3` (`eng`, `fra`, `hin`, `yue`, `apc`, `spa`) codes. At build time, the exporter joins `language_family`, `branch`, `glottocode`, `default_script`, and `text_direction` (`ltr`/`rtl`) automatically so models never drift on taxonomic labels.
- **Structural & Pragmatic Tags (`classification`):**
  - `unit_type` (`simplex_word`, `compound`, `phrasal_verb`, `idiomatic_phrase`, `clausal_formula`, `affix_or_particle`, `initialism_abbreviation`)
  - `primary_category` & `categories[]` (Axis 1: pragmatic function)
  - `taboo_domains[]` (Axis 2: cultural taboo source)
  - `formation_mechanisms[]` (`inherited_root`, `compounding`, `syllable_reversal`, `rhyming_slang`, `tonal_or_homophone_pun`, `phonetic_mincing`, `expletive_infixation_tmesis`, `sacred_profanation`, `semantic_inversion`, etc.)
  - `polarity_profile` (`bipolar_intimacy_dependent`, `playful_mild`, `bleached_intensifier`, `in_group_reclaimed_asymmetric`, `strictly_pejorative`)
  - `directionality[]`, `in_group_constraint`, `vitality`, and `taboo_score` (`1–5`).
- **Token & Model Provenance (`provenance`):**
  - Records `methodology_version`, `evidence_mode`, `generation` (`provider`, `model_id`, `model_family`, `skill_id`, `skill_sha256`, `thinking_mode`, `usage.{input_tokens, cached_tokens, output_tokens, reasoning_tokens}`, `generated_at`), and `audits[]` (`stage`, `model_id`, `model_family`, `verdict`, `audited_at`). Raw per-call cost receipts live in `data/spend.jsonl`.
