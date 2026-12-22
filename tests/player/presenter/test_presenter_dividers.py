"""➖ The hairlines between the presenter's queue rows: as wide as the widest
line shown, not the whole column.
"""
import os
import tempfile
import unittest

# Offscreen BEFORE any QApplication, state files into a temp dir.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_presdiv_"))

from tests.qt_test_support import qapp, reap_widget

SHORT = [("Tango", "Jealousy"), ("Rumba", "Sway"), ("Jive", "Hound Dog")]
LONG = [("Tango", "Jealousy"),
        ("Rumba", "An album-length title that runs on and on and on and on "
                  "and on and on far past any column on any screen"),
        ("Jive", "Hound Dog")]


def _presenter(upcoming):
    from player.presenter.presenter import PresenterWindow
    qapp()
    state = ("Langsamer Walzer", "Fascination",
             ("01:12", "− 01:48", False, 0.4), upcoming, ("", ""))
    w = PresenterWindow(lambda: state)
    w.resize(1280, 720)
    w.show()
    w._refresh()
    qapp().processEvents()
    return w


def _shown_dividers(w):
    return [div for row, div in w.next_rows[1:w.rows_shown]]


def _reach(w):
    """Where the widest shown line ends, from the column's left edge."""
    lines = [*w.next_lbls[:w.rows_shown], *w.next_sub_lbls[:w.rows_shown]]
    return max(ln.mapTo(w.next_box, ln.rect().topLeft()).x() + ln.drawn_width()
               for ln in lines)


class DividerWidthTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_short_lines_get_a_line_only_as_wide_as_the_widest_of_them(self):
        w = _presenter(SHORT)
        self.addCleanup(reap_widget, w)
        divs = _shown_dividers(w)
        self.assertEqual(len(divs), 2)
        reach = _reach(w)
        for div in divs:
            self.assertEqual(div.width(), reach)
            self.assertLess(div.width(), w.next_box.width())
            self.assertEqual(div.x(), 0, "the line starts at the column's edge")

    # ===== Core behavior =====
    def test_a_title_too_long_for_the_column_stops_the_line_at_its_edge(self):
        w = _presenter(LONG)
        self.addCleanup(reap_widget, w)
        for div in _shown_dividers(w):
            self.assertEqual(div.width(), w.next_box.width())

    def test_the_line_follows_the_queue_when_it_changes(self):
        state = {"up": LONG}
        from player.presenter.presenter import PresenterWindow
        qapp()
        w = PresenterWindow(lambda: ("Langsamer Walzer", "Fascination",
                                     ("01:12", "− 01:48", False, 0.4),
                                     state["up"], ("", "")))
        self.addCleanup(reap_widget, w)
        w.resize(1280, 720)
        w.show()
        w._refresh()
        state["up"] = SHORT
        w._refresh()
        qapp().processEvents()
        for div in _shown_dividers(w):
            self.assertLess(div.width(), w.next_box.width())


if __name__ == "__main__":
    unittest.main()
