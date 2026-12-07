"""Researcher-grade corpus exporter: 3-tier JSONL splits, metadata CSV, and Frictionless datapackage.json."""

from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path
from typing import Any

from .paths import iter_canonical_entry_paths, load_languages, project_root, resolve_language_typology, sha256_file
from .validate import validate_entry

CSV_COLUMNS = [
    "id",
    "lemma",
    "romanization",
    "bcp47",
    "iso639_3",
    "language_name",
    "variety_name",
    "language_family",
    "language_branch",
    "glottocode",
    "script",
    "direction",
    "unit_type",
    "lect_register",
    "access_tier",
    "signal_band",
    "trajectory_direction",
    "primary_category",
    "categories",
    "taboo_domains",
    "formation_mechanisms",
    "polarity_profile",
    "directionality",
    "in_group_constraint",
    "vitality",
    "taboo_score",
    "target_axes",
    "reclamation_status",
    "sense_count",
    "register_tags_attested",
    "ipa_primary",
    "literal_gloss",
    "one_liner",
    "evidence_mode",
    "generator_provider",
    "generator_model",
    "generator_family",
    "generator_input_tokens",
    "generator_output_tokens",
    "critic_models",
    "updated_at",
]


def export_corpus(out_dir: Path | None = None) -> dict[str, Any]:
    root = project_root()
    corpus_dir = out_dir or (root / "dist" / "corpus")
    corpus_dir.mkdir(parents=True, exist_ok=True)

    langs = load_languages()
    paths = iter_canonical_entry_paths(root)

    split_records: dict[str, list[dict[str, Any]]] = {
        "open": [],
        "contextual_reclaimed": [],
        "gated_slur": [],
        "full": [],
    }
    csv_rows: list[dict[str, Any]] = []

    for p in paths:
        entry = json.loads(p.read_text(encoding="utf-8"))
        errs, _ = validate_entry(entry, source_path=p)
        if errs:
            raise ValueError(f"Invalid canonical entry {p}: {'; '.join(errs)}")

        bcp47 = entry["headword"]["bcp47"]
        typ = resolve_language_typology(bcp47, langs) or {
            "display_name": bcp47,
            "variety_name": bcp47,
            "iso639_3": entry["headword"]["iso639_3"],
            "family": "Unknown",
            "branch": "Unknown",
            "glottocode": "",
            "direction": "ltr",
        }

        enriched = dict(entry)
        enriched["_typology"] = {
            "language_name": typ["display_name"],
            "variety_name": typ["variety_name"],
            "family": typ["family"],
            "branch": typ["branch"],
            "glottocode": typ["glottocode"],
            "direction": typ["direction"],
        }

        tier = entry["safety"]["access_tier"]
        split_records[tier].append(enriched)
        split_records["full"].append(enriched)

        senses = entry.get("senses", [])
        reg_tags: list[str] = []
        for s in senses:
            for t in s.get("register_tags", []):
                if t not in reg_tags:
                    reg_tags.append(t)

        prons = entry["grammar_and_pronunciation"].get("pronunciations") or []
        ipa_primary = prons[0]["ipa"] if prons else ""
        gen = entry["provenance"]["generation"]
        usage = gen.get("usage") or {}
        critics = [
            f"{a['model_id']}:{a['verdict']}"
            for a in entry["provenance"].get("audits", [])
            if a.get("stage") != "deterministic_validator"
        ]

        cls = entry["classification"]
        safety = entry["safety"]
        traj = entry["status_trajectory"]
        if tier == "gated_slur":
            signal_band = "red_gated_slur"
        elif tier == "contextual_reclaimed":
            signal_band = "orange_speaker_gated"
        elif int(cls["taboo_score"]) >= 3:
            signal_band = "amber_high_voltage"
        else:
            signal_band = "green_casual"

        csv_rows.append(
            {
                "id": entry["id"],
                "lemma": entry["headword"]["lemma"],
                "romanization": entry["headword"].get("romanization") or "",
                "bcp47": bcp47,
                "iso639_3": entry["headword"]["iso639_3"],
                "language_name": typ["display_name"],
                "variety_name": typ["variety_name"],
                "language_family": typ["family"],
                "language_branch": typ["branch"],
                "glottocode": typ["glottocode"],
                "script": entry["headword"]["script"],
                "direction": typ["direction"],
                "unit_type": entry["headword"]["unit_type"],
                "lect_register": entry["headword"].get("lect_register") or "",
                "access_tier": tier,
                "signal_band": signal_band,
                "trajectory_direction": traj["direction"],
                "primary_category": cls["primary_category"],
                "categories": "|".join(cls["categories"]),
                "taboo_domains": "|".join(cls["taboo_domains"]),
                "formation_mechanisms": "|".join(cls["formation_mechanisms"]),
                "polarity_profile": cls["polarity_profile"],
                "directionality": "|".join(cls["directionality"]),
                "in_group_constraint": cls["in_group_constraint"],
                "vitality": cls["vitality"],
                "taboo_score": cls["taboo_score"],
                "target_axes": "|".join(safety.get("target_axes") or []),
                "reclamation_status": safety.get("reclamation_status") or "not_applicable",
                "sense_count": len(senses),
                "register_tags_attested": "|".join(reg_tags),
                "ipa_primary": ipa_primary,
                "literal_gloss": entry["headword"]["literal_gloss"],
                "one_liner": entry["upfront"]["one_liner"],
                "evidence_mode": entry["provenance"]["evidence_mode"],
                "generator_provider": gen["provider"],
                "generator_model": gen["model_id"],
                "generator_family": gen["model_family"],
                "generator_input_tokens": usage.get("input_tokens", 0),
                "generator_output_tokens": usage.get("output_tokens", 0),
                "critic_models": "|".join(critics),
                "updated_at": entry["provenance"]["updated_at"],
            }
        )

    file_map = {
        "open": "vulgar-tongue-open.jsonl",
        "contextual_reclaimed": "vulgar-tongue-contextual.jsonl",
        "gated_slur": "vulgar-tongue-gated.jsonl",
        "full": "vulgar-tongue-full.jsonl",
    }

    resources_meta: list[dict[str, Any]] = []
    for key, fname in file_map.items():
        fpath = corpus_dir / fname
        with fpath.open("w", encoding="utf-8") as f:
            for rec in split_records[key]:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        resources_meta.append(
            {
                "name": f"vulgar-tongue-{key.replace('_', '-')}",
                "path": fname,
                "mediatype": "application/jsonl",
                "encoding": "utf-8",
                "records": len(split_records[key]),
                "bytes": fpath.stat().st_size,
                "sha256": sha256_file(fpath),
            }
        )

    csv_path = corpus_dir / "vulgar-tongue-metadata.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(csv_rows)

    resources_meta.append(
        {
            "name": "vulgar-tongue-metadata",
            "path": "vulgar-tongue-metadata.csv",
            "mediatype": "text/csv",
            "encoding": "utf-8",
            "records": len(csv_rows),
            "bytes": csv_path.stat().st_size,
            "sha256": sha256_file(csv_path),
        }
    )

    datapackage = {
        "profile": "data-package",
        "name": "vulgar-tongue",
        "title": "Vulgar Tongue: Multilingual Public-Domain Corpus of Slang, Profanity & Taboo Speech",
        "version": "0.2.0",
        "created": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "licenses": [
            {
                "name": "CC0-1.0",
                "title": "Creative Commons Zero v1.0 Universal",
                "path": "https://creativecommons.org/publicdomain/zero/1.0/",
            }
        ],
        "methodology_uri": "/methodology.html",
        "counts": {
            "total": len(split_records["full"]),
            "open": len(split_records["open"]),
            "contextual_reclaimed": len(split_records["contextual_reclaimed"]),
            "gated_slur": len(split_records["gated_slur"]),
            "languages": len({r["bcp47"] for r in csv_rows}),
        },
        "resources": resources_meta,
    }
    (corpus_dir / "datapackage.json").write_text(
        json.dumps(datapackage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return datapackage
