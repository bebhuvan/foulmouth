// Small hand-made entries for tests. Only the fields the site reads are filled in.
import type { Entry, RegisterTag } from "../src/lexicon/entry";

export function makeEntry(
  tags: RegisterTag[][],
  overrides: { tier?: Entry["safety"]["access_tier"]; taboo?: number; id?: string } = {},
): Entry {
  return {
    schema_version: "2.2.0",
    id: overrides.id ?? "en:test",
    license: "CC0-1.0",
    headword: {
      lemma: "test",
      bcp47: "en",
      script: "Latn",
      romanization: null,
      literal_gloss: "a test",
    },
    classification: {
      primary_category: "slang",
      categories: ["slang"],
      polarity_profile: "playful_or_mild",
      in_group_constraint: "none",
      vitality: "active_ubiquitous",
      taboo_score: overrides.taboo ?? 3,
    },
    safety: { access_tier: overrides.tier ?? "open" },
    upfront: { one_liner: "One line.", plain_english: "Plain." },
    senses: tags.map((register_tags, i) => ({
      sense_id: `s${i + 1}`,
      pos: "noun",
      register_tags,
      definition: "A definition.",
      examples: [{ text: "An example." }],
    })),
    etymology_and_history: { earliest_attestation: "Now.", story: "A story." },
    grammar_and_pronunciation: { parts_of_speech: ["noun"] },
    provenance: { updated_at: "2026-12-01T00:00:00Z" },
  };
}
