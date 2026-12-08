#!/usr/bin/env python3
"""An older app opening a newer database leaves its cached scan alone.

Run:  .venv/Scripts/python.exe -m pytest tests/planner/music/test_version_downgrade.py -n0

_version_changed treated any other stored value as a change: an older build
(the player on the venue laptop) cleared every cached tag row and wrote its
lower version back, and the newer app cleared everything again on its next
start, so each switch cost a full tag read of the library.
"""

import sqlite3
import unittest

from planner.music import db
from planner.music.db_schema import ensure_schema, invalidate_stale_metadata


def _stored(conn, key):
    return conn.execute("SELECT value FROM app_meta WHERE key = ?", (key,)).fetchone()[0]


class OlderAppTest(unittest.TestCase):

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        ensure_schema(self.conn)
        invalidate_stale_metadata(self.conn)   # stamps today's versions

    def _write_a_scan_row(self):
        self.conn.execute("INSERT INTO scan_meta (ckey) VALUES ('fp::Atemlos')")
        self.conn.execute("INSERT INTO scan_raw (ckey, raw, detect) VALUES ('fp::Atemlos', '{}', 0)")

    def _stamp(self, key, value):
        self.conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES (?, ?)",
                          (key, str(value)))

    def _rows(self):
        return self.conn.execute("SELECT COUNT(*) FROM scan_meta").fetchone()[0]

    # ===== Core behavior =====
    def test_a_newer_tag_read_version_is_kept_with_its_rows(self):
        self._write_a_scan_row()
        self._stamp("tag_read_version", db.TAG_READ_VERSION + 1)
        invalidate_stale_metadata(self.conn)
        self.assertEqual(self._rows(), 1)
        self.assertEqual(_stored(self.conn, "tag_read_version"), str(db.TAG_READ_VERSION + 1))

    def test_a_newer_dance_detect_version_is_kept_with_its_rows(self):
        self._write_a_scan_row()
        self._stamp("dance_detect_version", db.DANCE_DETECT_VERSION + 1)
        invalidate_stale_metadata(self.conn)
        self.assertEqual(_stored(self.conn, "dance_detect_version"),
                         str(db.DANCE_DETECT_VERSION + 1))

    def test_an_older_tag_read_version_still_clears_the_rows(self):
        self._write_a_scan_row()
        self._stamp("tag_read_version", db.TAG_READ_VERSION - 1)
        invalidate_stale_metadata(self.conn)
        self.assertEqual(self._rows(), 0)
        self.assertEqual(_stored(self.conn, "tag_read_version"), str(db.TAG_READ_VERSION))


if __name__ == "__main__":
    unittest.main()
