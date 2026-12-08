#!/usr/bin/env python3
"""🧹 Reference base: the exported list plays wherever it is saved.

Run:  py -m unittest tests.gui.test_reference_export -v

The export wrote each track's lines as the reference had them. A relative
`LW/a.mp3`, saved into another folder or onto another drive, named a file
that is not there; and the list was always plain UTF-8, whatever ⚙ Settings
→ Paths says the exports write.
"""

import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QMessageBox

from gui.dialogs.duplicate_dialog import DuplicateResolveDialog
from gui.workers import parse_m3u_blocks
from planner.playlist import m3u
from planner.playlist.playlist_text import playlist_line_path
from shared import ask


class ReferenceExportTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.refdir = root / "ref"
        (self.refdir / "LW").mkdir(parents=True)
        self.song = self.refdir / "LW" / "a (LW 29).mp3"
        self.song.write_bytes(b"ID3")
        self.ref = self.refdir / "Referenz.m3u"
        self.ref.write_text("#EXTM3U\n#EXTINF:180,Moon River\nLW/a (LW 29).mp3\n",
                            encoding="utf-8")
        self.outdir = root / "elsewhere"
        self.outdir.mkdir()
        self.out = self.outdir / "Referenz_cleaned.m3u"

    def export(self):
        """The dialog's 📤 export, its file and Yes/No questions answered."""
        host = SimpleNamespace(
            ref_result={"ref_path": self.ref, "kept_blocks": parse_m3u_blocks(self.ref),
                         "removed": []},
            _fill_ref_overview=mock.Mock(), ref_summary=mock.Mock())
        with mock.patch.object(ask, "save_file",
                               return_value=str(self.out)) as save, \
                mock.patch.object(ask.QMessageBox, "question",
                                  return_value=QMessageBox.StandardButton.No), \
                mock.patch.object(ask, "inform"), \
                mock.patch.object(ask, "error") as critical:
            DuplicateResolveDialog._on_ref_export_now(host)  # type: ignore[arg-type]
        critical.assert_not_called()
        return save

    def track_lines(self, text):
        return [ln for ln in text.splitlines() if ln and not ln.startswith("#")]

    # ===== Acceptance criteria =====

    def test_a_relative_track_saved_elsewhere_still_names_its_file(self):
        self.export()
        lines = self.track_lines(self.out.read_text(encoding="utf-8"))
        self.assertEqual([playlist_line_path(ln, self.outdir) for ln in lines], [self.song])

    def test_the_m3u_format_setting_is_honoured(self):
        m3u.set_m3u_format("utf-8-sig")
        self.addCleanup(m3u.set_m3u_format, "utf-8")
        self.export()
        self.assertTrue(self.out.read_bytes().startswith(b"\xef\xbb\xbf"))

    # ===== Core behavior =====

    def test_the_extinf_line_is_kept(self):
        self.export()
        self.assertIn("#EXTINF:180,Moon River", self.out.read_text(encoding="utf-8"))

    def test_the_default_name_takes_the_format_extension(self):
        m3u.set_m3u_format("m3u8")
        self.addCleanup(m3u.set_m3u_format, "utf-8")
        save = self.export()
        self.assertEqual(Path(save.call_args.args[2]).name, "Referenz_cleaned.m3u8")


if __name__ == "__main__":
    unittest.main(verbosity=2)
