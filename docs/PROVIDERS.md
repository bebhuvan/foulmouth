# Native API, Caching & Reasoning-Token Configuration Guide (`v2026`)

Configured in [`src/vulgartongue/providers.py`](../src/vulgartongue/providers.py) from the canonical upstream LLM documentation feeds (read these in full before modifying batch, caching, structured-output, or effort/thinking pipelines):
- **Google Gemini:** `https://aistudio.google.com/llms.txt` (and Gemini Docs MCP `gemini_search_docs` / `gemini_get_doc` when installed)
- **Anthropic Claude:** `https://platform.claude.com/llms-full.txt` (`anthropic-version: 2026-10-21`)

---

## 1. Do We Need Reasoning / Thinking Tokens?

**No for prose drafting where supported; clamp to `"low"` on mandatory-thinking models.**
- **Prose Drafting (`write-entry`):** `0` thought tokens on `claude-haiku-5-5` and `deepseek-v3.2` produces cleaner, simpler, warmer human writing.
- **Mandatory-Thinking Models (`gemini-4-*`, `gemini-3.8-flash`, `claude-sonnet-5-5`):** Clamped automatically to `"low"` (or `"minimal"` on `gemini-3.6-flash` / `3.5-flash-lite`) so they never default to `"high"` and waste 3,500+ output-billed tokens.

---

## 2. Provider-by-Provider Tuning (`src/vulgartongue/providers.py`)

### A. OpenRouter (`--provider openrouter`)
- **Prompt Caching Enabled (`~80–90%` prefix savings):** Sends system instructions as a `cache_control: {"type": "ephemeral"}` block on Anthropic and Google routes alongside sticky `"session_id": run_id`.
- **`:batch` Pricing Support:** Automatically resolves `:batch` 50% discount pricing.

### B. Native Anthropic Messages API (`--provider anthropic`)
- **Header:** `"anthropic-version": "2026-10-21"`.
- **Model-Aware Thinking Guard:** Sends `"thinking": {"type": "disabled"}` on `claude-haiku-5-5`, while routing `claude-sonnet-5-5` (which rejects `"disabled"` with HTTP 400) to `{"thinking": {"type": "between_tools"}, "output_config": {"effort": "low"}}`.
- **No Sampling Params (`temperature`):** Omitted automatically on Claude models per the 2026 breaking-change spec.
- **Prompt Caching (`>=512` tokens on Haiku 5.5):** Supports default `5m` (`1.25x` write / `0.10x` read) or `ANTHROPIC_CACHE_TTL=1h` (`2.0x` write / `0.10x` read).

### C. Native Google Gemini Interactions API (`--provider gemini`)
- **Endpoint & Revision:** `POST https://generativelanguage.googleapis.com/v1beta/interactions` with header `"Api-Revision": "2026-05-20"` and `"store": false`.
- **Implicit Caching & Flex Tier (`50%` off):** Prompts `>= 4,096` tokens trigger automatic implicit caching on Gemini 3.8 / Gemini 4; set `GEMINI_SERVICE_TIER=flex` in `.env` for 50% Flex Inference discounts on background waves (`Interactions API` uses `service_tier="flex"` rather than `/v1beta/batches`).
- **May 2026 Structured JSON:** Uses `"response_format": {"type": "text", "mime_type": "application/json"}`.

### D. DeepSeek / OpenAI-Compatible (`--provider openai_compat`) & OpenCode (`--provider opencode`)
- **DeepSeek:** Automatically sends `"thinking": {"type": "disabled"}` and parses `prompt_cache_hit_tokens` (note: DeepSeek offers additional off-peak discounts outside peak UTC windows).
- **OpenCode (`subq-savant-1.4-free`):** Streams prompt safely over `stdin` (`--format json -m opencode-go/subq-savant-1.4-free#low`), avoiding Linux `MAX_ARG_STRLEN` limits and logging exact token/reasoning counts at `$0.00` cost.
