#!/usr/bin/env python3
"""Tests for the autosave backup chain (autosave_playlist.1.json … .5.json).

Run:  py -m unittest tests.gui.test_autosave_backups -v

The chain is meant to hold five different states spaced at least five minutes
apart. copy2 gave the backup the live file's old mtime, so the five-minute
throttle saw the fresh backup as old and rotated again on the next save, and
an unchanged file was copied in once more: five slots, two distinct states.
"""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_autosavebak_"))

from gui import dialogs
from planner.store import JsonStore


class AutosaveBackupTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.live = self.dir / "autosave_playlist.json"
        patcher = mock.patch.object(dialogs, "AUTOSAVE", JsonStore.at(self.live))
        patcher.start()
        self.addCleanup(patcher.stop)

    def backup(self, n: int) -> Path:
        return self.dir / f"autosave_playlist.{n}.json"

    def age(self, path: Path, seconds: int) -> None:
        then = time.time() - seconds
        os.utime(path, (then, then))

    # ===== Acceptance criteria =====

    def test_an_unchanged_file_is_not_backed_up_again(self):
        self.live.write_text('{"version": 4, "deck_a": 1}', encoding="utf-8")
        self.backup(1).write_bytes(self.live.read_bytes())
        self.age(self.live, 3600)
        self.age(self.backup(1), 3600)
        dialogs._rotate_autosave_backups()
        self.assertFalse(self.backup(2).exists())

    def test_a_changed_file_rotates_at_most_once_per_five_minutes(self):
        self.live.write_text('{"version": 4, "deck_a": 1}', encoding="utf-8")
        self.age(self.live, 3600)    # last saved an hour ago
        self.assertTrue(dialogs.save_autosave({"version": 4, "deck_a": 2}))
        self.assertTrue(dialogs.save_autosave({"version": 4, "deck_a": 3}))
        self.assertTrue(self.backup(1).exists())
        self.assertFalse(self.backup(2).exists())

    # ===== Core behavior =====

    def test_a_changed_file_rotates_once_the_backup_is_old_enough(self):
        self.live.write_text('{"version": 4, "deck_a": 1}', encoding="utf-8")
        self.backup(1).write_text('{"version": 4, "deck_a": 0}', encoding="utf-8")
        self.age(self.backup(1), dialogs.AUTOSAVE_BACKUP_MIN_AGE + 10)
        dialogs._rotate_autosave_backups()
        self.assertEqual(self.backup(1).read_bytes(), self.live.read_bytes())
        self.assertEqual(self.backup(2).read_text(encoding="utf-8"),
                         '{"version": 4, "deck_a": 0}')


if __name__ == "__main__":
    unittest.main(verbosity=2)
