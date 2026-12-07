"""Zero-backend static web publisher for Vulgar Tongue: Cultural Folios, Street Survival Manual, Broadside Specimen Cards, Cousin Web, and Researcher Downloads."""

from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path
from typing import Any

from .export import export_corpus
from .paths import iter_canonical_entry_paths, load_languages, project_root, resolve_language_typology, slugify_entry_id

HUMAN_LABELS: dict[str, str] = {
    # Categories
    "obscenity": "Obscenity",
    "vulgarity": "Everyday Vulgarity",
    "slang": "Street Slang",
    "affectionate_profanity": "Affectionate Profanity",
    "blasphemy_and_oaths": "Blasphemy & Oaths",
    "minced_oath_and_euphemism": "Minced Oath & Euphemism",
    "creative_insult_and_roast": "Creative Insult & Roast",
    "curse_and_malediction": "Curse & Malediction",
    "cant_argot_and_cryptolect": "Cant & Coded Argot",
    "intensifier_and_expletive": "Pure Intensifier",
    "reclaimed_term": "Reclaimed Term",
    "slur_and_epithet": "Slur & Epithet",
    # Taboo domains
    "sex_and_genitalia": "Sex & Anatomy",
    "scatology_and_body": "Scatology & Body",
    "sacred_and_liturgical": "Sacred & Liturgical",
    "kinship_and_honor": "Kinship & Honor",
    "disease_and_mortality": "Disease & Mortality",
    "animality_and_dehumanization": "Animals & Horns",
    "intellect_and_folly": "Intellect & Folly",
    "class_crime_and_vice": "Class, Crime & Street",
    "group_identity_and_bigotry": "Group Identity & Bigotry",
    # Formation mechanisms
    "inherited_root": "Inherited Root",
    "compounding": "Compound",
    "affixation_derivation": "Affixation",
    "syllable_reversal": "Syllable Reversal (Verlan/Vesre)",
    "rhyming_slang": "Rhyming Slang",
    "tonal_or_homophone_pun": "Tonal / Homophone Pun",
    "phonetic_mincing": "Phonetic Mincing",
    "clipping_or_apocope": "Clipping / Apocope",
    "initialism_acronym": "Initialism / Acronym",
    "expletive_infixation_tmesis": "Expletive Infixation (Tmesis)",
    "reduplication": "Reduplication",
    "loanword": "Loanword",
    "calque": "Calque",
    "sacred_profanation": "Sacred Profanation",
    "disease_invocation": "Disease Invocation",
    "algospeak_respelling": "Algospeak Respelling",
    "semantic_inversion": "Semantic Inversion",
    "bleaching": "Semantic Bleaching",
    # Vitality & Register
    "active_ubiquitous": "Ubiquitous Today",
    "active_regional_or_subcultural": "Active Regional / Subcultural",
    "emerging_coinage": "Emerging Coinage",
    "receding_dated": "Receding / Dated",
    "historical_obsolete": "Historical / Obsolete",
    "taboo_marginalized_hate_speech": "Marginalized Hate Speech",
    "open": "Open Vernacular",
    "contextual_reclaimed": "Contextual / Reclaimed",
    "gated_slur": "Gated Slur",
    "literal": "Literal",
    "erotic": "Erotic",
    "hostile": "Hostile",
    "humorous": "Humorous",
    "warm_affectionate": "Warm & Affectionate",
    "solidarity_banter": "Solidarity & Banter",
    "exclamatory_awe_or_pain": "Awe, Shock & Pain",
    "emphatic_intensifier": "Intensifier",
    "dismissive_apathy": "Dismissive Apathy",
    "self_deprecating": "Self-Deprecating",
    "reclaimed_insider": "Reclaimed Insider",
    "dehumanizing_slur": "Dehumanizing Slur",
    "historical_archaic": "Historical / Archaic",
    "compound_curse": "Compound Curse",
    "idiom": "Idiom",
    "tmesis_infixation": "Tmesis Infixation",
    "minced_swerve": "Minced Swerve",
    "verbal_roast": "Verbal Roast",
    "wordplay_or_pun": "Wordplay / Pun",
    "sacred_or_kinship_stacking": "Liturgical / Kinship Stacking",
    "subcultural_coinage": "Subcultural Coinage",
    "algospeak_evasion": "Algospeak Evasion",
    # Trajectory directions
    "stable_vernacular": "Stable Vernacular",
    "neutral_to_slur": "Neutral / Descriptive → Slur",
    "honorific_to_insult": "Honorific → Insult",
    "slur_to_reclaimed": "Slur → Reclaimed Pride",
    "slur_to_bleached_neutral": "Former Slur → Bleached Casual",
    "insult_to_affectionate": "Taboo Curse → Peer Affection",
    "sacred_to_expletive": "Sacred Object → Secular Expletive",
    "contested_split": "Bifurcated Twin Trajectory",
}

