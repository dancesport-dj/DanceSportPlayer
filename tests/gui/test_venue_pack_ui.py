"""📦 ⚙ Settings → export / import a venue pack."""
import json
import os
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from PySide6.QtWidgets import QApplication, QMessageBox, QTabWidget

from gui.dialogs.settings_dialog import SettingsCallbacks, SettingsDialog
from gui.window import main_venue_pack
from planner.event import venue_pack as vp
from shared import ask, stores

YES = QMessageBox.StandardButton.Yes
NO = QMessageBox.StandardButton.No
CANCEL = QMessageBox.StandardButton.Cancel


def _host():
    """A MainWindow stand-in: the venue job runs inline, without a dialog."""
    host = mock.Mock()
    host._settings = {"library_dir": r"C:\lib", "font_scale": 2}
    host._run_venue_job.side_effect = lambda message, fn: fn(
        lambda done, total: None, lambda: False)
    return host


class VenuePackUiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="dp_venue_ui_"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.state = self.root / "state"
        env = mock.patch.dict(os.environ, {"DANCEPLAYLIST_STATE_DIR": str(self.state)})
        env.start()
        self.addCleanup(env.stop)
        self.state.mkdir()
        self.track = self.root / "lib" / "LW" / "Moon (LW 29).mp3"
        self.track.parent.mkdir(parents=True)
        self.track.write_bytes(b"M" * 64)
        (self.state / "autosave_playlist.json").write_text(
            json.dumps({"rows": [str(self.track)]}), encoding="utf-8")
        (self.state / "cartwall.json").write_text(
            json.dumps({"slot_keys": ["Ctrl+1"]}), encoding="utf-8")

    def test_settings_has_both_buttons(self):
        exp, imp = mock.Mock(), mock.Mock()
        dlg = SettingsDialog({}, None, callbacks=SettingsCallbacks(venue_export_cb=exp, venue_import_cb=imp))
        self.addCleanup(dlg.deleteLater)
        self.assertTrue(dlg.venue_export_btn.isEnabled())
        dlg.venue_export_btn.click()
        exp.assert_called_once()
        dlg2 = SettingsDialog({}, None, callbacks=SettingsCallbacks(venue_export_cb=exp, venue_import_cb=imp))
        self.addCleanup(dlg2.deleteLater)
        dlg2.venue_import_btn.click()
        imp.assert_called_once()

    def test_the_buttons_have_a_tab_of_their_own(self):
        dlg = SettingsDialog({}, None)
        self.addCleanup(dlg.deleteLater)
        tabs = dlg.findChild(QTabWidget)
        captions = [tabs.tabText(i) for i in range(tabs.count())]
        page = tabs.widget(captions.index("📦 Venue pack"))
        self.assertTrue(page.isAncestorOf(dlg.venue_export_btn))
        self.assertTrue(page.isAncestorOf(dlg.venue_import_btn))

    def test_buttons_are_off_without_callbacks(self):
        dlg = SettingsDialog({}, None)
        self.addCleanup(dlg.deleteLater)
        self.assertFalse(dlg.venue_export_btn.isEnabled())
        self.assertFalse(dlg.venue_import_btn.isEnabled())

    def _export(self, with_music: bool) -> Path:
        dest = self.root / "venue.dpvenue"
        host = _host()
        with mock.patch.object(QMessageBox, "question",
                               return_value=YES if with_music else NO), \
                mock.patch.object(ask, "save_file",
                                  return_value=str(dest)), \
                mock.patch.object(ask, "inform") as info:
            main_venue_pack.VenuePackMixin._export_venue_pack(host)
        # The desk is written out first, so the pack holds what is on screen.
        host._autosave_playlist.assert_called_once()
        host._save_cartwall.assert_called_once_with(edit=False)
        info.assert_called_once()
        return dest

    def test_export_without_music(self):
        dest = self._export(with_music=False)
        pack = vp.read_pack(dest)
        self.assertEqual(pack.docs["gui_settings.json"]["font_scale"], 2)
        self.assertEqual(pack.docs["autosave_playlist.json"],
                         {"rows": [str(self.track)]})
        self.assertEqual(pack.docs["cartwall.json"], {"slot_keys": ["Ctrl+1"]})
        self.assertEqual(pack.music, {})

    def test_the_notes_go_into_the_pack(self):
        # Marcel, 2026-12-04: notes in the venue pack "yes".
        notes = {"version": 2, "sheet": "**Finale** at 22:00"}
        (self.state / "notepad.json").write_text(json.dumps(notes), encoding="utf-8")
        pack = vp.read_pack(self._export(with_music=False))
        self.assertEqual(pack.docs["notepad.json"], notes)

    def test_the_sheet_on_screen_is_written_before_it_is_packed(self):
        host = _host()
        with mock.patch.object(QMessageBox, "question", return_value=NO),                 mock.patch.object(ask, "save_file", return_value=str(self.root / "v.dpvenue")),                 mock.patch.object(ask, "inform"):
            main_venue_pack.VenuePackMixin._export_venue_pack(host)
        host.notepad_dock.save.assert_called_once()

    def test_an_empty_sheet_stays_at_home(self):
        # An empty sheet would wipe the notes kept on the venue laptop.
        (self.state / "notepad.json").write_text(
            json.dumps({"version": 2, "sheet": ""}), encoding="utf-8")
        pack = vp.read_pack(self._export(with_music=False))
        self.assertNotIn("notepad.json", pack.docs)

    def test_the_notes_can_be_picked_on_import(self):
        from gui.dialogs.venue_parts_dialog import PackPartsDialog
        dlg = PackPartsDialog(None, ["cartwall.json", "notepad.json"])
        self.addCleanup(dlg.deleteLater)
        self.assertEqual(dlg.ticks["notepad.json"].text(), "📝 Notes")

    def test_a_failed_autosave_packs_the_desk_on_screen_not_the_old_file(self):
        """Review B25: the False of the autosave was dropped and the pack was
        built from the older file on disk."""
        dest = self.root / "venue.dpvenue"
        host = _host()
        host._autosave_playlist.return_value = False
        host._build_env.return_value = {"rows": ["on screen"]}
        with mock.patch.object(QMessageBox, "question", return_value=NO), \
                mock.patch.object(ask, "save_file", return_value=str(dest)), \
                mock.patch.object(ask, "inform"):
            main_venue_pack.VenuePackMixin._export_venue_pack(host)
        pack = vp.read_pack(dest)
        self.assertEqual(pack.docs["autosave_playlist.json"], {"rows": ["on screen"]})

    def test_a_settings_save_still_queued_goes_into_the_pack(self):
        """Review 2026-12-04: the export queued the settings and read the file
        at once; the writer thread had not written them yet."""
        class HeldWriter(stores.SettingsWriter):
            def post(self, s, *, report=True):
                self.op = (dict(s), report)     # waits until someone flushes

            def flush(self, timeout=5.0):
                if self.op is not None:
                    op, self.op = self.op, None
                    self._carry_out(op)
                return True

        with mock.patch.object(stores, "SETTINGS_WRITER", HeldWriter(inline=False)):
            dest = self._export(with_music=False)
        self.assertEqual(vp.read_pack(dest).docs["gui_settings.json"]["font_scale"], 2)

    def test_export_with_music(self):
        dest = self._export(with_music=True)
        with zipfile.ZipFile(dest) as z:
            self.assertIn("music/LW/Moon (LW 29).mp3", z.namelist())

    def test_a_track_gone_after_the_check_does_not_stop_the_export(self):
        """Review 2026-11-29: the size estimate stat'ed every track that had
        passed is_probeable; one gone in between (a NAS that dropped) raised
        out of the menu action."""
        gone = self.root / "lib" / "gone.mp3"
        (self.state / "autosave_playlist.json").write_text(
            json.dumps({"rows": [str(self.track), str(gone)]}), encoding="utf-8")
        with mock.patch.object(main_venue_pack, "is_probeable", return_value=True):
            dest = self._export(with_music=False)
        self.assertTrue(dest.is_file())

    def _suggested_name(self, answer) -> str:
        with mock.patch.object(QMessageBox, "question",
                               return_value=answer), \
                mock.patch.object(ask, "save_file",
                                  return_value="") as asked:
            main_venue_pack.VenuePackMixin._export_venue_pack(_host())
        return Path(asked.call_args.args[2]).name

    def test_the_suggested_name_marks_a_pack_with_music(self):
        self.assertRegex(self._suggested_name(YES),
                         r"^venue-\d{4}-\d\d-\d\d-with-music\.dpvenue$")
        self.assertRegex(self._suggested_name(NO),
                         r"^venue-\d{4}-\d\d-\d\d\.dpvenue$")

    def test_cancel_at_the_question_writes_nothing(self):
        with mock.patch.object(QMessageBox, "question",
                               return_value=CANCEL), \
                mock.patch.object(ask, "save_file") as asked:
            main_venue_pack.VenuePackMixin._export_venue_pack(_host())
        asked.assert_not_called()

    def test_import_with_music_stages_and_offers_a_restart(self):
        dest = self._export(with_music=True)
        music = self.root / "venue_music"
        host = _host()
        with mock.patch.object(ask, "open_file",
                               return_value=str(dest)), \
                mock.patch.object(main_venue_pack, "ask_pack_parts",
                                  side_effect=lambda parent, names: list(names)), \
                mock.patch.object(QMessageBox, "question",
                                  return_value=YES), \
                mock.patch.object(ask, "pick_folder",
                                  return_value=str(music)), \
                mock.patch.object(main_venue_pack.QTimer, "singleShot",
                                  side_effect=lambda ms, fn: fn()):
            main_venue_pack.VenuePackMixin._import_venue_pack(host)
        self.assertTrue(vp.has_pending(self.state))
        host._offer_restart.assert_called_once()
        staged = json.loads((self.state / vp.STAGE_DIR / "autosave_playlist.json")
                            .read_text(encoding="utf-8"))
        self.assertTrue(Path(staged["rows"][0]).is_relative_to(music))
        # The live files stay as they are until the next start applies it.
        live = json.loads((self.state / "autosave_playlist.json").read_text("utf-8"))
        self.assertEqual(live, {"rows": [str(self.track)]})

    def test_titles_that_could_not_be_unpacked_are_reported(self):
        """Review 2026-12-22 (PC5): they were left out without a word."""
        real_stage = vp.stage_import

        def one_left_out(*args, **kw):
            pack = real_stage(*args, **kw)
            pack.skipped = ["/Users/dj/a: b.mp3"]
            return pack

        for stage, said in ((one_left_out, 1), (real_stage, 0)):
            with self.subTest(said=said), \
                    mock.patch.object(main_venue_pack.venue_pack, "stage_import", stage), \
                    mock.patch.object(ask, "warn") as warn:
                host, _, _ = self._import_parts(["autosave_playlist.json"])
                self.assertEqual(warn.call_count, said)
                host._offer_restart.assert_called_once()

    def _import_parts(self, parts):
        dest = self._export(with_music=True)
        host = _host()
        asked = []
        with mock.patch.object(ask, "open_file",
                               return_value=str(dest)), \
                mock.patch.object(main_venue_pack, "ask_pack_parts",
                                  side_effect=lambda p, n: asked.append(list(n)) or parts), \
                mock.patch.object(QMessageBox, "question",
                                  return_value=NO) as question, \
                mock.patch.object(main_venue_pack.QTimer, "singleShot",
                                  side_effect=lambda ms, fn: fn()):
            main_venue_pack.VenuePackMixin._import_venue_pack(host)
        return host, asked, question

    def test_only_the_chosen_parts_are_staged(self):
        host, asked, _ = self._import_parts(["cartwall.json"])
        self.assertEqual(asked, [["gui_settings.json", "autosave_playlist.json",
                                  "cartwall.json"]])
        self.assertEqual(sorted(p.name for p in (self.state / vp.STAGE_DIR).glob("*.json")),
                         ["cartwall.json"])
        host._offer_restart.assert_called_once()

    def test_settings_alone_do_not_ask_about_the_music(self):
        _, _, question = self._import_parts(["gui_settings.json"])
        question.assert_not_called()
        self.assertTrue(vp.has_pending(self.state))

    def test_decks_do_ask_about_the_music(self):
        _, _, question = self._import_parts(["autosave_playlist.json"])
        question.assert_called_once()

    def test_cancelling_the_choice_stages_nothing(self):
        host, _, question = self._import_parts(None)
        self.assertFalse(vp.has_pending(self.state))
        question.assert_not_called()
        host._offer_restart.assert_not_called()

    def test_a_pack_of_one_part_is_asked_about_too(self):
        """Review 2026-11-29: a dropped pack carrying one part was staged
        without a question; the restart offer came only after it."""
        real_read = vp.read_pack

        def cartwall_only(src):
            pack = real_read(src)
            for name in [n for n in pack.docs if n != "cartwall.json"]:
                del pack.docs[name]
            return pack

        with mock.patch.object(main_venue_pack.venue_pack, "read_pack",
                               side_effect=cartwall_only):
            host, asked, _ = self._import_parts(None)
        self.assertEqual(asked, [["cartwall.json"]])
        self.assertFalse(vp.has_pending(self.state))
        host._offer_restart.assert_not_called()

    def test_a_wrong_file_is_refused(self):
        bad = self.root / "bad.dpvenue"
        bad.write_text("nope")
        host = _host()
        with mock.patch.object(ask, "open_file",
                               return_value=str(bad)), \
                mock.patch.object(ask, "warn") as warn:
            main_venue_pack.VenuePackMixin._import_venue_pack(host)
        warn.assert_called_once()
        self.assertFalse(vp.has_pending(self.state))
        host._offer_restart.assert_not_called()


if __name__ == "__main__":
    unittest.main()
