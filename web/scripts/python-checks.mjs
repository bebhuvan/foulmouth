// Runs the Python half of `verify` from the repo root: the unit tests, then the entry validator
// over every canonical entry. Prints only failures and warnings from the validator, not its
// thousands of OK lines; any failure stops verify.
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const repo = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const env = { ...process.env, PYTHONPATH: join(repo, "src") };

const tests = spawnSync("python3", ["-m", "unittest", "discover", "-s", "tests", "-q"], {
  cwd: repo,
  env,
  stdio: "inherit",
});
if (tests.status !== 0) process.exit(tests.status ?? 1);

const validate = spawnSync("python3", ["-m", "vulgartongue", "validate"], {
  cwd: repo,
  env,
  encoding: "utf8",
  maxBuffer: 256 * 1024 * 1024,
});
const lines = `${validate.stdout}${validate.stderr}`.split("\n");
const ok = lines.filter((l) => l.startsWith("OK ")).length;
for (const line of lines) if (line.trim() && !line.startsWith("OK ")) console.log(line);
console.log(`validate: ${ok} entries OK`);
process.exit(validate.status ?? 1);
