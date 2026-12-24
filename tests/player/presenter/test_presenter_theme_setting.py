"""🖥 The presenter screen's palette is picked in ⚙ Settings → 🖥 Presenter.

Run:  py -m unittest tests.player.presenter.test_presenter_theme_setting -v

It sat as a combo on the ▶ Playing panel, but it is set once per venue, not
switched on the night. Marcel: "move presenter theme in theme settings tab and
the timetable button a row up where presenter and monitor button is". Grown by
a picture and the AI's style for it, it moved on to a tab of its own. Marcel:
"if the setting is bigger put it in its own tab".
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Offscreen BEFORE any QApplication exists, and state files into a temp dir.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_presthemeset_"))

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from shared.appearance.presenter_theme import theme_choices, theme_for
from tests.qt_test_support import reap_widget, stub_window_startup


class LookTabTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _dlg(self, settings):
        from gui.dialogs.settings_dialog import SettingsDialog
        dlg = SettingsDialog(settings)
        self.addCleanup(reap_widget, dlg)
        return dlg

    def test_the_presenter_settings_have_a_tab_of_their_own(self):
        from PySide6.QtWidgets import QTabWidget
        dlg = self._dlg({})
        tabs = dlg.findChild(QTabWidget)
        captions = [tabs.tabText(i) for i in range(tabs.count())]
        self.assertEqual(captions.index("🖥 Presenter"), captions.index("🎨 Look") + 1)
        page = tabs.widget(captions.index("🖥 Presenter"))
        for widget in (dlg.presenter_theme_combo, dlg.presenter_picture_btn,
                       dlg.presenter_style_btn):
            self.assertTrue(page.isAncestorOf(widget))

    def test_edit_colours_shows_but_says_why_it_is_off_without_an_own_theme(self):
        """Marcel: "make edit colours visible not clickable if no saved theme
        selected and state in tooltip so"."""
        edit = self._dlg({}).presenter_theme_edit
        self.assertFalse(edit.isHidden())
        self.assertFalse(edit.isEnabled())
        self.assertIn("theme of your own", edit.toolTip())
        self.assertIn("Save as new theme", edit.toolTip())

    def test_choose_picture_sits_beside_edit_colours_and_import_export_below(self):
        """Marcel: "the choose picture button should be next to edit colors so
        import/export buttons should be below"."""
        dlg = self._dlg({})
        dlg.show()
        self.app.processEvents()
        edit, picture = dlg.presenter_theme_edit, dlg.presenter_picture_btn
        self.assertEqual(edit.mapTo(dlg, edit.rect().topLeft()).y(),
                         picture.mapTo(dlg, picture.rect().topLeft()).y())
        self.assertLess(edit.mapTo(dlg, edit.rect().topLeft()).x(),
                        picture.mapTo(dlg, picture.rect().topLeft()).x())
        for below in (dlg.presenter_theme_import, dlg.presenter_theme_export,
                      dlg.presenter_style_btn):
            self.assertGreater(below.mapTo(dlg, below.rect().topLeft()).y(),
                               picture.mapTo(dlg, picture.rect().topLeft()).y())

    def _live_dlg(self, settings):
        from gui.dialogs.settings_dialog import SettingsCallbacks, SettingsDialog
        shown = []
        dlg = SettingsDialog(settings, callbacks=SettingsCallbacks(
            presenter_live_cb=lambda key, picture, style: shown.append((key, picture, style))))
        self.addCleanup(reap_widget, dlg)
        return dlg, shown

    def test_a_theme_picked_shows_on_the_presenter_at_once(self):
        """Marcel: "if setting is on i need to do ok for the theme to change i
        would like it to be instant"."""
        dlg, shown = self._live_dlg({})
        combo = dlg.presenter_theme_combo
        combo.setCurrentIndex(combo.findData("light"))
        self.assertEqual(shown[-1][0], "light")

    def test_cancel_puts_the_theme_back(self):
        dlg, shown = self._live_dlg({"presenter_theme": "light"})
        combo = dlg.presenter_theme_combo
        combo.setCurrentIndex(combo.findData("default"))
        dlg.reject()
        self.assertEqual(shown[-1][0], "light")

    def test_ok_keeps_the_theme_shown(self):
        dlg, shown = self._live_dlg({"presenter_theme": "light"})
        combo = dlg.presenter_theme_combo
        combo.setCurrentIndex(combo.findData("default"))
        with mock.patch.object(dlg, "_save_ai_config"):
            dlg.accept()
        self.assertEqual(shown[-1][0], "default")

    def test_cancel_without_a_change_shows_nothing(self):
        dlg, shown = self._live_dlg({"presenter_theme": "light"})
        dlg.reject()
        self.assertEqual(shown, [])

    def test_the_tab_shows_a_preview_of_the_picked_theme(self):
        """Marcel 2026-12-19: show a preview image when picking a theme."""
        from PySide6.QtGui import QPixmap

        from gui.dialogs.settings_dialog import SettingsCallbacks, SettingsDialog
        drawn = []

        def draw(key, picture, style, size):
            drawn.append(key)
            return QPixmap(size)
        dlg = SettingsDialog({"presenter_theme": "light"},
                             callbacks=SettingsCallbacks(presenter_preview_cb=draw))
        self.addCleanup(reap_widget, dlg)
        self.assertEqual(drawn, ["light"])
        self.assertFalse(dlg.presenter_preview_lbl.pixmap().isNull())
        combo = dlg.presenter_theme_combo
        combo.setCurrentIndex(combo.findData("default"))
        self.assertEqual(drawn, ["light", "default"])

    def test_without_a_window_to_draw_it_the_preview_is_left_out(self):
        self.assertTrue(self._dlg({}).presenter_preview_lbl.isHidden())

    def test_the_ais_colours_show_at_once(self):
        picture = self._snow()
        dlg, shown = self._live_dlg({"presenter_picture": picture})
        reply = '{"text": "#102040", "accent": "#7a1830", "font": "Arial"}'
        with mock.patch("gui.dialogs.settings_presenter.PictureStyleWorker",
                        _answering(reply)), \
                mock.patch("shared.appearance.presenter_picture.offered_fonts",
                           return_value=["Arial", "Georgia"]):
            dlg.presenter_style_btn.click()
        self.assertEqual(shown[-1][1], picture)
        self.assertEqual(shown[-1][2]["text"], "#102040")

    def test_the_ai_run_shows_in_the_transcript_window_and_stops_there(self):
        """Owner's request, 2026-12-20: the picture AI shows its progress in a
        chat window like the other AI parts, with ⏹ to stop it."""
        dlg = self._dlg({"presenter_picture": self._snow()})
        with mock.patch("gui.dialogs.settings_presenter.PictureStyleWorker",
                        _answering(None)):
            dlg.presenter_style_btn.click()
        talk = dlg.picture_ai_log
        self.assertTrue(talk.isVisible())
        self.assertEqual(talk.steps[0][1], "The picture and the question")
        self.assertFalse(dlg.presenter_style_btn.isEnabled())
        talk.stop_btn.click()
        self.assertEqual(talk.status.text(), "Stopped — nothing was changed.")
        self.assertTrue(dlg.presenter_style_btn.isEnabled())
        self.assertEqual(dlg.presenter_style_btn.text(), "🤖 Colours and font by AI")

    def test_a_failed_painting_says_so_in_the_transcript_window(self):
        dlg = self._dlg({"presenter_picture": self._snow()})
        with mock.patch("gui.dialogs.settings_presenter.PictureLandscapeWorker",
                        _painting(None)), \
                mock.patch("gui.dialogs.settings_presenter.ask.warn"):
            dlg.presenter_landscape_btn.click()
        talk = dlg.picture_ai_log
        self.assertEqual(talk.steps[-1][:2], ("note", "It failed"))
        self.assertEqual(talk.status.text(), "Failed — nothing was changed.")

    def test_every_theme_is_offered_and_the_stored_one_picked(self):
        combo = self._dlg({"presenter_theme": "light"}).presenter_theme_combo
        self.assertEqual([combo.itemData(i) for i in range(combo.count())],
                         [key for key, _label in theme_choices()])
        self.assertEqual(combo.currentData(), "light")

    def test_nothing_stored_is_the_default(self):
        self.assertEqual(self._dlg({}).values()["presenter_theme"], "default")

    def test_the_pick_is_saved(self):
        dlg = self._dlg({})
        combo = dlg.presenter_theme_combo
        combo.setCurrentIndex(combo.findData("light"))
        self.assertEqual(dlg.values()["presenter_theme"], "light")

    def test_a_chosen_picture_is_kept_and_its_theme_picked(self):
        """🖼 Choose picture…: the file is copied into the app's folder, and
        the copy is what is saved, with the picture theme."""
        from shared.appearance import presenter_picture as pp
        from shared.appearance.presenter_theme import PICTURE_KEY
        folder = Path(tempfile.mkdtemp(prefix="dp_presthemeset_pic_"))
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        source = folder / "flyer.jfif"
        image = QImage(40, 60, QImage.Format.Format_RGB32)
        image.fill(QColor("#dfe7f2"))
        image.save(str(source), "JPG")
        dlg = self._dlg({})
        with mock.patch.object(pp, "PICTURE_DIR", folder / "kept"), \
                mock.patch("gui.dialogs.settings_presenter.ask.open_file",
                           return_value=str(source)):
            dlg.presenter_picture_btn.click()
        values = dlg.values()
        self.assertEqual(values["presenter_theme"], PICTURE_KEY)
        kept = Path(values["presenter_picture"])
        self.assertEqual(kept.parent, folder / "kept")
        self.assertTrue(kept.is_file())
        self.assertIn("flyer", dlg.presenter_picture_lbl.text())

    def test_a_picture_that_cannot_be_kept_says_so_and_changes_nothing(self):
        """A stick pulled out, a full disk: the click did nothing at all."""
        dlg = self._dlg({"presenter_picture": "C:/kept/flyer-1.jpg"})
        with mock.patch("gui.dialogs.settings_presenter.ask.open_file",
                        return_value="E:/flyer.jpg"), \
                mock.patch("shared.appearance.presenter_picture.keep_picture",
                           side_effect=OSError("device not ready")), \
                mock.patch("gui.dialogs.settings_presenter.ask.warn") as warned:
            dlg.presenter_picture_btn.click()
        self.assertIn("device not ready", warned.call_args.args[2])
        self.assertEqual(dlg.values()["presenter_picture"], "C:/kept/flyer-1.jpg")
        self.assertEqual(dlg.values()["presenter_theme"], "default")

    def test_a_cancelled_choice_changes_nothing(self):
        dlg = self._dlg({"presenter_picture": "C:/kept/flyer-1.jpg"})
        with mock.patch("gui.dialogs.settings_presenter.ask.open_file", return_value=""):
            dlg.presenter_picture_btn.click()
        self.assertEqual(dlg.values()["presenter_picture"], "C:/kept/flyer-1.jpg")
        self.assertEqual(dlg.values()["presenter_theme"], "default")

    def test_the_ais_colours_and_font_are_saved_with_the_picture(self):
        """🤖 Colours and font by AI: the answer is kept for this picture."""
        picture = self._snow()
        dlg = self._dlg({"presenter_picture": picture})
        reply = '{"text": "#102040", "accent": "#7a1830", "font": "Arial"}'
        with mock.patch("gui.dialogs.settings_presenter.PictureStyleWorker",
                        _answering(reply)), \
                mock.patch("shared.appearance.presenter_picture.offered_fonts",
                           return_value=["Arial", "Georgia"]):
            dlg.presenter_style_btn.click()
        self.assertEqual(dlg.values()["presenter_picture_style"], {
            "picture": picture, "text": "#102040", "accent": "#7a1830", "font": "Arial"})
        self.assertIn("Arial", dlg.presenter_picture_lbl.text())

    def test_a_style_for_an_earlier_picture_is_not_saved(self):
        dlg = self._dlg({"presenter_picture": "C:/kept/b.jpg",
                         "presenter_picture_style": {"picture": "C:/kept/a.jpg",
                                                     "text": "#102040"}})
        self.assertEqual(dlg.values()["presenter_picture_style"], {})

    def test_the_colours_are_asked_with_the_clis_model_and_login(self):
        """No key needed: the claude CLI is asked too, with the model and
        login the AI dialogs use (spec 120)."""
        picture = self._snow()
        dlg = self._dlg({"presenter_picture": picture, "ai_model": "sonnet",
                         "ai_claude_config_dir": "C:/login"})
        with mock.patch("gui.dialogs.settings_presenter.PictureStyleWorker") as chat:
            dlg.presenter_style_btn.click()
        args, kwargs = chat.call_args
        self.assertEqual(args[2], picture)
        self.assertEqual((kwargs["model"], kwargs["config_dir"]), ("sonnet", "C:/login"))

    def test_the_ai_button_is_left_out_of_the_player(self):
        """The 🤖 AI tab where its key is set is planning only."""
        self.assertTrue(self._dlg({"app_mode": "player"}).presenter_style_btn.isHidden())
        self.assertFalse(self._dlg({}).presenter_style_btn.isHidden())

    def test_the_painted_landscape_becomes_the_picture(self):
        """🤖 Landscape without text by AI: the image model's picture is kept
        and shown instead of the flyer, with the picture theme."""
        from shared.appearance import presenter_picture as pp
        from shared.appearance.presenter_theme import PICTURE_KEY
        flyer = self._snow()
        painted = QImage(32, 18, QImage.Format.Format_RGB32)
        painted.fill(QColor("#203050"))
        data = _png(painted)
        dlg = self._dlg({"presenter_picture": flyer})
        kept = Path(flyer).parent / "kept"
        with mock.patch("gui.dialogs.settings_presenter.PictureLandscapeWorker",
                        _painting(data)) as worker, \
                mock.patch.object(pp, "PICTURE_DIR", kept):
            dlg.presenter_landscape_btn.click()
        values = dlg.values()
        self.assertEqual(values["presenter_theme"], PICTURE_KEY)
        self.assertEqual(Path(values["presenter_picture"]).parent, kept)
        self.assertEqual(Path(values["presenter_picture"]).read_bytes(), data)
        self.assertIn("landscape", dlg.presenter_picture_lbl.text())
        self.assertEqual(worker.made[0]["image_model"], pp.LANDSCAPE_MODEL)

    def test_a_landscape_that_comes_late_leaves_the_newer_picture(self):
        """REVIEW 2026-12-22 (DC8): a picture chosen while the AI painted was
        replaced by the old flyer's landscape, and choosing it switched the
        button of the running painting on again."""
        from shared.appearance import presenter_picture as pp
        flyer, newer = self._snow(), self._snow()
        painted = QImage(32, 18, QImage.Format.Format_RGB32)
        painted.fill(QColor("#203050"))
        dlg = self._dlg({"presenter_picture": flyer})
        kept = Path(flyer).parent / "kept"
        held = []
        worker = _painting(_png(painted))
        worker.start = lambda self: held.append(self)
        with mock.patch("gui.dialogs.settings_presenter.PictureLandscapeWorker", worker), \
                mock.patch.object(pp, "PICTURE_DIR", kept), \
                mock.patch("gui.dialogs.settings_presenter.ask.open_file", return_value=newer):
            dlg.presenter_landscape_btn.click()
            dlg.presenter_picture_btn.click()
            chosen = dlg.values()["presenter_picture"]
            self.assertFalse(dlg.presenter_landscape_btn.isEnabled())
            self.assertTrue(dlg.presenter_style_btn.isEnabled())
            held[0].done.emit(_png(painted))
        self.assertEqual(dlg.values()["presenter_picture"], chosen)
        self.assertEqual(len(list(kept.glob("*-landscape-*"))), 1)
        self.assertTrue(dlg.presenter_landscape_btn.isEnabled())

    def test_the_landscape_worker_refuses_the_flyer_unchanged(self):
        """Its check sends a picture that is no picture, or the flyer itself,
        on to the other tier."""
        flyer = self._snow()
        dlg = self._dlg({"presenter_picture": flyer})
        with mock.patch("gui.dialogs.settings_presenter.PictureLandscapeWorker") as paint:
            dlg.presenter_landscape_btn.click()
        check = paint.call_args.kwargs["check"]
        with self.assertRaises(ValueError):
            check(Path(flyer).read_bytes())
        with self.assertRaises(ValueError):
            check(b"no picture")
        painted = QImage(32, 18, QImage.Format.Format_RGB32)
        painted.fill(QColor("#203050"))
        check(_png(painted))

    def test_a_landscape_that_cannot_be_kept_says_so_and_frees_the_button(self):
        """A full disk: the button stayed on "Painting…" until ⚙ was closed."""
        flyer = self._snow()
        dlg = self._dlg({"presenter_picture": flyer})
        with mock.patch("gui.dialogs.settings_presenter.PictureLandscapeWorker",
                        _painting(b"painted")), \
                mock.patch("shared.appearance.presenter_picture.keep_landscape",
                           side_effect=OSError("disk full")), \
                mock.patch("gui.dialogs.settings_presenter.ask.warn") as warned:
            dlg.presenter_landscape_btn.click()
        self.assertIn("disk full", warned.call_args.args[2])
        self.assertEqual(dlg.values()["presenter_picture"], flyer)
        self.assertTrue(dlg.presenter_landscape_btn.isEnabled())

    def test_a_failed_painting_keeps_the_flyer(self):
        flyer = self._snow()
        dlg = self._dlg({"presenter_picture": flyer})
        with mock.patch("gui.dialogs.settings_presenter.PictureLandscapeWorker",
                        _painting(None)), \
                mock.patch("gui.dialogs.settings_presenter.ask.warn") as warned:
            dlg.presenter_landscape_btn.click()
        warned.assert_called_once()
        self.assertEqual(dlg.values()["presenter_picture"], flyer)
        self.assertTrue(dlg.presenter_landscape_btn.isEnabled())

    def test_the_landscape_button_is_left_out_of_the_player(self):
        self.assertTrue(self._dlg({"app_mode": "player"}).presenter_landscape_btn.isHidden())
        self.assertFalse(self._dlg({}).presenter_landscape_btn.isHidden())

    def test_nothing_stored_is_no_picture(self):
        self.assertEqual(self._dlg({}).values()["presenter_picture"], "")
        self.assertFalse(self._dlg({}).presenter_style_btn.isEnabled())
        self.assertFalse(self._dlg({}).presenter_landscape_btn.isEnabled())

    def test_save_as_new_hands_the_ais_colours_and_font_to_the_editor(self):
        """Marcel 2026-12-19 asked whether the 🤖 button's colours and font
        reach ✎ Edit colours: on the picture theme Edit is off, so they reach
        the editor through ＋ Save as new theme."""
        from shared.appearance.presenter_theme import PICTURE_KEY
        picture = self._snow()
        style = {"picture": picture, "text": "#102040", "accent": "#7a1830",
                 "font": "Georgia"}
        dlg = self._dlg({"presenter_theme": PICTURE_KEY, "presenter_picture": picture,
                         "presenter_picture_style": style})
        started = []

        class Editor:
            def __init__(self, start, _parent):
                started.append(start)

            def exec(self):
                return 0
        with mock.patch("gui.dialogs.settings_presenter.PresenterThemeEditor", Editor):
            dlg.presenter_theme_new.click()
        self.assertEqual(started[0].hero, "#102040")
        self.assertEqual(started[0].up, "#7a1830")
        self.assertEqual(started[0].hero_families, ("Georgia",))

    def _snow(self) -> str:
        folder = Path(tempfile.mkdtemp(prefix="dp_presthemeset_ai_"))
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        image = QImage(40, 60, QImage.Format.Format_RGB32)
        image.fill(QColor("#dfe7f2"))
        image.save(str(folder / "snow.jpg"), "JPG")
        return str(folder / "snow.jpg")


