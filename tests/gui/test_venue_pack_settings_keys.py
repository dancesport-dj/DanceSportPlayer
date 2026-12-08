#!/usr/bin/env python3
"""📦 Every setting with a default is either carried by a venue pack or kept
on its machine: a decision, not an oversight.

Run:  py -m unittest tests.gui.test_venue_pack_settings_keys -v

The pack carries only the settings named in venue_pack.PACK_KEYS. A new
setting is left out of every pack until it is added there; this test makes
adding its default the moment that choice has to be made. It lives with the
GUI tests because the defaults are filled in gui.dialogs.load_settings.
"""

import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_venue_keys_"))

import gui.dialogs as dialogs
from planner.event.venue_pack import MACHINE_KEYS, PACK_KEYS
from planner.settings_defaults import DEFAULTS


class EverySettingIsDecidedTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_every_setting_with_a_default_is_carried_or_kept_here(self):
        known = set(dialogs.load_settings()) | set(DEFAULTS) | set(dialogs.SETTING_TYPES)
        undecided = sorted(known - PACK_KEYS - set(MACHINE_KEYS))
        self.assertEqual(undecided, [],
                         "add each to venue_pack.PACK_KEYS (the venue's) "
                         "or MACHINE_KEYS (this PC's)")


if __name__ == "__main__":
    unittest.main()
