// Copies the font files the site uses out of the Fontsource packages into public/fonts/, with a
// content hash in each name so they can be cached forever, and writes src/fonts/manifest.json:
// one record per @font-face (family, file, unicode-range). Pages then declare only the faces
// whose characters actually appear on them (see src/fonts/faces.ts).
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const pkgs = join(web, "node_modules", "@fontsource-variable");
const outDir = join(web, "public", "fonts");

/** family: CSS name the site uses; css: which Fontsource file; keep: which subsets to take. */
const SOURCES = [
  // Display and UI. Anybody's width axis gives the condensed headwords.
  { family: "Anybody", pkg: "anybody", css: "standard.css", keep: /./ },
  { family: "Newsreader", pkg: "newsreader", css: "wght.css", keep: /./ },
  { family: "Newsreader", pkg: "newsreader", css: "wght-italic.css", keep: /./ },
  // Anybody has no Cyrillic or Greek. Noto Sans Display has both, with a width axis down to 62.5%.
  { family: "FM Cyrl", pkg: "noto-sans-display", css: "wdth.css", keep: /-(cyrillic|greek)/ },
  { family: "FM Arab", pkg: "noto-kufi-arabic", css: "wght.css", keep: /-arabic-wght/ },
  { family: "FM Deva", pkg: "noto-sans-devanagari", css: "wght.css", keep: /-devanagari-wght/ },
  { family: "FM Beng", pkg: "noto-sans-bengali", css: "wght.css", keep: /-bengali-wght/ },
  { family: "FM Guru", pkg: "noto-sans-gurmukhi", css: "wght.css", keep: /-gurmukhi-wght/ },
  { family: "FM Taml", pkg: "noto-sans-tamil", css: "wght.css", keep: /-tamil-wght/ },
  { family: "FM Telu", pkg: "noto-sans-telugu", css: "wght.css", keep: /-telugu-wght/ },
  { family: "FM Knda", pkg: "noto-sans-kannada", css: "wght.css", keep: /-kannada-wght/ },
  { family: "FM Mlym", pkg: "noto-sans-malayalam", css: "wght.css", keep: /-malayalam-wght/ },
  { family: "FM Hebr", pkg: "noto-sans-hebrew", css: "wght.css", keep: /-hebrew-wght/ },
  { family: "FM Jpan", pkg: "noto-sans-jp", css: "wght.css", keep: /-\[\d+\]-wght/ },
  { family: "FM Hans", pkg: "noto-sans-sc", css: "wght.css", keep: /-\[\d+\]-wght/ },
  { family: "FM Hant", pkg: "noto-sans-tc", css: "wght.css", keep: /-\[\d+\]-wght/ },
  { family: "FM Kore", pkg: "noto-sans-kr", css: "wght.css", keep: /-\[\d+\]-wght/ },
];

const BLOCK = /\/\* ([^*]+?) \*\/\s*@font-face\s*{([^}]*)}/g;

function prop(body, name) {
  const m = body.match(new RegExp(`${name}:\\s*([^;]+);`));
  return m ? m[1].trim() : undefined;
}

rmSync(outDir, { recursive: true, force: true });
mkdirSync(outDir, { recursive: true });
const faces = [];

for (const src of SOURCES) {
  const dir = join(pkgs, src.pkg);
  const css = readFileSync(join(dir, src.css), "utf8");
  for (const [, label, body] of css.matchAll(BLOCK)) {
    if (!src.keep.test(label)) continue;
    const url = prop(body, "src")?.match(/url\(\.\/files\/([^)]+)\)/)?.[1];
    const range = prop(body, "unicode-range");
    if (!url || !range) throw new Error(`Unexpected @font-face in ${src.pkg}/${src.css}: ${label}`);
    const bytes = readFileSync(join(dir, "files", url));
    const hash = createHash("sha256").update(bytes).digest("hex").slice(0, 10);
    const file = url.replace(/\.woff2$/, `.${hash}.woff2`);
    writeFileSync(join(outDir, file), bytes);
    faces.push({
      family: src.family,
      file: `/fonts/${file}`,
      bytes: bytes.length,
      style: prop(body, "font-style") ?? "normal",
      weight: prop(body, "font-weight") ?? "400",
      stretch: prop(body, "font-stretch") ?? "100%",
      range,
    });
  }
}

if (faces.length === 0)
  throw new Error("No font faces found; are the Fontsource packages installed?");
writeFileSync(join(web, "src", "fonts", "manifest.json"), JSON.stringify(faces, null, 1) + "\n");
console.log(`fonts: ${faces.length} faces copied to public/fonts/`);
