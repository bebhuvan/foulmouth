// The JSON API: each entry's file exactly as the pipeline wrote it, at the same path the old
// site used (/api/entries/{lang}_{slug}.json), so existing links and scripts keep working.
import type { APIRoute, GetStaticPaths } from "astro";
import { dictionary } from "../../../lexicon/dictionary";
import { loadDictionary } from "../../../lexicon/load";

export const getStaticPaths = (() =>
  dictionary().words.map((w) => ({
    params: { file: `${w.lang}_${w.slug}` },
    props: { id: w.entry.id },
  }))) satisfies GetStaticPaths;

export const GET: APIRoute = ({ props }) => {
  const id = (props as { id: string }).id;
  const text = loadDictionary().files.get(id);
  if (text === undefined) throw new Error(`No stored file for ${id}`);
  return new Response(text, { headers: { "content-type": "application/json; charset=utf-8" } });
};
