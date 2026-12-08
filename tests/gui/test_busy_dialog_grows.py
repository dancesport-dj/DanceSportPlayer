"""A wait dialog grows at once when its message gains a line.

Run:  py -m unittest tests.gui.test_busy_dialog_grows -v

Marcel, on 🤸 Eintanzen / Party ▸ Generate: the progress dialog "tries to
show 2 lines but it is not completely visible". The build runs in a thread
and is quick, so its progress and its result can all be waiting in the queue
at once. The first progress gives the label its second line, the layout
only posts its resize, and that resize waits behind the result, which loads
the list on the GUI thread while the dialog still stands at one line.
"""
import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_busy_grows_"))

from PySide6.QtWidgets import QApplication

from gui.common import BusyDialog
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication(sys.argv)


class BusyGrowsTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_the_progress_line_fits_before_any_event_runs(self):
        dlg = BusyDialog(None, message="🤸 Building Party…")
        self.addCleanup(reap_widget, dlg)
        dlg.show_after(0)
        for _ in range(3):
            app.processEvents()
        dlg.set_progress(1, 120)
        # No processEvents here: the result's handler runs next.
        self.assertGreaterEqual(dlg.lbl.height(), dlg.lbl.sizeHint().height())
        dlg.finish()


if __name__ == "__main__":
    unittest.main(verbosity=2)
