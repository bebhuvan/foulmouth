// Plain-English words for the schema's codes, as a reader sees them.
import type { Entry } from "./entry";

export const VITALITY: Record<string, string> = {
  active_ubiquitous: "everywhere",
  active_regional_or_subcultural: "in use, locally",
  emerging_coinage: "new",
  receding_dated: "dated",
  historical_obsolete: "historical",
  taboo_marginalized_hate_speech: "hate speech",
};

export const RECLAIMED: Record<string, string> = {
  not_applicable: "not applicable",
  unreclaimed: "no",
  ironic_satirical_only: "only ironically",
  contested_partial: "partly, and contested",
  widely_reclaimed: "widely",
  historically_bleached_non_slur: "faded into a plain word",
};

const AXIS_NOUN: Record<string, string> = {
  race: "race",
  ethnicity_nationality: "ethnicity or nationality",
  caste_descent: "caste",
  religion_sect: "religion",
  sex_gender_misogyny: "sex",
  sexual_orientation: "sexual orientation",
  gender_identity: "gender identity",
  disability: "disability",
  class_occupation: "class or occupation",
};

const AXIS_ADJECTIVE: Record<string, string> = {
  race: "racial",
  ethnicity_nationality: "ethnic",
  caste_descent: "caste",
  religion_sect: "religious",
  sex_gender_misogyny: "misogynist",
  sexual_orientation: "homophobic",
  gender_identity: "transphobic",
  disability: "ableist",
  class_occupation: "class",
};

export function axisNouns(entry: Entry): string {
  return (entry.safety.target_axes ?? [])
    .map((a) => AXIS_NOUN[a] ?? a.replace(/_/g, " "))
    .join(", ");
}

/** "an ethnic slur", "a slur" when the entry gives no axis. */
export function slurKind(entry: Entry): string {
  const first = entry.safety.target_axes?.[0];
  const adj = first ? AXIS_ADJECTIVE[first] : undefined;
  if (!adj) return "a slur";
  return `${/^[aeiou]/.test(adj) ? "an" : "a"} ${adj} slur`;
}

/** "Mexican people, Mexican Americans and Latino people" */
export function listOf(items: readonly string[]): string {
  if (items.length <= 1) return items.join("");
  return `${items.slice(0, -1).join(", ")} and ${items.at(-1) ?? ""}`;
}

export function targets(entry: Entry): string {
  return listOf(entry.safety.targeted_groups ?? []);
}

/** The short form of a literal gloss: before any "; by extension…", without asides in brackets. */
export function shortGloss(gloss: string): string {
  const first = (gloss.split(";")[0] ?? gloss).replace(/\s*\([^)]*\)/g, "").trim();
  return first || gloss.trim();
}

export function paragraphs(text: string): string[] {
  return text
    .split(/\n\s*\n/)
    .map((p) => p.trim())
    .filter(Boolean);
}

const NUMBER_WORDS = [
  "",
  "One",
  "Two",
  "Three",
  "Four",
  "Five",
  "Six",
  "Seven",
  "Eight",
  "Nine",
  "Ten",
];

export function waysHeading(count: number): string {
  const n = NUMBER_WORDS[count] ?? String(count);
  return count === 1 ? "One way to use it" : `${n} ways to use it`;
}

/** First letter upper-cased, as one string (two template expressions would gain a space between). */
export function capitalise(text: string): string {
  return `${text[0]?.toUpperCase() ?? ""}${text.slice(1)}`;
}
