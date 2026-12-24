#!/usr/bin/env python3
"""⚙ Settings → 🤖 AI may name a command of your own instead of a known CLI.

Run:  py -m unittest tests.planner.test_own_cli_command -v

Owner's request, 2026-12-19: a program or a line for PowerShell, cmd or bash
of one's own. The question goes in on stdin, the answer is what it prints;
the line itself never reaches a log, since it may hold a key.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_own_cli_"))

from planner.generate import ai, llm, llm_backend

QUESTION = "Grüße äöüß — which waltz?\nsecond line"
WINDOWS = os.name == "nt"


class OwnCommandCase(unittest.TestCase):

    def setUp(self):
        folder = Path(tempfile.mkdtemp(prefix="dp own cli "))   # a space in the path
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        self.script = folder / "answer.py"
        self.script.write_text(
            "import sys\n"
            "data = sys.stdin.buffer.read()\n"
            "sys.stdout.buffer.write(b'ANSWER:' + data)\n", encoding="utf-8")
        self.sleeper = folder / "sleep.py"
        self.sleeper.write_text("import time\ntime.sleep(30)\n", encoding="utf-8")

    def line(self, script: Path, *rest: str, slash=False) -> str:
        exe, path = sys.executable, str(script)
        if slash:
            exe, path = exe.replace("\\", "/"), path.replace("\\", "/")
        return " ".join([f'"{exe}"', f'"{path}"', *rest])

    def ask(self, command: str, shell: str = "program", **kw) -> str:
        return llm_backend.call_own_cli(QUESTION, command=command, shell=shell,
                                        timeout=kw.pop("timeout", 60), **kw)


class RunsTheCommandTest(OwnCommandCase):

    # ===== Acceptance criteria =====

    def test_a_program_gets_the_question_and_its_output_is_the_answer(self):
        self.assertEqual(self.ask(self.line(self.script)), "ANSWER:" + QUESTION)

    @unittest.skipUnless(WINDOWS, "cmd is Windows'")
    def test_cmd_runs_the_line(self):
        self.assertEqual(self.ask(self.line(self.script), "cmd"), "ANSWER:" + QUESTION)

    @unittest.skipUnless(WINDOWS and shutil.which("powershell"), "PowerShell is Windows'")
    def test_powershell_hands_a_program_the_question_unchanged(self):
        command = "& " + self.line(self.script)
        self.assertEqual(self.ask(command, "powershell"), "ANSWER:" + QUESTION)

    @unittest.skipUnless(WINDOWS and shutil.which("powershell"), "PowerShell is Windows'")
    def test_powershells_own_text_keeps_its_umlauts(self):
        """What PowerShell itself prints (a cmdlet's answer, its error for a
        name it does not know) came in the console's code page, read as
        UTF-8: "ausf�hrbaren"."""
        self.assertEqual(self.ask('Write-Output "Grüße äöü"', "powershell"), "Grüße äöü")

    @unittest.skipUnless(llm_backend.resolve_bash(), "no bash here")
    def test_bash_runs_the_line(self):
        command = self.line(self.script, slash=True)
        self.assertEqual(self.ask(command, "bash"), "ANSWER:" + QUESTION)

    def test_a_failing_command_names_what_it_said(self):
        command = f'"{sys.executable}" -c "import sys; print(\'no model\'); sys.exit(3)"'
        with self.assertRaisesRegex(RuntimeError, "own command exited 3: no model"):
            self.ask(command)

    def test_an_empty_answer_is_an_error(self):
        with self.assertRaisesRegex(RuntimeError, "gave no answer"):
            self.ask(f'"{sys.executable}" -c "pass"')

    def test_no_command_set_says_so(self):
        with self.assertRaisesRegex(RuntimeError, "no own command"):
            self.ask("  ")

    def test_a_shell_this_system_has_not_is_refused(self):
        with self.assertRaisesRegex(RuntimeError, "cannot run it"):
            self.ask(self.line(self.script), "zsh")


class KeepsTheLineOutOfLogsTest(OwnCommandCase):

    def test_the_log_names_the_program_only(self):
        with self.assertLogs("dancesport", "INFO") as logs:
            self.ask(self.line(self.script, "--key", "sk-secret"))
        text = "\n".join(logs.output)
        self.assertIn(Path(sys.executable).name, text)
        self.assertNotIn("sk-secret", text)

    def test_a_timeout_does_not_quote_the_line(self):
        with self.assertRaises(subprocess.TimeoutExpired) as caught:
            self.ask(self.line(self.sleeper, "--key", "sk-secret"), timeout=1)
        self.assertNotIn("sk-secret", str(caught.exception))


class WhereTest(unittest.TestCase):

    def test_bash_on_windows_is_never_the_wsl_launcher(self):
        with mock.patch.object(llm_backend, "GIT_BASH", ()), \
                mock.patch.object(llm_backend.os, "name", "nt"), \
                mock.patch.object(llm_backend, "which_outside_cwd",
                                  return_value=r"C:\Windows\System32\bash.exe"):
            self.assertIsNone(llm_backend.resolve_bash())

    def test_a_program_is_found_by_its_first_word(self):
        found = llm_backend.own_where(f'"{sys.executable}" -c pass', "program")
        self.assertEqual(Path(found), Path(sys.executable))

    @unittest.skipUnless(os.name == "nt", "a shell elsewhere reads the backslashes as escapes")
    def test_a_program_on_a_share_is_named_without_asking_for_it(self):
        with mock.patch.object(llm_backend.os.path, "isfile") as asked:
            found = llm_backend.own_where(r'"\\nas-x1\tools\ai.exe" --fast', "program")
        self.assertEqual(found, r"\\nas-x1\tools\ai.exe")
        asked.assert_not_called()

    def test_an_unknown_program_is_not_found(self):
        self.assertIsNone(llm_backend.own_where("no-such-program-x1 run", "program"))


class AskPicksTheOwnCommandTest(unittest.TestCase):

    def test_ask_hands_it_the_line_and_names_the_program(self):
        cfg = {"api_key": "", "model": "m", "base_url": "https://example.test/v1",
               "cli": "own", "own_cli": {"command": "ollama run llama3 --key sk-x",
                                         "shell": "powershell"}}
        seen = {}

        def own(prompt, **kw):
            seen.update(kw)
            return "own answer"
        with mock.patch.object(ai, "load_openrouter_config", return_value=cfg), \
                mock.patch.object(llm, "call_own_cli", own):
            raw, backend = llm._ask("s", "u", model="opus", config_dir="", timeout=30,
                                    sleep=mock.Mock())
        self.assertEqual((raw, backend), ("own answer", "own command (ollama)"))
        self.assertEqual((seen["command"], seen["shell"]),
                         ("ollama run llama3 --key sk-x", "powershell"))

    def test_the_config_keeps_the_own_command(self):
        stored = {}
        with mock.patch.object(ai.OPENROUTER, "read", return_value={}), \
                mock.patch.object(ai.OPENROUTER, "write",
                                  side_effect=lambda cfg: stored.update(cfg) or True):
            ai.save_openrouter_config(None, "m", own_cli={"command": "x", "shell": "cmd"})
        self.assertEqual(stored["own_cli"], {"command": "x", "shell": "cmd"})


class ClaudeLoginsTest(unittest.TestCase):
    """Owner's request, 2026-12-20: each Claude Code login on the PC offered
    as a ready own command."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def _folder(self, name: str, login: bool = True):
        (self.home / name).mkdir()
        if login:
            (self.home / name / "settings.json").write_text("{}", encoding="utf-8")

    # ===== Acceptance criteria =====

    def test_each_login_folder_becomes_a_line_that_points_claude_at_it(self):
        self._folder(".claude-work")
        self._folder(".claude-home")
        logins = llm_backend.claude_logins(self.home)
        self.assertEqual([name for name, _line, _shell in logins], [".claude-home", ".claude-work"])
        _name, line, shell = logins[1]
        if WINDOWS:
            self.assertEqual(line, '$env:CLAUDE_CONFIG_DIR = "$HOME\\.claude-work"; claude -p')
            self.assertEqual(shell, "powershell")
        else:
            self.assertEqual(line, 'CLAUDE_CONFIG_DIR="$HOME/.claude-work" claude -p')
            self.assertEqual(shell, "bash")

    # ===== Core behavior =====

    def test_only_folders_claude_has_set_up_count(self):
        self._folder(".claude-gui", login=False)
        (self.home / ".claude-work.json").write_text("{}", encoding="utf-8")
        self._folder(".claude")
        self.assertEqual(llm_backend.claude_logins(self.home), [])

    def test_a_name_a_shell_would_read_as_code_is_left_out(self):
        self._folder(".claude-$x")
        self._folder(".claude-a b")
        self._folder(".claude-ok_1.x")
        self.assertEqual([n for n, _l, _s in llm_backend.claude_logins(self.home)],
                         [".claude-ok_1.x"])

    # ===== Minor cases =====

    def test_no_home_folder_no_logins(self):
        self.assertEqual(llm_backend.claude_logins(self.home / "missing"), [])


if __name__ == "__main__":
    unittest.main()
