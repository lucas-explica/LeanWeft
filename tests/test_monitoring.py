"""Local status-line helper tests; no client, network or transcript access."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "claude_statusline.py"
spec = importlib.util.spec_from_file_location("claude_statusline", SCRIPT)
statusline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(statusline)


class StatusLineTests(unittest.TestCase):
    def test_renders_cost_context_latest_usage_and_cache(self):
        payload = {
            "model": {"display_name": "Sonnet"},
            "cost": {"total_cost_usd": 0.427, "total_duration_ms": 754000},
            "context_window": {
                "used_percentage": 21.7,
                "current_usage": {
                    "input_tokens": 1200,
                    "cache_read_input_tokens": 2400,
                    "cache_creation_input_tokens": 500,
                    "output_tokens": 800,
                },
            },
            "prompt_cache": {"hit_ratio": 0.91},
            "session_id": "12345678-aaaa",
        }
        rendered = statusline.render(payload)
        self.assertIn("[Sonnet]", rendered)
        self.assertIn("$0.43 est.", rendered)
        self.assertIn("ctx 22%", rendered)
        self.assertIn("last in 4.1k", rendered)
        self.assertIn("cache r2.4k/w500", rendered)
        self.assertIn("out 800", rendered)
        self.assertIn("cache-hit 91%", rendered)
        self.assertIn("12m34s", rendered)
        self.assertIn("#12345678", rendered)

    def test_handles_missing_fields_after_compaction(self):
        rendered = statusline.render({"context_window": {"current_usage": None}})
        self.assertIn("[Claude]", rendered)
        self.assertNotIn("last in", rendered)

    def test_rejects_invalid_numbers(self):
        rendered = statusline.render({"cost": {"total_cost_usd": float("nan")},
                                      "context_window": {"used_percentage": -1}})
        self.assertNotIn("$", rendered)
        self.assertNotIn("ctx", rendered)

    def test_stdin_cli_is_local_and_handles_bad_json(self):
        good = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps({"model": {"display_name": "Opus"}}),
                              text=True, capture_output=True, check=True, timeout=5)
        self.assertIn("[Opus]", good.stdout)
        bad = subprocess.run([sys.executable, str(SCRIPT)], input="not-json", text=True,
                             capture_output=True, check=True, timeout=5)
        self.assertEqual(bad.stdout.strip(), "LeanWeft | usage unavailable")


if __name__ == "__main__":
    unittest.main()
