import { describe, expect, it } from "vitest";
import {
  cspProblems,
  gatedProblems,
  inlineScripts,
  localRefs,
  badSchemes,
  ungatedSlurs,
  ogImageOf,
} from "../scripts/check-site.mjs";
import { entryDescription, entryTitles } from "../src/lexicon/describe";
import type { Word } from "../src/lexicon/dictionary";
import { makeEntry } from "./fixtures";

const slur = makeEntry([["dehumanizing_slur"]], { tier: "gated_slur", id: "en:test" });

const page = (gate: string, entry: string) =>
  `<html><head><title>t</title></head><body><main id="main"><section class="gate">${gate}</section><article id="entry" class="gated-entry" hidden>${entry}</article></main></body></html>`;

describe("gated page rules", () => {
  it("passes a gate that names the harm but not the word", () => {
    expect(
      gatedProblems(page("<h1>This entry records a slur.</h1>", "<h1>test</h1>"), slur),
    ).toEqual([]);
  });

  it("catches an entry that is not marked hidden in the HTML", () => {
    const open = page("<h1>A slur.</h1>", "<h1>test</h1>").replace(" hidden>", ">");
    expect(gatedProblems(open, slur)).toEqual([
      "the entry is not marked hidden, so it shows if the CSS fails to load",
    ]);
  });

  it("catches the word shown before the gate is opened", () => {
    expect(gatedProblems(page("<h1>test</h1>", ""), slur)).toContain(
      "the word is visible before the gate is opened",
    );
  });

  it("does not count the word inside a longer word, or in an attribute", () => {
    expect(gatedProblems(page('<p data-term="test">testing contested</p>', ""), slur)).toEqual([]);
  });

  it("catches plates, mood colour, mood bands and quotations", () => {
    const html = page(
      "",
      '<h1 class="over pa-shrug pb-heat" data-w="x">x</h1><i class="m-heat">heat</i><div class="ring"></div><blockquote>q</blockquote>',
    );
    expect(gatedProblems(html, slur)).toEqual([
      "has headword plates",
      "uses mood colour",
      "has a mood band",
      "has a quotation block",
    ]);
  });

  it("catches an example sentence from the data", () => {
    expect(gatedProblems(page("", "<p>An example.</p>"), slur)).toEqual([
      "shows an example: An example.",
    ]);
  });
});

describe("page rules", () => {
  it("finds a slur headword printed on a page with no gate, as a whole word only", () => {
    const words = new Set(["test"]);
    expect(ungatedSlurs("<td>examples (<em>test</em>, others)</td>", words)).toEqual(["test"]);
    expect(ungatedSlurs('<p data-term="test">contested testing</p>', words)).toEqual([]);
  });

  it("reads the path of a page's card from its og:image", () => {
    expect(
      ogImageOf('<meta property="og:image" content="https://foulmouth.org/og/en/fuck.png">'),
    ).toBe("/og/en/fuck.png");
    expect(ogImageOf("<title>t</title>")).toBeUndefined();
  });

  it("allows JSON-LD and external scripts but not inline code", () => {
    const html =
      '<script type="application/ld+json">{}</script><script src="/a.js"></script><script>alert(1)</script>';
    expect(inlineScripts(html)).toEqual(["<script>alert(1)</script>"]);
  });

  it("finds local links and rejects schemes other than http, https and mailto", () => {
    const html =
      '<a href="/en/fuck/#x">a</a><img src="/i.png"><a href="//cdn.x/y">b</a><a href="javascript:alert(1)">c</a><a href="https://x">d</a>';
    expect(localRefs(html)).toEqual(["/en/fuck/", "/i.png"]);
    expect(badSchemes(html)).toEqual(["javascript"]);
  });
});

describe("CSP check", () => {
  const good =
    "/*\n  Content-Security-Policy: default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'\n  Strict-Transport-Security: x\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: x\n  Permissions-Policy: x\n";

  it("allows the analytics beacon by its exact address, and nothing else from outside", () => {
    const beacon = good.replace(
      "script-src 'self'",
      "script-src 'self' https://static.cloudflareinsights.com/beacon.min.js",
    );
    expect(cspProblems(beacon)).toEqual([]);
    // Cloudflare loads versioned copies (beacon.min.js/v…), allowed by the path ending in "/"
    const versioned = beacon.replace(
      "beacon.min.js",
      "beacon.min.js https://static.cloudflareinsights.com/beacon.min.js/",
    );
    expect(cspProblems(versioned)).toEqual([]);
    const host = good.replace(
      "script-src 'self'",
      "script-src 'self' https://static.cloudflareinsights.com",
    );
    expect(cspProblems(host)).toEqual([
      "loose script-src: 'self' https://static.cloudflareinsights.com",
    ]);
  });

  it("passes a strict policy", () => {
    expect(cspProblems(good)).toEqual([]);
  });

  it("fails inline scripts and missing headers", () => {
    const bad = good
      .replace("script-src 'self'", "script-src 'self' 'unsafe-inline'")
      .replace(/ {2}Referrer-Policy: x\n/, "");
    expect(cspProblems(bad)).toEqual([
      "loose script-src: 'self' 'unsafe-inline'",
      "missing Referrer-Policy",
    ]);
  });
});

describe("titles and descriptions", () => {
  const word = (id: string, tier: "open" | "gated_slur" = "open"): Word =>
    ({
      entry: makeEntry([["literal"]], { id, tier }),
      names: { language: "English", variety: "British English" },
    }) as unknown as Word;

  it("adds the entry id only when two words would share a title", () => {
    const titles = entryTitles([word("en-GB:a"), word("en-GB:b"), word("en-GB:c", "gated_slur")]);
    expect(titles.get("en-GB:a")).toBe(
      "test: meaning and use (British English, en-GB:a) · Foulmouth",
    );
    expect(titles.get("en-GB:b")).toBe(
      "test: meaning and use (British English, en-GB:b) · Foulmouth",
    );
    expect(titles.get("en-GB:c")).toMatch(/^test: .*slur \(British English\) · Foulmouth$/);
  });

  it("names the variety in a slur description, so the same word in two languages differs", () => {
    expect(entryDescription(word("en-GB:c", "gated_slur"))).toMatch(
      /^test \(British English\) is a slur used against/,
    );
  });
});
