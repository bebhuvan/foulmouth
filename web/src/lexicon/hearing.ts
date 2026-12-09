// "Who can hear it?" is a reading of the entry's taboo score (1 to 5), not a separate judgement:
// the same score always gives the same answer, and the page says where the answer comes from.
import type { Entry } from "./entry";

export const AUDIENCES = ["Friends", "Workmates", "Your gran", "Your boss", "Daytime TV"] as const;

/** Signal bars (0 to 4) per audience, by taboo score. */
const BARS: Record<number, readonly [number, number, number, number, number]> = {
  1: [4, 4, 3, 3, 4],
  2: [4, 3, 2, 2, 3],
  3: [4, 3, 1, 1, 1],
  4: [4, 2, 1, 0, 0],
  5: [3, 1, 0, 0, 0],
};

const VERDICT = ["don’t", "risky", "read the room", "mostly fine", "fine"] as const;

export interface Hearing {
  audience: (typeof AUDIENCES)[number];
  bars: number;
  verdict: string;
}

/** Only for open entries: for reclaimed words and slurs, who is speaking matters more than who hears. */
export function whoCanHear(entry: Entry): Hearing[] | null {
  if (entry.safety.access_tier !== "open") return null;
  const row = BARS[entry.classification.taboo_score];
  if (!row) throw new Error(`Taboo score out of range in ${entry.id}`);
  return AUDIENCES.map((audience, i) => {
    const bars = row[i] ?? 0;
    const verdict = audience === "Daytime TV" && bars === 0 ? "bleeped" : (VERDICT[bars] ?? "");
    return { audience, bars, verdict };
  });
}
