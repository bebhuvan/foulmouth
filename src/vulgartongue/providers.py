"""Model-agnostic LLM provider layer (OpenRouter w/ caching, Native Anthropic 2026, Native Gemini Interactions v1beta, OpenAI-compat/DeepSeek, and local OpenCode CLI via stdin)."""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .paths import load_dotenv, project_root


@dataclass
class LLMResponse:
    provider: str
    model_id: str
    model_family: str
    content: str
    finish_reason: str
    input_tokens: int
    cached_tokens: int
    output_tokens: int
    reasoning_tokens: int
    cost_usd: float
    latency_s: float
    raw_id: str | None = None


def infer_model_family(model_id: str) -> str:
    m = model_id.lower()
    if "claude" in m or m.startswith("anthropic/"):
        return "anthropic"
    if "gemini" in m or "gemma" in m or m.startswith("google/"):
        return "google"
    if "deepseek" in m:
        return "deepseek"
    if "gpt-" in m or m.startswith("openai/") or "/o1" in m or "/o3" in m or "/o4" in m:
        return "openai"
    if "mistral" in m or "ministral" in m or "codestral" in m:
        return "mistral"
    if "llama" in m or m.startswith("meta-llama/"):
        return "meta"
    if "grok" in m or m.startswith("x-ai/"):
        return "xai"
    if "qwen" in m:
        return "qwen"
    if "savant" in m or "subq" in m:
        return "subq"
    return "other"


def normalize_anthropic_model_id(model_id: str) -> str:
    """Normalize 'anthropic/claude-haiku-5.5:batch' -> native 'claude-haiku-5-5'."""
    m = model_id.split("/", 1)[-1] if "/" in model_id else model_id
    m = m.split(":", 1)[0]
    for prefix in ("claude-haiku-", "claude-sonnet-", "claude-opus-", "claude-fable-", "claude-mythos-"):
        if m.startswith(prefix):
            tail = m[len(prefix) :].replace(".", "-")
            return prefix + tail
    return m


def normalize_gemini_model_id(model_id: str) -> str:
    """Normalize 'google/gemini-3.8-flash:batch' -> native 'gemini-3.8-flash'."""
    m = model_id.split("/", 1)[-1] if "/" in model_id else model_id
    return m.split(":", 1)[0]


def select_gemini_thinking_level(gemini_model: str, thinking_mode: str) -> str:
    """Select optimal valid thinking_level per official 2026 Google Gemini thinking.md matrix.

    - gemini-4-* and gemini-3.8-flash do NOT support 'minimal'; lowest valid level is 'low'.
    - gemini-3.6-flash, gemini-3.5-flash-lite, gemini-3.1-flash-lite support 'minimal' (near-off).
    """
    if thinking_mode == "enabled":
        return "medium"
    m = gemini_model.lower()
    if any(k in m for k in ("3.6-flash", "3.5-flash-lite", "3.1-flash-lite", "3-flash-preview")):
        return "minimal"
    return "low"


def select_openrouter_reasoning_config(model_id: str, thinking_mode: str) -> dict[str, Any]:
    """Select exact OpenRouter reasoning config without triggering 400 fallback to 'high'."""
    if thinking_mode == "enabled":
        return {"effort": "medium"}
    fam = infer_model_family(model_id)
    if fam == "google":
        lvl = select_gemini_thinking_level(normalize_gemini_model_id(model_id), thinking_mode)
        return {"effort": lvl}
    if fam == "anthropic" and "sonnet-5" in model_id.lower():
        return {"effort": "low"}
    if fam in ("mistral", "openai", "xai"):
        return {"effort": "low"}
    return {"enabled": False}


_OR_PRICING_CACHE: dict[str, tuple[float, float]] | None = None


