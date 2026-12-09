// Adds to each page the @font-face rules for the characters on that page, plus a preload for the
// one display face seen above the fold. Runs in dev and while pages are pre-rendered at build.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { defineMiddleware } from "astro:middleware";
import { chooseFaces, codepointsOf, faceCss, visibleText, type Face } from "./fonts/faces";

let faces: Face[] | undefined;
function allFaces(): Face[] {
  faces ??= JSON.parse(
    readFileSync(join(process.cwd(), "src", "fonts", "manifest.json"), "utf8"),
  ) as Face[];
  return faces;
}

export const onRequest = defineMiddleware(async (_context, next) => {
  const response = await next();
  if (!response.headers.get("content-type")?.includes("text/html")) return response;
  const html = await response.text();
  if (!html.includes('<meta name="fm-faces">')) return new Response(html, response);
  const chosen = chooseFaces(allFaces(), codepointsOf(visibleText(html)));
  const display = chosen.find(
    (c) => c.face.family === "Anybody" && /anybody-latin-standard/.test(c.face.file),
  );
  const preload = display
    ? `<link rel="preload" href="${display.face.file}" as="font" type="font/woff2" crossorigin>`
    : "";
  const out = html.replace('<meta name="fm-faces">', `${preload}<style>${faceCss(chosen)}</style>`);
  return new Response(out, { status: response.status, headers: response.headers });
});
