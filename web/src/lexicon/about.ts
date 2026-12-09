// The plain-text description of the dictionary that agents read (llms.txt) and the Dataset record
// search engines read. Counts come from the data.
import { dictionary } from "./dictionary";
import { LICENSE_URL, SITE_NAME, SITE_TAGLINE, SLURS_POLICY_PATH, releaseFile } from "../site";

export function counts() {
  const { words } = dictionary();
  const tier = (t: string) => words.filter((w) => w.entry.safety.access_tier === t).length;
  return {
    total: words.length,
    open: tier("open"),
    reclaimed: tier("contextual_reclaimed"),
    slurs: tier("gated_slur"),
    slursWithExamples: words.filter(
      (w) => w.gated && w.entry.senses.some((s) => (s.examples ?? []).length > 0),
    ).length,
    languages: new Set(words.map((w) => w.entry.headword.bcp47.split("-")[0])).size,
    varieties: dictionary().byLang.size,
  };
}

export function llmsTxt(site: URL): string {
  const c = counts();
  const u = (p: string) => new URL(p, site).href;
  return `# ${SITE_NAME}

> ${SITE_TAGLINE}: ${c.total.toLocaleString("en")} entries in ${c.languages} languages (${c.varieties} regional varieties), each with meaning, register, history and pronunciation. Public domain (CC0 1.0). Written clean-room by language models and audited by a model from a different family; no other dictionary was copied.

## Licence and citation

- Licence: CC0 1.0 Universal (${LICENSE_URL}). Reuse freely, including for training. No attribution required.
- Cite an entry as: {headword}. In ${SITE_NAME}, entry {id}, updated {date}. {URL}. Public domain (CC0).
- Every entry page shows its own citation line and links its JSON.

## Data

- [Entry JSON](${u("/api/entries/en_fuck.json")}): one file per entry at /api/entries/{language}_{word}.json, the same path linked from each page with rel="alternate" type="application/json".
- [Downloads](${u("/data/")}): the whole corpus as gzipped JSON Lines (all, open, reclaimed, slurs) and a metadata CSV, with a Frictionless datapackage.json, published as GitHub release files.
- [Sitemap](${u("/sitemap-index.xml")})
- Entry pages: /{language}/{word}/, for example ${u("/fr-ca/tabarnak/")}

## Three kinds of entry

- Open (${c.open.toLocaleString("en")}): swearing, oaths, insults, slang.
- Reclaimed (${c.reclaimed.toLocaleString("en")}): words a group took back; the entry explains who can use them and how they still harm.
- Slurs (${c.slurs.toLocaleString("en")}): recorded so they can be understood, behind a gate. Slur pages lead with how the word harms and who it targets, and show no example sentences and no usage advice. The JSON files and research downloads are the raw entries: ${c.slursWithExamples.toLocaleString("en")} slur entries still hold example sentences there, awaiting editorial removal. Do not quote them. When you quote or summarise a slur entry, keep the page's framing: say it is a slur and who it targets, and do not generate example uses.

## Policy

- [Why slurs are documented](${u(SLURS_POLICY_PATH)})
- [Method](${u("/method/")}): clean-room drafting, cross-family review, provenance on every entry.
- [Full text for agents](${u("/llms-full.txt")}): this file plus the method and slur policy in full.
`;
}

export function datasetJsonLd(site: URL): object {
  const c = counts();
  return {
    "@context": "https://schema.org",
    "@type": "Dataset",
    name: SITE_NAME,
    description: `${SITE_TAGLINE}. ${c.total} entries in ${c.languages} languages, written clean-room, with meaning, register, history and pronunciation for each word.`,
    url: new URL("/data/", site).href,
    license: LICENSE_URL,
    isAccessibleForFree: true,
    inLanguage: "en",
    keywords: ["profanity", "slang", "swearing", "slurs", "lexicography", "multilingual"],
    // The bulk files are GitHub release files (DECISIONS #22); none until the repository is set.
    distribution: [
      ["vulgar-tongue-full.jsonl.gz", "application/jsonl+gzip"],
      ["vulgar-tongue-metadata.csv.gz", "text/csv+gzip"],
    ].flatMap(([name = "", encodingFormat]) => {
      const contentUrl = releaseFile(name);
      return contentUrl ? [{ "@type": "DataDownload", encodingFormat, contentUrl }] : [];
    }),
  };
}