def fetch_openrouter_models(timeout: int = 20) -> list[dict[str, Any]]:
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/models",
        headers={"Accept": "application/json", "User-Agent": "VulgarTongue/0.3"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return payload.get("data", [])


def get_openrouter_pricing(model_id: str) -> tuple[float, float]:
    global _OR_PRICING_CACHE
    if _OR_PRICING_CACHE is None:
        _OR_PRICING_CACHE = {}
        try:
            for item in fetch_openrouter_models():
                pricing = item.get("pricing") or {}
                p_in = float(pricing.get("prompt") or 0.0)
                p_out = float(pricing.get("completion") or 0.0)
                _OR_PRICING_CACHE[item["id"]] = (p_in, p_out)
        except Exception:
            pass
    if model_id in _OR_PRICING_CACHE:
        return _OR_PRICING_CACHE[model_id]
    if model_id.endswith(":batch"):
        base_in, base_out = _OR_PRICING_CACHE.get(model_id[:-6], (0.0, 0.0))
        return (base_in * 0.5, base_out * 0.5)
    return (0.0, 0.0)


def _anthropic_rates_per_m(native_model: str) -> tuple[float, float]:
    if "haiku-5-5" in native_model:
        return (0.10, 0.50)
    if "haiku-4-5" in native_model:
        return (1.00, 5.00)
    if "sonnet-5" in native_model:
        return (2.00, 10.00)
    if "opus-5-5" in native_model:
        return (4.00, 20.00)
    return (3.00, 15.00)


def _gemini_rates_per_m(native_model: str) -> tuple[float, float]:
    if "3.5-flash-lite" in native_model:
        return (0.30, 2.50)
    if "3.6-flash" in native_model or "3.7-flash" in native_model:
        return (0.75, 3.75)
    if "3.8-flash" in native_model:
        return (0.825, 4.125)
    if "4-hydrogen" in native_model:
        return (1.50, 7.50)
    if "4-neon" in native_model:
        return (3.00, 15.00)
    return (4.00, 20.00)


def estimate_cost_usd(
    provider: str,
    model_id: str,
    est_input_tokens: int = 20500,
    est_output_tokens: int = 4200,
) -> float:
    """Calibrated pre-flight estimator matching actual ~20.5k writer / ~9.8k critic token footprints."""
    if provider == "opencode" and "free" in model_id:
        return 0.0
    if provider == "openrouter":
        p_in, p_out = get_openrouter_pricing(model_id)
        if p_in or p_out:
            return est_input_tokens * p_in + est_output_tokens * p_out
    if provider == "anthropic":
        r_in, r_out = _anthropic_rates_per_m(normalize_anthropic_model_id(model_id))
        return (est_input_tokens * r_in + est_output_tokens * r_out) / 1_000_000
    if provider == "gemini":
        r_in, r_out = _gemini_rates_per_m(normalize_gemini_model_id(model_id))
        mult = 0.5 if os.environ.get("GEMINI_SERVICE_TIER", "").strip() == "flex" else 1.0
        return mult * (est_input_tokens * r_in + est_output_tokens * r_out) / 1_000_000
    return (est_input_tokens * 0.50 + est_output_tokens * 1.50) / 1_000_000


def log_spend(record: dict[str, Any], spend_path: Path | None = None) -> None:
    path = spend_path or (project_root() / "data" / "spend.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def cumulative_run_spend(run_id: str, spend_path: Path | None = None) -> float:
    path = spend_path or (project_root() / "data" / "spend.jsonl")
    if not path.is_file():
        return 0.0
    total = 0.0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("run_id") == run_id:
            total += float(rec.get("cost_usd", 0.0))
    return total


def build_provider_payload(
    *,
    provider: str,
    model_id: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.4,
    max_tokens: int = 8192,
    thinking_mode: str = "disabled",
    json_mode: bool = True,
    json_schema: dict[str, Any] | None = None,
    run_id: str | None = None,
) -> tuple[str, dict[str, str], dict[str, Any]]:
    """Construct exact verified HTTP (url, headers, body) tuple for unit-testable inspection and execution."""
    fam = infer_model_family(model_id)

    if provider in ("openrouter", "openai_compat"):
        if provider == "openrouter":
            url = "https://openrouter.ai/api/v1/chat/completions"
            api_key = os.environ.get("OPENROUTER_API_KEY", "")
            if not api_key:
                raise RuntimeError("Missing OPENROUTER_API_KEY in environment or .env")
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://vulgartongue.org",
                "X-Title": "Vulgar Tongue Clean-Room Lexicography",
            }
            # Enable OpenRouter prompt-prefix caching on Anthropic & Google routes (~80-90% input savings)
            sys_content: Any = (
                [{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}]
                if fam in ("anthropic", "google")
                else system_prompt
            )
        else:
            base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
            url = f"{base_url}/chat/completions"
            api_key = os.environ.get("OPENAI_API_KEY", "")
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
            sys_content = system_prompt

        body: dict[str, Any] = {
            "model": model_id,
            "messages": [
                {"role": "system", "content": sys_content},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": max_tokens,
        }
        if fam != "anthropic":
            body["temperature"] = temperature
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        if provider == "openrouter":
            body["reasoning"] = select_openrouter_reasoning_config(model_id, thinking_mode)
            if run_id:
                body["session_id"] = run_id
        elif ("deepseek" in url.lower() or fam == "deepseek") and thinking_mode == "disabled":
            body["thinking"] = {"type": "disabled"}
        return url, headers, body

    if provider == "anthropic":
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not api_key:
            raise RuntimeError("Missing ANTHROPIC_API_KEY in environment or .env")
        native_model = normalize_anthropic_model_id(model_id)
        cache_ttl = os.environ.get("ANTHROPIC_CACHE_TTL", "5m")
        cache_ctrl: dict[str, Any] = {"type": "ephemeral"}
        if cache_ttl == "1h":
            cache_ctrl["ttl"] = "1h"

        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2026-10-21",
            "Content-Type": "application/json",
        }
        body = {
            "model": native_model,
            "max_tokens": max_tokens,
            "system": [{"type": "text", "text": system_prompt, "cache_control": cache_ctrl}],
            "messages": [{"role": "user", "content": user_prompt}],
        }
        # claude-sonnet-5-5 rejects thinking={"type": "disabled"} with HTTP 400; use between_tools + low effort
        if "sonnet-5-5" in native_model:
            body["thinking"] = {"type": "between_tools"}
            body["output_config"] = {"effort": "low" if thinking_mode in ("disabled", "minimal") else "medium"}
        elif thinking_mode == "disabled":
            body["thinking"] = {"type": "disabled"}
        else:
            body["output_config"] = {"effort": "low" if thinking_mode == "minimal" else "medium"}

        if json_schema is not None:
            body.setdefault("output_config", {})["format"] = {
                "type": "json_schema",
                "schema": json_schema,
            }
        return url, headers, body

    if provider == "gemini":
        api_key = os.environ.get("GEMINI_API_KEY", "")
        if not api_key:
            raise RuntimeError("Missing GEMINI_API_KEY in environment or .env")
        native_model = normalize_gemini_model_id(model_id)
        api_ver = os.environ.get("GEMINI_API_VERSION", "v1beta")
        url = f"https://generativelanguage.googleapis.com/{api_ver}/interactions"
        headers = {
            "x-goog-api-key": api_key,
            "Api-Revision": "2026-05-20",
            "Content-Type": "application/json",
        }
        t_level = select_gemini_thinking_level(native_model, thinking_mode)
        gen_cfg: dict[str, Any] = {
            "temperature": temperature,
            "max_output_tokens": max(max_tokens, 8192),
            "thinking_level": t_level,
        }
        body = {
            "model": native_model,
            "system_instruction": system_prompt,
            "input": user_prompt,
            "store": False,
            "generation_config": gen_cfg,
        }
        service_tier = os.environ.get("GEMINI_SERVICE_TIER", "").strip()
        if service_tier:
            body["service_tier"] = service_tier
        if json_mode:
            fmt: dict[str, Any] = {"type": "text", "mime_type": "application/json"}
            if json_schema is not None:
                fmt["schema"] = json_schema
            body["response_format"] = fmt
        return url, headers, body

    raise ValueError(f"Unsupported HTTP provider: {provider!r}")


def call_llm(
    *,
    provider: str,
    model_id: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.4,
    max_tokens: int = 8192,
    thinking_mode: str = "disabled",
    json_mode: bool = True,
    json_schema: dict[str, Any] | None = None,
    run_id: str | None = None,
    purpose: str = "unspecified",
    timeout: int = 150,
) -> LLMResponse:
    """Execute a completion across openrouter, anthropic, gemini, openai_compat, or opencode."""
    load_dotenv()
    t0 = time.monotonic()

    if provider in ("openrouter", "openai_compat"):
        url, headers, body = build_provider_payload(
            provider=provider,
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            thinking_mode=thinking_mode,
            json_mode=json_mode,
            json_schema=json_schema,
            run_id=run_id,
        )
        data = _post_json(url, headers, body, timeout=timeout)
        if "_http_error" in data and data["_status"] in (400, 422) and "reasoning" in body:
            body["reasoning"] = {"effort": "low"}
            data = _post_json(url, headers, body, timeout=timeout)
        if "_http_error" in data and data["_status"] in (400, 422):
            body["messages"][0]["content"] = system_prompt
            body.pop("response_format", None)
            body.pop("reasoning", None)
            body.pop("thinking", None)
            body.pop("temperature", None)
            data = _post_json(url, headers, body, timeout=timeout)
        if "_http_error" in data:
            raise RuntimeError(f"{provider} HTTP {data['_status']}: {data['_http_error']}")

        choice = (data.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        content = msg.get("content") or ""
        finish_reason = str(choice.get("finish_reason") or "unknown")
        usage = data.get("usage") or {}
        in_tok = int(usage.get("prompt_tokens") or 0)
        out_tok = int(usage.get("completion_tokens") or 0)
        prompt_details = usage.get("prompt_tokens_details") or {}
        comp_details = usage.get("completion_tokens_details") or {}
        cached_tok = int(prompt_details.get("cached_tokens") or usage.get("prompt_cache_hit_tokens") or 0)
        reas_tok = int(comp_details.get("reasoning_tokens") or 0)

        if "cost" in usage and usage["cost"] is not None:
            cost_usd = float(usage["cost"])
        else:
            p_in, p_out = get_openrouter_pricing(model_id) if provider == "openrouter" else (0.0, 0.0)
            uncached_in = max(0, in_tok - cached_tok)
            cost_usd = (uncached_in + cached_tok * 0.1) * p_in + out_tok * p_out
        raw_id = data.get("id")

    elif provider == "anthropic":
        url, headers, body = build_provider_payload(
            provider=provider,
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            thinking_mode=thinking_mode,
            json_mode=json_mode,
            json_schema=json_schema,
            run_id=run_id,
        )
        native_model = body["model"]
        data = _post_json(url, headers, body, timeout=timeout)
        if "_http_error" in data:
            raise RuntimeError(f"anthropic HTTP {data['_status']}: {data['_http_error']}")
        finish_reason = str(data.get("stop_reason") or "unknown")
        if finish_reason == "refusal":
            raise RuntimeError(f"Anthropic safety classifier declined request (stop_reason='refusal') on {native_model}")

        blocks = data.get("content") or []
        content = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        usage = data.get("usage") or {}
        base_in = int(usage.get("input_tokens") or 0)
        cache_write = int(usage.get("cache_creation_input_tokens") or 0)
        cached_tok = int(usage.get("cache_read_input_tokens") or 0)
        in_tok = base_in + cache_write + cached_tok
        out_tok = int(usage.get("output_tokens") or 0)
        reas_tok = 0

        r_in, r_out = _anthropic_rates_per_m(native_model)
        write_mult = 2.0 if os.environ.get("ANTHROPIC_CACHE_TTL") == "1h" else 1.25
        cost_usd = (
            (base_in * r_in + cache_write * r_in * write_mult + cached_tok * r_in * 0.10 + out_tok * r_out)
            / 1_000_000
        )
        raw_id = data.get("id")
        model_id = native_model

    elif provider == "gemini":
        url, headers, body = build_provider_payload(
            provider=provider,
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            thinking_mode=thinking_mode,
            json_mode=json_mode,
            json_schema=json_schema,
            run_id=run_id,
        )
        native_model = body["model"]
        data = _post_json(url, headers, body, timeout=timeout)
        if "_http_error" in data:
            raise RuntimeError(f"gemini Interactions HTTP {data['_status']}: {data['_http_error']}")

        finish_reason = str(data.get("status") or "unknown")
        steps = data.get("steps") or []
        text_parts: list[str] = []
        for step in steps:
            if step.get("type") == "model_output":
                for c in step.get("content") or []:
                    if c.get("type") == "text":
                        text_parts.append(c.get("text", ""))
        content = "".join(text_parts) or str(data.get("output_text") or "")

        usage = data.get("usage") or {}
        in_tok = int(usage.get("total_input_tokens") or 0)
        cached_tok = int(usage.get("total_cached_tokens") or 0)
        out_tok = int(usage.get("total_output_tokens") or 0)
        reas_tok = int(usage.get("total_thought_tokens") or 0)

        r_in, r_out = _gemini_rates_per_m(native_model)
        tier_mult = 0.5 if body.get("service_tier") == "flex" else 1.0
        uncached_in = max(0, in_tok - cached_tok)
        cost_usd = (
            tier_mult * ((uncached_in + cached_tok * 0.10) * r_in + (out_tok + reas_tok) * r_out) / 1_000_000
        )
        raw_id = data.get("id")
        model_id = native_model

    elif provider == "opencode":
        # Pass prompt over stdin instead of CLI argv (avoids Linux 131KB MAX_ARG_STRLEN crash & ps aux leak)
        oc_model = model_id
        if "#" not in oc_model and thinking_mode in ("disabled", "minimal"):
            oc_model = f"{oc_model}#low"
        full_prompt = (
            "IMPORTANT: Do NOT call any tools, bash commands, file reads/edits, or web searches. "
            "Reply directly from your own linguistic memory with ONLY the requested raw JSON object.\n\n"
            f"=== SYSTEM INSTRUCTIONS ===\n{system_prompt}\n\n=== USER TASK ===\n{user_prompt}\n"
        )
        proc = subprocess.run(
            ["opencode", "run", "--archived", "--format", "json", "-m", oc_model],
            input=full_prompt,
            capture_output=True,
            text=True,
            timeout=max(timeout, 240),
            cwd="/tmp",
        )
        if proc.returncode != 0:
            raise RuntimeError(f"opencode exited {proc.returncode}: {proc.stderr[:600]}")
        text_chunks: list[str] = []
        in_tok = out_tok = cached_tok = reas_tok = 0
        finish_reason = "stop"
        cost_usd = 0.0
        raw_id = None
        for line in proc.stdout.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            part = ev.get("part") or {}
            if ev.get("type") == "text":
                text_chunks.append(part.get("text") or "")
            elif ev.get("type") == "step_finish":
                finish_reason = str(part.get("reason") or "stop")
                cost_usd += float(part.get("cost") or 0.0)
                toks = part.get("tokens") or {}
                in_tok += int(toks.get("input") or 0)
                out_tok += int(toks.get("output") or 0)
                reas_tok += int(toks.get("reasoning") or 0)
                cache_obj = toks.get("cache") or {}
                cached_tok += int(cache_obj.get("read") or 0)
                raw_id = ev.get("sessionID")
        content = "".join(text_chunks)

    else:
        raise ValueError(f"Unsupported provider: {provider!r}")

    latency_s = round(time.monotonic() - t0, 3)
    family = infer_model_family(model_id)
    resp = LLMResponse(
        provider=provider,
        model_id=model_id,
        model_family=family,
        content=content,
        finish_reason=finish_reason,
        input_tokens=in_tok,
        cached_tokens=cached_tok,
        output_tokens=out_tok,
        reasoning_tokens=reas_tok,
        cost_usd=round(cost_usd, 6),
        latency_s=latency_s,
        raw_id=raw_id,
    )

    log_spend(
        {
            "timestamp": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "run_id": run_id,
            "purpose": purpose,
            "provider": provider,
            "model_id": model_id,
            "model_family": family,
            "finish_reason": finish_reason,
            "input_tokens": in_tok,
            "cached_tokens": cached_tok,
            "output_tokens": out_tok,
            "reasoning_tokens": reas_tok,
            "cost_usd": resp.cost_usd,
            "latency_s": latency_s,
            "raw_id": raw_id,
        }
    )
    return resp


def _post_json(url: str, headers: dict[str, str], payload: dict[str, Any], timeout: int = 150) -> dict[str, Any]:
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=raw, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        return {"_http_error": err_body[:1200], "_status": e.code}


def extract_json_object(text: str) -> dict[str, Any]:
    """Robustly parse a JSON object from model text (stripping optional markdown fences)."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3].strip()
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        obj = json.loads(cleaned[start : end + 1])
        if isinstance(obj, dict):
            return obj
    raise ValueError(f"Response did not contain a valid JSON object (preview: {text[:240]!r})")
