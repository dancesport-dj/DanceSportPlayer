#!/usr/bin/env python3
"""⚙ Settings → 🤖 AI may name codex or opencode instead of the claude CLI.

Run:  py -m unittest tests.planner.test_other_cli_backends -v

Each CLI gets the question on stdin in an empty folder, with its own model
setting, and as few powers as it offers: codex runs read-only and keeps no
session, opencode runs with every tool permission denied.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_other_cli_"))

from planner.generate import ai, llm, llm_backend


class FakeCli:
    """Stands in for subprocess.Popen: records the call, writes codex's answer
    file when asked for one, and prints `stdout`."""

    def __init__(self, stdout="", returncode=0, answer=None):
        self.seen = {}
        self.stdout, self.returncode, self.answer = stdout, returncode, answer

    def __call__(self, cmd, **kw):
        fake = self
        fake.seen.update(cmd=cmd, env=kw.get("env"), cwd=kw.get("cwd"),
                         cwd_files=os.listdir(kw["cwd"]) if kw.get("cwd") else None)

        class Proc:
            returncode = fake.returncode
            pid = 1

            def communicate(self, input=None, timeout=None):
                if input is not None:
                    fake.seen["stdin"] = input
                if fake.answer is not None and "-o" in cmd:
                    Path(cmd[cmd.index("-o") + 1]).write_text(fake.answer, encoding="utf-8")
                return fake.stdout, ""
        return Proc()


class CodexTest(unittest.TestCase):

    def run_codex(self, model="", fake=None):
        fake = fake or FakeCli(stdout="progress noise", answer="the answer")
        with mock.patch.object(llm_backend, "resolve_cli_bin", return_value="codex.exe"), \
                mock.patch.object(llm_backend.subprocess, "Popen", fake):
            out = llm_backend.call_codex_cli("the question", model=model)
        return out, fake.seen

    # ===== Acceptance criteria =====

    def test_the_answer_comes_from_the_last_message_file(self):
        out, seen = self.run_codex()
        self.assertEqual(out, "the answer")
        self.assertEqual(seen["stdin"], "the question")
        self.assertEqual(seen["cmd"][-1], "-")

    def test_it_runs_read_only_without_a_session_in_an_empty_folder(self):
        _out, seen = self.run_codex()
        cmd = seen["cmd"]
        self.assertEqual(cmd[1], "exec")
        self.assertEqual(cmd[cmd.index("--sandbox") + 1], "read-only")
        self.assertIn("--ephemeral", cmd)
        self.assertIn("--skip-git-repo-check", cmd)
        self.assertEqual(seen["cwd_files"], [])

    def test_its_own_model_goes_along(self):
        _out, seen = self.run_codex("gpt-6.1")
        self.assertEqual(seen["cmd"][seen["cmd"].index("-m") + 1], "gpt-6.1")

    def test_no_model_leaves_it_to_codex(self):
        _out, seen = self.run_codex("")
        self.assertNotIn("-m", seen["cmd"])

    # ===== Error handling =====

    def test_a_model_name_with_shell_syntax_is_refused(self):
        with self.assertRaises(ValueError):
            self.run_codex("gpt & calc")

    def test_a_failed_run_names_its_output(self):
        with self.assertRaisesRegex(RuntimeError, "codex exec exited 1: not logged in"):
            self.run_codex(fake=FakeCli(stdout="not logged in", returncode=1))

    def test_an_empty_answer_is_an_error(self):
        with self.assertRaisesRegex(RuntimeError, "no answer"):
            self.run_codex(fake=FakeCli(stdout="", answer=""))

    def test_a_missing_codex_says_so(self):
        with mock.patch.object(llm_backend, "resolve_cli_bin", return_value=None), \
                self.assertRaisesRegex(RuntimeError, "codex CLI not found"):
            llm_backend.call_codex_cli("q")


class OpencodeTest(unittest.TestCase):

    def run_opencode(self, model="", fake=None):
        fake = fake or FakeCli(stdout="\x1b[1mthe answer\x1b[0m\n")
        with mock.patch.object(llm_backend, "resolve_cli_bin", return_value="opencode.exe"), \
                mock.patch.object(llm_backend.subprocess, "Popen", fake):
            out = llm_backend.call_opencode_cli("the question", model=model)
        return out, fake.seen

    # ===== Acceptance criteria =====

    def test_the_answer_is_its_output_without_colour_codes(self):
        out, seen = self.run_opencode()
        self.assertEqual(out, "the answer")
        self.assertEqual(seen["stdin"], "the question")
        self.assertEqual(seen["cmd"][1], "run")

    def test_every_tool_permission_is_denied(self):
        _out, seen = self.run_opencode()
        content = json.loads(seen["env"]["OPENCODE_CONFIG_CONTENT"])
        self.assertEqual(content["permission"], "deny")
        self.assertEqual(seen["env"]["OPENCODE_DISABLE_PROJECT_CONFIG"], "1")
        self.assertNotIn("--auto", seen["cmd"])
        self.assertEqual(seen["cwd_files"], [])

    def test_a_provider_model_and_variant_go_along(self):
        _out, seen = self.run_opencode("anthropic/claude-sonnet-5-5#high")
        self.assertEqual(seen["cmd"][seen["cmd"].index("-m") + 1],
                         "anthropic/claude-sonnet-5-5#high")

    # ===== Error handling =====

    def test_a_model_without_its_provider_is_refused(self):
        with self.assertRaises(ValueError):
            self.run_opencode("sonnet")

    def test_a_failed_run_names_its_output(self):
        with self.assertRaisesRegex(RuntimeError, "opencode run exited 2: no provider"):
            self.run_opencode(fake=FakeCli(stdout="no provider", returncode=2))


class AskPicksTheCliTest(unittest.TestCase):

    def ask(self, cfg):
        base = {"api_key": "", "model": "m", "base_url": "https://example.test/v1"}
        calls = {}

        def make(name):
            def call(prompt, **kw):
                calls[name] = kw
                return f"{name} answer"
            return call
        with mock.patch.object(ai, "load_openrouter_config", return_value={**base, **cfg}), \
                mock.patch.object(llm, "call_claude_cli", make("claude")), \
                mock.patch.object(llm, "call_codex_cli", make("codex")), \
                mock.patch.object(llm, "call_opencode_cli", make("opencode")):
            raw, backend = llm._ask("s", "u", model="opus", config_dir="C:/login",
                                    timeout=30, sleep=mock.Mock())
        return raw, backend, calls

    # ===== Acceptance criteria =====

    def test_claude_stays_the_default(self):
        raw, backend, calls = self.ask({})
        self.assertEqual((raw, backend), ("claude answer", "claude -p (opus)"))
        self.assertEqual(calls["claude"]["config_dir"], "C:/login")

    def test_codex_gets_its_own_model(self):
        raw, backend, calls = self.ask({"cli": "codex",
                                        "cli_models": {"codex": "gpt-6.1"}})
        self.assertEqual((raw, backend), ("codex answer", "codex exec (gpt-6.1)"))
        self.assertEqual(calls["codex"]["model"], "gpt-6.1")
        self.assertNotIn("claude", calls)

    def test_opencode_without_a_model_uses_its_own_default(self):
        raw, backend, calls = self.ask({"cli": "opencode"})
        self.assertEqual((raw, backend), ("opencode answer", "opencode run (default)"))
        self.assertEqual(calls["opencode"]["model"], "")

    def test_an_unknown_cli_falls_back_to_claude(self):
        _raw, backend, _calls = self.ask({"cli": "gemini"})
        self.assertEqual(backend, "claude -p (opus)")


if __name__ == "__main__":
    unittest.main()
