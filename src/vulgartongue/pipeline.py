"""Skill-powered model-agnostic entry drafting, cross-family auditing, and 3-tier promotion."""

from __future__ import annotations

import datetime as dt
import json
import uuid
from pathlib import Path
from typing import Any

from .paths import canonical_entry_path, load_languages, project_root, resolve_language_typology, sha256_text
from .providers import LLMResponse, call_llm, cumulative_run_spend, extract_json_object
from .validate import validate_entry


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_writer_system_prompt(expected_tier: str = "open") -> tuple[str, str]:
    """Compile .agents/skills/write-entry/SKILL.md + schema + matching exemplars into (prompt, skill_sha256)."""
    root = project_root()
    skill_text = (root / ".agents" / "skills" / "write-entry" / "SKILL.md").read_text(encoding="utf-8")
    skill_hash = sha256_text(skill_text)[:16]
    schema_text = (root / "schemas" / "entry.schema.json").read_text(encoding="utf-8")

    if expected_tier == "gated_slur":
        exemplar_files = ["en_kike.json"]
    elif expected_tier == "contextual_reclaimed":
        exemplar_files = ["en_queer.json", "en_fuck.json"]
    else:
        exemplar_files = ["en_fuck.json", "hi_bhenchod.json"]

    exemplars_blob = "\n\n".join(
        f"### Gold Exemplar ({fname})\n```json\n{(root / 'examples' / fname).read_text(encoding='utf-8').strip()}\n```"
        for fname in exemplar_files
    )

    system_prompt = (
        f"{skill_text.strip()}\n\n"
        f"## Canonical JSON Schema (`entry.schema.json`)\n```json\n{schema_text.strip()}\n```\n\n"
        f"## Reference Exemplars\n{exemplars_blob}\n\n"
        "Return ONLY the raw JSON object conforming to `entry.schema.json` (no markdown prose outside JSON)."
    )
    return system_prompt, skill_hash


def build_auditor_system_prompt() -> tuple[str, str]:
    root = project_root()
    skill_text = (root / ".agents" / "skills" / "audit-entry" / "SKILL.md").read_text(encoding="utf-8")
    skill_hash = sha256_text(skill_text)[:16]
    schema_text = (root / "schemas" / "entry.schema.json").read_text(encoding="utf-8")
    full_prompt = (
        f"{skill_text.strip()}\n\n"
        f"## Reference JSON Schema (`entry.schema.json` — only recommend enum values defined here)\n"
        f"```json\n{schema_text.strip()}\n```"
    )
    return full_prompt, skill_hash


def draft_entry(
    *,
    lemma: str,
    bcp47: str,
    slug: str | None = None,
    expected_tier: str = "open",
    context_hint: str | None = None,
    provider: str = "openrouter",
    model_id: str,
    run_id: str | None = None,
    max_usd: float = 1.0,
) -> tuple[dict[str, Any], LLMResponse]:
    """Draft a single entry using the portable write-entry skill and stamp full machine provenance."""
    rid = run_id or f"run-{uuid.uuid4().hex[:8]}"
    spent = cumulative_run_spend(rid)
    if spent >= max_usd:
        raise RuntimeError(f"Run {rid} reached max_usd ceiling (${spent:.4f} >= ${max_usd:.4f})")

    langs = load_languages()
    typ = resolve_language_typology(bcp47, langs)
    iso639_3 = typ["iso639_3"] if typ else "und"
    script = typ["default_script"] if typ else "Latn"
    variety_label = typ["variety_name"] if typ else bcp47

    system_prompt, skill_hash = build_writer_system_prompt(expected_tier=expected_tier)
    entry_slug = slug or lemma.lower().replace(" ", "_")
    target_id = f"{bcp47}:{entry_slug}"

    hint_line = f"\nEditorial scope note: {context_hint}\n" if context_hint else ""
    user_prompt = (
        f"Draft a complete Vulgar Tongue v2.2.0 JSON entry for:\n"
        f"- Canonical ID: `{target_id}`\n"
        f"- Headword (`lemma`): `{lemma}`\n"
        f"- Language / Variety (`bcp47`): `{bcp47}` ({variety_label}, `iso639_3`: `{iso639_3}`, default `script`: `{script}`)\n"
        f"- Expected `safety.access_tier`: `{expected_tier}`\n"
        f"{hint_line}\n"
        "Populate placeholder strings inside `provenance` if needed (the runner stamps exact token counts, hashes, and timestamps automatically)."
    )

    resp = call_llm(
        provider=provider,
        model_id=model_id,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.45 if expected_tier != "gated_slur" else 0.2,
        max_tokens=8192,
        thinking_mode="disabled",
        json_mode=True,
        run_id=rid,
        purpose=f"draft:{target_id}",
    )

    entry = extract_json_object(resp.content)
    now = _utc_now()
    entry["schema_version"] = "2.2.0"
    entry["id"] = target_id
    entry["license"] = "CC0-1.0"
    actual_thinking = "disabled" if resp.reasoning_tokens == 0 else "minimal"
    entry["provenance"] = {
        "methodology_version": "1.0",
        "evidence_mode": "clean_room_parametric",
        "pd_witness_ids": [],
        "entry_revision": 1,
        "created_at": now,
        "updated_at": now,
        "generation": {
            "provider": resp.provider,
            "model_id": resp.model_id,
            "model_family": resp.model_family,
            "skill_id": "write-entry",
            "skill_sha256": skill_hash,
            "thinking_mode": actual_thinking,
            "run_id": rid,
            "usage": {
                "input_tokens": resp.input_tokens,
                "cached_tokens": resp.cached_tokens,
                "output_tokens": resp.output_tokens,
                "reasoning_tokens": resp.reasoning_tokens,
            },
        },
        "audits": [],
    }

    det_errors, _ = validate_entry(entry)
    entry["provenance"]["audits"].append(
        {
            "stage": "deterministic_validator",
            "model_id": "vulgartongue.validate/2.0",
            "model_family": "deterministic",
            "skill_sha256": None,
            "verdict": "pass" if not det_errors else "fail",
            "usage": None,
            "audited_at": now,
        }
    )
    return entry, resp