def _answering(reply: str | None):
    """A chat worker that answers `reply` as soon as it is started."""

    class Answering(QObject):
        done = Signal(str)
        error = Signal(str)
        step = Signal(str, str, str)
        cancelled = Signal()
        alive: list = []        # a real worker lives on as its dialog's child

        def __init__(self, *_args, **_kwargs):
            super().__init__()
            Answering.alive.append(self)

        def cancel(self):
            self.cancelled.emit()

        def start(self):
            if reply is None:       # a run still out, until ⏹
                self.step.emit("sent", "The picture and the question", "pick colours")
                return
            self.done.emit(reply)

    return Answering


def _painting(data: bytes | None):
    """An image worker that hands back `data` as soon as it is started, or
    fails when it is None. `made` keeps the arguments it was made with."""

    class Painting(QObject):
        done = Signal(bytes)
        error = Signal(str)
        step = Signal(str, str, str)
        cancelled = Signal()
        made: list = []

        def cancel(self):
            self.cancelled.emit()

        def __init__(self, *_args, **kwargs):
            super().__init__()
            Painting.made.append(kwargs)

        def start(self):
            if data is None:
                self.error.emit("HTTP 402: no credits")
            else:
                self.done.emit(data)

    return Painting


def _png(image: QImage) -> bytes:
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(data)


class WindowTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings

        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_presthemeset_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls, {"app_mode": "both"})

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, self.win)
        self.panel = self.win.desks[0].play_panel

    def test_the_panel_has_no_theme_combo_any_more(self):
        self.assertFalse(hasattr(self.panel, "presenter_theme_combo"))

    def test_the_timetable_sits_beside_presenter_and_monitor(self):
        row = self.panel.presenter_btn.parentWidget()
        self.assertIs(self.panel.presenter_screen_combo.parentWidget(), row)
        self.assertIs(self.panel.timetable_btn.parentWidget(), row)

    def test_the_presenter_opens_in_the_stored_theme(self):
        self.win._settings["presenter_theme"] = "light"
        with mock.patch("player.presenter.presenter.PresenterWindow.show_on_screen"):
            self.win._toggle_presenter(True)
        self.addCleanup(self.win._toggle_presenter, False)
        self.assertIs(self.win.presenter.theme, theme_for("light"))

    def test_a_settings_pick_repaints_an_open_presenter(self):
        with mock.patch("player.presenter.presenter.PresenterWindow.show_on_screen"):
            self.win._toggle_presenter(True)
        self.addCleanup(self.win._toggle_presenter, False)
        self._save_settings({"presenter_theme": "light"})
        self.assertIs(self.win.presenter.theme, theme_for("light"))
        self.assertEqual(self.win._settings["presenter_theme"], "light")

    def test_settings_show_a_theme_on_the_open_presenter_before_ok(self):
        with mock.patch("player.presenter.presenter.PresenterWindow.show_on_screen"):
            self.win._toggle_presenter(True)
        self.addCleanup(self.win._toggle_presenter, False)
        self.win._settings_callbacks([]).presenter_live_cb("light", "", {})
        self.assertIs(self.win.presenter.theme, theme_for("light"))

    def test_the_window_draws_the_preview_in_the_asked_look(self):
        from PySide6.QtCore import QSize
        draw = self.win._settings_callbacks([]).presenter_preview_cb
        dark, light = (draw(key, "", {}, QSize(288, 162)) for key in ("default", "light"))
        self.assertLessEqual(dark.width(), 288)
        self.assertEqual(dark.height(), 162)
        self.assertNotEqual(dark.toImage(), light.toImage())

    def test_the_presenter_opens_on_the_stored_picture(self):
        from shared.appearance.presenter_theme import PICTURE_KEY
        path = self._picture()
        self.win._settings.update(presenter_theme=PICTURE_KEY, presenter_picture=path)
        with mock.patch("player.presenter.presenter.PresenterWindow.show_on_screen"):
            self.win._toggle_presenter(True)
        self.addCleanup(self.win._toggle_presenter, False)
        self.assertEqual(self.win.presenter.theme.picture, path)

    def test_a_new_picture_repaints_an_open_presenter(self):
        """The key stays 'picture', only the file changes: still a repaint."""
        from shared.appearance.presenter_theme import PICTURE_KEY
        self.win._settings.update(presenter_theme=PICTURE_KEY,
                                  presenter_picture=self._picture("#dfe7f2"))
        with mock.patch("player.presenter.presenter.PresenterWindow.show_on_screen"):
            self.win._toggle_presenter(True)
        self.addCleanup(self.win._toggle_presenter, False)
        second = self._picture("#101830")
        self._save_settings({"presenter_picture": second})
        self.assertEqual(self.win.presenter.theme.picture, second)

    def test_an_own_theme_re_coloured_repaints_an_open_presenter(self):
        """Saved at once under the same key: no setting changes, the screen does."""
        from dataclasses import replace

        from shared.appearance import presenter_themes
        from shared.appearance.presenter_theme import OWN
        own = presenter_themes.copy_of(theme_for("light"), "Hochzeit")
        OWN[own.key] = own
        self.addCleanup(OWN.pop, own.key, None)
        self.win._settings["presenter_theme"] = own.key
        with mock.patch("player.presenter.presenter.PresenterWindow.show_on_screen"):
            self.win._toggle_presenter(True)
        self.addCleanup(self.win._toggle_presenter, False)
        OWN[own.key] = replace(own, up="#aa3366")
        self._save_settings({})
        self.assertEqual(self.win.presenter.theme.up, "#aa3366")

    def _picture(self, colour="#dfe7f2") -> str:
        folder = Path(tempfile.mkdtemp(prefix="dp_presthemeset_win_"))
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        image = QImage(40, 60, QImage.Format.Format_RGB32)
        image.fill(QColor(colour))
        path = folder / f"pic-{colour[1:]}.jpg"
        image.save(str(path), "JPG")
        return str(path)

    def _save_settings(self, change):
        """⚙ Settings opened, `change` made, Save pressed."""
        from PySide6.QtWidgets import QDialog
        given = dict(self.win._settings)

        class Dlg:
            def __init__(self, *_a, **_k):
                pass

            def exec(self):
                return QDialog.DialogCode.Accepted

            def values(self):
                return {**given, **change}

            def running_look_touched(self):
                return False

            def deleteLater(self):
                pass

        with mock.patch("gui.window.main_global.SettingsDialog", Dlg), \
                mock.patch("gui.window.main_global.save_settings_now"):
            self.win._open_settings()


