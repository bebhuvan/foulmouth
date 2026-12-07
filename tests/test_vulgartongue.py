"""Deterministic unit test suite for Vulgar Tongue (schema, prose hygiene, providers, exports, and static site)."""

from __future__ import annotations

import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from vulgartongue.paths import iter_canonical_entry_paths, sha256_file
from vulgartongue.pipeline import audit_entry_cross_family
from vulgartongue.providers import build_provider_payload, normalize_anthropic_model_id
from vulgartongue.site import build_site
from vulgartongue.validate import validate_entry


class VulgarTongueTests(unittest.TestCase):
    def test_canonical_and_exemplar_entries_valid(self) -> None:
        exemplars = list((ROOT / "examples").glob("*.json"))
        self.assertGreaterEqual(len(exemplars), 4)
        for p in exemplars:
            data = json.loads(p.read_text(encoding="utf-8"))
            errs, _ = validate_entry(data, source_path=p)
            self.assertEqual(errs, [], f"Exemplar {p.name} failed validation: {errs}")

        canon = iter_canonical_entry_paths(ROOT)
        self.assertGreaterEqual(len(canon), 9)
        for p in canon:
            data = json.loads(p.read_text(encoding="utf-8"))
            errs, _ = validate_entry(data, source_path=p, require_cross_family_audit=True)
            self.assertEqual(errs, [], f"Canonical entry {p} failed validation: {errs}")

    def test_tier_segregation_and_gated_invariants(self) -> None:
        slur = json.loads((ROOT / "examples" / "en_kike.json").read_text(encoding="utf-8"))

        bad_open = copy.deepcopy(slur)
        bad_open["safety"]["access_tier"] = "open"
        errs, _ = validate_entry(bad_open)
        self.assertTrue(any("cannot have safety.access_tier='open'" in e for e in errs))

        bad_fg = copy.deepcopy(slur)
        bad_fg["field_guide"] = {
            "how_to_pull_it_off": "x",
            "how_to_get_punched": "y",
            "emergency_swerve": None,
        }
        bad_fg["escalation_ladder"] = [{"rung": 1, "expression": "x", "romanization": None, "vibe": "y"}]
        errs, _ = validate_entry(bad_fg)
        self.assertTrue(any("field_guide=null" in e for e in errs))
        self.assertTrue(any("escalation_ladder=[]" in e for e in errs))

        bad_hm = copy.deepcopy(slur)
        bad_hm["harm_and_marginalization"] = None
        errs, _ = validate_entry(bad_hm)
        self.assertTrue(any("harm_and_marginalization object is required" in e for e in errs))

        wrong_folder = ROOT / "entries" / "open" / "en" / "kike.json"
        errs, _ = validate_entry(slur, source_path=wrong_folder)
        self.assertTrue(any("segregation mismatch" in e for e in errs))

    def test_non_latin_romanization_bowdlerization_and_prose_hygiene(self) -> None:
        hi = json.loads((ROOT / "examples" / "hi_bhenchod.json").read_text(encoding="utf-8"))

        missing_rom = copy.deepcopy(hi)
        missing_rom["senses"][0]["examples"][0]["romanization"] = None
        errs, _ = validate_entry(missing_rom)
        self.assertTrue(any("romanization required" in e for e in errs))

        censored = copy.deepcopy(hi)
        censored["headword"]["lemma"] = "बहन***"
        errs, _ = validate_entry(censored)
        self.assertTrue(any("bowdlerized" in e for e in errs))

        cliche = copy.deepcopy(hi)
        cliche["social_life_and_register"] += " Scholars note this is a pattern common to many words across ages, classes, and genders."
        errs, _ = validate_entry(cliche)
        self.assertTrue(any("anonymous_authority" in e for e in errs))
        self.assertTrue(any("moralizing_tail" in e for e in errs))
        self.assertTrue(any("generic_sociology" in e for e in errs))

    def test_provider_payload_builders_and_cross_family_law(self) -> None:
        self.assertEqual(normalize_anthropic_model_id("anthropic/claude-haiku-5.5:batch"), "claude-haiku-5-5")

        env = {
            "OPENROUTER_API_KEY": "test-or",
            "ANTHROPIC_API_KEY": "test-ant",
            "GEMINI_API_KEY": "test-gem",
            "OPENAI_API_KEY": "test-ds",
            "OPENAI_BASE_URL": "https://api.deepseek.com/v1",
        }
        with mock.patch.dict(os.environ, env, clear=False):
            # 1. Gemini v1beta/interactions + Api-Revision + thinking_level
            url, headers, body = build_provider_payload(
                provider="gemini",
                model_id="google/gemini-4-hydrogen",
                system_prompt="sys",
                user_prompt="usr",
            )
            self.assertTrue(url.endswith("/v1beta/interactions"))
            self.assertEqual(headers["Api-Revision"], "2026-05-20")
            self.assertEqual(body["generation_config"]["thinking_level"], "low")
            self.assertEqual(body["response_format"]["mime_type"], "application/json")
            self.assertFalse(body["store"])

            _, _, body_lite = build_provider_payload(
                provider="gemini",
                model_id="gemini-3.5-flash-lite",
                system_prompt="sys",
                user_prompt="usr",
            )
            self.assertEqual(body_lite["generation_config"]["thinking_level"], "minimal")

            # 2. Anthropic Haiku 5.5 vs Sonnet 5.5 thinking guard + no temperature
            _, ant_headers, haiku_body = build_provider_payload(
                provider="anthropic",
                model_id="anthropic/claude-haiku-5.5:batch",
                system_prompt="sys",
                user_prompt="usr",
            )
            self.assertEqual(ant_headers["anthropic-version"], "2026-10-21")
            self.assertNotIn("temperature", haiku_body)
            self.assertEqual(haiku_body["thinking"], {"type": "disabled"})

            _, _, sonnet_body = build_provider_payload(
                provider="anthropic",
                model_id="claude-sonnet-5-5",
                system_prompt="sys",
                user_prompt="usr",
            )
            self.assertEqual(sonnet_body["thinking"], {"type": "between_tools"})
            self.assertEqual(sonnet_body["output_config"]["effort"], "low")

            # 3. OpenRouter prompt caching block + session_id
            _, _, or_body = build_provider_payload(
                provider="openrouter",
                model_id="anthropic/claude-haiku-5.5",
                system_prompt="sys",
                user_prompt="usr",
                run_id="wave-1",
            )
            self.assertIsInstance(or_body["messages"][0]["content"], list)
            self.assertIn("cache_control", or_body["messages"][0]["content"][0])
            self.assertEqual(or_body["session_id"], "wave-1")
            self.assertEqual(or_body["reasoning"], {"enabled": False})

            # 4. DeepSeek openai_compat thinking disabled
            _, _, ds_body = build_provider_payload(
                provider="openai_compat",
                model_id="deepseek-chat",
                system_prompt="sys",
                user_prompt="usr",
            )
            self.assertEqual(ds_body["thinking"], {"type": "disabled"})

        # 5. Cross-Family Critic Law blocks self-grading
        haiku_entry = json.loads((ROOT / "entries" / "open" / "es-ar" / "boludo.json").read_text(encoding="utf-8"))
        with self.assertRaises(ValueError):
            audit_entry_cross_family(haiku_entry, critic_model_id="anthropic/claude-sonnet-5.5")

    def test_export_and_site_build_smoke(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site_dir = Path(tmp) / "site"
            info = build_site(site_dir)
            self.assertGreaterEqual(info["entries_built"], 9)

            # Verify Frictionless datapackage checksums
            dp = json.loads((site_dir / "corpus" / "datapackage.json").read_text(encoding="utf-8"))
            for res in dp["resources"]:
                fpath = site_dir / "corpus" / res["path"]
                self.assertTrue(fpath.is_file())
                self.assertEqual(sha256_file(fpath), res["sha256"])

            # Verify Markdown table & inline bold/code rendered cleanly on methodology.html
            meth_html = (site_dir / "methodology.html").read_text(encoding="utf-8")
            self.assertIn("<table class='dl'>", meth_html)
            self.assertNotIn("**", meth_html)

            # Verify standalone survival handbook, traffic-light badges, trajectory, & scrubbed meta on gated slur
            self.assertTrue((site_dir / "survival.html").is_file())
            index_html = (site_dir / "index.html").read_text(encoding="utf-8")
            self.assertIn("sig-amber", index_html)
            self.assertIn("sig-red", index_html)
            kike_html = (site_dir / "entry" / "en" / "kike.html").read_text(encoding="utf-8")
            self.assertIn("Gated sociolinguistic reference entry", kike_html)
            self.assertIn("Mechanics of Targeting, Insult &amp; Marginalization", kike_html)
            self.assertIn("Historical Mutation Trajectory", kike_html)
            self.assertNotIn("kike (English)", kike_html.split("</head>")[0].lower())


if __name__ == "__main__":
    unittest.main()
