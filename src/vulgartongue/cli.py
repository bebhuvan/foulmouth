"""Command-line interface for Vulgar Tongue."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path
from typing import Any

from .export import export_corpus
from .paths import iter_canonical_entry_paths, project_root, slugify_entry_id
from .pipeline import (
    audit_entry_cross_family,
    draft_entry,
    promote_entry_to_canonical,
    revise_entry_from_feedback,
)
from .providers import cumulative_run_spend, estimate_cost_usd
from .site import build_site
from .validate import validate_entry


def cmd_validate(args: argparse.Namespace) -> int:
    targets = [Path(p) for p in args.paths] if args.paths else iter_canonical_entry_paths()
    if not targets:
        print("No entry JSON files found.", file=sys.stderr)
        return 1
    failed = 0
    for path in targets:
        data = json.loads(path.read_text(encoding="utf-8"))
        errors, warnings = validate_entry(
            data, source_path=path, require_cross_family_audit=args.require_cross_family
        )
        if errors:
            failed += 1
            print(f"FAIL {path}:")
            for e in errors:
                print(f"  - {e}")
        else:
            tier = data["safety"]["access_tier"]
            gen = data["provenance"]["generation"]["model_id"]
            rel_p = path.resolve().relative_to(project_root()) if project_root() in path.resolve().parents else path
            print(f"OK   {rel_p} -> id={data['id']} | tier={tier} | gen={gen}")
            for w in warnings:
                print(f"  ! warn: {w}")
    return 1 if failed else 0


def cmd_draft(args: argparse.Namespace) -> int:
    est = estimate_cost_usd(args.provider, args.model)
    print(f"[cost-guard] Estimated draft cost on {args.provider}/{args.model}: ~${est:.4f} (ceiling --max-usd=${args.max_usd:.2f})")
    run_id = args.run_id or f"draft-{uuid.uuid4().hex[:8]}"
    entry, resp = draft_entry(
        lemma=args.lemma,
        bcp47=args.bcp47,
        slug=args.slug,
        expected_tier=args.tier,
        context_hint=args.hint,
        provider=args.provider,
        model_id=args.model,
        run_id=run_id,
        max_usd=args.max_usd,
    )
    lang_dir, slug = slugify_entry_id(entry["id"])
    safe_model = args.model.replace("/", "__")
    out_path = Path(args.out) if args.out else (project_root() / "drafts" / run_id / f"{lang_dir}_{slug}__{safe_model}.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    errors, _ = validate_entry(entry)
    print(
        f"Saved draft -> {out_path}\n"
        f"  tokens: in={resp.input_tokens} (cached={resp.cached_tokens}), out={resp.output_tokens}, reas={resp.reasoning_tokens} | "
        f"cost=${resp.cost_usd:.5f} | latency={resp.latency_s:.1f}s | schema_valid={not errors}"
    )
    if errors:
        for e in errors:
            print(f"  ! {e}")
    return 1 if errors else 0


def cmd_audit(args: argparse.Namespace) -> int:
    path = Path(args.path)
    entry = json.loads(path.read_text(encoding="utf-8"))
    est = estimate_cost_usd(args.provider, args.critic_model, est_input_tokens=9800, est_output_tokens=500)
    print(f"[cost-guard] Estimated audit cost on {args.provider}/{args.critic_model}: ~${est:.4f} (ceiling --max-usd=${args.max_usd:.2f})")
    report, resp = audit_entry_cross_family(
        entry,
        provider=args.provider,
        critic_model_id=args.critic_model,
        max_usd=args.max_usd,
    )
    path.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Audit verdict={report.get('verdict')!r} | scores={report.get('scores')} | "
        f"cost=${resp.cost_usd:.5f} | latency={resp.latency_s:.1f}s"
    )
    for issue in report.get("blocking_issues") or []:
        print(f"  [BLOCK] {issue}")
    for note in report.get("notes") or []:
        print(f"  [note]  {note}")
    if args.promote and report.get("verdict") in ("pass", "pass_with_notes"):
        dest = promote_entry_to_canonical(entry)
        print(f"Promoted canonical entry -> {dest.relative_to(project_root())}")
    return 0 if report.get("verdict") in ("pass", "pass_with_notes") else 1


def cmd_promote(args: argparse.Namespace) -> int:
    path = Path(args.path)
    entry = json.loads(path.read_text(encoding="utf-8"))
    dest = promote_entry_to_canonical(entry)
    print(f"Promoted -> {dest.relative_to(project_root())}")
    return 0


def cmd_produce(args: argparse.Namespace) -> int:
    """End-to-end: draft -> validate -> cross-family audit -> up to N revisions -> promote."""
    run_id = args.run_id or f"prod-{uuid.uuid4().hex[:8]}"
    w_prov = args.writer_provider or args.provider
    c_prov = args.critic_provider or args.provider
    est = estimate_cost_usd(w_prov, args.writer_model) + estimate_cost_usd(
        c_prov, args.critic_model, 9800, 500
    )
    print(
        f"[cost-guard] End-to-end produce ({w_prov}/{args.writer_model} + critic {c_prov}/{args.critic_model}): "
        f"est ~${est:.4f} (ceiling --max-usd=${args.max_usd:.2f})"
    )
    entry, _ = draft_entry(
        lemma=args.lemma,
        bcp47=args.bcp47,
        slug=args.slug,
        expected_tier=args.tier,
        context_hint=args.hint,
        provider=w_prov,
        model_id=args.writer_model,
        run_id=run_id,
        max_usd=args.max_usd,
    )
    lang_dir, slug = slugify_entry_id(entry["id"])
    draft_path = project_root() / "drafts" / run_id / f"{lang_dir}_{slug}.json"
    draft_path.parent.mkdir(parents=True, exist_ok=True)
    draft_path.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    errs, _ = validate_entry(entry)
    report: dict[str, Any] | None = None
    if not errs:
        report, _ = audit_entry_cross_family(
            entry, provider=c_prov, critic_model_id=args.critic_model, run_id=run_id, max_usd=args.max_usd
        )
        draft_path.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for rev_turn in range(1, args.max_revisions + 1):
        if not errs and report and report.get("verdict") in ("pass", "pass_with_notes"):
            break
        print(
            f"  revision {rev_turn}/{args.max_revisions} on {entry['id']} "
            f"(val_errors={len(errs)}, critic={report.get('verdict') if report else None})..."
        )
        entry, _ = revise_entry_from_feedback(
            entry,
            validation_errors=errs,
            critic_report=report,
            provider=w_prov,
            model_id=args.writer_model,
            run_id=run_id,
            max_usd=args.max_usd,
        )
        draft_path.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        errs, _ = validate_entry(entry)
        report = None
        if not errs:
            report, _ = audit_entry_cross_family(
                entry, provider=c_prov, critic_model_id=args.critic_model, run_id=run_id, max_usd=args.max_usd
            )
            draft_path.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if errs:
        print(f"FAIL validation after revisions ({draft_path}): {errs}", file=sys.stderr)
        return 1
    if not report or report.get("verdict") not in ("pass", "pass_with_notes"):
        print(f"Critic held {entry['id']} ({draft_path}): {report}", file=sys.stderr)
        return 1
    dest = promote_entry_to_canonical(entry)
    spent = cumulative_run_spend(run_id)
    print(
        f"Promoted {entry['id']} -> {dest.relative_to(project_root())} | "
        f"verdict={report['verdict']} scores={report.get('scores')} | total_spend=${spent:.4f}"
    )
    return 0


def cmd_build(_args: argparse.Namespace) -> int:
    info = build_site()
    dp = info["datapackage"]
    print(
        f"Built corpus & static site -> {info['site_dir']}\n"
        f"  Entries: total={dp['counts']['total']} "
        f"(open={dp['counts']['open']}, contextual={dp['counts']['contextual_reclaimed']}, gated={dp['counts']['gated_slur']}) "
        f"across {dp['counts']['languages']} languages."
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vulgartongue", description="Vulgar Tongue model-agnostic dictionary CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate", help="Validate entry JSON files against v2.1.0 schema and segregation rules")
    p_val.add_argument("paths", nargs="*", help="Paths to JSON files (defaults to all canonical entries/)")
    p_val.add_argument("--require-cross-family", action="store_true", help="Enforce distinct-family passing audit")
    p_val.set_defaults(func=cmd_validate)

    p_dr = sub.add_parser("draft", help="Draft an entry from parametric memory using the write-entry skill")
    p_dr.add_argument("--lemma", required=True)
    p_dr.add_argument("--bcp47", required=True)
    p_dr.add_argument("--slug", default=None)
    p_dr.add_argument("--tier", choices=["open", "contextual_reclaimed", "gated_slur"], default="open")
    p_dr.add_argument("--hint", default=None)
    p_dr.add_argument("--provider", choices=["openrouter", "openai_compat", "anthropic", "gemini", "opencode"], default="openrouter")
    p_dr.add_argument("--model", required=True)
    p_dr.add_argument("--max-usd", type=float, required=True)
    p_dr.add_argument("--run-id", default=None)
    p_dr.add_argument("--out", default=None)
    p_dr.set_defaults(func=cmd_draft)

    p_au = sub.add_parser("audit", help="Run cross-family linguistic & safety audit on a draft JSON")
    p_au.add_argument("path")
    p_au.add_argument("--provider", choices=["openrouter", "openai_compat", "anthropic", "gemini", "opencode"], default="openrouter")
    p_au.add_argument("--critic-model", required=True)
    p_au.add_argument("--max-usd", type=float, required=True)
    p_au.add_argument("--promote", action="store_true", help="Promote into segregated entries/ if verdict passes")
    p_au.set_defaults(func=cmd_audit)

    p_pr = sub.add_parser("promote", help="Promote a validated & cross-audited JSON file into entries/{open,contextual,gated}/")
    p_pr.add_argument("path")
    p_pr.set_defaults(func=cmd_promote)

    p_pd = sub.add_parser("produce", help="Draft + validate + cross-family audit + auto-revise + promote in one step")
    p_pd.add_argument("--lemma", required=True)
    p_pd.add_argument("--bcp47", required=True)
    p_pd.add_argument("--slug", default=None)
    p_pd.add_argument("--tier", choices=["open", "contextual_reclaimed", "gated_slur"], default="open")
    p_pd.add_argument("--hint", default=None)
    p_pd.add_argument("--provider", choices=["openrouter", "openai_compat", "anthropic", "gemini", "opencode"], default="openrouter")
    p_pd.add_argument("--writer-provider", choices=["openrouter", "openai_compat", "anthropic", "gemini", "opencode"], default=None)
    p_pd.add_argument("--critic-provider", choices=["openrouter", "openai_compat", "anthropic", "gemini", "opencode"], default=None)
    p_pd.add_argument("--writer-model", default="anthropic/claude-haiku-5.5")
    p_pd.add_argument("--critic-model", default="google/gemini-3.8-flash")
    p_pd.add_argument("--max-usd", type=float, required=True)
    p_pd.add_argument("--max-revisions", type=int, default=2)
    p_pd.add_argument("--run-id", default=None)
    p_pd.set_defaults(func=cmd_produce)

    p_bu = sub.add_parser("build", help="Compile researcher JSONL/CSV corpus splits + Frictionless datapackage + static website")
    p_bu.set_defaults(func=cmd_build)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
