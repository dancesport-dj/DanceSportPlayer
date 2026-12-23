"""A claude.exe in the current folder is not the claude CLI (review item 31).

Windows' lookup tries the current folder first, so a planted claude.exe would
otherwise run with every prompt the app sends.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from planner import path_lookup
from planner.generate import llm_backend


class ResolveClaudeBinCwdTests(unittest.TestCase):
    def resolve(self, found):
        with mock.patch.dict(os.environ, {"CLAUDE_BIN": ""}), \
                mock.patch.object(path_lookup.shutil, "which", return_value=found), \
                mock.patch.object(llm_backend, "CLAUDE_BIN_FALLBACKS", ()):
            return llm_backend.resolve_claude_bin()

    def test_a_copy_in_the_current_folder_is_skipped(self):
        self.assertIsNone(self.resolve(str(Path.cwd() / "claude.exe")))

    def test_a_copy_elsewhere_on_the_path_is_used(self):
        elsewhere = str(Path.cwd().parent / "bin" / "claude.exe")
        self.assertEqual(self.resolve(elsewhere), elsewhere)


class ClaudeBinShadowTests(unittest.TestCase):
    """A copy in the current folder must not hide the real one further down
    PATH: one which() call returned the cwd copy and gave up on PATH."""

    NAME = "claude.exe" if os.name == "nt" else "claude"

    def setUp(self):
        self.cwd = Path(tempfile.mkdtemp(prefix="dp_cwd_"))
        self.elsewhere = Path(tempfile.mkdtemp(prefix="dp_path_"))
        old = Path.cwd()
        os.chdir(self.cwd)
        self.addCleanup(os.chdir, old)

    def tool_in(self, folder: Path) -> Path:
        exe = folder / self.NAME
        exe.write_bytes(b"")
        exe.chmod(0o755)
        return exe

    # ===== Acceptance criteria =====
    def test_a_copy_in_the_current_folder_does_not_hide_the_one_on_path(self):
        self.tool_in(self.cwd)
        real = self.tool_in(self.elsewhere)
        path = os.pathsep.join(map(str, (self.cwd, self.elsewhere)))
        with mock.patch.dict(os.environ, {"CLAUDE_BIN": "", "PATH": path}), \
                mock.patch.object(llm_backend, "CLAUDE_BIN_FALLBACKS", ()):
            found = llm_backend.resolve_claude_bin()
        self.assertIsNotNone(found)
        self.assertEqual(Path(found).resolve(), real.resolve())


@unittest.skipUnless(os.name == "nt", "PowerShell is offered on Windows only")
class PowerShellShadowTests(ClaudeBinShadowTests):
    """Review 2026-12-22 PG7: an own command's PowerShell came from a plain
    which(), which takes a powershell.exe in the current folder."""

    NAME = "powershell.exe"

    def test_a_copy_in_the_current_folder_does_not_hide_the_one_on_path(self):
        self.tool_in(self.cwd)
        real = self.tool_in(self.elsewhere)
        with mock.patch.dict(os.environ, {"PATH": str(self.elsewhere)}):
            started = llm_backend.own_argv("claude -p", "powershell")[0]
            shown = llm_backend.own_where("claude -p", "powershell")
        self.assertEqual([Path(started).resolve(), Path(shown or "").resolve()], [real.resolve()] * 2)

    def test_a_copy_in_the_current_folder_alone_is_not_started(self):
        self.tool_in(self.cwd)
        with mock.patch.dict(os.environ, {"PATH": str(self.elsewhere)}):
            self.assertIsNone(llm_backend.own_where("claude -p", "powershell"))
            with self.assertRaisesRegex(RuntimeError, "no PowerShell"):
                llm_backend.own_argv("claude -p", "powershell")


if __name__ == "__main__":
    unittest.main()
