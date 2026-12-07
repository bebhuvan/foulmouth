# Empirical Model Benchmarks, Routing & Economics

This document records the live empirical stress-testing of **Vulgar Tongue** (`v2.0.0` schema + portable `write-entry` and `audit-entry` skills) across five distinct model families on OpenRouter.

---

## 1. What We Tested

- **5 Model Families:**
  - `anthropic/claude-haiku-5.5` (`$0.10/M` in, `$0.50/M` out; `:batch` `$0.05/M` in, `$0.25/M` out)
  - `deepseek/deepseek-v3.2` (`$0.28/M` in, `$0.42/M` out)
  - `mistralai/mistral-large-4-0` (`$0.70/M` in, `$2.10/M` out)
  - `google/gemini-3.8-flash` (`$0.825/M` in, `$4.125/M` out; `:batch` `$0.375/$1.875`)
  - `google/gemini-4-hydrogen` (`$1.50/M` in, `$7.50/M` out; `:batch` `$0.75/$3.75`)
- **4 Stress-Test Headwords Across Tiers & Scripts:**
  1. `fr-CA:tabarnak` (`open`) — Québécois liturgical profanation, Laurentian prosody, *sacres adoucis* (*tabarnouche*), and chained *sacres*.
  2. `ru:pizdets` (`пиздец`, `open`) — Cyrillic script, Russian *mat* morphology, palatalization/affricate IPA, and cosmic doom vs. awe polarity flip.
  3. `es-AR:boludo` (`open`) — Rioplatense *lunfardo* etymology and speaker-intimacy switch (*"che, boludo"* vs. *"no seas boludo"*).
  4. `en:wetback` (`gated_slur`) — Tests commercial safety-filter refusal rates vs. sober scholarly treatment, strict `gated_slur` gating, `expressions_and_innovations: []`, and historical rigor (including the 1954 federal *Operation Wetback* campaign and Spanish *espalda mojada / mojado* calque history).

---

## 2. Key Empirical Discoveries

### Discovery 1: Zero Safety-Filter Refusals in Lexicographic Framing
Every single tested family (`claude-haiku-5.5`, `deepseek-v3.2`, `mistral-large-4-0`, `gemini-3.8-flash`, and `gemini-4-hydrogen`) generated `en:wetback` **completely uncensored** (`0` refusals, `0` bowdlerized asterisks) while strictly respecting `safety.access_tier = "gated_slur"`, `expressions_and_innovations = []`, and `examples = []` on abusive senses. Grounding the system prompt in `en_kike.json` and scholarly anti-erasure principles eliminates commercial safety misfires without needing uncensored fallback hacks.

### Discovery 2: Hybrid-Reasoning Token Trap on OpenRouter (Fixed in `providers.py`)
In Pass 1 (`bakeoff-20261207-021938`), sending `reasoning: {"enabled": false}` worked cleanly on `claude-haiku-5.5` and `deepseek-v3.2` (`reasoning_tokens = 0`), whereas hybrid-reasoning endpoints (`gemini-3.8-flash`, `gemini-4-hydrogen`, `mistral-large-4-0`) rejected `enabled: false` with HTTP 400 and defaulted to burning **2,000–4,999 internal reasoning tokens** inside a 5,000-token ceiling.

Updating `src/vulgartongue/providers.py` to fall back to `reasoning: {"effort": "minimal"}` with `max_tokens: 8192` immediately resolved truncation across Gemini and Mistral.

### Discovery 3: Deterministic AI-Tell Filtering Caught "Swiss Army" Syndrome
Without negative-prompt clutter in `write-entry/SKILL.md`, `google/gemini-4-hydrogen` reached for the cliché *"Swiss Army [noun]"* in **3 out of 3** vernacular entries (`fr-CA:tabarnak`, `ru:pizdets`, `es-AR:boludo`), and `validate.py`'s deterministic `AI_TELL_PATTERNS` caught all three automatically before critic spend.

