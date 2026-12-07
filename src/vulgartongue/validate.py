"""Pure-Python deterministic schema, linguistic, anti-cliché prose-hygiene, and tier-segregation validator."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .paths import TIER_TO_DIR, load_languages, project_root, resolve_language_typology

AI_TELL_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("delve", re.compile(r"\bdelv(?:e|es|ed|ing)\b", re.IGNORECASE)),
    ("tapestry", re.compile(r"\btapestr(?:y|ies)\b", re.IGNORECASE)),
    ("testament_to", re.compile(r"\btestament to\b", re.IGNORECASE)),
    ("multifaceted", re.compile(r"\bmultifaceted\b", re.IGNORECASE)),
    ("intricate_interplay", re.compile(r"\bintricate interplay\b", re.IGNORECASE)),
    ("swiss_army", re.compile(r"\bswiss[- ]army\b", re.IGNORECASE)),
    ("underscore_verb", re.compile(r"\bunderscor(?:es|ing)\b", re.IGNORECASE)),
    (
        "anonymous_authority",
        re.compile(r"\b(?:scholars|linguists|etymologists)\s+(?:generally\s+|often\s+)?(?:note|link|trace)\b", re.IGNORECASE),
    ),
    (
        "generic_sociology",
        re.compile(r"\bacross\s+(?:ages|generations),\s*classes,\s*and\s*genders\b", re.IGNORECASE),
    ),
    (
        "moralizing_tail",
        re.compile(r"\ba pattern (?:common to|shared with) many\b", re.IGNORECASE),
    ),
    (
        "ui_self_reference",
        re.compile(r"\bdocumented here under gated\b", re.IGNORECASE),
    ),
    (
        "up_to_eleven",
        re.compile(r"\b(?:dial(?:s|ed|ing)?|turn(?:s|ed|ing)?)\b[^.]{0,40}\bup to eleven\b", re.IGNORECASE),
    ),
]

BOWDLER_RE = re.compile(r"(\*+|—+|[a-zA-Z]-[a-zA-Z]-)")


def _load_schema() -> dict[str, Any]:
    path = project_root() / "schemas" / "entry.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _check_json_node(value: Any, node: dict[str, Any], defs: dict[str, Any], loc: str, errors: list[str]) -> None:
    if "$ref" in node:
        ref = node["$ref"]
        if ref.startswith("#/$defs/"):
            def_name = ref.split("/")[-1]
            _check_json_node(value, defs[def_name], defs, loc, errors)
            return

    expected_type = node.get("type")
    if expected_type is not None:
        allowed_types = expected_type if isinstance(expected_type, list) else [expected_type]
        matched = False
        for t in allowed_types:
            if t == "null" and value is None:
                matched = True
            elif t == "string" and isinstance(value, str):
                matched = True
            elif t == "integer" and isinstance(value, int) and not isinstance(value, bool):
                matched = True
            elif t == "number" and isinstance(value, (int, float)) and not isinstance(value, bool):
                matched = True
            elif t == "boolean" and isinstance(value, bool):
                matched = True
            elif t == "array" and isinstance(value, list):
                matched = True
            elif t == "object" and isinstance(value, dict):
                matched = True
        if not matched:
            errors.append(f"{loc}: expected type {allowed_types}, got {type(value).__name__}")
            return

    if value is None:
        return

    if "const" in node and value != node["const"]:
        errors.append(f"{loc}: expected const {node['const']!r}, got {value!r}")

    if "enum" in node and value not in node["enum"]:
        errors.append(f"{loc}: {value!r} not in allowed enum {node['enum']}")

    if isinstance(value, str):
        if "minLength" in node and len(value) < node["minLength"]:
            errors.append(f"{loc}: string shorter than minLength={node['minLength']}")
        if "pattern" in node and not re.search(node["pattern"], value):
            errors.append(f"{loc}: {value!r} does not match pattern {node['pattern']!r}")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in node and value < node["minimum"]:
            errors.append(f"{loc}: {value} < minimum {node['minimum']}")
        if "maximum" in node and value > node["maximum"]:
            errors.append(f"{loc}: {value} > maximum {node['maximum']}")

    if isinstance(value, list):
        if "minItems" in node and len(value) < node["minItems"]:
            errors.append(f"{loc}: array length {len(value)} < minItems={node['minItems']}")
        if "maxItems" in node and len(value) > node["maxItems"]:
            errors.append(f"{loc}: array length {len(value)} > maxItems={node['maxItems']}")
        if node.get("uniqueItems"):
            seen: list[Any] = []
            for item in value:
                if item in seen:
                    errors.append(f"{loc}: duplicate item {item!r} violates uniqueItems")
                    break
                seen.append(item)
        if "items" in node:
            for idx, item in enumerate(value):
                _check_json_node(item, node["items"], defs, f"{loc}[{idx}]", errors)

    if isinstance(value, dict):
        for req in node.get("required", []):
            if req not in value:
                errors.append(f"{loc}: missing required key {req!r}")
        props = node.get("properties", {})
        addl = node.get("additionalProperties", True)
        for k, v in value.items():
            subloc = f"{loc}.{k}" if loc else k
            if k in props:
                _check_json_node(v, props[k], defs, subloc, errors)
            elif addl is False:
                errors.append(f"{loc}: unexpected property {k!r}")
            elif isinstance(addl, dict):
                _check_json_node(v, addl, defs, subloc, errors)


def _iter_prose_strings(entry: dict[str, Any]) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    upfront = entry.get("upfront", {})
    for k in ("one_liner", "plain_english"):
        if isinstance(upfront.get(k), str):
            out.append((f"upfront.{k}", upfront[k]))
    if isinstance(entry.get("social_life_and_register"), str):
        out.append(("social_life_and_register", entry["social_life_and_register"]))
    etym = entry.get("etymology_and_history", {})
    if isinstance(etym.get("story"), str):
        out.append(("etymology_and_history.story", etym["story"]))
    for idx, v in enumerate(entry.get("headword", {}).get("orthographic_variants", [])):
        if isinstance(v.get("note"), str):
            out.append((f"headword.orthographic_variants[{idx}].note", v["note"]))
    for idx, s in enumerate(entry.get("senses", [])):
        if isinstance(s.get("definition"), str):
            out.append((f"senses[{idx}].definition", s["definition"]))
    for idx, item in enumerate(entry.get("expressions_and_innovations", [])):
        if isinstance(item.get("meaning_and_craft"), str):
            out.append((f"expressions_and_innovations[{idx}].meaning_and_craft", item["meaning_and_craft"]))
    fg = entry.get("field_guide")
    if isinstance(fg, dict):
        for k in ("how_to_pull_it_off", "how_to_get_punched", "emergency_swerve"):
            if isinstance(fg.get(k), str):
                out.append((f"field_guide.{k}", fg[k]))
    hm = entry.get("harm_and_marginalization")
    if isinstance(hm, dict):
        for k in ("mechanism_of_harm", "historical_and_institutional_use", "contemporary_manifestations"):
            if isinstance(hm.get(k), str):
                out.append((f"harm_and_marginalization.{k}", hm[k]))
    st = entry.get("status_trajectory")
    if isinstance(st, dict) and isinstance(st.get("summary"), str):
        out.append(("status_trajectory.summary", st["summary"]))
    return out


def validate_entry(
    entry: dict[str, Any],
    *,
    source_path: Path | None = None,
    require_cross_family_audit: bool = False,
) -> tuple[list[str], list[str]]:
    """Return (blocking_errors, warnings) for a single entry dict."""
    errors: list[str] = []
    warnings: list[str] = []

    schema = _load_schema()
    defs = schema.get("$defs", {})
    _check_json_node(entry, schema, defs, "<root>", errors)
    if errors:
        return errors, warnings

    # 1. ID prefix & language registry check
    head = entry["headword"]
    bcp47 = head["bcp47"]
    id_lang = entry["id"].split(":", 1)[0]
    if id_lang != bcp47:
        errors.append(f"id prefix {id_lang!r} must match headword.bcp47 {bcp47!r}")

    langs = load_languages()
    typology = resolve_language_typology(bcp47, langs)
    if typology is None:
        warnings.append(f"headword.bcp47 {bcp47!r} not yet in data/languages.json (will use fallback typology)")

    # 2. Anti-bowdlerization & variant-duplication check
    lemma = head["lemma"]
    if BOWDLER_RE.search(lemma):
        errors.append(f"headword.lemma {lemma!r} appears bowdlerized/censored")

    for v_idx, var in enumerate(head.get("orthographic_variants", [])):
        if var.get("form", "").strip() == lemma.strip():
            errors.append(f"headword.orthographic_variants[{v_idx}].form duplicates headword.lemma {lemma!r}")
        v_script = var.get("script", head["script"])
        if v_script != "Latn" and not (var.get("romanization") or "").strip():
            errors.append(f"headword.orthographic_variants[{v_idx}].romanization required when script={v_script!r}")

    # 3. Non-Latin script romanization & example bowdlerization checks
    is_non_latin = head["script"] != "Latn"
    if is_non_latin and not (head.get("romanization") or "").strip():
        errors.append(f"headword.romanization is required when headword.script={head['script']!r}")

    for s_idx, sense in enumerate(entry["senses"]):
        for ex_idx, ex in enumerate(sense.get("examples", [])):
            if "*" in (ex.get("text") or ""):
                errors.append(f"senses[{s_idx}].examples[{ex_idx}].text contains bowdlerized '*'")
            if is_non_latin and not (ex.get("romanization") or "").strip():
                errors.append(f"senses[{s_idx}].examples[{ex_idx}].romanization required for non-Latin script")

    if is_non_latin:
        for e_idx, expr in enumerate(entry.get("expressions_and_innovations", [])):
            # Only require romanization if expression actually contains non-ASCII characters
            if any(ord(ch) > 255 for ch in expr.get("expression", "")) and not (expr.get("romanization") or "").strip():
                errors.append(f"expressions_and_innovations[{e_idx}].romanization required for non-Latin script")
        for r_idx, rung in enumerate(entry.get("escalation_ladder", [])):
            if any(ord(ch) > 255 for ch in rung.get("expression", "")) and not (rung.get("romanization") or "").strip():
                errors.append(f"escalation_ladder[{r_idx}].romanization required for non-Latin script")

    # 4. Escalation ladder ordering check
    ladder = entry.get("escalation_ladder") or []
    if ladder:
        rungs = [int(item["rung"]) for item in ladder]
        if rungs != sorted(rungs) or len(set(rungs)) != len(rungs):
            errors.append(f"escalation_ladder rungs must be strictly ascending without duplicates, got {rungs}")

    # 5. Primary category in categories
    cls = entry["classification"]
    if cls["primary_category"] not in cls["categories"]:
        errors.append(f"classification.primary_category {cls['primary_category']!r} missing from categories")

    # 6. Safety tier rules (3-tier segregation invariants)
    safety = entry["safety"]
    tier = safety["access_tier"]
    cats = set(cls["categories"])

    if tier in ("gated_slur", "contextual_reclaimed"):
        if not safety.get("target_axes"):
            errors.append(f"safety.target_axes must be non-empty when access_tier={tier!r}")
        if not safety.get("targeted_groups"):
            errors.append(f"safety.targeted_groups must be non-empty when access_tier={tier!r}")
        if not safety.get("reclamation_status") or safety.get("reclamation_status") == "not_applicable":
            errors.append(f"safety.reclamation_status must be specific when access_tier={tier!r}")
        if not isinstance(entry.get("harm_and_marginalization"), dict):
            errors.append(f"harm_and_marginalization object is required when access_tier={tier!r}")

    if "slur_and_epithet" in cats and tier == "open":
        errors.append("entry tagged 'slur_and_epithet' cannot have safety.access_tier='open'")

    if tier == "gated_slur":
        if entry.get("expressions_and_innovations"):
            errors.append("gated_slur entry must have empty expressions_and_innovations=[]")
        if entry.get("field_guide") is not None:
            errors.append("gated_slur entry must have field_guide=null")
        if entry.get("escalation_ladder"):
            errors.append("gated_slur entry must have empty escalation_ladder=[]")
        for s_idx, sense in enumerate(entry["senses"]):
            if "dehumanizing_slur" in sense.get("register_tags", []) and sense.get("examples"):
                errors.append(
                    f"senses[{s_idx}] with 'dehumanizing_slur' on gated_slur entry must not include synthetic examples"
                )

    # 7. Prose cliché / AI-tell check
    for field_loc, text in _iter_prose_strings(entry):
        for label, pat in AI_TELL_PATTERNS:
            m = pat.search(text)
            if m:
                errors.append(f"{field_loc}: banned AI-tell cliché {m.group(0)!r} ({label})")

    # 8. Canonical folder segregation check (if file sits inside entries/)
    if source_path is not None:
        resolved = source_path.resolve()
        entries_root = (project_root() / "entries").resolve()
        if entries_root in resolved.parents:
            rel_parts = resolved.relative_to(entries_root).parts
            expected_dir = TIER_TO_DIR[tier]
            if not rel_parts or rel_parts[0] != expected_dir:
                errors.append(
                    f"segregation mismatch: access_tier={tier!r} belongs in entries/{expected_dir}/, found in entries/{rel_parts[0] if rel_parts else ''}"
                )

    # 9. Optional cross-family audit verification
    if require_cross_family_audit:
        gen_family = entry["provenance"]["generation"]["model_family"]
        audits = entry["provenance"].get("audits", [])
        passed_cross = [
            a
            for a in audits
            if a.get("verdict") in ("pass", "pass_with_notes")
            and (gen_family == "human" or a.get("model_family") != gen_family)
        ]
        if not passed_cross:
            errors.append(
                f"cross-family audit required: generation.model_family={gen_family!r} lacks passing audit from distinct family"
            )

    return errors, warnings
