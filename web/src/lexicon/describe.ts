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

export function entryTitle(w: Word): string {
  const { lemma } = w.entry.headword;
  switch (w.entry.safety.access_tier) {
    case "gated_slur":
      return `${lemma}: ${slurKind(w.entry)} (${w.names.variety}) · ${SITE_NAME}`;
    case "contextual_reclaimed":
      return `${lemma}: reclaimed word and slur (${w.names.variety}) · ${SITE_NAME}`;
    case "open":
      return `${lemma}: meaning and use (${w.names.variety}) · ${SITE_NAME}`;
  }
}

export function entryDescription(w: Word): string {
  const e = w.entry;
  if (e.safety.access_tier === "gated_slur") {
    const who = targets(e);
    return clip(
      `${e.headword.lemma} is a slur used against ${who || "a group of people"}. How it harms, where it came from, and why it is recorded. No examples of use.`,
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
    license: LICENSE_URL,
    isAccessibleForFree: true,
    dateModified: w.entry.provenance.updated_at,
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
    },
  };
}
