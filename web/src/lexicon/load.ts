// Reads the dictionary from disk at build time. The Python pipeline owns these files; the site
// only reads them and never writes back. Every file is checked once here; a bad one stops the build.
import { readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { entrySchema, type Entry } from "./entry";
import { languagesSchema, type LanguageRegistry } from "./languages";

/** The dictionary repo root (the folder above web/). Tests point this at fixtures. */
function repoRoot(): string {
  return process.env["FM_REPO_ROOT"] ?? resolve(process.cwd(), "..");
}

function jsonFilesUnder(dir: string): string[] {
  const out: string[] = [];
  for (const item of readdirSync(dir, { withFileTypes: true })) {
    const path = join(dir, item.name);
    if (item.isDirectory()) out.push(...jsonFilesUnder(path));
    else if (item.name.endsWith(".json")) out.push(path);
  }
  return out.sort();
}

function readEntry(path: string): Entry {
  let raw: unknown;
  try {
    raw = JSON.parse(readFileSync(path, "utf8"));
  } catch (err) {
    throw new Error(`${path} is not valid JSON: ${String(err)}`, { cause: err });
  }
  const parsed = entrySchema.safeParse(raw);
  if (!parsed.success) {
    const issues = parsed.error.issues
      .slice(0, 5)
      .map((i) => `${i.path.join(".")}: ${i.message}`)
      .join("; ");
    throw new Error(`${path} does not match the entry shape the site needs: ${issues}`);
  }
  return parsed.data;
}

let cache: { entries: Entry[]; languages: LanguageRegistry } | undefined;

export function loadDictionary(): { entries: Entry[]; languages: LanguageRegistry } {
  if (cache) return cache;
  const root = repoRoot();
  const languages = languagesSchema.parse(
    JSON.parse(readFileSync(join(root, "data", "languages.json"), "utf8")),
  ).languages;
  const entries = jsonFilesUnder(join(root, "entries")).map(readEntry);
  const seen = new Set<string>();
  for (const e of entries) {
    if (seen.has(e.id)) throw new Error(`Duplicate entry id ${e.id}`);
    seen.add(e.id);
  }
  cache = { entries, languages };
  return cache;
}