SITE_CSS = """
:root {
  --paper: #fbf8f1;
  --paper-card: #fffdf8;
  --ink: #1a1815;
  --ink-muted: #5b554c;
  --border: #dfd7c6;
  --accent: #8f2d1e;
  --ctx-bg: #f6efe0;
  --ctx-border: #c59b45;
  --gate-bg: #26211e;
  --gate-ink: #f7f3eb;
  --tag-bg: #efe9dc;
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--paper); color: var(--ink);
  font-family: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; line-height: 1.62;
}
a { color: var(--accent); text-decoration-thickness: 1px; text-underline-offset: 2px; }
header.topbar {
  border-bottom: 2px solid var(--ink); padding: 1rem 1.5rem;
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline;
  gap: 1rem; max-width: 1100px; margin: 0 auto;
}
.brand { font-size: 1.45rem; font-weight: 700; letter-spacing: -0.01em; color: var(--ink); text-decoration: none; }
.brand span { font-weight: 400; font-style: italic; font-size: 0.96rem; color: var(--ink-muted); margin-left: 0.45rem; }
nav a { margin-left: 1.05rem; font-family: system-ui, -apple-system, sans-serif; font-size: 0.88rem; color: var(--ink); text-decoration: none; }
nav a:hover { color: var(--accent); text-decoration: underline; }
main { max-width: 1100px; margin: 0 auto; padding: 2rem 1.5rem 4rem; }
.hero { border-bottom: 1px solid var(--border); padding-bottom: 1.4rem; margin-bottom: 1.5rem; }
.hero h1 { font-size: 2.3rem; margin: 0 0 0.5rem; line-height: 1.16; }
.hero p { font-size: 1.1rem; color: var(--ink-muted); max-width: 780px; margin: 0.4rem 0; }
.folios { display: grid; grid-template-columns: repeat(auto-fit, minmax(245px, 1fr)); gap: 0.85rem; margin: 0 0 1.6rem; }
.folio-card {
  background: var(--paper-card); border: 1px solid var(--border); border-top: 3px solid var(--ink);
  border-radius: 5px; padding: 0.9rem 1rem; cursor: pointer; transition: border-color 0.15s;
}
.folio-card:hover, .folio-card.active { border-color: var(--accent); border-top-color: var(--accent); }
.folio-card h3 { margin: 0 0 0.25rem; font-size: 1.02rem; }
.folio-card p { margin: 0; font-size: 0.84rem; color: var(--ink-muted); font-family: system-ui, sans-serif; line-height: 1.42; }
.fun-bar { display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 0 0 1.1rem; align-items: center; font-family: system-ui, sans-serif; }
.btn-fun {
  padding: 0.44rem 0.85rem; border: 1px solid var(--ink); background: var(--paper-card);
  border-radius: 4px; cursor: pointer; font-size: 0.83rem; font-weight: 600; color: var(--ink);
}
.btn-fun:hover, .btn-fun.active { background: var(--accent); color: #fff; border-color: var(--accent); }
.controls {
  display: grid; grid-template-columns: 2fr 1fr 1fr 1fr auto; gap: 0.75rem;
  margin-bottom: 1.3rem; font-family: system-ui, -apple-system, sans-serif;
}
@media (max-width: 820px) { .controls { grid-template-columns: 1fr 1fr; } }
input, select {
  padding: 0.56rem 0.72rem; border: 1px solid var(--border); background: var(--paper-card);
  border-radius: 4px; font-size: 0.9rem; color: var(--ink);
}
label.gate-toggle { display: flex; align-items: center; gap: 0.4rem; font-size: 0.84rem; color: var(--ink-muted); cursor: pointer; }
.cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(315px, 1fr)); gap: 1rem; }
.card {
  background: var(--paper-card); border: 1px solid var(--border); border-radius: 6px;
  padding: 1.1rem 1.2rem; display: flex; flex-direction: column; justify-content: space-between;
}
.card h2 { margin: 0; font-size: 1.45rem; }
.card h2 a { color: var(--ink); text-decoration: none; }
.card h2 a:hover { color: var(--accent); }
.meta-row { font-family: system-ui, sans-serif; font-size: 0.78rem; color: var(--ink-muted); margin: 0.25rem 0 0.55rem; }
.pill {
  display: inline-block; padding: 0.12rem 0.5rem; border-radius: 3px; background: var(--tag-bg);
  font-family: system-ui, sans-serif; font-size: 0.73rem; margin: 0.12rem 0.22rem 0.12rem 0; color: var(--ink);
}
.pill.tier-contextual_reclaimed { background: var(--ctx-bg); border: 1px solid var(--ctx-border); }
.pill.tier-gated_slur { background: #f3dede; border: 1px solid #b55454; color: #691919; }
.sig-badge {
  display: inline-flex; align-items: center; gap: 0.38rem; padding: 0.16rem 0.56rem;
  border-radius: 999px; font-family: system-ui, sans-serif; font-size: 0.74rem; font-weight: 700;
  margin: 0.12rem 0.3rem 0.12rem 0; border: 1px solid transparent;
}
.sig-dot { width: 0.55rem; height: 0.55rem; border-radius: 50%; display: inline-block; }
.sig-green { background: #e6f4ea; color: #1b5e20; border-color: #a8dab5; }
.sig-green .sig-dot { background: #2e7d32; }
.sig-amber { background: #fef7e0; color: #7a4f01; border-color: #f6d365; }
.sig-amber .sig-dot { background: #d97706; }
.sig-orange { background: #fff0e5; color: #8c3400; border-color: #f3b07c; }
.sig-orange .sig-dot { background: #ea580c; }
.sig-red { background: #fce8e6; color: #7f1d1d; border-color: #f28b82; }
.sig-red .sig-dot { background: #dc2626; }
.legend-bar {
  display: flex; flex-wrap: wrap; gap: 0.55rem; align-items: center; margin: 0 0 1.25rem;
  padding: 0.6rem 0.85rem; background: var(--paper-card); border: 1px solid var(--border); border-radius: 5px;
  font-family: system-ui, sans-serif; font-size: 0.79rem; color: var(--ink-muted);
}
.traj-flow {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.75rem; margin: 0.85rem 0;
}
.traj-step {
  background: var(--paper-card); border: 1px solid var(--border); border-left: 3px solid var(--ink);
  border-radius: 5px; padding: 0.75rem 0.9rem; position: relative;
}
.traj-era { font-family: system-ui, sans-serif; font-size: 0.75rem; text-transform: uppercase; color: var(--ink-muted); font-weight: 700; }
.traj-status { font-weight: 700; font-size: 0.96rem; margin: 0.15rem 0 0.3rem; }
.harm-box {
  background: #faf5f3; border: 1px solid #dcc7c0; border-left: 4px solid #8f2d1e;
  border-radius: 5px; padding: 1rem 1.25rem; margin: 1rem 0;
}
.entry-head { border-bottom: 2px solid var(--ink); padding-bottom: 1.1rem; margin-bottom: 1.4rem; }
.entry-lemma { font-size: 2.8rem; margin: 0; line-height: 1.12; }
.entry-rom { font-size: 1.15rem; color: var(--ink-muted); font-style: italic; }
.lead-box { background: var(--paper-card); border-left: 4px solid var(--accent); padding: 1rem 1.35rem; margin: 1.2rem 0 1.8rem; }
.lead-one { font-weight: 700; font-size: 1.14rem; margin: 0 0 0.6rem; }
.banner-ctx {
  background: var(--ctx-bg); border: 1px solid var(--ctx-border); padding: 0.9rem 1.15rem; border-radius: 5px;
  margin-bottom: 1.4rem; font-family: system-ui, sans-serif; font-size: 0.9rem;
}
.gate-overlay { background: var(--gate-bg); color: var(--gate-ink); padding: 2rem; border-radius: 6px; margin: 1.5rem 0; }
.gate-overlay a { color: #f3b5a8; }
.gate-btn {
  margin-top: 1rem; padding: 0.6rem 1.1rem; background: #c24936; color: #fff; border: none;
  border-radius: 4px; font-weight: 600; cursor: pointer; font-size: 0.92rem;
}
.survival-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 0.9rem; margin: 1rem 0; }
.surv-card { border-radius: 6px; padding: 1rem 1.1rem; border: 1px solid var(--border); background: var(--paper-card); }
.surv-ok { border-top: 4px solid #2e6f40; }
.surv-bad { border-top: 4px solid #b32d2e; }
.surv-swerve { border-top: 4px solid #b7791f; }
.surv-card h4 { margin: 0 0 0.45rem; font-family: system-ui, sans-serif; font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.04em; }
.ladder { display: flex; flex-direction: column; gap: 0.45rem; margin: 0.9rem 0; }
.rung {
  display: flex; align-items: baseline; gap: 0.8rem; padding: 0.5rem 0.85rem;
  background: var(--paper-card); border: 1px solid var(--border); border-radius: 4px;
}
.rung-num { font-family: system-ui, sans-serif; font-weight: 700; font-size: 0.76rem; padding: 0.1rem 0.45rem; border-radius: 3px; background: var(--tag-bg); white-space: nowrap; }
.rung-4 .rung-num, .rung-5 .rung-num { background: #f3dede; color: #7a1c1c; }
.specimen-box {
  max-width: 620px; margin: 1.5rem auto; padding: 1.8rem 2rem; background: #fffdf7;
  border: 3px double var(--ink); box-shadow: 0 8px 28px rgba(0,0,0,0.07);
}
.specimen-colophon {
  margin-top: 1.2rem; padding-top: 0.6rem; border-top: 1px solid var(--border);
  font-family: system-ui, sans-serif; font-size: 0.74rem; color: var(--ink-muted); display: flex; justify-content: space-between;
}
section.block { margin: 2rem 0; }
section.block h3 {
  font-family: system-ui, sans-serif; text-transform: uppercase; letter-spacing: 0.06em;
  font-size: 0.83rem; color: var(--ink-muted); border-bottom: 1px solid var(--border); padding-bottom: 0.35rem;
}
ol.senses { padding-left: 1.3rem; }
ol.senses li { margin-bottom: 1.15rem; }
.ex-box { margin: 0.45rem 0 0.45rem 0.8rem; padding-left: 0.8rem; border-left: 2px solid var(--border); font-size: 0.96rem; }
.ex-tone { font-family: system-ui, sans-serif; font-size: 0.8rem; color: var(--ink-muted); }
table.dl { width: 100%; border-collapse: collapse; font-family: system-ui, sans-serif; font-size: 0.88rem; margin: 1.2rem 0; }
table.dl th, table.dl td { border-bottom: 1px solid var(--border); padding: 0.6rem 0.55rem; text-align: left; vertical-align: top; }
table.dl th { font-weight: 700; border-bottom: 2px solid var(--ink); }
footer.prov {
  margin-top: 3rem; padding-top: 1rem; border-top: 1px solid var(--border);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.77rem; color: var(--ink-muted);
}
"""


