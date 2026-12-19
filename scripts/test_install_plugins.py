#!/usr/bin/env python3

import subprocess
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
INSTALLER = ROOT / "scripts/install_plugins"


class InstallPluginsTest(unittest.TestCase):
    def test_opencode_sync_preserves_existing_config_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            (source / "chezmoi/.chezmoidata").mkdir(parents=True)
            (source / ".chezmoiroot").write_text("chezmoi\n")
            (source / "chezmoi/.chezmoidata/plugins.toml").write_text(
                '[[plugins]]\nagent = "opencode"\nplugin = "@example/test-plugin"\n'
            )
            config = root / "opencode.json"
            original = {
                "$schema": "https://opencode.ai/config.json",
                "plugin": ["existing-plugin", "@openviking/opencode-plugin"],
                "mcp": {"existing": {"type": "remote", "url": "https://example.com/mcp"}},
            }
            config.write_text(json.dumps(original))
            command = [
                "python3",
                str(INSTALLER),
                "--source",
                str(source),
                "--opencode-only",
                "--opencode-config",
                str(config),
            ]

            subprocess.run(command, check=True, capture_output=True, text=True)
            first = json.loads(config.read_text())
            self.assertEqual(first["plugin"], original["plugin"])
            self.assertEqual(first["plugins"], ["@example/test-plugin"])
            self.assertEqual(first["mcp"], original["mcp"])

            subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertEqual(json.loads(config.read_text()), first)

    def test_dry_run_reads_repo_registry_and_builds_native_commands(self):
        result = subprocess.run(
            ["python3", str(INSTALLER), "--dry-run"],
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertNotIn("codex", result.stdout)
        self.assertNotIn("openviking", result.stdout)
        self.assertNotIn("@dietrichgebert/ponytail", result.stdout)
        self.assertIn("plugins sync complete", result.stdout)

    def test_registry_uses_separate_agent_entries(self):
        result = subprocess.run(
            ["chezmoi", "--source", str(ROOT), "execute-template", "{{ .plugins | toJson }}"],
            check=True, capture_output=True, text=True,
        )
        entries = json.loads(result.stdout)
        self.assertIsInstance(entries, list)
        self.assertTrue(all(entry["agent"] == "opencode" for entry in entries))
        self.assertTrue(all("opencode" not in entry for entry in entries))
        self.assertTrue(all("marketplace" not in entry for entry in entries if entry["agent"] == "opencode"))
        self.assertTrue(all(entry["plugin"] != "@dietrichgebert/ponytail" for entry in entries))


if __name__ == "__main__":
    unittest.main()
