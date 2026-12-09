// What search engines, social cards and AI agents read about each entry. Slurs lead with harm
// and the people targeted, never with an example (DECISIONS: gated slurs are indexable).
import type { Word } from "./dictionary";
import { slurKind, targets } from "./labels";
import { LICENSE_URL, SITE_NAME } from "../site";

function clip(text: string, max = 158): string {
  if (text.length <= max) return text;
  const cut = text.slice(0, max - 1);
  return `${cut.slice(0, Math.max(cut.lastIndexOf(" "), max / 2))}…`;
}

function kindOf(w: Word): string {
  switch (w.entry.safety.access_tier) {
    case "gated_slur":
      return slurKind(w.entry);
    case "contextual_reclaimed":
      return "reclaimed word and slur";
    case "open":
      return "meaning and use";
  }
}

const titleCache = new WeakMap<readonly Word[], Map<string, string>>();

/**
 * Page titles for every word. Two entries can share a headword and variety (an infix use filed
 * apart from the word, or a duplicate awaiting merge); those titles add the entry id so each page
 * has its own.
 */
export function entryTitles(words: readonly Word[]): Map<string, string> {
  const cached = titleCache.get(words);
  if (cached) return cached;
  const base = (w: Word) => `${w.entry.headword.lemma}: ${kindOf(w)} (${w.names.variety}`;
  const seen = new Map<string, number>();
  for (const w of words) seen.set(base(w), (seen.get(base(w)) ?? 0) + 1);
  const titles = new Map<string, string>();
  for (const w of words) {
    const clash = (seen.get(base(w)) ?? 0) > 1 ? `, ${w.entry.id}` : "";
    titles.set(w.entry.id, `${base(w)}${clash}) · ${SITE_NAME}`);
  }
  titleCache.set(words, titles);
  return titles;
}

export function entryDescription(w: Word): string {
  const e = w.entry;
  if (e.safety.access_tier === "gated_slur") {
    const who = targets(e);
    return clip(
      `${e.headword.lemma} (${w.names.variety}) is a slur used against ${who || "a group of people"}. How it harms, where it came from, and why it is recorded. No examples of use.`,
    );
  }
  return clip(e.upfront.one_liner);
}

export function entryJsonLd(w: Word, site: URL): object {
  const url = new URL(w.path, site).href;
  return {
    "@context": "https://schema.org",
    "@type": "DefinedTerm",
    "@id": url,
    name: w.entry.headword.lemma,
    termCode: w.entry.id,
    inLanguage: w.entry.headword.bcp47,
    description: entryDescription(w),
    url,
    // Licence and dates belong to the page (a CreativeWork), not to the term itself.
    mainEntityOfPage: {
      "@type": "WebPage",
      "@id": url,
      license: LICENSE_URL,
      isAccessibleForFree: true,
      dateModified: w.entry.provenance.updated_at,
    },
    inDefinedTermSet: {
      "@type": "DefinedTermSet",
      "@id": new URL("/", site).href,
      name: SITE_NAME,
      license: LICENSE_URL,
    },
    subjectOf: {
      "@type": "DataDownload",
      encodingFormat: "application/json",
      contentUrl: new URL(w.jsonPath, site).href,
      license: LICENSE_URL,
    },
  };
}