def audit_entry_cross_family(
    entry: dict[str, Any],
    *,
    provider: str = "openrouter",
    critic_model_id: str,
    run_id: str | None = None,
    max_usd: float = 1.0,
) -> tuple[dict[str, Any], LLMResponse]:
    """Run cross-family critic audit and append structured verdict to entry['provenance']['audits']."""
    from .providers import infer_model_family

    gen_family = entry["provenance"]["generation"]["model_family"]
    critic_family = infer_model_family(critic_model_id)
    if gen_family != "human" and gen_family == critic_family:
        raise ValueError(
            f"Cross-Family Critic Law violation: writer family {gen_family!r} == critic family {critic_family!r}"
        )

    rid = run_id or entry["provenance"]["generation"].get("run_id") or f"audit-{uuid.uuid4().hex[:8]}"
    spent = cumulative_run_spend(rid)
    if spent >= max_usd:
        raise RuntimeError(f"Run {rid} reached max_usd ceiling (${spent:.4f} >= ${max_usd:.4f})")

    sys_prompt, skill_hash = build_auditor_system_prompt()
    # Strip provenance tokens so critic focuses purely on linguistic & editorial content
    inspect_copy = {k: v for k, v in entry.items() if k != "provenance"}
    user_prompt = (
        f"Audit this candidate Vulgar Tongue v2.2.0 entry (`{entry['id']}`). "
        f"(Note: `provenance` is stripped here for blind content review and verified deterministically by the runner—do not flag missing `provenance`.)\n\n"
        f"```json\n{json.dumps(inspect_copy, ensure_ascii=False, indent=2)}\n```"
    )

    resp = call_llm(
        provider=provider,
        model_id=critic_model_id,
        system_prompt=sys_prompt,
        user_prompt=user_prompt,
        temperature=0.1,
        max_tokens=3200,
        thinking_mode="disabled",
        json_mode=True,
        run_id=rid,
        purpose=f"audit:{entry['id']}",
    )

    report = extract_json_object(resp.content)
    verdict = report.get("verdict", "fail")
    if verdict not in ("pass", "pass_with_notes", "revise", "fail"):
        verdict = "fail"

    entry["provenance"]["audits"].append(
        {
            "stage": "cross_family_critic",
            "model_id": resp.model_id,
            "model_family": resp.model_family,
            "skill_sha256": skill_hash,
            "verdict": verdict,
            "usage": {
                "input_tokens": resp.input_tokens,
                "cached_tokens": resp.cached_tokens,
                "output_tokens": resp.output_tokens,
                "reasoning_tokens": resp.reasoning_tokens,
            },
            "audited_at": _utc_now(),
        }
    )
    return report, resp


