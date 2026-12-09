// Colour on this site only ever means a mood. Moods are not stored in the entries; they are
// worked out here from each sense's register tags, so the same data always gives the same colours.
import type { Entry, RegisterTag, Sense } from "./entry";

export const MOODS = ["heat", "warmth", "shock", "body", "shrug"] as const;
export type Mood = (typeof MOODS)[number];

/** Tags with no mood (historical_archaic, dehumanizing_slur) are skipped. */
const TAG_MOOD: Partial<Record<RegisterTag, Mood>> = {
  hostile: "heat",
  warm_affectionate: "warmth",
  solidarity_banter: "warmth",
  reclaimed_insider: "warmth",
  humorous: "warmth",
  exclamatory_awe_or_pain: "shock",
  literal: "body",
  erotic: "body",
  emphatic_intensifier: "shrug",
  dismissive_apathy: "shrug",
  self_deprecating: "shrug",
};

/** A sense's mood is the mood of its first tag that has one; writers list the main register first. */
export function senseMood(sense: Sense): Mood | null {
  for (const tag of sense.register_tags) {
    const mood = TAG_MOOD[tag];
    if (mood) return mood;
  }
  return null;
}

export interface MoodShare {
  mood: Mood;
  senses: number;
}

/** How many senses carry each mood, largest first; ties keep the order the senses appear in. */
export function moodBand(entry: Entry): MoodShare[] {
  if (entry.safety.access_tier === "gated_slur") return [];
  const counts = new Map<Mood, number>();
  for (const sense of entry.senses) {
    const mood = senseMood(sense);
    if (mood) counts.set(mood, (counts.get(mood) ?? 0) + 1);
  }
  return [...counts.entries()]
    .map(([mood, senses]) => ({ mood, senses }))
    .sort((a, b) => b.senses - a.senses);
}

/** Paler moods slip up-left; deeper ones go down-right, where more of the plate shows. */
const DEPTH: readonly Mood[] = ["shock", "heat", "body", "shrug", "warmth"];

export interface Plates {
  a: Mood;
  b: Mood;
}

/** The two strongest moods become the headword's plates. Gated slurs and mood-less entries get none. */
export function plates(entry: Entry): Plates | null {
  const top = moodBand(entry)
    .slice(0, 2)
    .map((m) => m.mood);
  const [first, second = first] = top;
  if (!first || !second) return null;
  const [b, a] = [first, second].sort((x, y) => DEPTH.indexOf(x) - DEPTH.indexOf(y)) as [
    Mood,
    Mood,
  ];
  return { a, b };
}

export function plateClasses(entry: Entry): string {
  const p = plates(entry);
  return p ? `pa-${p.a} pb-${p.b}` : "";
}

export const MOOD_GLOSS: Record<Mood, string> = {
  heat: "anger, thrown at someone",
  warmth: "affection too big for polite words",
  shock: "awe, disbelief",
  body: "bodies, sex, what comes out",
  shrug: "worn smooth, a comma",
};
