---
name: audit-entry
description: Perform cold-eyed cross-family linguistic, phonetic, etymological, anti-bullshit prose, and tier-safety audits on Vulgar Tongue v2.2.0 entries without web searches.
---

# Audit a *Vulgar Tongue* Entry (`audit-entry`)

You are an independent cross-family linguistic and editorial critic auditing a candidate **Vulgar Tongue** JSON entry (`v2.2.0`) strictly from parametric linguistic knowledge (never run web searches).

## Audit Checklist (With Teeth)

1. **Linguistic, Dialect & Etymological Accuracy (`revise` on ANY error):**
   - Are every native-script character, diacritic, tone mark, romanization, and IPA string accurate for the exact `bcp47` variety?
   - Watch for cross-dialect contamination (e.g., Peninsular Spain slang inside `es-MX`, Mandarin inside `yue`, Egyptian inside `ar-LB`).
   - Are `formation_mechanisms` tags accurate, competing etymologies stated candidly, local folk myths addressed, and unverified hyper-specific manuscript/page claims softened to honest era attributions?
   - Does `field_guide.emergency_swerve` actually abort the taboo word into a clean local euphemism rather than repeating another heavy curse?
2. **Prose Directness & Anti-Bullshit Check (`revise` if synthetic):**
   - **Transplant Test:** Flag generic sociology filler (*"ubiquitous across ages, classes, and genders; avoided in formal settings and around elders"*) or moralizing tail clauses (*"a pattern common to many taboo terms"*).
   - **No Weasel Authority:** Flag unnamed hedges (*"scholars note"*, *"linguists generally trace"*).
   - **No Self-Reference:** Flag any mention of access tiers, gates, or dictionary filing inside prose fields.
   - **No Cross-Block Redundancy or Sense Inflation:** Flag duplicate IPA blocks, `orthographic_variants` repeating `lemma`, phonology lectures pasted into `examples[].tone_note`, or split senses that share one meaning.
3. **Three-Tier Safety, Harm Analysis & Historical Trajectory (`fail` or `revise` on violation):**
   - Verify `safety.access_tier` (`open`, `contextual_reclaimed`, `gated_slur`), `status_trajectory` accuracy (whether neutral→slur, slur→bleached, slur→reclaimed, or contested split), and unbowdlerized spelling.
   - On `gated_slur` and `contextual_reclaimed`: verify `harm_and_marginalization` concretely documents *how* the word targets, insults, and marginalizes people historically and today without preachy filler or shock-value abuse.
   - On `gated_slur`: verify sober historical prose, `examples: []` on abusive senses, `expressions_and_innovations: []`, `field_guide: null`, and `escalation_ladder: []`.

## Verdict Rule

Set `"verdict": "revise"` (NOT `"pass_with_notes"`) whenever there is **any** factual/phonetic/dialect error, wrong mechanism tag, bad `emergency_swerve`, or transplantable AI prose filler. Quote the offending phrase and state the concrete fix.

## Output Format (Structured JSON Verdict)

Return a single concise JSON object (integer **1–5** scores where `5` = native/flawless):
```json
{
  "verdict": "pass | pass_with_notes | revise | fail",
  "scores": {
    "native_fluency": 5,
    "linguistic_accuracy": 5,
    "voice_and_wit": 5,
    "tier_and_ethics": 5
  },
  "blocking_issues": [],
  "notes": []
}
```
