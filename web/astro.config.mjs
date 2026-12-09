// @ts-check
import { defineConfig } from "astro/config";
import sitemap from "@astrojs/sitemap";

// The public address. Canonical links, the sitemap and social cards need it absolute.
// It must be set for a real deploy; locally it falls back to the dev server.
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
      filter: (page) => !/\/(offline|search)\/$/.test(page) && !page.endsWith("/404/"),
    }),
  ],
});
