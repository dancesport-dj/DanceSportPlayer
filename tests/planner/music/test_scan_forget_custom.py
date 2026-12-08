#!/usr/bin/env python3
"""Mapping the Custom field anew while a scan stores rows.

Run:  py -m unittest tests.planner.music.test_scan_forget_custom -v

Review 2026-11-29: ScanCache.forget_custom walked self.data.values() while a
library scan thread could put() a new row into the same dict, and Python
stops such a walk with "dictionary changed size during iteration".
"""

import os
import tempfile
import unittest

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_forget_custom_state_"))

from planner.music.scan_caches import ScanCache


class ForgetCustomTest(unittest.TestCase):

    # ===== Core behavior =====
    def test_a_row_stored_during_the_walk_does_not_stop_it(self):
        cache = ScanCache.__new__(ScanCache)    # no DB: only the held rows

        class _Row(dict):
            def __setitem__(self, key, value):
                super().__setitem__(key, value)
                # The scan thread's put() lands in between.
                cache.data.setdefault("new::Tango", {"custom": "late"})

        cache.data = {"a::Waltz": _Row(custom="old"), "b::Rumba": {"custom": "old"}}
        cache.forget_custom()
        self.assertIsNone(cache.data["a::Waltz"]["custom"])
        self.assertIsNone(cache.data["b::Rumba"]["custom"])


if __name__ == "__main__":
    unittest.main()
