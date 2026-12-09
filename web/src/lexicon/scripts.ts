// How each writing system needs setting: tall scripts need more line height than Latin's tight
// display leading, and Han characters need the right regional face.
const TALL = new Set([
  "Deva",
  "Beng",
  "Guru",
  "Taml",
  "Telu",
  "Knda",
  "Mlym",
  "Arab",
  "Hebr",
  "Thai",
  "Sinh",
]);
const HAN: Record<string, string> = {
  Jpan: "s-Jpan",
  Hans: "s-Hans",
  Hant: "s-Hant",
  Kore: "s-Kore",
};

export function scriptClass(script: string): string {
  if (TALL.has(script)) return "tall";
  return HAN[script] ?? "";
}

const graphemes = new Intl.Segmenter("und", { granularity: "grapheme" });

/** What a reader sees as letters: a Devanagari syllable with its marks counts once. */
export function letterCount(text: string): number {
  return [...graphemes.segment(text)].length;
}

/** Headwords run from "af" to 37-character phrases; long ones step down so they fit the column. */
export function lengthClass(lemma: string): string {
  const n = letterCount(lemma);
  if (n <= 7) return "";
  if (n <= 11) return "len-m";
  if (n <= 18) return "len-l";
  return "len-xl";
}
