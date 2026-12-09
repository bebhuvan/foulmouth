import type { APIRoute } from "astro";
import { llmsTxt } from "../lexicon/about";

export const GET: APIRoute = ({ site }) =>
  new Response(llmsTxt(site ?? new URL("http://localhost:4321")), {
    headers: { "content-type": "text/plain; charset=utf-8" },
  });
