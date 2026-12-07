"""Repository paths, .env loading, SHA-256 hashing, language registry, and 3-tier segregation mapping."""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

TIER_TO_DIR = {
    "open": "open",
    "contextual_reclaimed": "contextual",
    "gated_slur": "gated",
}


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def load_dotenv(env_path: Path | None = None) -> dict[str, str]:
    path = env_path or (project_root() / ".env")
    loaded: dict[str, str] = {}
    if not path.is_file():
        return loaded
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip("'").strip('"')
        loaded[k] = v
        os.environ.setdefault(k, v)
    return loaded


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_languages() -> dict[str, Any]:
    path = project_root() / "data" / "languages.json"
    return json.loads(path.read_text(encoding="utf-8"))["languages"]


def resolve_language_typology(bcp47: str, languages: dict[str, Any] | None = None) -> dict[str, Any] | None:
    langs = languages or load_languages()
    base = bcp47.split("-")[0]
    if bcp47 in langs:
        rec = langs[bcp47]
        return {
            "base_code": bcp47,
            "bcp47": bcp47,
            "display_name": rec["display_name"],
            "variety_name": rec["display_name"],
            "iso639_3": rec["iso639_3"],
            "family": rec["family"],
            "branch": rec["branch"],
            "glottocode": rec["glottocode"],
            "default_script": rec["default_script"],
            "direction": rec["direction"],
        }
    if base in langs:
        rec = langs[base]
        variety_name = rec.get("varieties", {}).get(bcp47, f"{rec['display_name']} ({bcp47})")
        return {
            "base_code": base,
            "bcp47": bcp47,
            "display_name": rec["display_name"],
            "variety_name": variety_name,
            "iso639_3": rec["iso639_3"],
            "family": rec["family"],
            "branch": rec["branch"],
            "glottocode": rec["glottocode"],
            "default_script": rec["default_script"],
            "direction": rec["direction"],
        }
    return None


def slugify_entry_id(entry_id: str) -> tuple[str, str]:
    """Return (base_lang, filename_stem) for an entry ID like 'fr-CA:tabarnak' -> ('fr-ca', 'tabarnak')."""
    bcp47, slug = entry_id.split(":", 1)
    safe_lang = re.sub(r"[^a-zA-Z0-9_-]", "_", bcp47.lower())
    safe_slug = re.sub(r"[^a-z0-9_.-]", "_", slug.lower())
    return safe_lang, safe_slug


def canonical_entry_path(entry: dict[str, Any], root: Path | None = None) -> Path:
    base = root or project_root()
    tier = entry["safety"]["access_tier"]
    tier_dir = TIER_TO_DIR[tier]
    lang_dir, slug = slugify_entry_id(entry["id"])
    return base / "entries" / tier_dir / lang_dir / f"{slug}.json"


def iter_canonical_entry_paths(root: Path | None = None, tier_filter: str | None = None) -> list[Path]:
    base = (root or project_root()) / "entries"
    if not base.exists():
        return []
    if tier_filter and tier_filter in TIER_TO_DIR:
        sub = base / TIER_TO_DIR[tier_filter]
        return sorted(sub.rglob("*.json")) if sub.exists() else []
    return sorted(base.rglob("*.json"))
