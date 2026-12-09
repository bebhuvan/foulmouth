// The whole dictionary as the pages see it: each entry plus what the site works out from it
// (its URL, language names, moods). Built once per build from the files on disk.
import type { Entry } from "./entry";
import { directionOf, nameLanguage, type LanguageName, type LanguageRegistry } from "./languages";
import { loadDictionary } from "./load";
import { moodBand, plates, type MoodShare, type Plates } from "./moods";
import { entryJsonPath, entryKey, entryPath } from "./routes";

export interface Word {
  entry: Entry;
  path: string;
  jsonPath: string;
  lang: string;
  slug: string;
  names: LanguageName;
  dir: "ltr" | "rtl";
  band: MoodShare[];
  plates: Plates | null;
  gated: boolean;
}

export function toWord(entry: Entry, names: LanguageName): Word {
  const { lang, slug } = entryKey(entry.id);
  return {
    entry,
    path: entryPath(entry.id),
    jsonPath: entryJsonPath(entry.id),
    lang,
    slug,
    names,
    dir: directionOf(entry.headword.script),
    band: moodBand(entry),
    plates: plates(entry),
    gated: entry.safety.access_tier === "gated_slur",
  };
}

export interface Dictionary {
  words: Word[];
  byId: Map<string, Word>;
  /** Lower-cased BCP-47 tag (the URL segment) to its words, sorted by headword. */
  byLang: Map<string, Word[]>;
  languages: LanguageRegistry;
  /** Names for any tag, including ones only mentioned (cousins, regional notes). Unknown tags show as written. */
  nameOf: (bcp47: string) => LanguageName;
}

const collator = new Intl.Collator("en", { sensitivity: "base", numeric: true });

export function byHeadword(a: Word, b: Word): number {
  return collator.compare(a.entry.headword.lemma, b.entry.headword.lemma);
}

let built: Dictionary | undefined;

export function dictionary(): Dictionary {
  if (built) return built;
  const { entries, languages } = loadDictionary();
  const words = entries.map((e) => toWord(e, nameLanguage(e.headword.bcp47, languages)));
  const byId = new Map<string, Word>();
  const byPath = new Map<string, string>();
  const byLang = new Map<string, Word[]>();
  for (const w of words) {
    const clash = byPath.get(w.path);
    if (clash) throw new Error(`Entries ${clash} and ${w.entry.id} would share the URL ${w.path}`);
    byPath.set(w.path, w.entry.id);
    byId.set(w.entry.id, w);
    const list = byLang.get(w.lang) ?? [];
    list.push(w);
    byLang.set(w.lang, list);
  }
  for (const list of byLang.values()) list.sort(byHeadword);
  words.sort(byHeadword);
  const nameOf = (bcp47: string): LanguageName => {
    try {
      return nameLanguage(bcp47, languages);
    } catch {
      return { language: bcp47, variety: bcp47 };
    }
  };
  built = { words, byId, byLang, languages, nameOf };
  return built;
}
