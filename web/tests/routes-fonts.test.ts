import { describe, expect, it } from "vitest";
import { entryJsonPath, entryKey, entryPath } from "../src/lexicon/routes";
import { chooseFaces, codepointsOf, parseRange, visibleText, type Face } from "../src/fonts/faces";
import { nameLanguage } from "../src/lexicon/languages";
import { capitalise, slurKind, listOf } from "../src/lexicon/labels";
import { makeEntry } from "./fixtures";

describe("routes", () => {
  it("matches the Python slug rule, so URLs and JSON file names agree", () => {
    expect(entryKey("fr-CA:tabarnak")).toEqual({ lang: "fr-ca", slug: "tabarnak" });
    expect(entryPath("en-US-x-aave:bull dagger")).toBe("/en-us-x-aave/bull_dagger/");
    expect(entryJsonPath("en:fuck")).toBe("/api/entries/en_fuck.json");
  });

  it("refuses an id without a language", () => {
    expect(() => entryKey("fuck")).toThrow();
  });
});

const face = (family: string, range: string): Face => ({
  family,
  file: `/fonts/${family}.woff2`,
  bytes: 1,
  style: "normal",
  weight: "100 900",
  stretch: "100%",
  range,
});

describe("font faces", () => {
  const latin = face("Anybody", "U+0000-00FF");
  const deva = face("FM Deva", "U+0900-097F");
  const cjk = face(
    "FM Jpan",
    Array.from({ length: 100 }, (_, i) => `U+${(0x4e00 + i * 2).toString(16)}`).join(","),
  );

  it("parses single code points and ranges", () => {
    expect(parseRange("U+0041, U+0900-097F")).toEqual([
      [0x41, 0x41],
      [0x900, 0x97f],
    ]);
  });

  it("declares a script's face only when the page has that script", () => {
    expect(chooseFaces([latin, deva], codepointsOf("fuck")).map((c) => c.face.family)).toEqual([
      "Anybody",
    ]);
    expect(chooseFaces([latin, deva], codepointsOf("साला sala")).map((c) => c.face.family)).toEqual(
      ["Anybody", "FM Deva"],
    );
  });

  it("shrinks long ranges to the characters on the page", () => {
    const [chosen] = chooseFaces([cjk], codepointsOf("一"));
    expect(chosen?.range).toBe("U+4e00");
  });

  it("reads headword copies held in data-w, and ignores scripts and styles", () => {
    const text = visibleText(
      '<style>.x{content:"ж"}</style><h1 data-w="साला">x</h1><script>"ж"</script>',
    );
    expect(text).toContain("साला");
    expect(text).not.toContain("ж");
  });
});

describe("labels", () => {
  const registry = {
    ar: {
      display_name: "Arabic",
      direction: "rtl" as const,
      varieties: { "ar-EG": "Egyptian Arabic (Masri, arz)" },
    },
  };

  it("names a variety without the codes in brackets", () => {
    expect(nameLanguage("ar-EG", registry)).toEqual({
      language: "Arabic",
      variety: "Egyptian Arabic",
    });
    expect(nameLanguage("ar", registry)).toEqual({ language: "Arabic", variety: "Arabic" });
  });

  it("fails loudly on a language missing from the registry", () => {
    expect(() => nameLanguage("xx", registry)).toThrow(/not in data\/languages.json/);
  });

  it("describes a slur by its first target axis", () => {
    const e = makeEntry([["hostile"]], { tier: "gated_slur" });
    expect(
      slurKind({ ...e, safety: { ...e.safety, target_axes: ["ethnicity_nationality"] } }),
    ).toBe("an ethnic slur");
    expect(slurKind(e)).toBe("a slur");
    expect(listOf(["a", "b", "c"])).toBe("a, b and c");
  });
});

describe("short glosses", () => {
  it("drops asides in brackets and anything after a semicolon", async () => {
    const { shortGloss } = await import("../src/lexicon/labels");
    expect(shortGloss("tabernacle (the locked receptacle on an altar)")).toBe("tabernacle");
    expect(shortGloss("to copulate; by extension an all-purpose verb")).toBe("to copulate");
    expect(shortGloss("(only an aside)")).toBe("(only an aside)");
  });
});

describe("capitalise", () => {
  it("returns one joined string, so templates cannot put a space after the first letter", () => {
    expect(capitalise("heat")).toBe("Heat");
    expect(capitalise("")).toBe("");
  });
});
