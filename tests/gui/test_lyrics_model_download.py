#!/usr/bin/env python3
"""📝 A model download that fails says why, whatever failed.

Run:  py -m unittest tests.gui.test_lyrics_model_download -v
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_lyrics_dl_"))

from gui import lyrics_model
from gui.lyrics_model import ModelDownload


class ModelDownloadTest(unittest.TestCase):

    def said(self, error: Exception) -> list[str]:
        download = ModelDownload(Path("model"))
        why: list[str] = []
        download.failed.connect(why.append)
        with mock.patch.object(lyrics_model.model_fetch, "fetch", side_effect=error):
            download.run()
        return why

    # ===== Core behavior =====

    def test_a_failed_fetch_is_told(self):
        self.assertEqual(self.said(lyrics_model.model_fetch.FetchError("no net")), ["no net"])

    def test_a_folder_that_cannot_be_written_is_told(self):
        self.assertEqual(self.said(PermissionError("the file is held")), ["the file is held"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