def _esc(val: Any) -> str:
    return html.escape(str(val or ""))


def _hlabel(slug: str) -> str:
    return HUMAN_LABELS.get(slug, slug.replace("_", " ").title())


def _signal_info(entry: dict[str, Any]) -> tuple[str, str]:
    """Return (css_class, human_label) for the 4-band visual hazard indicator."""
    tier = entry["safety"]["access_tier"]
    score = int(entry["classification"]["taboo_score"])
    if tier == "gated_slur":
        return ("sig-red", "Targeted Slur (Gated)")
    if tier == "contextual_reclaimed":
        return ("sig-orange", "Speaker-Gated / Reclaimed")
    if score >= 3:
        return ("sig-amber", "High-Voltage Profanity")
    return ("sig-green", "Casual Vernacular")


def _render_signal_badge(entry: dict[str, Any]) -> str:
    cls_name, label = _signal_info(entry)
    return f'<span class="sig-badge {cls_name}"><span class="sig-dot"></span>{_esc(label)}</span>'


def _render_trajectory(entry: dict[str, Any]) -> str:
    traj = entry.get("status_trajectory")
    if not isinstance(traj, dict):
        return ""
    dir_label = _hlabel(traj.get("direction", ""))
    steps_html = []
    for idx, st in enumerate(traj.get("stages") or [], 1):
        steps_html.append(
            f"""<div class="traj-step">
              <div class="traj-era">Stage {idx} · {_esc(st['era'])}</div>
              <div class="traj-status">{_esc(st['status'])}</div>
              <div style="font-size:0.89rem">{_esc(st['note'])}</div>
            </div>"""
        )
    return f"""
    <section class="block">
      <h3>Historical Mutation Trajectory · <span class="pill">{_esc(dir_label)}</span></h3>
      <p style="margin:0.4rem 0 0.8rem"><strong>Arc:</strong> {_esc(traj.get('summary', ''))}</p>
      <div class="traj-flow">{''.join(steps_html)}</div>
    </section>"""


def _render_harm_block(entry: dict[str, Any]) -> str:
    hm = entry.get("harm_and_marginalization")
    if not isinstance(hm, dict):
        return ""
    return f"""
    <section class="block">
      <h3>Mechanics of Targeting, Insult &amp; Marginalization</h3>
      <div class="harm-box">
        <p style="margin:0 0 0.65rem"><strong>Linguistic Mechanism of Harm:</strong> {_esc(hm['mechanism_of_harm'])}</p>
        <p style="margin:0 0 0.65rem"><strong>Historical &amp; Institutional Subordination:</strong> {_esc(hm['historical_and_institutional_use'])}</p>
        <p style="margin:0"><strong>Contemporary Manifestations:</strong> {_esc(hm['contemporary_manifestations'])}</p>
      </div>
    </section>"""


def _inline_md(text: str) -> str:
    """Render inline `code`, **bold**, *italic*, and [links](href) safely."""
    escaped = _esc(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', escaped)
    return escaped


def _paras(text: str) -> str:
    chunks = [p.strip() for p in (text or "").split("\n\n") if p.strip()]
    return "\n".join(f"<p>{_esc(p)}</p>" for p in chunks)


def _layout(title: str, body_html: str, *, root_prefix: str = "", meta_desc: str = "") -> str:
    desc = meta_desc or "Vulgar Tongue — A Multilingual Public-Domain (CC0-1.0) Dictionary of Slang, Obscenities, Vulgarities & Taboo Speech."
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_esc(title)}</title>
  <meta name="description" content="{_esc(desc)}">
  <link rel="stylesheet" href="{root_prefix}assets/style.css">
</head>
<body>
  <header class="topbar">
    <a class="brand" href="{root_prefix}index.html">Vulgar Tongue <span>CC0-1.0 Multilingual Commons</span></a>
    <nav>
      <a href="{root_prefix}index.html">Atlas &amp; Dictionary</a>
      <a href="{root_prefix}survival.html">Street Survival Guide</a>
      <a href="{root_prefix}methodology.html">Methodology</a>
      <a href="{root_prefix}editorial/why-we-document-slurs.html">Editorial Note</a>
      <a href="{root_prefix}downloads.html">Researcher Corpus</a>
    </nav>
  </header>
  <main>
{body_html}
  </main>
