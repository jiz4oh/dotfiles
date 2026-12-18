#!/usr/bin/env python3
"""Blackbox CLI and hook protocol tests for agent-testguard & agent-testguard-hook."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
GUARD_BIN = REPO_ROOT / "chezmoi" / "bin" / "executable_agent-testguard"
HOOK_BIN = REPO_ROOT / "chezmoi" / "bin" / "executable_agent-testguard-hook"


def init_temp_repo(td: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=td, check=True)
    subprocess.run(["git", "config", "core.hooksPath", "/dev/null"], cwd=td, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=td, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=td, check=True)
    (td / "README.md").write_text("init\n")
    subprocess.run(["git", "add", "README.md"], cwd=td, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=td, check=True)


class AgentTestguardCLITest(unittest.TestCase):
    def test_blocks_cross_layer_stack_and_allows_structured_exemption(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            init_temp_repo(root)
            (root / "cmd" / "bridge").mkdir(parents=True)
            (root / "internal" / "foo").mkdir(parents=True)
            (root / "cmd" / "bridge" / "feature_e2e_test.go").write_text(
                "package main\nimport \"testing\"\nfunc TestFeatureE2E(t *testing.T) {}\n"
            )
            (root / "internal" / "foo" / "foo_test.go").write_text(
                "package foo_test\nimport \"testing\"\n"
                "type stubStore struct{ calls int }\n"
                "func (s *stubStore) Get() int { s.calls++; return 1 }\n"
                "func (s *stubStore) Set(v int) { s.calls++ }\n"
                "func TestFoo(t *testing.T) { s := &stubStore{}; _ = s.Get() }\n"
            )
            subprocess.run(["git", "add", "."], cwd=root, check=True)

            proc = subprocess.run(
                [sys.executable, str(GUARD_BIN), "--repo", str(root), "--staged", "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1)
            rules = {v["rule"] for v in json.loads(proc.stdout)["violations"]}
            self.assertIn("cross-layer-stack", rules)
            self.assertIn("mock-stub-interaction", rules)

            # Adding structured allowlist exemption clears the block
            (root / "testguard-allowlist.yaml").write_text(
                "exemptions:\n"
                "  - file: internal/foo/foo_test.go\n"
                "    rule: \"*\"\n"
                "    reason: legacy transition test pending E2E migration\n"
            )
            proc2 = subprocess.run(
                [sys.executable, str(GUARD_BIN), "--repo", str(root), "--staged", "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc2.returncode, 0, proc2.stdout)

    def test_pure_stateless_logic_calculator_has_zero_false_positives(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            init_temp_repo(root)
            (root / "sites" / "calc" / "tests").mkdir(parents=True)
            (root / "sites" / "calc" / "tests" / "calculators.test.mjs").write_text(
                "import test from 'node:test';\nimport assert from 'node:assert/strict';\n"
                "test('adds fee', () => assert.equal(1 + 2, 3));\n"
            )
            proc = subprocess.run(
                [sys.executable, str(GUARD_BIN), "--repo", str(root), "--working-tree", "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_hook_soft_warns_pretool_injects_preinvocation_and_hard_blocks_stop(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "repo"
            art = Path(td) / "art"
            root.mkdir()
            art.mkdir()
            init_temp_repo(root)
            priv_call = "state." + "_handle_callback({})"
            bad_py = f"import unittest\nclass T(unittest.TestCase):\n    def test_x(self):\n        {priv_call}\n"
            test_path = root / "test_demo.py"
            test_path.write_text(bad_py)

            # 1. PreToolUse returns allow (soft warning only) and persists state file
            pre_in = {
                "hookEventName": "PreToolUse",
                "cwd": str(root),
                "artifactDirectoryPath": str(art),
                "toolCall": {"name": "write_file", "args": {"Path": str(test_path), "Content": bad_py}},
            }
            p1 = subprocess.run([sys.executable, str(HOOK_BIN)], input=json.dumps(pre_in), capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(p1.stdout)["decision"], "allow")

            # 2. PreInvocation consumes soft warning once and injects systemMessage
            inv_in = {"hookEventName": "PreInvocation", "cwd": str(root), "artifactDirectoryPath": str(art), "invocationNum": 1}
            p2 = subprocess.run([sys.executable, str(HOOK_BIN)], input=json.dumps(inv_in), capture_output=True, text=True, check=True)
            out2 = json.loads(p2.stdout)
            self.assertIn("injectSteps", out2)
            self.assertIn("whitebox-private", out2["injectSteps"][0]["systemMessage"]["systemMessage"])
            # Second PreInvocation is a no-op (debounced)
            p2b = subprocess.run([sys.executable, str(HOOK_BIN)], input=json.dumps(inv_in), capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(p2b.stdout), {})

            # 3. Stop hard-blocks on first pass, allows when continuationActive=True
            stop_in = {"hookEventName": "Stop", "cwd": str(root), "terminationReason": "NO_TOOL_CALL", "continuationActive": False}
            p3 = subprocess.run([sys.executable, str(HOOK_BIN)], input=json.dumps(stop_in), capture_output=True, text=True, check=True)
            out3 = json.loads(p3.stdout)
            self.assertEqual(out3["decision"], "continue")
            self.assertIn("whitebox-private", out3["reason"])

            stop_in["continuationActive"] = True
            p3b = subprocess.run([sys.executable, str(HOOK_BIN)], input=json.dumps(stop_in), capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(p3b.stdout)["decision"], "")


if __name__ == "__main__":
    unittest.main()
