// Builds the researcher downloads for a GitHub release (DECISIONS #22), not for the website: the
// Python exporter (src/vulgartongue/export.py) validates every entry and writes the JSONL splits,
// metadata CSV and datapackage.json; this script gzips them into web/release/ with a SHA256SUMS file.
// Run by .github/workflows/release-data.yml; locally with `pnpm corpus`.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const repo = join(web, "..");
const raw = join(web, ".corpus");
const out = join(web, "release");

rmSync(raw, { recursive: true, force: true });
rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });

execFileSync(
  "python3",
  [
    "-c",
    "import sys; from pathlib import Path; from vulgartongue.export import export_corpus; export_corpus(Path(sys.argv[1]))",
    raw,
  ],
  { cwd: repo, env: { ...process.env, PYTHONPATH: join(repo, "src") }, stdio: "inherit" },
);

const sha = (bytes) => createHash("sha256").update(bytes).digest("hex");
const files = [];
for (const name of readdirSync(raw).sort()) {
  const bytes = readFileSync(join(raw, name));
  if (name === "datapackage.json") {
    writeFileSync(join(out, name), bytes);
    continue;
  }
  const gz = gzipSync(bytes, { level: 9 });
  writeFileSync(join(out, `${name}.gz`), gz);
  files.push(`${sha(gz)}  ${name}.gz`);
}
writeFileSync(join(out, "SHA256SUMS"), `${files.join("\n")}\n`);
rmSync(raw, { recursive: true, force: true });
console.log(`corpus: ${files.length} files gzipped into web/release/`);
