#!/usr/bin/env python3
"""A long drop check keeps the window alive and can be cancelled.

Run:  py -m unittest tests.gui.dialogs.test_drop_check_cancel -v

With 🔇 on, the Check-music drop tab runs a 2-3 s ffmpeg noise probe per
track on the GUI thread. Over 20 tournament lists that was 741 probes: the
window redrew only every fifth track, not at all for a drop of up to 12
tracks, and nothing could stop the pass. The open-deck check already pumps
every track and has a Cancel; the drop tab now does the same.
"""

import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QLabel, QWidget

import gui.dialogs.drop_check as drop_check
from gui.dialogs.drop_check import FileDropCheckPanel
from gui.window.main_music import MusicCheckMixin
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])


class _Host(QWidget, MusicCheckMixin):
    library = SimpleNamespace(lib=object(), cache=object())

    def _external_entry(self, path):
        return object()

    def track_issues(self, e, probe_silence=True, in_final=False):
        return []


class MusicDropTicksTest(unittest.TestCase):

    def test_every_track_ticks_the_progress(self):
        host = _Host()
        self.addCleanup(reap_widget, host)
        ticks = []
        tracks = [Path(f"C:/t/{n} (LW 29).mp3") for n in range(7)]
        box = host._dropped_music_results(tracks, lambda d, t: ticks.append(d))
        self.addCleanup(reap_widget, box)
        self.assertEqual(ticks, list(range(1, 8)))


class DropPanelCancelTest(unittest.TestCase):

    def _panel(self, run_fn):
        # Adding a file runs a check at once; the one under test runs on refresh().
        panel = FileDropCheckPanel("info", run_fn=lambda ps, cb: QLabel(""))
        self.addCleanup(reap_widget, panel)
        panel.files.add_paths(["C:/t/a.m3u"])
        panel.run_fn = run_fn
        return panel

    def test_cancel_stops_the_pass(self):
        seen = []

        def run(paths, progress_cb):
            for done in range(1, 41):
                if done == 3:
                    # The click a tick's processEvents delivers.
                    self.assertFalse(panel.cancel_btn.isHidden())
                    panel.cancel_btn.click()
                progress_cb(done, 40)
                seen.append(done)
            return QLabel("all done")

        panel = self._panel(run)
        summaries = []
        panel.resultsReady.connect(summaries.append)
        panel.refresh()
        self.assertEqual(seen, [1, 2])
        self.assertIn("cancelled", panel.results.widget().text())
        self.assertTrue(panel.cancel_btn.isHidden())
        self.assertEqual(summaries[-1], {"files": 1})

    def test_a_check_that_fails_does_not_leave_the_old_results_up(self):
        """Only a cancel was caught: any other error left the last pass's results
        on screen, as if they belonged to the files now listed, and the host never
        heard that the pass had ended."""
        panel = self._panel(lambda paths, cb: QLabel("old results"))
        panel.refresh()
        self.assertEqual(panel.results.widget().text(), "old results")

        def broken(paths, progress_cb):
            raise OSError("share went away")

        panel.run_fn = broken
        summaries = []
        panel.resultsReady.connect(summaries.append)
        with self.assertLogs("dancesport.gui.drop_check", "ERROR"):
            panel.refresh()
        text = panel.results.widget().text()
        self.assertNotIn("old results", text)
        self.assertIn("share went away", text)
        self.assertEqual(summaries, [{"files": 1}])
        self.assertFalse(panel._busy)
        self.assertTrue(panel.cancel_btn.isHidden())

    def test_the_next_drop_runs_again(self):
        runs = []

        def run(paths, progress_cb):
            runs.append(1)
            if len(runs) == 1:
                panel.cancel_btn.click()
            progress_cb(1, 40)
            return QLabel("all done")

        panel = self._panel(run)
        panel.refresh()
        panel.refresh()
        self.assertEqual(panel.results.widget().text(), "all done")

    def test_cancel_also_drops_the_check_a_new_file_asked_for(self):
        """A file dropped during the pass had the whole check start again right
        after Cancel, and a second Cancel was needed (DA9)."""
        runs = []

        def run(paths, progress_cb):
            runs.append(len(paths))
            if len(runs) == 1:
                panel.files.add_paths(["C:/t/b.m3u"])
                panel.cancel_btn.click()
            progress_cb(1, 40)
            return QLabel("all done")

        panel = self._panel(run)
        panel.refresh()
        app.processEvents()
        self.assertEqual(runs, [1])
        self.assertIn("cancelled", panel.results.widget().text())
        panel.refresh()
        self.assertEqual(runs, [1, 2])

    def test_a_short_check_still_pumps_events(self):
        fired = []

        def run(paths, progress_cb):
            QTimer.singleShot(0, lambda: fired.append(1))
            progress_cb(1, 3)
            self.assertEqual(fired, [1])
            return QLabel("ok")

        self._panel(run).refresh()

    def test_a_slow_short_check_shows_cancel(self):
        # 3 tracks, but each probe takes seconds: past 250 ms the Cancel shows.
        clock = iter([0.0, 0.1, 0.4])
        visible = []

        def run(paths, progress_cb):
            progress_cb(1, 3)
            visible.append(not panel.cancel_btn.isHidden())
            progress_cb(2, 3)
            visible.append(not panel.cancel_btn.isHidden())
            return QLabel("ok")

        panel = self._panel(run)
        with mock.patch.object(drop_check.time, "monotonic",
                               side_effect=lambda: next(clock)):
            panel.refresh()
        self.assertEqual(visible, [False, True])


class CloseDuringPassTest(unittest.TestCase):
    """Review 9.B: the 🎵 window deletes itself on close, and a close delivered by
    a tick's processEvents took the panel away under the running pass: the next
    tick raised, the check logged a failure and _refresh raised into the slot."""

    def _run_closing(self, how) -> bool:
        """Close the window mid-pass via `how`; is it still alive once the pass ended?"""
        from PySide6.QtCore import QEvent, Qt

        from gui.window.main_music import MusicReportDialog
        dlg = MusicReportDialog()
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        panel = FileDropCheckPanel("info", run_fn=lambda ps, cb: QLabel(""), parent=dlg)
        dlg.music_panel = panel
        panel.files.add_paths(["C:/t/a.m3u"])
        dlg.show()
        seen = []

        def run(paths, progress_cb):
            QTimer.singleShot(0, lambda: how(dlg))
            for done in range(1, 41):
                progress_cb(done, 40)
                seen.append(done)
            return QLabel("all done")

        panel.run_fn = run
        with self.assertNoLogs("dancesport.gui.drop_check", "ERROR"):
            panel.refresh()
        self.assertLess(len(seen), 40, "the close stopped the pass")
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        import shiboken6
        return shiboken6.isValid(dlg)

    def test_close_waits_for_the_pass(self):
        self.assertFalse(self._run_closing(lambda dlg: dlg.close()),
                         "the window closed once the pass ended")

    def test_escape_waits_for_the_pass(self):
        self.assertFalse(self._run_closing(lambda dlg: dlg.reject()),
                         "the window closed once the pass ended")


if __name__ == "__main__":
    unittest.main(verbosity=2)
