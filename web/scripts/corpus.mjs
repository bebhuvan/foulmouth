// Builds the researcher downloads. The Python exporter (src/vulgartongue/export.py) validates every
// entry and writes the JSONL splits, metadata CSV and datapackage.json; this script gzips them into
// public/corpus/ and records sizes and checksums for the downloads page.
// Files are gzipped because Cloudflare serves at most 25 MiB per file and the full corpus is larger.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const repo = join(web, "..");
const raw = join(web, ".corpus");
const out = join(web, "public", "corpus");
const LIMIT = 25 * 1024 * 1024;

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
  if (gz.length > LIMIT)
    throw new Error(`${name}.gz is ${gz.length} bytes, over the host's 25 MiB file limit`);
  writeFileSync(join(out, `${name}.gz`), gz);
  files.push({ name: `${name}.gz`, bytes: gz.length, unpacked: bytes.length, sha256: sha(gz) });
}

const datapackage = JSON.parse(readFileSync(join(raw, "datapackage.json"), "utf8"));
writeFileSync(
  join(out, "downloads.json"),
  JSON.stringify({ counts: datapackage.counts, created: datapackage.created, files }, null, 1),
);
rmSync(raw, { recursive: true, force: true });
console.log(`corpus: ${files.length} files gzipped into public/corpus/`);
