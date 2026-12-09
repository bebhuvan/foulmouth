// Writes dist/sw.js after the build. The worker's version is a hash of the shell files it caches,
// so every deploy that changes CSS, scripts or fonts gets a new cache and drops the old one.
import { createHash } from "node:crypto";
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const dist = join(dirname(fileURLToPath(import.meta.url)), "..", "dist");
const astro = readdirSync(join(dist, "_astro")).map((f) => `/_astro/${f}`);
// The Latin display and reading fonts every page uses; other scripts' fonts are cached as they are met.
const fonts = readdirSync(join(dist, "fonts"))
  .filter((f) => /^(anybody-latin-standard|newsreader-latin-wght)-/.test(f))
  .map((f) => `/fonts/${f}`);
const shell = ["/", "/offline/", "/manifest.webmanifest", "/icon-192.png", ...astro, ...fonts];
const version = createHash("sha256")
  .update(shell.join("\n"))
  .update(readFileSync(join(dist, "offline", "index.html")))
  .digest("hex")
  .slice(0, 12);

const worker = readFileSync(join(dirname(fileURLToPath(import.meta.url)), "sw.template.js"), "utf8")
  .replace("__VERSION__", version)
  .replace("__SHELL__", JSON.stringify(shell));
writeFileSync(join(dist, "sw.js"), worker);
console.log(`sw: version ${version}, ${shell.length} shell files`);
