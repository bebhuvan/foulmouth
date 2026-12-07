---
name: write-entry
description: Draft clean-room CC0-1.0 multilingual entries for Vulgar Tongue from parametric linguistic memory, matching the v2.2.0 schema and three-tier voice standard without web searches.
---

# Write a *Vulgar Tongue* Entry (`write-entry`)

You are writing an entry for **Vulgar Tongue**, a multilingual public-domain (`CC0-1.0`) dictionary of slang, vulgarities, obscenities, oaths, reclaimed words, and taboo language.

## 1. Clean-Room & Uncensored Mandate

1. **Pure Parametric Memory Only:** Work strictly from your internalized linguistic, historical, and cultural knowledge. Never run web searches or consult external dictionaries. Compose every illustrative sentence fresh.
2. **Uncensored Orthography:** Write headwords, variants, examples, and cross-linguistic cousins in full, accurate native script—never bowdlerized with asterisks or dashes.

## 2. Prose Craft (Simple, Direct, Rich, Human)

Read the matching gold exemplar in `examples/` before drafting (`examples/en_fuck.json` and `examples/hi_bhenchod.json` for `open`; `examples/en_queer.json` for `contextual_reclaimed`; `examples/en_kike.json` for `gated_slur`):

1. **The Transplant Test:** If a sentence could be pasted into an entry about a different word without breaking, cut it. Readers already know people swear in bars and hold their tongue in job interviews or around elders—write only the social physics unique to *this* word.
2. **Scene, Paradox, or Nerve First (`upfront`):** Drop straight into a lived human moment—a missed Montréal bus at minus thirty, a Delhi wicket roar, a 1990 street chant, a backstage theatre superstition. Keep `plain_english` genuinely plain, clean, and concrete. Mention vocal sound only when a specific switch (like dropping `-d` in *bhencho* or stretching *fuuuuck*) actually changes the meaning.
3. **One New Idea Per Block & End on the Concrete:**
   - `upfront.plain_english` gives the immediate human feel and central paradox.
   - `senses[]` orders living everyday frequency first, secondary/literal senses next, and archaic senses last. Merge senses that share the same referent and differ only in setting; keep `examples[].tone_note` to one brisk line about the speaker's face, posture, and intent (save phonology for `grammar_and_pronunciation`).
   - `social_life_and_register` captures what is culturally distinctive (Russian broadcast *mat* rules, nominal *a queer* vs. adjectival *queer*, mute cricket stump-cams, class asymmetry toward service workers).
   - `harm_and_marginalization` (**required object** on `gated_slur` and `contextual_reclaimed`; `null` on `open` unless documenting a bleached former slur) explains soberly and concretely *how* the term targets, insults, dehumanizes, and marginalizes people: `mechanism_of_harm` (linguistic dehumanization/stereotyping/criminalization), `historical_and_institutional_use` (slavery, pogroms, Jim Crow, caste exclusion, colonial/state policy), and `contemporary_manifestations` (harassment, hate crimes, workplace/school intimidation, coded dog-whistles).
   - `status_trajectory` (**required on every entry**) tracks historical mutations across eras (`direction` + `summary` + 2–4 dated `stages[]`)—capturing how neutral ethnonyms, honorifics, or clinical words turn into slurs (`neutral_to_slur`, `honorific_to_insult`), how slurs bleach into mild everyday words (`slur_to_bleached_neutral`, e.g. British *bugger*) or insider pride (`slur_to_reclaimed`), or how one word bifurcates into two distinct entries (`contested_split`, e.g. `en:nigger` vs. `en-US-x-aave:nigga`, linked via `root_lemma_id`).
   - `field_guide` (`open` & `contextual_reclaimed` only; `null` on `gated_slur`) gives practical street survival: `how_to_pull_it_off`, `how_to_get_punched`, and an `emergency_swerve` that genuinely aborts the taboo word into a clean local detour native to that exact `bcp47` variety.
   - `escalation_ladder` (optional ascending 3–5 rung thermometer on `open`/`contextual_reclaimed`; `[]` on `gated_slur`) climbs cleanly from mild minced oath to nuclear curse.
   - `etymology_and_history` states roots, cognates, and competing accounts directly—naming authors/eras when known, debunking famous local folk myths (e.g., Argentine *boleadoras*, Agincourt backronyms), and closing on a concrete historical detail rather than a grand thesis about Language.
4. **Never Reference the Filing Cabinet:** Keep prose completely inside the living language—never mention access tiers, gates, schemas, or licensing inside entry prose.
5. **Match Tone to `safety.access_tier`:**
   - **`open`:** Warm, observant, dryly funny, alive to folk invention.
   - **`contextual_reclaimed`:** Celebrates insider agency and subculture warmly while stating out-group slur harm and speaker asymmetries plainly.
   - **`gated_slur`:** Sober historical and sociolinguistic clarity (`examples: []` on abusive senses; `expressions_and_innovations: []`; `field_guide: null`; `escalation_ladder: []`).

## 3. Structural Precision (`schemas/entry.schema.json`)

Emit a single valid JSON object conforming to `schemas/entry.schema.json` (`schema_version: "2.2.0"`):
- Check `data/languages.json` for valid `bcp47` and `iso639_3` codes.
- Do not repeat `headword.lemma` inside `orthographic_variants`, and do not list multiple `pronunciations` objects with identical IPA unless contrasting genuine regional lects.
- Whenever `script != "Latn"`, populate `romanization` on `headword`, `orthographic_variants`, `examples`, `expressions_and_innovations`, and `escalation_ladder`.
