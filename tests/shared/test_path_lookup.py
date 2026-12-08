"""shared.path_lookup: a helper program on PATH, never the one in the current folder.

Run:  py -m unittest tests.shared.test_path_lookup -v
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from shared import path_lookup

TOOL = "dp_probe_tool.exe" if os.name == "nt" else "dp_probe_tool"


def _tool_in(folder: Path) -> Path:
    exe = folder / TOOL
    exe.write_bytes(b"")
    exe.chmod(0o755)
    return exe


class WhichOutsideCwdTest(unittest.TestCase):

    def setUp(self):
        self.cwd = Path(tempfile.mkdtemp(prefix="dp_cwd_"))
        self.elsewhere = Path(tempfile.mkdtemp(prefix="dp_path_"))
        old = Path.cwd()
        os.chdir(self.cwd)
        self.addCleanup(os.chdir, old)

    def path(self, *folders: Path):
        return mock.patch.dict(os.environ, {"PATH": os.pathsep.join(map(str, folders))})

    # ===== Acceptance criteria =====
    def test_a_copy_in_the_current_folder_does_not_hide_the_one_on_path(self):
        # Review 12-07 F75: a cwd hit ended the search with None.
        _tool_in(self.cwd)
        real = _tool_in(self.elsewhere)
        with self.path(self.cwd, self.elsewhere):
            found = path_lookup.which_outside_cwd(TOOL)
        self.assertEqual(Path(found).resolve(), real.resolve())

    # ===== Core behavior =====
    def test_only_the_current_folder_has_it_is_none(self):
        _tool_in(self.cwd)
        with self.path(self.cwd):
            self.assertIsNone(path_lookup.which_outside_cwd(TOOL))


if __name__ == "__main__":
    unittest.main()
