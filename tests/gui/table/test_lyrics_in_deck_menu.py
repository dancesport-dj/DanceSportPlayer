"""📝 Show lyrics… in the playlist and wishlist row menu, as in the library.

Run:  py -m unittest tests.gui.table.test_lyrics_in_deck_menu -v

Marcel, 2026-12-02: "i also want the lyrics context menu from library in
normal playlist and waitlist menu". The library's menu has 📝 Show lyrics…
(Ctrl+L); the decks and wishlists had neither the entry nor the key.
"""
import unittest
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from gui.table.table_host import TableHost
from tests.gui.table.test_remove_with_slot import _Base, _e

LYRICS = "📝  Show lyrics…\tCtrl+L"
CTRL = Qt.KeyboardModifier.ControlModifier


class LyricsInDeckMenuTest(_Base):

    def wishlist(self, *titles):
        t = self.table()
        t.flat_mode = True
        t.render_flat_entries([_e(x) for x in titles])
        return t

    def shown(self, _t):
        """The paths the window was asked to show the lyrics of. The table
        builds its host on every call, so the class is patched."""
        shown = []
        p = mock.patch.object(TableHost, "show_lyrics",
                              lambda _host, path: shown.append(path))
        p.start()
        self.addCleanup(p.stop)
        return shown

    # ===== Acceptance criteria =====

    def test_a_playlist_title_shows_its_lyrics_from_the_menu(self):
        t = self.deck({"Final": [[_e("A"), _e("B", "TG")]]})
        shown = self.shown(t)
        self.menu(t, self.row_of(t, "B"), pick=LYRICS)
        self.assertEqual([p.stem for p in shown], ["B"])

    def test_a_wishlist_title_shows_its_lyrics_from_the_menu(self):
        t = self.wishlist("A", "B")
        shown = self.shown(t)
        self.menu(t, self.row_of(t, "A"), pick=LYRICS)
        self.assertEqual([p.stem for p in shown], ["A"])

    # ===== Core behavior =====

    def test_ctrl_l_shows_the_lyrics_of_the_selected_title(self):
        t = self.party("A", "B")
        shown = self.shown(t)
        t.selectRow(self.row_of(t, "B"))
        # QTest.keyClick with Ctrl leaves QApplication.keyboardModifiers() at
        # Ctrl; a later test's selection then acts as a Ctrl-click.
        self.addCleanup(QTest.keyRelease, t, Qt.Key.Key_Control)
        QTest.keyClick(t, Qt.Key.Key_L, CTRL)
        self.assertEqual([p.stem for p in shown], ["B"])

    def test_the_host_asks_the_window(self):
        t = self.party("A")
        win = mock.Mock()
        with mock.patch.object(t, "window", return_value=win):
            t.host.show_lyrics(t.row_meta[self.row_of(t, "A")].entry.path)
        win._show_lyrics.assert_called_once()
        self.assertEqual(win._show_lyrics.call_args.args[0].stem, "A")

    # ===== Coverage and null checks =====

    def test_an_empty_slot_offers_no_lyrics(self):
        t = self.deck({"Final": [[_e("A"), None]]})
        empty = next(r for r, m in enumerate(t.row_meta)
                     if m is not None and m.round_name and not m.filled)
        self.assertNotIn(LYRICS, self.menu(t, empty))

    def test_ctrl_l_with_nothing_selected_does_nothing(self):
        t = self.party("A")
        shown = self.shown(t)
        t.clearSelection()
        t.setCurrentCell(-1, -1)
        self.addCleanup(QTest.keyRelease, t, Qt.Key.Key_Control)
        QTest.keyClick(t, Qt.Key.Key_L, CTRL)
        self.assertEqual(shown, [])


if __name__ == "__main__":
    unittest.main()
