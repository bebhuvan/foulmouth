// llms.txt plus the method and slur policy in full, from the project's own docs.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { APIRoute } from "astro";
import { llmsTxt } from "../lexicon/about";

const doc = (name: string) => readFileSync(join(process.cwd(), "..", "docs", name), "utf8");

export const GET: APIRoute = ({ site }) => {
  const body = [
    llmsTxt(site ?? new URL("http://localhost:4321")),
    "---\n",
    doc("EDITORIAL_SLURS_NOTE.md"),
    "---\n",
    doc("METHODOLOGY.md"),
    "---\n",
    doc("TAXONOMY.md"),
  ].join("\n");
  return new Response(body, { headers: { "content-type": "text/plain; charset=utf-8" } });
};
