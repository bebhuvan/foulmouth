import { describe, expect, it } from "vitest";
import { moodBand, plates, senseMood } from "../src/lexicon/moods";
import { whoCanHear } from "../src/lexicon/hearing";
import { makeEntry } from "./fixtures";

// The register tags of the six senses of entries/open/en/fuck.json, in order.
const FUCK = makeEntry([
  ["emphatic_intensifier"],
  ["literal", "erotic"],
  ["exclamatory_awe_or_pain", "self_deprecating"],
  ["warm_affectionate", "solidarity_banter"],
  ["hostile"],
  ["dismissive_apathy", "humorous"],
]);

describe("moods", () => {
  it("gives fuck the moods the approved mock shows, sense by sense", () => {
    expect(FUCK.senses.map((s) => senseMood(s))).toEqual([
      "shrug",
      "body",
      "shock",
      "warmth",
      "heat",
      "shrug",
    ]);
  });

  it("sizes the band by senses, largest first, ties in sense order", () => {
    expect(moodBand(FUCK)).toEqual([
      { mood: "shrug", senses: 2 },
      { mood: "body", senses: 1 },
      { mood: "shock", senses: 1 },
      { mood: "warmth", senses: 1 },
      { mood: "heat", senses: 1 },
    ]);
  });

  it("puts the paler of the two strongest moods on plate A and the deeper on plate B", () => {
    expect(plates(FUCK)).toEqual({ a: "shrug", b: "body" });
    expect(plates(makeEntry([["hostile"], ["warm_affectionate"]]))).toEqual({
      a: "warmth",
      b: "heat",
    });
  });

  it("uses one mood for both plates when a word has only one", () => {
    expect(plates(makeEntry([["hostile"]]))).toEqual({ a: "heat", b: "heat" });
  });

  it("skips tags with no mood and takes the next one", () => {
    expect(senseMood(makeEntry([["historical_archaic", "literal"]]).senses[0]!)).toBe("body");
    expect(senseMood(makeEntry([["dehumanizing_slur", "hostile"]]).senses[0]!)).toBe("heat");
  });

  it("gives no plates and no band to a word whose senses carry no mood", () => {
    const e = makeEntry([["historical_archaic"]]);
    expect(moodBand(e)).toEqual([]);
    expect(plates(e)).toBeNull();
  });

  it("never gives a gated slur a band or plates, whatever its tags", () => {
    const slur = makeEntry([["hostile"], ["reclaimed_insider"]], { tier: "gated_slur" });
    expect(moodBand(slur)).toEqual([]);
    expect(plates(slur)).toBeNull();
  });
});

describe("who can hear it", () => {
  it("reads straight from the taboo score", () => {
    const bars = (taboo: number) =>
      whoCanHear(makeEntry([["hostile"]], { taboo }))?.map((h) => h.bars);
    expect(bars(1)).toEqual([4, 4, 3, 3, 4]);
    expect(bars(5)).toEqual([3, 1, 0, 0, 0]);
  });

  it("says bleeped for daytime TV at zero bars", () => {
    expect(whoCanHear(makeEntry([["hostile"]], { taboo: 4 }))?.at(-1)).toEqual({
      audience: "Daytime TV",
      bars: 0,
      verdict: "bleeped",
    });
  });

  it("is not shown for reclaimed words or slurs", () => {
    expect(whoCanHear(makeEntry([["hostile"]], { tier: "contextual_reclaimed" }))).toBeNull();
    expect(whoCanHear(makeEntry([["hostile"]], { tier: "gated_slur" }))).toBeNull();
  });
});