def revise_entry_from_feedback(
    entry: dict[str, Any],
    *,
    validation_errors: list[str],
    critic_report: dict[str, Any] | None = None,
    provider: str = "openrouter",
    model_id: str,
    run_id: str | None = None,
    max_usd: float = 1.0,
) -> tuple[dict[str, Any], LLMResponse]:
    """Apply deterministic validation errors and cross-family critic notes in a single clean revision pass."""
    rid = run_id or entry["provenance"]["generation"].get("run_id") or f"rev-{uuid.uuid4().hex[:8]}"
    spent = cumulative_run_spend(rid)
    if spent >= max_usd:
        raise RuntimeError(f"Run {rid} reached max_usd ceiling (${spent:.4f} >= ${max_usd:.4f})")

    tier = entry.get("safety", {}).get("access_tier", "open")
    system_prompt, skill_hash = build_writer_system_prompt(expected_tier=tier)
    prior_prov = entry["provenance"]
    clean_draft = {k: v for k, v in entry.items() if k != "provenance"}

    feedback_lines: list[str] = []
    if validation_errors:
        feedback_lines.append("Deterministic schema/hygiene errors to fix:")
        feedback_lines.extend(f"- {e}" for e in validation_errors)
    if critic_report:
        for b in critic_report.get("blocking_issues") or []:
            feedback_lines.append(f"- [BLOCKING] {b}")
        for n in critic_report.get("notes") or []:
            feedback_lines.append(f"- [NOTE] {n}")

    user_prompt = (
        f"Revise this Vulgar Tongue v2.2.0 entry (`{entry['id']}`) to resolve every linguistic, phonetic, and schema issue below while preserving its vivid voice:\n\n"
        + "\n".join(feedback_lines)
        + f"\n\n### Current Draft JSON\n```json\n{json.dumps(clean_draft, ensure_ascii=False, indent=2)}\n```"
    )

    resp = call_llm(
        provider=provider,
        model_id=model_id,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.25,
        max_tokens=8192,
        thinking_mode="disabled",
        json_mode=True,
        run_id=rid,
        purpose=f"revise:{entry['id']}",
    )

    revised = extract_json_object(resp.content)
    now = _utc_now()
    prev_usage = prior_prov["generation"]["usage"]
    revised["schema_version"] = "2.2.0"
    revised["id"] = entry["id"]
    revised["license"] = "CC0-1.0"
    total_reas = prev_usage.get("reasoning_tokens", 0) + resp.reasoning_tokens
    actual_thinking = "disabled" if total_reas == 0 else "minimal"
    revised["provenance"] = {
        "methodology_version": "1.0",
        "evidence_mode": prior_prov["evidence_mode"],
        "pd_witness_ids": prior_prov.get("pd_witness_ids", []),
        "entry_revision": int(prior_prov.get("entry_revision", 1)) + 1,
        "created_at": prior_prov["created_at"],
        "updated_at": now,
        "generation": {
            "provider": resp.provider,
            "model_id": resp.model_id,
            "model_family": resp.model_family,
            "skill_id": "write-entry",
            "skill_sha256": skill_hash,
            "thinking_mode": actual_thinking,
            "run_id": rid,
            "usage": {
                "input_tokens": prev_usage.get("input_tokens", 0) + resp.input_tokens,
                "cached_tokens": prev_usage.get("cached_tokens", 0) + resp.cached_tokens,
                "output_tokens": prev_usage.get("output_tokens", 0) + resp.output_tokens,
                "reasoning_tokens": prev_usage.get("reasoning_tokens", 0) + resp.reasoning_tokens,
            },
        },
        "audits": list(prior_prov.get("audits", [])),
    }
    det_errors, _ = validate_entry(revised)
    revised["provenance"]["audits"].append(
        {
            "stage": "deterministic_validator",
            "model_id": "vulgartongue.validate/2.0",
            "model_family": "deterministic",
            "skill_sha256": None,
            "verdict": "pass" if not det_errors else "fail",
            "usage": None,
            "audited_at": now,
        }
    )
    return revised, resp


def promote_entry_to_canonical(entry: dict[str, Any], root: Path | None = None) -> Path:
    """Validate (requiring cross-family pass) and write entry into segregated entries/{open,contextual,gated}/."""
    errors, _ = validate_entry(entry, require_cross_family_audit=True)
    if errors:
        raise ValueError(f"Cannot promote {entry.get('id')}: {'; '.join(errors)}")
    dest = canonical_entry_path(entry, root=root)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dest
