// Cloudflare deploy settings for Foulmouth: a static site with no server code (DECISIONS #24).
// Deploy from web/ with `cf deploy dist` after `SITE_URL=https://foulmouth.org pnpm build` (README).
// A plain object, so the `cf` npm package (which only adds types) is not a dependency.
export default {
  worker: {
    name: "foulmouth",
    compatibilityDate: "2026-12-09",
    assets: {
      htmlHandling: "auto-trailing-slash",
      notFoundHandling: "404-page",
    },
    domains: ["foulmouth.org", "www.foulmouth.org"],
  },
};
