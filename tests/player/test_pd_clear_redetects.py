#!/usr/bin/env python3
"""🐂 ✖ forgets a Paso Doble's highlights and lets the program find them
again at once.

Owner's request, 2026-12-20: a separate "🐂 Recalculate" in ✏️ edit mode
did what ✖ does for a loaded title, so it went; ✖ now runs the detection
at once with the highlight stop off too, and the chips show what it found.

Run:  py -m unittest tests.player.test_pd_clear_redetects -v
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pd_recalc_"))

from PySide6.QtWidgets import QApplication, QToolButton

from player.widgets.play_mode_panel import PlayModePanel
from player.window import main_pd
from tests.player.test_pd_manual_kept import PATH, _Cache, _Desk

app = QApplication.instance() or QApplication([])


class _ClearingCache(_Cache):
    def clear_pd_highlights(self, path):
        self.times.pop(str(path), None)
        self.manual.discard(str(path))

    def get_pd_highlights(self, path):
        return self.times.get(str(path))


class _Worker:
    """Stands in for PdHighlightWorker: records the start, never decodes."""
    started = []

    def __init__(self, path, key="", parent=None):
        self.key = key
        self.done = mock.Mock()
        self.error = mock.Mock()

    def start(self):
        _Worker.started.append(self.key)

    def isRunning(self):
        return True


class NoRecalculateButtonTest(unittest.TestCase):

    def test_the_edit_row_has_no_recalculate_button(self):
        panel = PlayModePanel({"pd_highlight_stop": True})
        self.addCleanup(panel.deleteLater)
        panel.set_pd_marks([44.3, 90.0])
        self.assertEqual([b for b in panel.findChildren(QToolButton)
                          if b.text().startswith("🐂")], [])
        self.assertIn("again now", panel.pd_clear_btn.toolTip())


class ClearRedetectsTest(unittest.TestCase):

    def setUp(self):
        self.desk = _Desk()
        self.desk.library.cache = _ClearingCache()
        self.desk._refresh_pd_chips = mock.Mock()
        self.desk._settings = {}
        _Worker.started = []
        patcher = mock.patch.object(main_pd, "PdHighlightWorker", _Worker)
        patcher.start()
        self.addCleanup(patcher.stop)
        confirm = mock.patch.object(main_pd.ask, "confirm", return_value=True)
        self.confirm = confirm.start()
        self.addCleanup(confirm.stop)

    # ===== Acceptance criteria =====

    def test_clear_forgets_the_marks_and_runs_the_detection_now(self):
        self.desk.pd_highlights[str(PATH)] = [40.0, 80.0, 120.0]
        self.desk.library.cache.times[str(PATH)] = [40.0, 80.0, 120.0]
        self.desk._clear_pd_highlight()
        self.assertNotIn(str(PATH), self.desk.pd_highlights)
        self.assertNotIn(str(PATH), self.desk.library.cache.times)
        self.assertEqual(_Worker.started, [str(PATH)])

    def test_what_it_finds_shows_on_the_chips(self):
        self.desk._clear_pd_highlight()
        self.desk._refresh_pd_chips.reset_mock()
        self.desk._on_pd_highlights(str(PATH), [42.0, 85.0, 130.0])
        self.assertEqual(self.desk.pd_highlights[str(PATH)], [42.0, 85.0, 130.0])
        self.desk._refresh_pd_chips.assert_called()

    # ===== Core behavior =====

    def test_no_keeps_the_marks_and_runs_nothing(self):
        self.desk.library.cache.put_pd_highlights(PATH, [6.0], manual=True)
        self.desk.pd_highlights[str(PATH)] = [6.0]
        self.confirm.return_value = False
        self.desk._clear_pd_highlight()
        self.assertEqual(self.desk.pd_highlights[str(PATH)], [6.0])
        self.assertEqual(_Worker.started, [])

    def test_it_runs_with_the_highlight_stop_off_too(self):
        self.desk.play_panel.pd_highlight_stop = lambda: False
        self.desk._clear_pd_highlight()
        self.assertEqual(_Worker.started, [str(PATH)])

    def test_a_title_that_took_over_during_the_question_keeps_its_own_stop(self):
        """The old title's stop was armed on it: it could end anywhere."""
        self.desk.pd_highlights[str(PATH)] = [40.0, 80.0, 120.0]

        def next_title_starts(*_a, **_kw):
            self.desk._playback.path = Path(r"C:\music\next.mp3")
            self.desk.pd_stop_at = 95.0
            return True

        self.confirm.side_effect = next_title_starts
        self.desk._clear_pd_highlight()
        self.assertEqual(self.desk.pd_stop_at, 95.0)
        self.assertNotIn(str(PATH), self.desk.pd_highlights)

    # ===== Minor cases =====

    def test_nothing_on_the_deck_does_nothing(self):
        self.desk._playback.path = None
        self.desk._clear_pd_highlight()
        self.assertEqual(_Worker.started, [])


if __name__ == "__main__":
    unittest.main()
