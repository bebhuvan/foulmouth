// @ts-check
import { defineConfig } from "astro/config";
import sitemap from "@astrojs/sitemap";

// The public address. Canonical links, the sitemap, JSON-LD, llms.txt and social cards all use it.
// A build without it would quietly point them all at localhost, so `astro build` refuses to run.
// `pnpm verify` passes a local address on purpose; a deploy passes the real one (README).
const building = process.argv.includes("build");
if (building && !process.env.SITE_URL)
  throw new Error(
    "Set SITE_URL to the site's public address, e.g. SITE_URL=https://example.org pnpm build",
  );
const site = process.env.SITE_URL ?? "http://localhost:4321";

export default defineConfig({
  site,
  output: "static",
  trailingSlash: "always",
  build: { format: "directory", inlineStylesheets: "never" },
  compressHTML: true,
  prefetch: false,
  devToolbar: { enabled: false },
  // Scripts always go to their own hashed file, so the CSP never needs to allow inline script.
  vite: { build: { assetsInlineLimit: 0 } },
  integrations: [
    sitemap({
      filter: (page) =>
        !/\/(offline|search)\/$/.test(page) &&
        !page.endsWith("/404/") &&
        !page.includes("/og-card/"),
    }),
  ],
});
