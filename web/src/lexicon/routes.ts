// Every URL on the site is made here, so links and pages can never disagree.

/** Same rule as slugify_entry_id in src/vulgartongue/paths.py, so URLs match the JSON API file names. */
export function entryKey(id: string): { lang: string; slug: string } {
  const at = id.indexOf(":");
  if (at < 1) throw new Error(`Entry id without a language: ${id}`);
  const lang = id
    .slice(0, at)
    .toLowerCase()
    .replace(/[^a-z0-9_-]/g, "_");
  const slug = id
    .slice(at + 1)
    .toLowerCase()
    .replace(/[^a-z0-9_.-]/g, "_");
  return { lang, slug };
}

export function entryPath(id: string): string {
  const { lang, slug } = entryKey(id);
  return `/${lang}/${slug}/`;
}

export function entryJsonPath(id: string): string {
  const { lang, slug } = entryKey(id);
  return `/api/entries/${lang}_${slug}.json`;
}

export function languagePath(bcp47: string): string {
  return `/${bcp47.toLowerCase()}/`;
}

export function moodPath(mood: string, page = 1): string {
  return page === 1 ? `/moods/${mood}/` : `/moods/${mood}/${page}/`;
}

export function browsePath(script: string, letter?: string): string {
  const s = script.toLowerCase();
  return letter ? `/browse/${s}/${letter}/` : `/browse/${s}/`;
}