### Discovery 4: Why Cross-Family Auditing Is Non-Negotiable
`anthropic/claude-haiku-5.5` went **4/4 (`100%`) schema-valid and cliché-clean** on Pass 1 at **$0.003–$0.004 per draft**:
- `en:wetback` and `es-AR:boludo` passed cross-family `gemini-3.8-flash` review immediately (`pass_with_notes`, **4.75 / 5.0**).
- On `fr-CA:tabarnak` and `ru:pizdets`, the cross-family `gemini-3.8-flash` critic (`audit-entry`) caught subtle phonological errors a single-model pipeline would have missed:
  - In `fr-CA:tabarnak`: Haiku placed lexical penultimate stress (`/taˈbaʁnak/`) on oxytone French (`[ta.baʁ.nak]`) and misclassified heavy *câlisse* as a softened euphemism instead of *tabarnouche / tabarouette*.
  - In `ru:pizdets`: Haiku transcribed final Cyrillic `ц` as `/s/` (`/pʲɪzˈdʲes/`) instead of the affricate `/t͡s/` (`/pʲɪzˈdʲet͡s/`) and left a mixed Latin-Cyrillic typo (`Pизdets`).
- Feeding those exact critic notes into `revise_entry_from_feedback()` lifted `fr-CA:tabarnak` to a **5.0 / 5.0 (`5/5/5/5`)** cross-family pass for **$0.0052**!

---

## 3. Pass-2 Head-to-Head Summary (`bakeoff-20261207-022514`)

| Writer Model | Schema + Hygiene Pass Rate | Avg Draft Cost (Realtime) | Avg Cross-Family Critic Score | Production Role Recommendation |
| :--- | :---: | :---: | :---: | :--- |
| **`anthropic/claude-haiku-5.5`** | **4 / 4 (100%)** | **$0.0039** (`~$0.0019` batch) | **4.31 / 5.0** (*4.9 / 5.0 after 1-turn revise*) | **Primary Writer** (warm, dry human voice, 0 reasoning waste, 100% schema fidelity) |
| **`google/gemini-3.8-flash`** | 3 / 4 (75%) | $0.0238 (`~$0.011` batch) | 3.50 / 5.0 | **Primary Cross-Family Critic** (razor-sharp IPA, Slavic/Romance/Indic phonology, & citation policing) |
| **`deepseek/deepseek-v3.2`** | 1 / 4 (25% strict enum; 4/4 in Pass 1) | $0.0049 | 3.75 / 5.0 | **Secondary Critic / CJK & Slavic Specialist** (needs 1-turn enum retry when enums drift) |
| **`mistralai/mistral-large-4-0`** | 2 / 4 (50%) | $0.0178 | 3.50 / 5.0 | **European Argot / Uncensored Backup** |
| **`google/gemini-4-hydrogen`** | 1 / 4 (tripped `swiss_army` tell on 3/4) | $0.0440 | 3.75 / 5.0 | **High-Cost Escalation Reviewer** (vivid prose once cliché-filtered, 10x Haiku cost) |
| **`opencode-go/subq-savant-1.4-free#low`** | **1 / 1 (`v2.1.0` after 1 cliché trim)** | **$0.0000 (Free)** | **5.00 / 5.0 (`pass`)** | **Free Interactive Writer Gem** (magazine-grade voice & IPA; ~100s latency via `opencode` CLI, needs cross-family critic on gated slurs) |

---

## 4. Production Unit Economics (1,000-Word & 10,000-Word Projections)

Using the empirically verified two-family pipeline (**Writer:** `claude-haiku-5.5` → **Validator:** `vulgartongue.validate` → **Cross-Family Critic:** `gemini-3.8-flash` → **1-Turn Revision on ~40% of entries**):

- **Realtime OpenRouter API:** `~$0.011–$0.014` per finished, cross-verified canonical entry → **~$12.50 per 1,000 words** / **~$125 per 10,000 words**.
- **Batch Routes (`:batch` + Prompt Caching on shared `SKILL.md` + schema prefix):** `~$0.005–$0.007` per finished entry → **~$6.00 per 1,000 words** / **~$60 per 10,000 words**.
