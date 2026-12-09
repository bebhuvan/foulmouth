// How words are grouped on index pages. Gated slurs never appear in A–Z or mood lists; language
// pages list them last, labelled by who they target, so a reader meets the gate before the word.
import type { Word } from "./dictionary";
import type { Mood } from "./moods";

export function readable(words: readonly Word[]): Word[] {
  return words.filter((w) => !w.gated);
}

export function strongestMood(w: Word): Mood | undefined {
  return w.band[0]?.mood;
}

/** Latin headwords file under their first letter without accents; anything else under "#". */
export function letterOf(lemma: string): string {
  const first = lemma.normalize("NFD").replace(/[̀-ͯ]/g, "").charAt(0).toUpperCase();
  return /^[A-Z]$/.test(first) ? first : "#";
}

export const LETTERS = [...Array.from({ length: 26 }, (_, i) => String.fromCharCode(65 + i)), "#"];

/** URL segment for a letter: "#" becomes "other". */
export function letterSlug(letter: string): string {
  return letter === "#" ? "other" : letter.toLowerCase();
}

export const SCRIPT_NAMES: Record<string, string> = {
  Latn: "Latin",
  Cyrl: "Cyrillic",
  Arab: "Arabic",
  Taml: "Tamil",
  Deva: "Devanagari",
  Kore: "Korean (Hangul)",
  Hans: "Chinese (simplified)",
  Hant: "Chinese (traditional)",
  Jpan: "Japanese",
  Grek: "Greek",
  Hebr: "Hebrew",
  Beng: "Bengali",
  Knda: "Kannada",
  Telu: "Telugu",
  Mlym: "Malayalam",
  Guru: "Gurmukhi",
};

export function scriptName(code: string): string {
  return SCRIPT_NAMES[code] ?? code;
}

/** Top-level URL segments that pages own; a language tag must never take one. */
export const RESERVED = new Set([
  "api",
  "browse",
  "data",
  "languages",
  "method",
  "moods",
  "offline",
  "search",
  "why-slurs",
  "og",
  "fonts",
  "corpus",
  "_astro",
]);
