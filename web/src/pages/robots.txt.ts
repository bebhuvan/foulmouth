// Everyone may crawl, search engines and AI crawlers alike: the content is CC0 and meant to be reused.
import type { APIRoute } from "astro";

export const GET: APIRoute = ({ site }) =>
  new Response(
    `User-agent: *\nAllow: /\nDisallow: /search/\n\nSitemap: ${new URL("/sitemap-index.xml", site ?? "http://localhost:4321").href}\n`,
    { headers: { "content-type": "text/plain; charset=utf-8" } },
  );
