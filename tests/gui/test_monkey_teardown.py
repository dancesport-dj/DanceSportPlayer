#!/usr/bin/env python3
"""A monkey window leaves no thread running behind it.

A walk that lands on the tapped route starts pair_route's audio QThread, which
only the app's aboutToQuit stops, and a unittest run never quits the app. The
thread then ran until the interpreter destroyed it at exit: 0xC0000409 after
"OK", which Git Bash reports as exit code 127 (monkey nightly, seed 202611244).
"""

import unittest

from player.audio import pair_route
from tests.gui.monkey_support import LoadedWindow


class TeardownTest(LoadedWindow):

    # ===== Acceptance criteria =====

    def test_the_cleanup_stops_the_audio_tap_thread(self):
        thread, _closer = pair_route._audio_thread()   # as a tapped route's _wire does
        self.assertTrue(thread.isRunning())
        self.doCleanups()
        self.assertFalse(thread.isRunning())
        self.assertIsNone(pair_route._thread)


if __name__ == "__main__":
    unittest.main()
