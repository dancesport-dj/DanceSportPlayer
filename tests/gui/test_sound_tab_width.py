"""🔊 Sound and ▶ Player fit the dialog in every language, with no sideways scroll.

Run:  py -m unittest tests.gui.test_sound_tab_width -v

A QCheckBox never wraps its text. The German "🔇  Die Soundkarte zwischen den
Titeln freigeben — nimmt das Rauschen weg, …" needed 865 px in an 820 px wide
page, so the whole tab scrolled sideways (Marcel, 2026-12-12: "fix it"). The
checkbox keeps its title; the explanation after the dash is a wrapping note
below it.
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_soundwidth_"))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QCheckBox, QLabel, QTabWidget

from planner import i18n
from tests.qt_test_support import reap_widget


def layout_holding(lyt, widget):
    """The layout, `lyt` or one nested in it, that holds `widget` directly."""
    if lyt.indexOf(widget) >= 0:
        return lyt
    for i in range(lyt.count()):
        inner = lyt.itemAt(i).layout()
        found = inner and layout_holding(inner, widget)
        if found:
            return found
    return None


class SoundTabWidthTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _sound_page(self, lang):
        from gui.dialogs.settings_dialog import SettingsDialog
        i18n.set_active(lang)
        i18n.install_text_hook()
        self.addCleanup(i18n._restore_text_hook)
        self.addCleanup(i18n.set_active, i18n.DEFAULT_LANGUAGE)
        dlg = SettingsDialog({"sound_advanced_open": True}, open_tab="player")
        self.addCleanup(reap_widget, dlg)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        dlg.resize(860, 900)
        dlg.show()
        self.app.processEvents()
        tabs = dlg.findChild(QTabWidget)
        # The captions are translated: the pages are found by what they hold.
        pages = [tabs.widget(i).widget() for i in range(tabs.count())
                 if tabs.widget(i).widget().isAncestorOf(dlg.backend_combo)
                 or tabs.widget(i).widget().isAncestorOf(dlg.preview_chk)]
        self.assertEqual(len(pages), 2)
        return dlg, pages

    # ===== Acceptance criteria =====

    def test_no_checkbox_carries_an_explanation_in_any_language(self):
        """The pixel width itself is not testable here: the offscreen
        platform's fallback font is about twice as wide as Segoe UI. The
        rule behind it is: the explanation after the dash is never part of
        the unwrappable checkbox text."""
        for lang in ("en", "de", "es", "nl", "ru"):
            _dlg, pages = self._sound_page(lang)
            for chk in (c for page in pages for c in page.findChildren(QCheckBox)):
                with self.subTest(lang=lang, chk=chk.text()):
                    self.assertNotIn(" — ", chk.text())

    # ===== Core behavior =====

    def test_the_explanation_is_a_wrapping_note_below_the_checkbox(self):
        dlg, _pages = self._sound_page("de")
        for chk in (dlg.release_audio_chk, dlg.mute_sys_chk, dlg.preview_chk,
                    dlg.artwork_chk, dlg.waveform_chk):
            with self.subTest(chk=chk.text()):
                self.assertNotIn(" — ", chk.text())
                lyt = layout_holding(chk.parentWidget().layout(), chk)
                note = lyt.itemAt(lyt.indexOf(chk) + 1).widget()
                self.assertIsInstance(note, QLabel)
                self.assertTrue(note.wordWrap())