class SettingsBesideThePresenterTest(unittest.TestCase):
    """⚙ Settings open on one monitor must leave the presenter screen on the
    other one usable: its ✕, Esc and transport. Qt says so with a
    WindowBlocked event, which a QTest click would not notice."""

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings

        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_presblock_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls, {"app_mode": "both"})

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, self.win)
        with mock.patch("player.presenter.presenter.PresenterWindow.show_on_screen"):
            self.win._toggle_presenter(True)
        self.win.presenter.show()
        self.addCleanup(self._close_presenter)

    def _close_presenter(self):
        if self.win.presenter is not None:
            self.win.presenter.close()

    def test_the_chosen_monitor_reaches_the_already_made_window(self):
        """Its native window is made at once (to untie it), on the main
        monitor; only setGeometry would leave it there, full screen on the
        wrong one (seen on a third monitor, 2026-12-19). Shown there first, then
        full screen, it lands where asked. One monitor offscreen, so the order
        is what is pinned."""
        from PySide6.QtGui import QGuiApplication

        from player.presenter import fill_screen
        from player.presenter.presenter import PresenterWindow
        seen = []
        with mock.patch.object(PresenterWindow, "show",
                               lambda w: seen.append(("show", w.geometry()))), \
                mock.patch.object(PresenterWindow, "showFullScreen",
                                  lambda w: seen.append(("full", w.geometry()))):
            self.win.presenter.show_on_screen(0)
        where = QGuiApplication.screens()[0].geometry()
        # A Mac fills the screen with a frameless window, not with full screen.
        filled = "show" if fill_screen.MAC else "full"
        self.assertEqual(seen, [("show", where), (filled, where)])
        self.assertEqual(self.win.presenter.geometry(), where)

    def _with_settings_open(self, inside):
        """Run `inside(dialog)` while the real Settings dialog is in exec()."""
        from PySide6.QtCore import QTimer

        def step():
            dlg = self.win.settings_dlg
            if dlg is None or not dlg.isVisible():
                QTimer.singleShot(20, step)
                return
            try:
                inside(dlg)
            finally:
                dlg.reject()

        QTimer.singleShot(0, step)
        self.win._open_settings()

    @unittest.skipIf(sys.platform == "darwin", "Settings stays app-modal on a Mac")
    def test_the_presenter_is_not_blocked_while_settings_is_open(self):
        from PySide6.QtCore import QEvent

        blocked = []

        class Watch(QObject):
            def eventFilter(self, obj, event):
                if event.type() == QEvent.Type.WindowBlocked:
                    blocked.append(obj)
                return False

        watch = Watch()
        self.win.presenter.installEventFilter(watch)
        self.win.presenter.windowHandle().installEventFilter(watch)
        self._with_settings_open(lambda dlg: self.app.processEvents())
        self.assertEqual(blocked, [])

    def test_full_screen_and_back_keeps_the_screen_untied(self):
        handle = self.win.presenter.windowHandle()
        self.win.presenter.showFullScreen()
        self.win.presenter.showNormal()
        self.win.presenter.hide()
        self.win.presenter.show()
        self.app.processEvents()
        self.assertIsNone(handle.transientParent())
        # …and it still goes with the app: the main window owns it.
        self.assertIs(self.win.presenter.parentWidget(), self.win)

    def test_the_presenter_closes_while_settings_is_open(self):
        def inside(dlg):
            self.win.presenter.close()
            self.app.processEvents()
            self.assertIsNone(self.win.presenter)
            self.assertFalse(self.win.desks[0].play_panel.presenter_btn.isChecked())
            # A theme picked afterwards has no screen to go to.
            self.win._settings_callbacks([]).presenter_live_cb("light", "", {})

        self._with_settings_open(inside)
        self.assertIsNone(self.win.presenter)


if __name__ == "__main__":
    unittest.main()
