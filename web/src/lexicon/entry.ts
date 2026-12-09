// The shape of an entry as the site uses it. The Python validator (schemas/entry.schema.json)
// is the full contract; this checks, once, at the point where the site reads the files, the
// fields the pages rely on. Anything that fails stops the build with the file's name.
import { z } from "astro/zod";

export const ACCESS_TIERS = ["open", "contextual_reclaimed", "gated_slur"] as const;

export const REGISTER_TAGS = [
  "literal",
  "erotic",
  "hostile",
  "humorous",
  "warm_affectionate",
  "solidarity_banter",
  "self_deprecating",
  "dismissive_apathy",
  "exclamatory_awe_or_pain",
  "emphatic_intensifier",
  "historical_archaic",
  "dehumanizing_slur",
  "reclaimed_insider",
] as const;

const nullableText = z.string().nullable().optional();

const example = z.object({
  text: z.string(),
  romanization: nullableText,
  english_gloss: nullableText,
  tone_note: z.string().optional(),
});

const sense = z.object({
  sense_id: z.string(),
  pos: z.string(),
  register_tags: z.array(z.enum(REGISTER_TAGS)).min(1),
  definition: z.string(),
  examples: z.array(example).optional(),
});

export const entrySchema = z.looseObject({
  schema_version: z.string(),
  id: z.string().regex(/^[A-Za-z0-9-]+:.+$/),
  license: z.literal("CC0-1.0"),
  headword: z.looseObject({
    lemma: z.string().min(1),
    bcp47: z.string(),
    script: z.string(),
    romanization: nullableText,
    literal_gloss: z.string(),
    root_lemma_id: nullableText,
    orthographic_variants: z
      .array(
        z
          .object({ form: z.string(), romanization: nullableText, note: z.string().optional() })
          .loose(),
      )
      .optional(),
  }),
  classification: z.looseObject({
    primary_category: z.string(),
    categories: z.array(z.string()),
    polarity_profile: z.string(),
    in_group_constraint: z.string(),
    vitality: z.string(),
    taboo_score: z.number().int().min(1).max(5),
  }),
  safety: z.looseObject({
    access_tier: z.enum(ACCESS_TIERS),
    target_axes: z.array(z.string()).optional(),
    targeted_groups: z.array(z.string()).optional(),
    reclamation_status: z.string().optional(),
  }),
  status_trajectory: z
    .looseObject({
      direction: z.string(),
      summary: z.string(),
      stages: z.array(z.object({ era: z.string(), status: z.string(), note: z.string() })),
    })
    .optional(),
  upfront: z.object({ one_liner: z.string(), plain_english: z.string() }),
  senses: z.array(sense).min(1),
  social_life_and_register: z.string().optional(),
  harm_and_marginalization: z
    .object({
      mechanism_of_harm: z.string(),
      historical_and_institutional_use: z.string(),
      contemporary_manifestations: z.string(),
    })
    .nullable()
    .optional(),
  field_guide: z
    .object({
      how_to_pull_it_off: z.string(),
      how_to_get_punched: z.string(),
      emergency_swerve: nullableText,
    })
    .nullable()
    .optional(),
  escalation_ladder: z
    .array(
      z.object({
        rung: z.number().int(),
        expression: z.string(),
        romanization: nullableText,
        vibe: z.string(),
      }),
    )
    .optional(),
  etymology_and_history: z.object({ earliest_attestation: z.string(), story: z.string() }),
  expressions_and_innovations: z
    .array(
      z.looseObject({
        expression: z.string(),
        romanization: nullableText,
        literal_gloss: nullableText,
        meaning_and_craft: z.string(),
      }),
    )
    .optional(),
  grammar_and_pronunciation: z.looseObject({
    parts_of_speech: z.array(z.string()),
    grammar_notes: z.string().optional(),
    pronunciations: z
      .array(
        z.object({
          region: z.string(),
          ipa: z.string(),
          say_it: z.string(),
          prosody_note: nullableText,
        }),
      )
      .optional(),
  }),
  regional_notes: z.array(z.object({ bcp47: z.string(), note: z.string() })).optional(),
  cross_linguistic_cousins: z
    .array(
      z.object({
        bcp47: z.string(),
        target_entry_id: nullableText,
        term: z.string(),
        romanization: nullableText,
        literal_gloss: z.string(),
        contrast_note: z.string(),
      }),
    )
    .optional(),
  provenance: z.looseObject({
    updated_at: z.string(),
  }),
});

export type Entry = z.infer<typeof entrySchema>;
export type Sense = Entry["senses"][number];
export type RegisterTag = (typeof REGISTER_TAGS)[number];
export type AccessTier = (typeof ACCESS_TIERS)[number];
