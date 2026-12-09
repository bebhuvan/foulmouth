// Chooses which @font-face rules a page needs, from the characters actually on it. A page in
// Latin script declares only Anybody and Newsreader; a Tamil entry adds the Tamil face; a Japanese
// entry adds just the slices of Noto Sans JP that hold its characters.

export interface Face {
  family: string;
  file: string;
  bytes: number;
  style: string;
  weight: string;
  stretch: string;
  range: string;
}

type Interval = readonly [number, number];

export function parseRange(range: string): Interval[] {
  return range.split(",").map((part) => {
    const [lo = "", hi] = part.trim().replace(/^U\+/i, "").split("-");
    const start = parseInt(lo, 16);
    const end = hi === undefined ? start : parseInt(hi, 16);
    if (Number.isNaN(start) || Number.isNaN(end))
      throw new Error(`Bad unicode-range part: ${part}`);
    return [start, end] as const;
  });
}

interface Parsed {
  intervals: Interval[];
  min: number;
  max: number;
}

const parsedCache = new Map<string, Parsed>();

/** Ranges are parsed once and kept sorted, so each lookup is a binary search. */
function parsed(range: string): Parsed {
  let p = parsedCache.get(range);
  if (!p) {
    const intervals = parseRange(range).sort((a, b) => a[0] - b[0]);
    p = {
      intervals,
      min: intervals[0]?.[0] ?? 0,
      max: Math.max(...intervals.map((i) => i[1])),
    };
    parsedCache.set(range, p);
  }
  return p;
}

function covers(p: Parsed, cp: number): boolean {
  if (cp < p.min || cp > p.max) return false;
  let lo = 0;
  let hi = p.intervals.length - 1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    const [start, end] = p.intervals[mid] ?? [0, -1];
    if (cp < start) hi = mid - 1;
    else if (cp > end) lo = mid + 1;
    else return true;
  }
  return false;
}

export function codepointsOf(text: string): Set<number> {
  const out = new Set<number>();
  for (const ch of text) {
    const cp = ch.codePointAt(0);
    if (cp !== undefined && cp > 0x20) out.add(cp);
  }
  return out;
}

const hex = (cp: number): string => `U+${cp.toString(16)}`;

/** Ranges longer than this are replaced by the page's own characters, which keeps CJK rules short. */
const LONG_RANGE = 240;

export interface ChosenFace {
  face: Face;
  /** The unicode-range to declare on this page. */
  range: string;
}

export function chooseFaces(faces: readonly Face[], codepoints: ReadonlySet<number>): ChosenFace[] {
  const chosen: ChosenFace[] = [];
  for (const face of faces) {
    const p = parsed(face.range);
    const used = [...codepoints].filter((cp) => covers(p, cp)).sort((a, b) => a - b);
    if (used.length === 0) continue;
    const range = face.range.length > LONG_RANGE ? used.map(hex).join(",") : face.range;
    chosen.push({ face, range });
  }
  return chosen;
}

export function faceCss(chosen: readonly ChosenFace[]): string {
  return chosen
    .map(({ face, range }) => {
      const rules = [
        `font-family:"${face.family}"`,
        `src:url(${face.file}) format("woff2")`,
        `font-style:${face.style}`,
        `font-weight:${face.weight}`,
        `font-stretch:${face.stretch}`,
        "font-display:swap",
        `unicode-range:${range}`,
      ];
      const ui =
        face.family === "Anybody"
          ? `@font-face{${rules
              .join(";")
              .replace('"Anybody"', '"Anybody UI"')
              .replace(/font-stretch:[^;]+/, "font-stretch:85%")}}`
          : "";
      return `@font-face{${rules.join(";")}}${ui}`;
    })
    .join("");
}

/** The text a reader can see, including headword copies in data-w (drawn by CSS). */
export function visibleText(html: string): string {
  const withoutCode = html.replace(/<(script|style)\b[^>]*>[\s\S]*?<\/\1>/gi, " ");
  const attrs = [
    ...withoutCode.matchAll(/\s(?:data-w|placeholder|value|alt|aria-label)="([^"]*)"/g),
  ].map((m) => m[1]);
  return withoutCode.replace(/<[^>]+>/g, " ") + " " + attrs.join(" ");
}
