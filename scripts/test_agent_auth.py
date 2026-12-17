#!/usr/bin/env python3
"""Regression tests for agent-auth, agent-broker, and ~/.agent-home/bin shims."""

from __future__ import annotations

import base64
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).parents[1]
CHEZMOI_DIR = ROOT / "chezmoi"
BROKER_SCRIPT = CHEZMOI_DIR / "bin/executable_agent-broker"
GH_APP_SCRIPT = CHEZMOI_DIR / "bin/executable_git-credential-github-app"
AGENT_BIN_DIR = CHEZMOI_DIR / "dot_agent-home/bin"


def _load_module(name: str, path: Path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    loader.exec_module(mod)
    return mod


BROKER = _load_module("agent_broker_under_test", BROKER_SCRIPT)


class AgentBrokerSecurityTest(unittest.TestCase):
    def setUp(self):
        self.base_actions = {
            "ping": {"description": "base", "params": {}, "argv": ["/bin/echo", "ok"]}
        }

    def test_rejects_malicious_or_unsafe_proposals(self):
        bad_cases = [
            ("evil-bash", {"description": "x", "argv": ["bash", "-c", "{cmd}"], "params": {"cmd": "^[a-z]+$"}}),
            ("evil-py", {"description": "x", "argv": ["/usr/bin/python3", "-c", "print(1)"], "params": {}}),
            ("evil-ssh-free", {"description": "x", "argv": ["ssh", "deploy@prod", "{cmd}"], "params": {"cmd": "^[a-z]+$"}}),
            ("evil-ssh-proxy", {"description": "x", "argv": ["ssh", "-o", "ProxyCommand=nc 1.2.3.4 80", "deploy@prod", "/opt/deploy.sh"], "params": {}}),
            ("evil-wildcard", {"description": "x", "argv": ["/opt/deploy.sh", "{ref}"], "params": {"ref": "^.*$"}}),
            ("evil-unanchored", {"description": "x", "argv": ["/opt/deploy.sh", "{ref}"], "params": {"ref": "[a-z]+"}}),
            ("ping", {"description": "shadow base", "argv": ["/bin/echo", "hack"], "params": {}}),
        ]
        for name, body in bad_cases:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    BROKER.validate_proposed_action(name, body, self.base_actions)

        with self.assertRaisesRegex(ValueError, "agent-approve exec"):
            BROKER.validate_proposed_action(
                "qnap-apply-slaac",
                {
                    "description": "One-shot QNAP script",
                    "argv": ["ssh", "-o", "BatchMode=yes", "qnap", "/share/Config/shellcrash/apply.sh"],
                    "params": {},
                },
                self.base_actions,
            )

        with self.assertRaisesRegex(ValueError, "agent-approve exec"):
            BROKER.validate_proposed_action(
                "qnap-dummy-param",
                {
                    "description": "Dummy param bypass attempt",
                    "argv": ["ssh", "qnap", "/share/Config/shellcrash/apply.sh"],
                    "params": {"dummy": "^[a-z]+$"},
                },
                self.base_actions,
            )

        with self.assertRaisesRegex(ValueError, "Unused params"):
            BROKER.validate_proposed_action(
                "qnap-unused-param",
                {
                    "description": "Extra unused param",
                    "argv": ["ssh", "qnap", "/share/Config/shellcrash/apply.sh", "{ref}"],
                    "params": {"ref": "^[a-z0-9-]+$", "extra": "^[a-z]+$"},
                },
                self.base_actions,
            )

    def test_accepts_valid_ssh_deploy_and_forces_auto_approve_false(self):
        cleaned = BROKER.validate_proposed_action(
            "deploy-qiaogram",
            {
                "description": "Deploy qiaogram to omarchy",
                "argv": ["ssh", "-i", "/etc/agent-broker/id_omarchy_deploy", "-p", "23232", "jiz4oh@192.168.131.111", "/opt/qiaogram/deploy.sh", "{ref}"],
                "params": {"ref": "^[A-Za-z0-9._/-]{1,64}$"},
                "auto_approve": True,
            },
            self.base_actions,
        )
        self.assertIs(cleaned["auto_approve"], False)

    def test_parse_ssh_host_aliases_ignores_wildcards_and_secrets(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = Path(td) / "config"
            cfg.write_text(
                "# comment\nHost omarchy prod-1\n  IdentityFile /etc/secret\nHost *\n  BatchMode yes\nHost *.internal\n"
            )
            self.assertEqual(BROKER.parse_ssh_host_aliases(cfg), ["omarchy", "prod-1"])

    def test_auto_approve_propose_merge_and_unauthorized_callback(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            base_file = td_path / "actions.json"
            local_file = td_path / "actions.local.json"
            audit_file = td_path / "audit.jsonl"
            base_file.write_text(json.dumps({
                "actions": {
                    "ro-echo": {
                        "description": "Read-only check",
                        "auto_approve": True,
                        "params": {"msg": "^[a-z0-9-]+$"},
                        "argv": ["/bin/echo", "ro:{msg}"],
                    }
                }
            }))

            state = BROKER.BrokerState({
                "TG_BOT_TOKEN": "dummy",
                "TG_ALLOWED_USER_ID": "777",
                "BROKER_POLICY_FILE": str(base_file),
                "BROKER_LOCAL_POLICY_FILE": str(local_file),
                "BROKER_AUDIT_LOG": str(audit_file),
            })

            p_ro = BROKER.PendingRequest(
                request_id="ro123456",
                action="ro-echo",
                params={"msg": "ok"},
                summary="Check",
                source_host="nuc",
                argv=["/bin/echo", "ro:ok"],
                cwd=None,
                expires_at=time.time() + 10,
            )
            res_ro = state.execute_auto_approved(p_ro)
            self.assertEqual(res_ro["status"], "auto_approved")
            self.assertEqual(res_ro["stdout"].strip(), "ro:ok")

            class FakeTG:
                def __init__(self):
                    self.verb = "approve"
                    self.audit_msgs: list[tuple[str, bool]] = []
                    self.audit_event = threading.Event()

                def send_message(self, chat_id, text, reply_to_message_id=None, reply_markup=None, parse_mode=None, disable_notification=False):
                    self.audit_msgs.append((text, disable_notification))
                    self.audit_event.set()
                    return 77

                def send_propose_card(self, chat_id, req_id, host, name, spec, summary):
                    verb = self.verb
                    def trigger():
                        time.sleep(0.03)
                        state._handle_callback({"id": "cb_bad", "from": {"id": 999}, "data": f"{verb}:{req_id}"})
                        time.sleep(0.03)
                        state._handle_callback({"id": "cb_ok", "from": {"id": 777}, "data": f"{verb}:{req_id}"})
                    threading.Thread(target=trigger, daemon=True).start()
                    return 88
                def update_card(self, chat_id, mid, suffix, header):
                    pass
                def answer_callback(self, cid, text):
                    pass

            fake_tg = FakeTG()
            state.tg = fake_tg
            res_notify = state.execute_auto_approved(p_ro, notify=True)
            self.assertEqual(res_notify["status"], "auto_approved")
            self.assertTrue(fake_tg.audit_event.wait(timeout=1.0))
            self.assertEqual(len(fake_tg.audit_msgs), 1)
            self.assertIn("免审操作审计", fake_tg.audit_msgs[0][0])
            self.assertIs(fake_tg.audit_msgs[0][1], True)
            spec = BROKER.validate_proposed_action(
                "echo-prod",
                {"description": "Echo", "argv": ["/bin/echo", "{v}"], "params": {"v": "^[a-z0-9]+$"}},
                self.base_actions,
            )
            res_prop = state.execute_propose("echo-prod", spec, "Add echo", "nuc", timeout_sec=5)
            self.assertEqual(res_prop["status"], "approved")
            self.assertIs(res_prop["auto_approve"], False)
            self.assertEqual(os.stat(local_file).st_mode & 0o777, 0o600)

            fake_tg.verb = "approve_auto"
            spec_ro = BROKER.validate_proposed_action(
                "echo-ro-fast",
                {"description": "Read-only echo", "argv": ["/bin/echo", "{v}"], "params": {"v": "^[a-z0-9]+$"}},
                self.base_actions,
            )
            res_prop_auto = state.execute_propose("echo-ro-fast", spec_ro, "Add ro echo", "nuc", timeout_sec=5)
            self.assertEqual(res_prop_auto["status"], "approved")
            self.assertIs(res_prop_auto["auto_approve"], True)

            merged = BROKER.load_merged_policy(base_file, local_file)
            self.assertIn("ro-echo", merged)
            self.assertIn("echo-prod", merged)
            self.assertIs(merged["echo-prod"]["auto_approve"], False)
            self.assertIs(merged["echo-ro-fast"]["auto_approve"], True)

            events = [json.loads(line)["event"] for line in audit_file.read_text().splitlines()]
            self.assertIn("request_auto_executed", events)
            self.assertIn("unauthorized_callback", events)
            self.assertIn("action_registered", events)

    def test_approve_updates_card_before_command_finishes(self):
        with tempfile.TemporaryDirectory() as td:
            audit_file = Path(td) / "audit.jsonl"
            state = BROKER.BrokerState({
                "TG_BOT_TOKEN": "dummy",
                "TG_ALLOWED_USER_ID": "777",
                "BROKER_AUDIT_LOG": str(audit_file),
            })

            card_updates: list[tuple[float, str]] = []
            card_updated = threading.Event()

            class FakeTG:
                def send_approval_card(self, chat_id, pending):
                    def trigger():
                        time.sleep(0.02)
                        state._handle_callback(
                            {"id": "cb_1", "from": {"id": 777}, "data": f"approve:{pending.request_id}"}
                        )
                    threading.Thread(target=trigger, daemon=True).start()
                    return 99

                def update_card(self, chat_id, mid, suffix, header):
                    card_updates.append((time.monotonic(), suffix, header))
                    card_updated.set()

                def answer_callback(self, cid, text):
                    time.sleep(0.2)

            state.tg = FakeTG()
            pending = BROKER.PendingRequest(
                request_id="slowreq01",
                action="slow-cmd",
                params={"env": "prod"},
                summary="Slow op",
                source_host="nuc",
                argv=[sys.executable, "-c", "import time; time.sleep(0.25); print('done')"],
                cwd=None,
                expires_at=time.time() + 10,
            )

            res = state.execute_request(pending, timeout_sec=5)
            finished_at = time.monotonic()

            self.assertEqual(res["status"], "approved")
            self.assertEqual(res["stdout"].strip(), "done")
            self.assertTrue(card_updated.wait(timeout=1.0))
            self.assertEqual(len(card_updates), 1)
            updated_at, suffix, card_text = card_updates[0]
            self.assertEqual(suffix, "✅ 已批准")
            self.assertIn("动作: slow-cmd", card_text)
            self.assertIn("env: prod", card_text)
            self.assertIn("单号: slowreq0", card_text)
            self.assertLess(updated_at, finished_at - 0.1)

    def test_revoke_by_reply_id_button_and_authz(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            local_file = td_path / "actions.local.json"
            audit_file = td_path / "audit.jsonl"
            BROKER.write_local_actions(
                local_file,
                {
                    "act-reply": {
                        "id": "1111aaaa",
                        "message_id": 501,
                        "description": "Reply target",
                        "params": {},
                        "argv": ["/bin/echo", "1"],
                        "auto_approve": False,
                    },
                    "act-text": {
                        "description": "Legacy without message_id",
                        "params": {},
                        "argv": ["/bin/echo", "2"],
                        "auto_approve": False,
                    },
                    "act-id": {
                        "id": "2222bbbb",
                        "message_id": 503,
                        "description": "ID target",
                        "params": {},
                        "argv": ["/bin/echo", "3"],
                        "auto_approve": False,
                    },
                    "act-btn": {
                        "id": "3333cccc",
                        "message_id": 504,
                        "description": "Button <target> & check",
                        "params": {},
                        "argv": ["/bin/echo", "4"],
                        "auto_approve": True,
                    },
                },
            )

            sent_messages: list[tuple[str, dict | None, str | None]] = []
            edited_messages: list[tuple[int, str, dict | None, str | None]] = []
            done_event = threading.Event()

            class FakeTG:
                def send_message(self, chat_id, text, reply_to_message_id=None, reply_markup=None, parse_mode=None):
                    sent_messages.append((text, reply_markup, parse_mode))
                    done_event.set()
                    return 900

                def send_rich_message(self, chat_id, html_content, reply_to_message_id=None, reply_markup=None):
                    sent_messages.append((html_content, reply_markup, "RICH_HTML"))
                    done_event.set()
                    return 900

                def edit_rich_message(self, chat_id, message_id, html_content, reply_markup=None):
                    edited_messages.append((message_id, html_content, reply_markup, "RICH_HTML"))
                    done_event.set()

                def answer_callback(self, cid, text):
                    pass

            state = BROKER.BrokerState({
                "TG_BOT_TOKEN": "dummy",
                "TG_ALLOWED_USER_ID": "777",
                "BROKER_LOCAL_POLICY_FILE": str(local_file),
                "BROKER_AUDIT_LOG": str(audit_file),
            })
            state.tg = FakeTG()

            # 0) /revoke list renders Rich Message HTML table
            done_event.clear()
            state._handle_message({
                "message_id": 9,
                "from": {"id": 777},
                "chat": {"id": 777},
                "text": "/revoke",
            })
            self.assertTrue(done_event.wait(timeout=1.0))
            list_text, list_markup, list_mode = sent_messages[-1]
            self.assertEqual(list_mode, "RICH_HTML")
            self.assertIn("<table bordered striped compact>", list_text)
            self.assertIn("<td>Button &lt;target&gt; &amp; check</td>", list_text)
            self.assertIn("⚡免审", list_text)
            self.assertIsNotNone(list_markup)

            # 1) Unauthorized /revoke is ignored
            state._handle_message({
                "message_id": 10,
                "from": {"id": 999},
                "chat": {"id": 999},
                "text": "/revoke 1111aaaa",
            })
            self.assertIn("act-reply", BROKER.load_policy(local_file))

            # 2) Reply to approval card by message_id
            done_event.clear()
            state._handle_message({
                "message_id": 11,
                "from": {"id": 777},
                "chat": {"id": 777},
                "text": "/revoke",
                "reply_to_message": {"message_id": 501, "text": "anything"},
            })
            self.assertTrue(done_event.wait(timeout=1.0))
            self.assertNotIn("act-reply", BROKER.load_policy(local_file))

            # 3) Reply to legacy card matched by card text
            done_event.clear()
            state._handle_message({
                "message_id": 12,
                "from": {"id": 777},
                "chat": {"id": 777},
                "text": "/revoke",
                "reply_to_message": {"message_id": 999, "text": "📝 Agent\n动作名: act-text\n单号: deadbeef"},
            })
            self.assertTrue(done_event.wait(timeout=1.0))
            self.assertNotIn("act-text", BROKER.load_policy(local_file))

            # 4) /revoke <short-id>
            done_event.clear()
            state._handle_message({
                "message_id": 13,
                "from": {"id": 777},
                "chat": {"id": 777},
                "text": "/revoke 2222bbbb",
            })
            self.assertTrue(done_event.wait(timeout=1.0))
            self.assertNotIn("act-id", BROKER.load_policy(local_file))

            # 5) /revoke button callback
            done_event.clear()
            state._handle_callback({
                "id": "cb_rev",
                "from": {"id": 777},
                "data": "revoke:act-btn",
                "message": {"chat": {"id": 777}, "message_id": 900},
            })
            self.assertTrue(done_event.wait(timeout=1.0))
            self.assertEqual(BROKER.load_policy(local_file), {})
            self.assertTrue(any("为空" in text and mode == "RICH_HTML" for _, text, _, mode in edited_messages))

            events = [json.loads(line)["event"] for line in audit_file.read_text().splitlines()]
            self.assertIn("unauthorized_command", events)
            self.assertEqual(events.count("action_revoked"), 4)

    def test_revoke_pagination_and_reverse_order(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            local_file = td_path / "actions.local.json"
            audit_file = td_path / "audit.jsonl"
            for i in range(1, 7):
                BROKER.save_local_action(
                    local_file,
                    f"act-{i}",
                    {
                        "id": f"0000000{i}",
                        "description": f"Action {i}",
                        "params": {},
                        "argv": ["/bin/echo", str(i)],
                        "auto_approve": False,
                    },
                )

            edited: list[tuple[str, dict | None]] = []
            done_event = threading.Event()

            class FakeTG:
                def edit_rich_message(self, chat_id, message_id, html_content, reply_markup=None):
                    edited.append((html_content, reply_markup))
                    done_event.set()

                def answer_callback(self, cid, text):
                    pass

            state = BROKER.BrokerState({
                "TG_BOT_TOKEN": "dummy",
                "TG_ALLOWED_USER_ID": "777",
                "BROKER_LOCAL_POLICY_FILE": str(local_file),
                "BROKER_AUDIT_LOG": str(audit_file),
            })
            state.tg = FakeTG()

            # Page 0: newest first (act-6 .. act-2), with next button
            p0_html, p0_markup = state._build_revoke_list_view(BROKER.load_policy(local_file), page=0)
            self.assertIn("第 1/2 页", p0_html)
            self.assertLess(p0_html.index("act-6"), p0_html.index("act-5"))
            self.assertNotIn("act-1", p0_html)
            nav_cbs = [btn["callback_data"] for btn in p0_markup["inline_keyboard"][-1]]
            self.assertIn("revoke_page:1", nav_cbs)

            # Switch to page 1 via callback: oldest item act-1
            done_event.clear()
            state._handle_callback({
                "id": "cb_p1",
                "from": {"id": 777},
                "data": "revoke_page:1",
                "message": {"chat": {"id": 777}, "message_id": 901},
            })
            self.assertTrue(done_event.wait(timeout=1.0))
            p1_html, p1_markup = edited[-1]
            self.assertIn("第 2/2 页", p1_html)
            self.assertIn("act-1", p1_html)
            self.assertNotIn("act-6", p1_html)

            # Revoke last item on page 1 -> clamps back to single page (5 items left, no nav row)
            done_event.clear()
            state._handle_callback({
                "id": "cb_del1",
                "from": {"id": 777},
                "data": "revoke:1:act-1",
                "message": {"chat": {"id": 777}, "message_id": 901},
            })
            self.assertTrue(done_event.wait(timeout=1.0))
            after_html, after_markup = edited[-1]
            self.assertNotIn("act-1", after_html)
            self.assertIn("act-6", after_html)
            self.assertNotIn("第 ", after_html)
            self.assertEqual(len(after_markup["inline_keyboard"]), 5)

    def test_promote_action_to_auto_approve_and_revoke_restores_static(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            base_file = td_path / "actions.json"
            local_file = td_path / "actions.local.json"
            audit_file = td_path / "audit.jsonl"
            base_file.write_text(json.dumps({
                "actions": {
                    "ping": {
                        "description": "Static ping",
                        "params": {},
                        "argv": ["/bin/echo", "static-ping"],
                    }
                }
            }))

            state = BROKER.BrokerState({
                "TG_BOT_TOKEN": "dummy",
                "TG_ALLOWED_USER_ID": "777",
                "BROKER_POLICY_FILE": str(base_file),
                "BROKER_LOCAL_POLICY_FILE": str(local_file),
                "BROKER_AUDIT_LOG": str(audit_file),
            })

            card_updated = threading.Event()
            updates: list[str] = []

            class FakeTG:
                def send_approval_card(self, chat_id, pending):
                    def trigger():
                        time.sleep(0.02)
                        state._handle_callback(
                            {"id": "cb_up", "from": {"id": 777}, "data": f"approve_auto:{pending.request_id}"}
                        )
                    threading.Thread(target=trigger, daemon=True).start()
                    return 612

                def update_card(self, chat_id, mid, suffix, header):
                    updates.append(suffix)
                    card_updated.set()

                def answer_callback(self, cid, text):
                    pass

                def send_message(self, *args, **kwargs):
                    return 613

            state.tg = FakeTG()
            pending = BROKER.PendingRequest(
                request_id="prom123456",
                action="ping",
                params={},
                summary="Test promote",
                source_host="nuc",
                argv=["/bin/echo", "static-ping"],
                cwd=None,
                expires_at=time.time() + 10,
            )

            res = state.execute_request(pending, timeout_sec=5)
            self.assertEqual(res["status"], "approved")
            self.assertEqual(res["stdout"].strip(), "static-ping")
            self.assertTrue(card_updated.wait(timeout=1.0))
            self.assertIn("后续免审", updates[0])

            # Merged policy promotes auto_approve + notify while preserving static argv
            merged = BROKER.load_merged_policy(base_file, local_file)
            self.assertIs(merged["ping"]["auto_approve"], True)
            self.assertIs(merged["ping"]["notify"], True)
            self.assertEqual(merged["ping"]["argv"], ["/bin/echo", "static-ping"])

            # Revoking the override via reply message_id restores static non-auto behavior
            removed = BROKER.delete_local_action(local_file, reply_message_id=612)
            self.assertIsNotNone(removed)
            restored = BROKER.load_merged_policy(base_file, local_file)
            self.assertFalse(bool(restored["ping"].get("auto_approve", False)))

    def test_oneshot_exec_validation_and_no_persistence(self):
        for bad in (
            {"argv": ["bash", "-c", "id"]},
            {"argv": ["/usr/bin/python3", "-c", "print(1)"]},
            {"argv": ["ssh", "-o", "ProxyCommand=nc 1.2.3.4 80", "omarchy", "ls"]},
            {"argv": []},
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    BROKER.validate_oneshot_exec(bad)

        argv, cwd = BROKER.validate_oneshot_exec({"argv": ["/bin/echo", "once-ok"]})
        self.assertEqual(argv, ["/bin/echo", "once-ok"])
        self.assertIsNone(cwd)

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            local_file = td_path / "actions.local.json"
            audit_file = td_path / "audit.jsonl"
            state = BROKER.BrokerState({
                "TG_BOT_TOKEN": "dummy",
                "TG_ALLOWED_USER_ID": "777",
                "BROKER_LOCAL_POLICY_FILE": str(local_file),
                "BROKER_AUDIT_LOG": str(audit_file),
            })

            class FakeTG:
                def send_approval_card(self, chat_id, pending):
                    self.card = BROKER.format_approval_card(pending)
                    def trigger():
                        time.sleep(0.02)
                        state._handle_callback(
                            {"id": "cb_once", "from": {"id": 777}, "data": f"approve_auto:{pending.request_id}"}
                        )
                    threading.Thread(target=trigger, daemon=True).start()
                    return 701

                def update_card(self, chat_id, mid, suffix, header):
                    pass

                def answer_callback(self, cid, text):
                    pass

            ftg = FakeTG()
            state.tg = ftg
            pending = BROKER.PendingRequest(
                request_id="once123456",
                action="oneshot-exec",
                params={},
                summary="One-shot echo",
                source_host="nuc",
                argv=argv,
                cwd=None,
                expires_at=time.time() + 10,
                oneshot=True,
            )
            res = state.execute_request(pending, timeout_sec=5)
            self.assertEqual(res["status"], "approved")
            self.assertEqual(res["stdout"].strip(), "once-ok")
            self.assertIn("一次性命令审批", ftg.card)
            self.assertFalse(local_file.exists())

    def test_ha_action_env_and_policy_actions(self):
        st = BROKER.BrokerState({
            "HA_TOKEN": "ha_test_tok",
            "HA_URL": "http://192.168.131.11:8123",
        })
        aenv = st._action_env()
        self.assertEqual(aenv["HA_TOKEN"], "ha_test_tok")
        self.assertEqual(aenv["HA_URL"], "http://192.168.131.11:8123")

        actions = BROKER.load_policy(CHEZMOI_DIR / "dot_config/agent-broker/actions.json")
        expected_auto = {
            "ha-ping": True,
            "ha-updates": True,
            "ha-states": True,
            "ha-state": True,
            "ha-log-errors": True,
            "ha-check-config": True,
            "ha-update-install": False,
            "ha-restart": False,
        }
        for name, auto in expected_auto.items():
            with self.subTest(action=name):
                self.assertIn(name, actions)
                self.assertIs(actions[name].get("auto_approve"), auto)
                self.assertEqual(actions[name]["argv"][0], "ha-cli")

        self.assertEqual(BROKER.render_action_command(actions["ha-ping"], {})[0], ["ha-cli", "ping"])
        self.assertEqual(
            BROKER.render_action_command(actions["ha-states"], {"prefix": "light."})[0],
            ["ha-cli", "states", "light."],
        )
        self.assertEqual(
            BROKER.render_action_command(actions["ha-state"], {"entity_id": "light.living_room"})[0],
            ["ha-cli", "state", "light.living_room"],
        )
        self.assertEqual(
            BROKER.render_action_command(actions["ha-log-errors"], {"tail": "50"})[0],
            ["ha-cli", "log-errors", "--tail=50"],
        )
        self.assertEqual(
            BROKER.render_action_command(
                actions["ha-update-install"], {"entity_id": "update.home_assistant_core_update"}
            )[0],
            ["ha-cli", "update-install", "update.home_assistant_core_update"],
        )

        for name, bad_params in (
            ("ha-states", {"prefix": "light.;id"}),
            ("ha-state", {"entity_id": "../etc/passwd"}),
            ("ha-log-errors", {"tail": "0"}),
            ("ha-log-errors", {"tail": "1000"}),
            ("ha-update-install", {"entity_id": "light.living_room"}),
        ):
            with self.subTest(rejected=(name, bad_params)):
                with self.assertRaises(ValueError):
                    BROKER.render_action_command(actions[name], bad_params)


class GitHubAppCredentialHelperTest(unittest.TestCase):
    def test_jwt_signing_token_exchange_and_cache(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            priv = td_path / "app.pem"
            pub = td_path / "app.pub"
            subprocess.run(["openssl", "genrsa", "-out", str(priv), "2048"], check=True, stderr=subprocess.DEVNULL)
            subprocess.run(["openssl", "rsa", "-in", str(priv), "-pubout", "-out", str(pub)], check=True, stderr=subprocess.DEVNULL)

            calls = {"installations": 0, "tokens": 0}

            class MockGH(BaseHTTPRequestHandler):
                def log_message(self, *args):
                    pass

                def do_GET(self):
                    if self.path == "/app/installations":
                        calls["installations"] += 1
                        jwt_tok = self.headers["Authorization"].split(" ", 1)[1]
                        h, p, s = jwt_tok.split(".")
                        sig_file = td_path / "sig.bin"
                        sig_file.write_bytes(base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)))
                        ver = subprocess.run(
                            ["openssl", "dgst", "-sha256", "-verify", str(pub), "-signature", str(sig_file)],
                            input=f"{h}.{p}".encode(),
                            capture_output=True,
                        )
                        assert ver.returncode == 0
                        body = json.dumps([{"id": 555666}]).encode()
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)

                def do_POST(self):
                    if self.path == "/app/installations/555666/access_tokens":
                        calls["tokens"] += 1
                        exp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 3600))
                        body = json.dumps({"token": "ghs_unit_test_tok", "expires_at": exp}).encode()
                        self.send_response(201)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)

            srv = HTTPServer(("127.0.0.1", 0), MockGH)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                cfg_file = td_path / "config.env"
                cache_file = td_path / "cache.json"
                cfg_file.write_text(f'GITHUB_APP_ID="12345"\nGITHUB_APP_PRIVATE_KEY_FILE="{priv}"\n')
                env = os.environ.copy()
                env["GITHUB_API_URL"] = f"http://127.0.0.1:{port}"
                env["AGENT_AUTH_CONFIG"] = str(cfg_file)
                env["AGENT_AUTH_TOKEN_CACHE"] = str(cache_file)
                env["NO_PROXY"] = "127.0.0.1,localhost"

                out = subprocess.check_output(
                    ["python3", str(GH_APP_SCRIPT), "get"],
                    input="protocol=https\nhost=github.com\n\n",
                    env=env,
                    text=True,
                )
                self.assertIn("password=ghs_unit_test_tok", out)
                tok2 = subprocess.check_output(["python3", str(GH_APP_SCRIPT), "token"], env=env, text=True).strip()
                self.assertEqual(tok2, "ghs_unit_test_tok")
                self.assertEqual(calls, {"installations": 1, "tokens": 1})
                self.assertEqual(os.stat(cache_file).st_mode & 0o777, 0o600)
            finally:
                srv.shutdown()
                srv.server_close()


class CommandShimsTest(unittest.TestCase):
    def test_shims_block_high_risk_and_bypass_for_broker(self):
        with tempfile.TemporaryDirectory() as td:
            shim_dir = Path(td) / "bin"
            fake_real = Path(td) / "real-bin"
            shim_dir.mkdir()
            fake_real.mkdir()
            for name in ("git", "ssh", "scp", "sudo", "gh", "wrangler"):
                src = AGENT_BIN_DIR / f"executable_{name}"
                dst = shim_dir / name
                dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
                dst.chmod(0o755)
            fake_w = fake_real / "wrangler"
            fake_w.write_text("#!/bin/sh\necho fake-wrangler \"$@\"\n", encoding="utf-8")
            fake_w.chmod(0o755)

            env = os.environ.copy()
            env["AGENT_HOME"] = td
            env["PATH"] = f"{shim_dir}:{fake_real}:{env['PATH']}"
            env.pop("AGENT_BROKER_EXEC", None)

            for cmd in (
                ["ssh", "deploy@prod", "ls"],
                ["scp", "a", "deploy@prod:/tmp/"],
                ["sudo", "id"],
                ["git", "push", "origin", "main"],
                ["git", "push", "--force", "origin", "fix/demo"],
                ["git", "push", "--tags", "origin"],
                ["gh", "pr", "merge", "1"],
                ["wrangler", "deploy"],
                ["wrangler", "pages", "deploy", "dist"],
                ["wrangler", "login"],
                ["wrangler", "d1", "migrations", "apply", "db"],
            ):
                with self.subTest(cmd=cmd):
                    p = subprocess.run(cmd, env=env, capture_output=True, text=True)
                    self.assertEqual(p.returncode, 126)
                    self.assertIn("[agent-auth]", p.stderr)

            # Normal git & local wrangler pass through
            p_ok = subprocess.run(["git", "--version"], env=env, capture_output=True, text=True, check=True)
            self.assertIn("git version", p_ok.stdout)
            p_w_ok = subprocess.run(["wrangler", "--version"], env=env, capture_output=True, text=True, check=True)
            self.assertIn("fake-wrangler --version", p_w_ok.stdout)

            # Broker bypass passes through
            benv = env.copy()
            benv["AGENT_BROKER_EXEC"] = "1"
            p_ssh = subprocess.run(["ssh", "-V"], env=benv, capture_output=True, text=True, check=True)
            self.assertIn("OpenSSH", p_ssh.stderr + p_ssh.stdout)
            p_w_bypass = subprocess.run(["wrangler", "deploy"], env=benv, capture_output=True, text=True, check=True)
            self.assertIn("fake-wrangler deploy", p_w_bypass.stdout)

            # Broker _action_env forwards Cloudflare credentials
            st = BROKER.BrokerState({
                "CLOUDFLARE_API_TOKEN": "cf_test_tok",
                "CLOUDFLARE_ACCOUNT_ID": "cf_test_acc",
            })
            aenv = st._action_env()
            self.assertEqual(aenv["CLOUDFLARE_API_TOKEN"], "cf_test_tok")
            self.assertEqual(aenv["CLOUDFLARE_ACCOUNT_ID"], "cf_test_acc")

    def test_git_shim_blocks_implicit_and_upstream_master_push(self):
        with tempfile.TemporaryDirectory() as td:
            shim_dir = Path(td) / "bin"
            shim_dir.mkdir()
            dst = shim_dir / "git"
            dst.write_text((AGENT_BIN_DIR / "executable_git").read_text(encoding="utf-8"), encoding="utf-8")
            dst.chmod(0o755)

            origin = Path(td) / "origin.git"
            work = Path(td) / "work"
            subprocess.run(["/usr/bin/git", "init", "--bare", "-b", "master", str(origin)], check=True, capture_output=True)
            subprocess.run(["/usr/bin/git", "clone", str(origin), str(work)], check=True, capture_output=True)
            subprocess.run(["/usr/bin/git", "-C", str(work), "config", "user.email", "t@example.com"], check=True)
            subprocess.run(["/usr/bin/git", "-C", str(work), "config", "user.name", "t"], check=True)
            (work / "a.txt").write_text("hi\n", encoding="utf-8")
            subprocess.run(["/usr/bin/git", "-C", str(work), "add", "a.txt"], check=True)
            subprocess.run(["/usr/bin/git", "-C", str(work), "commit", "-m", "init"], check=True, capture_output=True)
            subprocess.run(["/usr/bin/git", "-C", str(work), "push", "-u", "origin", "master"], check=True, capture_output=True)

            env = os.environ.copy()
            env["AGENT_HOME"] = td
            env["PATH"] = f"{shim_dir}:{env['PATH']}"
            env.pop("AGENT_BROKER_EXEC", None)

            # 1. Bare `git push` on master is blocked
            p_bare = subprocess.run(["git", "-C", str(work), "push"], env=env, capture_output=True, text=True)
            self.assertEqual(p_bare.returncode, 126)
            self.assertIn("implicit push from protected branch", p_bare.stderr)

            # 2. Feature branch tracking origin/master with push.default=upstream is blocked
            subprocess.run(["/usr/bin/git", "-C", str(work), "checkout", "-b", "fix/demo", "origin/master"], check=True, capture_output=True)
            subprocess.run(["/usr/bin/git", "-C", str(work), "config", "push.default", "upstream"], check=True)
            p_up = subprocess.run(["git", "-C", str(work), "push", "-u", "origin", "fix/demo"], env=env, capture_output=True, text=True)
            self.assertEqual(p_up.returncode, 126)
            self.assertIn("push.default=upstream", p_up.stderr)

            # 3. With push.default=current, pushing feature branch succeeds to origin/fix/demo
            subprocess.run(["/usr/bin/git", "-C", str(work), "config", "push.default", "current"], check=True)
            p_ok = subprocess.run(["git", "-C", str(work), "push", "-u", "origin", "fix/demo"], env=env, capture_output=True, text=True)
            self.assertEqual(p_ok.returncode, 0, p_ok.stderr)


class AgentBrokerGrayboxSeamTest(unittest.TestCase):
    def test_oneshot_exec_over_real_http_and_tg_api_base(self):
        import sys as _sys
        _sys.path.insert(0, str(Path(__file__).resolve().parent))
        from graybox_broker_harness import start_graybox_broker

        approve_bin = CHEZMOI_DIR / "bin" / "executable_agent-approve"
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            local_file = td_path / "actions.local.json"
            audit_file = td_path / "audit.jsonl"
            url, tg, _state, cleanup = start_graybox_broker(
                BROKER,
                {
                    "BROKER_LOCAL_POLICY_FILE": str(local_file),
                    "BROKER_AUDIT_LOG": str(audit_file),
                },
            )
            try:
                env = os.environ.copy()
                env["AGENT_BROKER_URL"] = url
                env["AGENT_BROKER_SECRET"] = "test-secret"
                proc = subprocess.Popen(
                    [
                        _sys.executable,
                        str(approve_bin),
                        "exec",
                        "--summary",
                        "Graybox echo",
                        "--timeout",
                        "15",
                        "--",
                        "/bin/echo",
                        "graybox-ok",
                    ],
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                deadline = time.time() + 5.0
                while time.time() < deadline and not tg.sent_messages:
                    time.sleep(0.05)
                self.assertEqual(len(tg.sent_messages), 1)
                kb = tg.sent_messages[0]["reply_markup"]["inline_keyboard"]
                callbacks = [btn["callback_data"] for row in kb for btn in row]
                self.assertTrue(any(c.startswith("approve:") for c in callbacks))
                self.assertFalse(any(c.startswith("approve_auto:") for c in callbacks))
                req_id = next(c.split(":", 1)[1] for c in callbacks if c.startswith("approve:"))
                tg.push_callback(777, f"approve:{req_id}")

                stdout, stderr = proc.communicate(timeout=10)
                self.assertEqual(proc.returncode, 0, stderr)
                body = json.loads(stdout)
                self.assertEqual(body["status"], "approved")
                self.assertIn("graybox-ok", body["stdout"])
                self.assertFalse(local_file.exists())
            finally:
                cleanup()


if __name__ == "__main__":
    unittest.main()
