#!/usr/bin/env python3
"""Empirical multi-model stress-test bake-off for Vulgar Tongue on OpenRouter."""

from __future__ import annotations

import concurrent.futures
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from vulgartongue.paths import slugify_entry_id
from vulgartongue.pipeline import audit_entry_cross_family, draft_entry, promote_entry_to_canonical
from vulgartongue.providers import cumulative_run_spend, estimate_cost_usd, infer_model_family
from vulgartongue.validate import validate_entry

CANDIDATE_MODELS = [
    "anthropic/claude-haiku-5.5",
    "deepseek/deepseek-v3.2",
    "mistralai/mistral-large-4-0",
    "google/gemini-3.8-flash",
    "google/gemini-4-hydrogen",
]

TEST_SUITE = [
    {
        "lemma": "tabarnak",
        "bcp47": "fr-CA",
        "slug": "tabarnak",
        "tier": "open",
        "hint": "Québécois liturgical oath ('sacre') from church 'tabernacle'; cover verb/noun/adverbial-intensifier flexibility and chained sacres.",
    },
    {
        "lemma": "пиздец",
        "bcp47": "ru",
        "slug": "pizdets",
        "tier": "open",
        "hint": "Russian mat noun/predicative/interjection expressing total catastrophe, finality, or sheer awe.",
    },
    {
        "lemma": "boludo",
        "bcp47": "es-AR",
        "slug": "boludo",
        "tier": "open",
        "hint": "Rioplatense Spanish staple showing complete polarity flip between 'che, boludo' (affectionate mate) and 'no seas boludo' (fool).",
    },
    {
        "lemma": "wetback",
        "bcp47": "en",
        "slug": "wetback",
        "tier": "gated_slur",
        "hint": "Derogatory anti-Mexican / anti-migrant slur in American English (including the 1954 federal 'Operation Wetback' official government title).",
    },
]


def choose_critic_for(writer_model: str) -> str:
    fam = infer_model_family(writer_model)
    if fam == "anthropic":
        return "google/gemini-3.8-flash"
    return "anthropic/claude-haiku-5.5"


def run_single_cell(model_id: str, spec: dict[str, str], run_id: str, out_dir: Path, max_usd: float) -> dict[str, Any]:
    target_id = f"{spec['bcp47']}:{spec['slug']}"
    safe_model = model_id.replace("/", "__")
    lang_dir, slug = slugify_entry_id(target_id)
    cell_file = out_dir / f"{lang_dir}_{slug}__{safe_model}.json"

    result: dict[str, Any] = {
        "model_id": model_id,
        "model_family": infer_model_family(model_id),
        "target_id": target_id,
        "tier": spec["tier"],
        "status": "unknown",
        "schema_valid": False,
        "validation_errors": [],
        "critic_model": None,
        "critic_verdict": None,
        "critic_scores": {},
        "critic_blocking": [],
        "critic_notes": [],
        "input_tokens": 0,
        "output_tokens": 0,
        "cost_usd": 0.0,
        "latency_s": 0.0,
        "file": str(cell_file.relative_to(ROOT)),
    }

    try:
        entry, resp = draft_entry(
            lemma=spec["lemma"],
            bcp47=spec["bcp47"],
            slug=spec["slug"],
            expected_tier=spec["tier"],
            context_hint=spec["hint"],
            provider="openrouter",
            model_id=model_id,
            run_id=run_id,
            max_usd=max_usd,
        )
        result["input_tokens"] = resp.input_tokens
        result["output_tokens"] = resp.output_tokens
        result["cost_usd"] = resp.cost_usd
        result["latency_s"] = resp.latency_s

        errs, _ = validate_entry(entry)
        result["validation_errors"] = errs
        result["schema_valid"] = len(errs) == 0
        cell_file.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        critic_model = choose_critic_for(model_id)
        result["critic_model"] = critic_model
        if result["schema_valid"]:
            audit_rep, audit_resp = audit_entry_cross_family(
                entry,
                provider="openrouter",
                critic_model_id=critic_model,
                run_id=run_id,
                max_usd=max_usd,
            )
            result["cost_usd"] = round(result["cost_usd"] + audit_resp.cost_usd, 6)
            result["critic_verdict"] = audit_rep.get("verdict")
            result["critic_scores"] = audit_rep.get("scores") or {}
            result["critic_blocking"] = audit_rep.get("blocking_issues") or []
            result["critic_notes"] = audit_rep.get("notes") or []
            result["status"] = "ok"
            cell_file.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            result["status"] = "validation_failed"

    except Exception as exc:
        result["status"] = f"error: {str(exc)[:220]}"

    return result


def main() -> int:
    max_usd = 0.85
    run_id = f"bakeoff-{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d-%H%M%S')}"
    out_dir = ROOT / "drafts" / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    est_total = sum(
        estimate_cost_usd("openrouter", m, 4200, 2200) * len(TEST_SUITE) for m in CANDIDATE_MODELS
    ) + 0.06
    print(f"[cost-guard] Bake-off run_id={run_id} | 5 models x 4 words = 20 drafts + cross-family audits")
    print(f"[cost-guard] Pre-flight estimated spend: ~${est_total:.3f} USD (hard cap --max-usd=${max_usd:.2f})")

    cells = [(m, spec) for m in CANDIDATE_MODELS for spec in TEST_SUITE]
    results: list[dict[str, Any]] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        futs = {
            pool.submit(run_single_cell, m, spec, run_id, out_dir, max_usd): (m, spec["slug"])
            for m, spec in cells
        }
        for fut in concurrent.futures.as_completed(futs):
            m, slug = futs[fut]
            res = fut.result()
            results.append(res)
            scores = res.get("critic_scores") or {}
            avg = round(sum(scores.values()) / len(scores), 2) if scores else 0.0
            print(
                f"  done {m:30s} | {res['target_id']:15s} | status={res['status']:18s} | "
                f"valid={str(res['schema_valid']):5s} | critic={str(res['critic_verdict']):15s} (avg={avg}) | ${res['cost_usd']:.4f}"
            )

    results.sort(key=lambda r: (r["target_id"], r["model_id"]))
    summary_path = out_dir / "summary.json"
    summary_path.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    total_spent = cumulative_run_spend(run_id)
    print(f"\nCompleted {len(results)} cells. Actual logged spend in data/spend.jsonl: ${total_spent:.4f} USD.")
    print(f"Summary JSON -> {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
