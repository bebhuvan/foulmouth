// Turns a BCP-47 tag into the names a reader sees, using data/languages.json.
import { z } from "astro/zod";

export const languagesSchema = z.object({
  languages: z.record(
    z.string(),
    z.looseObject({
      display_name: z.string(),
      direction: z.enum(["ltr", "rtl"]),
      varieties: z.record(z.string(), z.string()).optional(),
    }),
  ),
});

export type LanguageRegistry = z.infer<typeof languagesSchema>["languages"];

export interface LanguageName {
  /** The language alone: "Arabic". */
  language: string;
  /** The variety if the tag names one, else the language: "Egyptian Arabic". */
  variety: string;
}

/** Variety names in the registry carry codes in brackets ("Egyptian Arabic (Masri, arz)"); readers don't need them. */
function plain(name: string): string {
  return name.replace(/\s*\([^)]*\)\s*$/, "").trim();
}

export function nameLanguage(bcp47: string, registry: LanguageRegistry): LanguageName {
  const base = bcp47.split("-")[0] ?? bcp47;
  const exact = registry[bcp47];
  if (exact) return { language: exact.display_name, variety: exact.display_name };
  const rec = registry[base];
  if (!rec) throw new Error(`Language ${bcp47} is not in data/languages.json`);
  const varieties = rec.varieties ?? {};
  const key = Object.keys(varieties).find((k) => k.toLowerCase() === bcp47.toLowerCase());
  const variety = key ? varieties[key] : undefined;
  return { language: rec.display_name, variety: variety ? plain(variety) : rec.display_name };
}

const RTL_SCRIPTS = new Set(["Arab", "Hebr", "Syrc", "Thaa", "Nkoo"]);

export function directionOf(script: string): "ltr" | "rtl" {
  return RTL_SCRIPTS.has(script) ? "rtl" : "ltr";
}