</body>
</html>
"""


def _render_field_guide(entry: dict[str, Any]) -> str:
    fg = entry.get("field_guide")
    if not isinstance(fg, dict):
        return ""
    swerve_card = ""
    if fg.get("emergency_swerve"):
        swerve_card = f"""
        <div class="surv-card surv-swerve">
          <h4>Mid-Syllable Grandma Bailout</h4>
          <p style="margin:0;font-size:0.95rem">{_esc(fg['emergency_swerve'])}</p>
        </div>"""
    return f"""
    <section class="block">
      <h3>Street Survival Guide (How Not to Get Your Teeth Knocked Out)</h3>
      <div class="survival-grid">
        <div class="surv-card surv-ok">
          <h4>Green Lights — How to Pull It Off</h4>
          <p style="margin:0;font-size:0.95rem">{_esc(fg['how_to_pull_it_off'])}</p>
        </div>
        <div class="surv-card surv-bad">
          <h4>Red Zones — Fastest Way to Get Punched</h4>
          <p style="margin:0;font-size:0.95rem">{_esc(fg['how_to_get_punched'])}</p>
        </div>
        {swerve_card}
      </div>
    </section>"""


def _render_escalation_ladder(entry: dict[str, Any]) -> str:
    ladder = entry.get("escalation_ladder") or []
    if not ladder:
        return ""
    rows = []
    for item in ladder:
        rnum = int(item.get("rung", 1))
        rom = f" <em>({_esc(item['romanization'])})</em>" if item.get("romanization") else ""
        rows.append(
            f'<div class="rung rung-{rnum}"><span class="rung-num">Rung {rnum}/5</span>'
            f'<div><strong>{_esc(item["expression"])}</strong>{rom} — {_esc(item["vibe"])}</div></div>'
        )
    return f"""
    <section class="block">
      <h3>The Escalation Thermometer</h3>
      <div class="ladder">{''.join(rows)}</div>
    </section>"""


def _render_specimen_card(entry: dict[str, Any], typ: dict[str, Any]) -> str:
    if entry["safety"]["access_tier"] != "open":
        return ""
    head = entry["headword"]
    prons = entry["grammar_and_pronunciation"].get("pronunciations") or []
    ipa = prons[0]["ipa"] if prons else ""
    say = prons[0]["say_it"] if prons else ""
    fg = entry.get("field_guide") or {}
    swerve = f"<p style='margin:0.4rem 0;font-size:0.9rem'><strong>Grandma Bailout:</strong> {_esc(fg.get('emergency_swerve'))}</p>" if fg.get("emergency_swerve") else ""
    return f"""
    <div style="margin:0 0 1rem;font-family:system-ui,sans-serif">
      <button class="btn-fun" type="button" onclick="const el=document.getElementById('specCard'); el.hidden=!el.hidden;">
        Toggle Broadside Specimen Card (Share / Screenshot View)
      </button>
    </div>
    <div id="specCard" class="specimen-box" hidden>
      <div class="meta-row" style="margin:0">{_esc(typ['variety_name'])} · <code>{_esc(head['bcp47'])}</code> · <code>{_esc(ipa)}</code> (“{_esc(say)}”)</div>
      <h2 style="font-size:2.3rem;margin:0.2rem 0">{_esc(head['lemma'])}</h2>
      <p style="font-style:italic;margin:0.2rem 0 0.8rem;color:var(--ink-muted)">lit. “{_esc(head['literal_gloss'])}”</p>
      <p style="font-weight:700;margin:0 0 0.8rem">{_esc(entry['upfront']['one_liner'])}</p>
      <p style="margin:0.4rem 0;font-size:0.9rem"><strong>How to Pull It Off:</strong> {_esc(fg.get('how_to_pull_it_off', ''))}</p>
      <p style="margin:0.4rem 0;font-size:0.9rem"><strong>How to Get Punched:</strong> {_esc(fg.get('how_to_get_punched', ''))}</p>
      {swerve}
      <div class="specimen-colophon">
        <span>Vulgar Tongue · Clean-Room Multilingual Commons</span>
        <span>CC0-1.0 Public Domain</span>
      </div>
    </div>"""


def _render_entry_page(
    entry: dict[str, Any],
    typ: dict[str, Any],
    json_rel_href: str,
    id_to_href: dict[str, tuple[str, str]],
    backlinks: list[tuple[str, str, str]],
) -> str:
    head = entry["headword"]
    cls = entry["classification"]
    safety = entry["safety"]
    tier = safety["access_tier"]
    dir_attr = "rtl" if typ.get("direction") == "rtl" else "ltr"

    if tier == "gated_slur":
        meta_desc = f"Gated sociolinguistic reference entry ({typ['variety_name']}) — Vulgar Tongue CC0-1.0."
    else:
        meta_desc = f"{head['lemma']} ({typ['variety_name']}): {entry['upfront']['one_liner']}"

    rom_html = f'<div class="entry-rom">{_esc(head.get("romanization"))}</div>' if head.get("romanization") else ""
    pills = "".join(f'<span class="pill">{_esc(_hlabel(c))}</span>' for c in cls["categories"])
    dom_pills = "".join(f'<span class="pill">{_esc(_hlabel(d))}</span>' for d in cls["taboo_domains"])
    mech_pills = "".join(f'<span class="pill">{_esc(_hlabel(m))}</span>' for m in cls["formation_mechanisms"])

    banner_html = ""
    if tier == "contextual_reclaimed":
        groups = ", ".join(safety.get("targeted_groups") or [])
        banner_html = f"""
        <div class="banner-ctx">
          <strong>Speaker &amp; Context Symmetry Note:</strong> Widely reclaimed inside
          <strong>{_esc(groups)}</strong> communities while retaining sharp derogatory force in hostile outsider speech.
          See <a href="../../editorial/why-we-document-slurs.html">Why We Document Epithets &amp; Reclaimed Terms</a>.
        </div>"""

    senses_items: list[str] = []
    for s in entry["senses"]:
        rtags = " · ".join(_hlabel(t) for t in s.get("register_tags", []))
        exs_html = ""
        for ex in s.get("examples") or []:
            rom_line = f"<div><em>{_esc(ex['romanization'])}</em></div>" if ex.get("romanization") else ""
            gloss_line = f"<div>“{_esc(ex['english_gloss'])}”</div>" if ex.get("english_gloss") else ""
            exs_html += f"""
            <div class="ex-box" dir="{dir_attr}">
              <div><strong>{_esc(ex['text'])}</strong></div>
              {rom_line}
              {gloss_line}
              <div class="ex-tone">{_esc(ex['tone_note'])}</div>
            </div>"""
        senses_items.append(
            f"<li><strong>({_esc(s['pos'])})</strong> <span class='pill'>{_esc(rtags)}</span> {_esc(s['definition'])}{exs_html}</li>"
        )

    expr_html = ""
    if entry.get("expressions_and_innovations"):
        rows = []
        for it in entry["expressions_and_innovations"]:
            lit = f" (lit. “{_esc(it['literal_gloss'])}”)" if it.get("literal_gloss") else ""
            rows.append(
                f"<li><strong>{_esc(it['expression'])}</strong>{lit} <span class='pill'>{_esc(_hlabel(it['kind']))}</span> — {_esc(it['meaning_and_craft'])}</li>"
            )
        expr_html = f"""
        <section class="block">
          <h3>Expressions, Compounds &amp; Verbal Invention</h3>
          <ul>{''.join(rows)}</ul>
        </section>"""

    prons = []
    for pr in entry["grammar_and_pronunciation"]["pronunciations"]:
        pnote = f" — {_esc(pr['prosody_note'])}" if pr.get("prosody_note") else ""
        prons.append(f"<li><strong>{_esc(pr['region'])}:</strong> <code>{_esc(pr['ipa'])}</code> (“{_esc(pr['say_it'])}”){pnote}</li>")

    cousins_html = ""
    if entry.get("cross_linguistic_cousins") or backlinks:
        crows = []
        for c in entry.get("cross_linguistic_cousins") or []:
            crom = f" (<em>{_esc(c['romanization'])}</em>)" if c.get("romanization") else ""
            tid = c.get("target_entry_id")
            if tid and tid in id_to_href:
                rel_u, _ = id_to_href[tid]
                term_disp = f"<a href='../../{_esc(rel_u)}'>{_esc(c['term'])}</a>"
            else:
                term_disp = _esc(c["term"])
            crows.append(
                f"<li><strong>[{_esc(c['bcp47'])}] {term_disp}</strong>{crom} — lit. “{_esc(c['literal_gloss'])}”. {_esc(c['contrast_note'])}</li>"
            )
        back_html = ""
        if backlinks:
            blinks = ", ".join(
                f"<a href='../../{_esc(b_href)}'>{_esc(b_lemma)} (<code>{_esc(b_lang)}</code>)</a>"
                for b_href, b_lemma, b_lang in backlinks
            )
            back_html = f"<p style='font-size:0.9rem;color:var(--ink-muted)'><strong>Follow the Cousin Web — Also compared in:</strong> {blinks}</p>"
        ul_part = f"<ul>{''.join(crows)}</ul>" if crows else ""
        cousins_html = f"""
        <section class="block">
          <h3>Cross-Linguistic Cousins</h3>
          {ul_part}
          {back_html}
        </section>"""

    gen = entry["provenance"]["generation"]
    usage = gen.get("usage") or {}
    audits_summary = ", ".join(f"{a['stage']}={a['verdict']} ({a['model_id']})" for a in entry["provenance"].get("audits", []))

    core_article = f"""
    <div id="entry-content" {"hidden" if tier == "gated_slur" else ""}>
      {banner_html}
      {_render_specimen_card(entry, typ)}
      <div class="entry-head">
        <div class="meta-row">
          {_render_signal_badge(entry)}
          {_esc(typ['variety_name'])} · <code>{_esc(head['bcp47'])}</code> / <code>{_esc(head['iso639_3'])}</code> ·
          {_esc(typ['family'])} ({_esc(typ['branch'])}) · Taboo Score {cls['taboo_score']}/5 · {_esc(_hlabel(cls['vitality']))}
        </div>
        <h1 class="entry-lemma" dir="{dir_attr}">{_esc(head['lemma'])}</h1>
        {rom_html}
        <div class="meta-row">Literal gloss: “{_esc(head['literal_gloss'])}”</div>
        <div>{pills}{dom_pills}{mech_pills}</div>
      </div>

      <div class="lead-box">
        <div class="lead-one">{_esc(entry['upfront']['one_liner'])}</div>
        {_paras(entry['upfront']['plain_english'])}
      </div>

      <section class="block">
        <h3>Living Senses &amp; Register</h3>
        <ol class="senses">{''.join(senses_items)}</ol>
      </section>

      <section class="block">
        <h3>Social Life, Intimacy &amp; Register</h3>
        {_paras(entry['social_life_and_register'])}
      </section>

      {_render_harm_block(entry)}
      {_render_trajectory(entry)}
      {_render_field_guide(entry)}
      {_render_escalation_ladder(entry)}

      <section class="block">
        <h3>Lineage, Etymology &amp; Semantic Shifts</h3>
        <p><strong>Earliest attestation:</strong> {_esc(entry['etymology_and_history']['earliest_attestation'])}</p>
        {_paras(entry['etymology_and_history']['story'])}
      </section>

      {expr_html}

      <section class="block">
        <h3>Grammar &amp; Pronunciation</h3>
        <p><strong>Parts of speech:</strong> {_esc(', '.join(entry['grammar_and_pronunciation']['parts_of_speech']))}</p>
        <p>{_esc(entry['grammar_and_pronunciation']['grammar_notes'])}</p>
        <ul>{''.join(prons)}</ul>
      </section>

      {cousins_html}

      <footer class="prov">
        ID: {_esc(entry['id'])} · Schema v{_esc(entry['schema_version'])} · License: CC0-1.0 ·
        Evidence: {_esc(entry['provenance']['evidence_mode'])} (<a href="../../methodology.html">Methodology v{_esc(entry['provenance']['methodology_version'])}</a>)<br>
        Generator: {_esc(gen['provider'])}/{_esc(gen['model_id'])} (thinking={_esc(gen['thinking_mode'])}, in={usage.get('input_tokens', 0)}, out={usage.get('output_tokens', 0)} tok) ·
        Audits: {_esc(audits_summary)} ·
        <a href="../../{json_rel_href}">Download Raw Entry JSON</a>
      </footer>
    </div>
    """

    gate_box = ""
    if tier == "gated_slur":
        groups = ", ".join(safety.get("targeted_groups") or [])
        axes = ", ".join(_hlabel(a) for a in (safety.get("target_axes") or []))
        gate_box = f"""
        <div id="gate-warning" class="gate-overlay">
          <h2 style="margin-top:0">Content Gate: Severe Group Epithet ({_esc(axes)})</h2>
          <p>This reference entry documents a derogatory slur historically or currently directed against <strong>{_esc(groups)}</strong>.</p>
          <p><em>Vulgar Tongue</em> records group epithets in sober sociolinguistic and historical terms—refusing historical erasure while distinguishing scholarly documentation from casual profanity. Read our full policy: <a href="../../editorial/why-we-document-slurs.html">Why We Document Slurs &amp; Group Epithets</a>.</p>
          <button class="gate-btn" onclick="document.getElementById('entry-content').hidden=false; document.getElementById('gate-warning').hidden=true;">
            Reveal Sober Reference Entry
          </button>
        </div>
        """

    return _layout(f"{head['lemma']} ({typ['variety_name']}) — Vulgar Tongue", gate_box + core_article, root_prefix="../../", meta_desc=meta_desc)


def _simple_markdown_page(md_text: str) -> str:
    """Render Markdown headings, inline bold/code/links, lists, and GitHub-style tables cleanly."""
    lines = md_text.splitlines()
    out: list[str] = ["<article style='max-width:820px'>"]
    in_list = False
    table_rows: list[list[str]] = []

    def flush_list() -> None:
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    def flush_table() -> None:
        nonlocal table_rows
        if not table_rows:
            return
        header = table_rows[0]
        body = [r for r in table_rows[1:] if not all(set(cell.strip()) <= {"-", ":"} for cell in r)]
        th_html = "".join(f"<th>{_inline_md(c.strip())}</th>" for c in header)
        tr_html = "".join(
            "<tr>" + "".join(f"<td>{_inline_md(c.strip())}</td>" for c in row) + "</tr>" for row in body
        )
        out.append(f"<table class='dl'><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table>")
        table_rows = []

    for raw in lines:
        line = raw.rstrip()
        stripped = line.lstrip()
        if stripped.startswith("|") and stripped.endswith("|"):
            flush_list()
            cells = stripped.strip("|").split("|")
            table_rows.append(cells)
            continue
        else:
            flush_table()

        if not stripped:
            flush_list()
            continue
        if stripped.startswith("# "):
            flush_list()
            out.append(f"<h1>{_inline_md(stripped[2:])}</h1>")
        elif stripped.startswith("## "):
            flush_list()
            out.append(f"<h2>{_inline_md(stripped[3:])}</h2>")
        elif stripped.startswith("### "):
            flush_list()
            out.append(f"<h3>{_inline_md(stripped[4:])}</h3>")
        elif stripped.startswith("---"):
            flush_list()
            out.append("<hr style='border:none;border-top:1px solid var(--border);margin:1.8rem 0'>")
        elif re.match(r"^([-*]|\d+\.)\s+", stripped):
            if not in_list:
                out.append("<ul>")
                in_list = True
            item = re.sub(r"^([-*]|\d+\.)\s+", "", stripped, count=1)
            out.append(f"<li>{_inline_md(item)}</li>")
        elif stripped.startswith("> "):
            flush_list()
            out.append(
                f"<blockquote style='border-left:3px solid var(--accent);padding-left:1rem;font-style:italic'>{_inline_md(stripped[2:])}</blockquote>"
            )
        else:
            if in_list:
                out[-1] = out[-1][:-5] + " " + _inline_md(stripped) + "</li>"
            else:
                out.append(f"<p>{_inline_md(stripped)}</p>")

    flush_list()
    flush_table()
    out.append("</article>")
    return "\n".join(out)


def _render_survival_handbook(entries_meta: list[tuple[dict[str, Any], dict[str, Any], str]]) -> str:
    """Standalone 'How Not to Get Punched' & 'Grandma Bailout Wall' cultural handbook."""
    swerve_rows: list[str] = []
    guide_cards: list[str] = []
    for entry, typ, href in entries_meta:
        if entry["safety"]["access_tier"] == "gated_slur":
            continue
        fg = entry.get("field_guide")
        if not isinstance(fg, dict):
            continue
        lemma = entry["headword"]["lemma"]
        bcp = entry["headword"]["bcp47"]
        if fg.get("emergency_swerve"):
            swerve_rows.append(
                f"<tr><td><a href='{_esc(href)}'><strong>{_esc(lemma)}</strong></a> (<code>{_esc(bcp)}</code>)</td>"
                f"<td>{_esc(typ['variety_name'])}</td><td>{_esc(fg['emergency_swerve'])}</td></tr>"
            )
        guide_cards.append(
            f"""<article class="card">
              <div>
                <div class="meta-row">{_esc(typ['variety_name'])} · <code>{_esc(bcp)}</code></div>
                <h2><a href="{_esc(href)}">{_esc(lemma)}</a></h2>
                <p style="font-size:0.9rem;margin:0.5rem 0"><strong style="color:#2e6f40">Pull It Off:</strong> {_esc(fg['how_to_pull_it_off'])}</p>
                <p style="font-size:0.9rem;margin:0.5rem 0"><strong style="color:#b32d2e">Get Punched:</strong> {_esc(fg['how_to_get_punched'])}</p>
              </div>
            </article>"""
        )

    return f"""
    <section class="hero">
      <h1>How Not to Get Punched Across Languages.</h1>
      <p>Standard dictionaries define taboo words and leave you to discover the blast radius on your own. Here is the field manual: how native speakers turn filth into affection, what starts an instant brawl, and the exact syllable where people pull the emergency handbrake when Grandma walks into the kitchen.</p>
    </section>

    <section class="block">
      <h3>The Global Grandma Bailout Wall (Mid-Syllable Emergency Swerves)</h3>
      <table class="dl">
        <thead><tr><th>Headword</th><th>Language / Variety</th><th>Emergency Mid-Syllable Detour</th></tr></thead>
        <tbody>{''.join(swerve_rows)}</tbody>
      </table>
    </section>

    <section class="block">
      <h3>Street Survival Cards</h3>
      <div class="cards">{''.join(guide_cards)}</div>
    </section>
    """


def build_site(site_dir: Path | None = None) -> dict[str, Any]:
    root = project_root()
    out = site_dir or (root / "dist" / "site")
    if out.exists():
        shutil.rmtree(out)
    (out / "assets").mkdir(parents=True, exist_ok=True)
    (out / "editorial").mkdir(parents=True, exist_ok=True)
    (out / "api" / "entries").mkdir(parents=True, exist_ok=True)

    datapackage = export_corpus(root / "dist" / "corpus")
    shutil.copytree(root / "dist" / "corpus", out / "corpus")
    (out / "assets" / "style.css").write_text(SITE_CSS.strip() + "\n", encoding="utf-8")

    langs = load_languages()
    loaded_entries: list[tuple[dict[str, Any], dict[str, Any], str, str]] = []
    id_to_href: dict[str, tuple[str, str]] = {}
    term_lookup: dict[tuple[str, str], str] = {}

    for p in iter_canonical_entry_paths(root):
        entry = json.loads(p.read_text(encoding="utf-8"))
        bcp47 = entry["headword"]["bcp47"]
        typ = resolve_language_typology(bcp47, langs) or {
            "display_name": bcp47,
            "variety_name": bcp47,
            "family": "Unknown",
            "branch": "Unknown",
            "direction": "ltr",
        }
        lang_dir, slug = slugify_entry_id(entry["id"])
        rel_html = f"entry/{lang_dir}/{slug}.html"
        rel_json = f"api/entries/{lang_dir}_{slug}.json"
        loaded_entries.append((entry, typ, rel_html, rel_json))
        id_to_href[entry["id"]] = (rel_html, entry["headword"]["lemma"])
        term_lookup[(bcp47.split("-")[0], entry["headword"]["lemma"].lower())] = entry["id"]

    # Build bidirectional Cousin Web backlinks (including root_lemma_id splits like nigger <-> nigga)
    backlinks_map: dict[str, list[tuple[str, str, str]]] = {e["id"]: [] for e, _, _, _ in loaded_entries}
    for entry, _, src_href, _ in loaded_entries:
        root_id = entry["headword"].get("root_lemma_id")
        if root_id and root_id in id_to_href and root_id != entry["id"]:
            r_href, r_lemma = id_to_href[root_id]
            r_lang = root_id.split(":", 1)[0]
            tup_fwd = (r_href, r_lemma, r_lang)
            if tup_fwd not in backlinks_map[entry["id"]]:
                backlinks_map[entry["id"]].append(tup_fwd)
            tup_rev = (src_href, entry["headword"]["lemma"], entry["headword"]["bcp47"])
            if tup_rev not in backlinks_map[root_id]:
                backlinks_map[root_id].append(tup_rev)
        if entry["safety"]["access_tier"] == "gated_slur":
            continue
        for c in entry.get("cross_linguistic_cousins") or []:
            tid = c.get("target_entry_id")
            if not tid:
                tid = term_lookup.get((c["bcp47"].split("-")[0], c["term"].lower()))
                if tid:
                    c["target_entry_id"] = tid
            if tid and tid in backlinks_map and tid != entry["id"]:
                tup = (src_href, entry["headword"]["lemma"], entry["headword"]["bcp47"])
                if tup not in backlinks_map[tid]:
                    backlinks_map[tid].append(tup)

    index_cards: list[dict[str, Any]] = []
    survival_list: list[tuple[dict[str, Any], dict[str, Any], str]] = []

    for entry, typ, rel_html, rel_json in loaded_entries:
        html_dest = out / rel_html
        html_dest.parent.mkdir(parents=True, exist_ok=True)
        (out / rel_json).write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        html_dest.write_text(
            _render_entry_page(entry, typ, rel_json, id_to_href, backlinks_map.get(entry["id"], [])),
            encoding="utf-8",
        )
        survival_list.append((entry, typ, rel_html))

        tier = entry["safety"]["access_tier"]
        bcp47 = entry["headword"]["bcp47"]
        sig_cls, sig_label = _signal_info(entry)
        index_cards.append(
            {
                "id": entry["id"],
                "raw_lemma": entry["headword"]["lemma"],
                "romanization": entry["headword"].get("romanization") or "",
                "bcp47": bcp47,
                "language": typ["display_name"],
                "variety": typ["variety_name"],
                "tier": tier,
                "tier_label": _hlabel(tier),
                "sig_cls": sig_cls,
                "sig_label": sig_label,
                "traj_dir": entry["status_trajectory"]["direction"],
                "traj_label": _hlabel(entry["status_trajectory"]["direction"]),
                "categories": entry["classification"]["categories"],
                "category_labels": [_hlabel(c) for c in entry["classification"]["categories"]],
                "taboo_domains": entry["classification"]["taboo_domains"],
                "domain_labels": [_hlabel(d) for d in entry["classification"]["taboo_domains"]],
                "mechanisms": entry["classification"]["formation_mechanisms"],
                "polarity": entry["classification"]["polarity_profile"],
                "register_tags": sorted({t for s in entry.get("senses", []) for t in s.get("register_tags", [])}),
                "has_swerve": bool((entry.get("field_guide") or {}).get("emergency_swerve")),
                "taboo_score": entry["classification"]["taboo_score"],
                "one_liner": entry["upfront"]["one_liner"],
                "href": rel_html,
            }
        )

    # Standalone Street Survival Handbook page
    (out / "survival.html").write_text(
        _layout("Street Survival Guide & Grandma Bailouts — Vulgar Tongue", _render_survival_handbook(survival_list)),
        encoding="utf-8",
    )

    cards_json = json.dumps(index_cards, ensure_ascii=False)
    labels_json = json.dumps(HUMAN_LABELS, ensure_ascii=False)
    index_body = f"""
    <section class="hero">
      <h1>The Unvarnished Half of Human Speech.</h1>
      <p>A multilingual, clean-room <strong>CC0-1.0 Public Domain</strong> atlas of vulgarities, obscenities, street slang, liturgical oaths, kinship flips, reclaimed words, and soberly gated historical epithets.</p>
      <p style="font-size:0.94rem"><em>“There are no bad words. Bad thoughts. Bad intentions. And wooooords.”</em> — George Carlin · <a href="survival.html">Read “How Not to Get Punched” Field Manual</a> · <a href="downloads.html">Download JSONL / CSV Corpus</a></p>
    </section>

    <section style="margin-bottom:1.4rem">
      <div class="meta-row" style="text-transform:uppercase;letter-spacing:0.06em;font-weight:700">Swearing Engines of the World — Cultural Folios</div>
      <div class="folios">
        <div class="folio-card" data-folio="kinship">
          <h3>The Great Kinship &amp; Anatomy Flip</h3>
          <p>How insults built on sisters, cuckold horns, and anatomy melt into the warmest bear-hug greetings between lifelong friends.</p>
        </div>
        <div class="folio-card" data-folio="sacred">
          <h3>Raiding the Sacristy</h3>
          <p>When bedrooms fail to shock, speakers walk up the church aisle and hurl tabernacles, chalices, and Hosts at stubbed toes.</p>
        </div>
        <div class="folio-card" data-folio="doom">
          <h3>Cosmic Doom &amp; Finality</h3>
          <p>Words built for collapsed ceilings, missed last trains, and sunsets too huge for polite adjectives.</p>
        </div>
        <div class="folio-card" data-folio="reclaimed">
          <h3>Linguistic Judo &amp; Chameleons</h3>
          <p>Words that mutated across centuries: medieval slurs bleached into grandma-safe banter, or sneers reclaimed as pride.</p>
        </div>
      </div>
    </section>

    <div class="legend-bar">
      <strong>Traffic-Light Signal Guide:</strong>
      <span class="sig-badge sig-green"><span class="sig-dot"></span>Casual Vernacular</span>
      <span class="sig-badge sig-amber"><span class="sig-dot"></span>High-Voltage Profanity (Context/Intimacy)</span>
      <span class="sig-badge sig-orange"><span class="sig-dot"></span>Speaker-Gated / Reclaimed</span>
      <span class="sig-badge sig-red"><span class="sig-dot"></span>Targeted Slur (Click-Through Gated)</span>
    </div>

    <div class="fun-bar">
      <button class="btn-fun" type="button" id="rollWordBtn">Deal a Random Word</button>
      <span style="font-size:0.82rem;color:var(--ink-muted);margin-left:0.3rem">Filter by Moment:</span>
      <button class="btn-fun sit-btn active" type="button" data-sit="all">All</button>
      <button class="btn-fun sit-btn" type="button" data-sit="love">Bear-Hug &amp; Best Mates</button>
      <button class="btn-fun sit-btn" type="button" data-sit="toe">Stubbed Toe / Disaster</button>
      <button class="btn-fun sit-btn" type="button" data-sit="swerve">Grandma Walked In</button>
    </div>

    <div class="controls">
      <input id="q" type="search" placeholder="Search headword, romanization, meaning, or mechanism…" aria-label="Search">
      <select id="langFilter"><option value="">All Languages</option></select>
      <select id="catFilter"><option value="">All Categories</option></select>
      <select id="domFilter"><option value="">All Taboo Domains</option></select>
      <label class="gate-toggle"><input id="showGated" type="checkbox"> Include gated slurs</label>
    </div>

    <div id="statsBar" class="meta-row" style="margin-bottom:1rem"></div>
    <div id="cardsGrid" class="cards"></div>

    <script>
    const ENTRIES = {cards_json};
    const LABELS = {labels_json};
    const qEl = document.getElementById('q');
    const langEl = document.getElementById('langFilter');
    const catEl = document.getElementById('catFilter');
    const domEl = document.getElementById('domFilter');
    const gateEl = document.getElementById('showGated');
    const grid = document.getElementById('cardsGrid');
    const stats = document.getElementById('statsBar');

    function uniq(arr) {{ return [...new Set(arr)].sort(); }}
    uniq(ENTRIES.map(e => e.language)).forEach(l => langEl.add(new Option(l, l)));
    uniq(ENTRIES.flatMap(e => e.categories)).forEach(c => catEl.add(new Option(LABELS[c] || c, c)));
    uniq(ENTRIES.flatMap(e => e.taboo_domains)).forEach(d => domEl.add(new Option(LABELS[d] || d, d)));

    function esc(s) {{
      const d = document.createElement('div'); d.textContent = s || ''; return d.innerHTML;
    }}

    let activeSit = 'all';
    let activeFolio = '';

    document.querySelectorAll('.sit-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        activeSit = btn.dataset.sit;
        activeFolio = '';
        document.querySelectorAll('.sit-btn').forEach(b => b.classList.toggle('active', b === btn));
        document.querySelectorAll('.folio-card').forEach(f => f.classList.remove('active'));
        render();
      }});
    }});

    document.querySelectorAll('.folio-card').forEach(card => {{
      card.addEventListener('click', () => {{
        const f = card.dataset.folio;
        activeFolio = (activeFolio === f) ? '' : f;
        document.querySelectorAll('.folio-card').forEach(c => c.classList.toggle('active', c.dataset.folio === activeFolio));
        render();
      }});
    }});

    document.getElementById('rollWordBtn').addEventListener('click', () => {{
      const openPool = ENTRIES.filter(e => e.tier === 'open');
      if (openPool.length) {{
        const pick = openPool[Math.floor(Math.random() * openPool.length)];
        window.location.href = pick.href;
      }}
    }});

    const POLARITY_LABELS = {{
      bipolar_intimacy_dependent: 'Brawl ↔ Bear Hug',
      bipolar_context_dependent: 'Doom ↔ Awe',
      playful_or_mild: 'Playful / Mild',
      bleached_intensifier: 'Pure Rocket Fuel',
      in_group_reclaimed_asymmetric: 'Insider Pride / Out-Group Sting',
      strictly_pejorative: 'Strictly Hostile'
    }};

    function render() {{
      const q = qEl.value.trim().toLowerCase();
      const lang = langEl.value;
      const cat = catEl.value;
      const dom = domEl.value;
      const incGated = gateEl.checked;

      const filtered = ENTRIES.filter(e => {{
        if (!incGated && e.tier === 'gated_slur') return false;
        if (lang && e.language !== lang) return false;
        if (cat && !e.categories.includes(cat)) return false;
        if (dom && !e.taboo_domains.includes(dom)) return false;
        if (activeSit === 'love' && !(e.register_tags.includes('warm_affectionate') || e.register_tags.includes('solidarity_banter'))) return false;
        if (activeSit === 'toe' && !e.register_tags.includes('exclamatory_awe_or_pain')) return false;
        if (activeSit === 'swerve' && !e.has_swerve) return false;
        if (activeFolio === 'kinship' && e.polarity !== 'bipolar_intimacy_dependent') return false;
        if (activeFolio === 'sacred' && !e.taboo_domains.includes('sacred_and_liturgical')) return false;
        if (activeFolio === 'doom' && !(e.polarity === 'bipolar_context_dependent' || e.register_tags.includes('exclamatory_awe_or_pain'))) return false;
        if (activeFolio === 'reclaimed' && !['slur_to_reclaimed', 'slur_to_bleached_neutral', 'contested_split'].includes(e.traj_dir)) return false;
        if (q) {{
          const hay = [e.raw_lemma, e.romanization, e.variety, e.one_liner, ...e.category_labels, ...e.mechanisms].join(' ').toLowerCase();
          if (!hay.includes(q)) return false;
        }}
        return true;
      }});

      stats.textContent = `Showing ${{filtered.length}} of ${{ENTRIES.length}} canonical entries (${{incGated ? 'all 3 tiers visible' : 'gated slurs hidden by default'}}).`;
      grid.innerHTML = filtered.map(e => {{
        const rom = e.romanization ? `<div class="meta-row"><em>${{esc(e.romanization)}}</em></div>` : '';
        const pills = e.category_labels.slice(0, 2).map(c => `<span class="pill">${{esc(c)}}</span>`).join('');
        const polBadge = POLARITY_LABELS[e.polarity] ? `<span class="pill">${{esc(POLARITY_LABELS[e.polarity])}}</span>` : '';
        const sigBadge = `<span class="sig-badge ${{esc(e.sig_cls)}}"><span class="sig-dot"></span>${{esc(e.sig_label)}}</span>`;
        const trajBadge = `<span class="pill">${{esc(e.traj_label)}}</span>`;
        return `<article class="card">
          <div>
            <div class="meta-row">${{sigBadge}} ${{esc(e.variety)}} · <code>${{esc(e.bcp47)}}</code></div>
            <h2><a href="${{esc(e.href)}}">${{esc(e.raw_lemma)}}</a></h2>
            ${{rom}}
            <p style="font-size:0.95rem;margin:0.6rem 0">${{esc(e.one_liner)}}</p>
          </div>
          <div>${{trajBadge}}${{polBadge}}${{pills}}</div>
        </article>`;
      }}).join('');
    }}

    [qEl, langEl, catEl, domEl, gateEl].forEach(el => el.addEventListener('input', render));
    render();
    </script>
    """
    (out / "index.html").write_text(_layout("Vulgar Tongue — Multilingual Public-Domain Dictionary", index_body), encoding="utf-8")

    meth_md = (root / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
    (out / "methodology.html").write_text(
        _layout("Methodology & Provenance — Vulgar Tongue", _simple_markdown_page(meth_md)), encoding="utf-8"
    )
    slur_md = (root / "docs" / "EDITORIAL_SLURS_NOTE.md").read_text(encoding="utf-8")
    (out / "editorial" / "why-we-document-slurs.html").write_text(
        _layout("Why We Document Slurs & Group Epithets — Vulgar Tongue", _simple_markdown_page(slur_md), root_prefix="../"),
        encoding="utf-8",
    )

    dl_rows = []
    for res in datapackage["resources"]:
        dl_rows.append(
            f"<tr><td><a href='corpus/{_esc(res['path'])}'><code>{_esc(res['path'])}</code></a></td>"
            f"<td>{_esc(res['mediatype'])}</td><td>{res['records']}</td>"
            f"<td>{res['bytes']:,} B</td><td><code>{res['sha256'][:16]}…</code></td></tr>"
        )
    dl_body = f"""
    <article style="max-width:880px">
      <h1>Researcher Corpus Downloads (CC0-1.0)</h1>
      <p>Every entry in <em>Vulgar Tongue</em> is dedicated unconditionally to the public domain (<code>CC0-1.0</code>) with full typological joining, linguistic formation tags, three-tier safety segregation, and model/token provenance.</p>
      <p>Machine-readable Frictionless descriptor: <a href="corpus/datapackage.json"><code>corpus/datapackage.json</code></a> · Schema: <code>schemas/entry.schema.json</code> (v2.1.0)</p>
      <table class="dl">
        <thead><tr><th>File</th><th>Format</th><th>Records</th><th>Size</th><th>SHA-256</th></tr></thead>
        <tbody>{''.join(dl_rows)}</tbody>
      </table>
      <h3>Quick Load Examples (DuckDB SQL)</h3>
      <pre style="background:var(--paper-card);border:1px solid var(--border);padding:1rem;overflow-x:auto"><code>SELECT bcp47, language_family, access_tier, count(*)
FROM 'vulgar-tongue-metadata.csv'
GROUP BY ALL ORDER BY 4 DESC;</code></pre>
    </article>
    """
    (out / "downloads.html").write_text(_layout("Researcher Corpus Downloads — Vulgar Tongue", dl_body), encoding="utf-8")
    return {"site_dir": str(out), "entries_built": len(index_cards), "datapackage": datapackage}
