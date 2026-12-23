"""📨 Guest requests, desk side: the inbox, the ⭐ wishlist, the badge and the window."""
import http.client
import json
import os
import types
import unittest
from pathlib import Path
from typing import Any, cast
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QEventLoop, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMainWindow, QTableWidget

from gui.decks.running_order import Row, RunningOrder
from planner.terms import dance_name
from player.dialogs import remote_dialog
from player.dialogs.guest_dialog import GuestDialog, guest_qr_url, inbox_row
from player.window import main_guest
from player.window.main_guest import GuestDesk, GuestMixin, path_id, song_id, song_label
from shared.remote.guest_page import GUEST_CODE_HEADER, GUEST_DEVICE_HEADER
from tests.qt_test_support import windows_fonts


def _entry(name, dance="LW", artist="Someone", other_genre="", tag_genre=""):
    return types.SimpleNamespace(path=Path(rf"F:\music\{name}.mp3"), title=name,
                                 tag_artist=artist, dance=dance, other_genre=other_genre,
                                 tag_genre=tag_genre)


class _Wishlist:
    """A wishlist table as far as the inbox uses it: skips a title it holds."""

    def __init__(self):
        self.entries = []

    def rowCount(self):
        return len(self.entries)

    def append_entry(self, entry):
        if entry not in self.entries:
            self.entries.append(entry)


class _Deck(QTableWidget):
    """The deck on air, as far as the guest desk reads and marks it."""

    def __init__(self):
        super().__init__()
        self.played_paths = set()
        self.row_meta = RunningOrder()
        self.current_play_row = -1
        self.wish_marks = set()

    def set_wish_marks(self, paths, _icon):
        self.wish_marks = paths


class _Window(GuestMixin, QMainWindow):
    def __init__(self, entries):
        super().__init__()
        self._settings = {"guest_port": 0}
        self.library = cast(Any, types.SimpleNamespace(
            lib=types.SimpleNamespace(entries=entries)))
        self.wishlist = _Wishlist()
        self.played = _Deck()
        self._deckset = cast(Any, types.SimpleNamespace(wishlists=[self.wishlist],
                                                        all_tables=[self.played]))
        self.span = None    # (rate, played, left) of the title on air
        self.left = None    # seconds until the title on air ends

    def _presenter_span(self):
        return self.span

    def _presenter_secs_left(self):
        return self.left

    def presenter_state(self):
        return "Slow Waltz", "Moon River", ("", "", False, 0.0), [], ("", "")

    def upcoming_songs(self, count):
        return [("Tango", "Hernando's Hideaway", Path(r"F:\music\Hernando's Hideaway.mp3")),
                ("Samba", "Senorita", Path(r"F:\music\Senorita.mp3"))][:count]


class GuestDeskTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.moon = _entry("Moon River")
        self.samba = _entry("Senorita", dance="SA")
        self.win = _Window([self.moon, self.samba])
        self.addCleanup(self.win.deleteLater)
        self.desk = self.win.guest_desk()
        self.addCleanup(self.win._guest_shutdown)

    def _start(self):
        real = main_guest.gs.GuestServer
        # Loopback only: binding every interface from a test run would raise
        # the Windows firewall prompt.
        local = lambda *a, **k: real(*a, **{**k, "host": "127.0.0.1"})  # noqa: E731
        with mock.patch.object(main_guest.gs, "GuestServer", side_effect=local):
            self.desk.set_running(True)
        self.assertIsNotNone(self.desk.server)

    def _server(self):
        srv = self.desk.server
        if srv is None:
            self.fail("the guest server is not running")
        return srv

    def _post(self, body, device=""):
        srv = self._server()
        conn = http.client.HTTPConnection("127.0.0.1", srv.port, timeout=5)
        headers = {GUEST_CODE_HEADER: srv.code, "Content-Type": "application/json"}
        if device:
            headers[GUEST_DEVICE_HEADER] = device
        conn.request("POST", "/api/request", body=json.dumps(body), headers=headers)
        status = conn.getresponse().status
        conn.close()
        return status

    def _wait_for_inbox(self, n):
        loop = QEventLoop()
        QTimer.singleShot(2000, loop.quit)
        self.desk.changed.connect(lambda: len(self.desk.inbox) >= n and loop.quit())
        if len(self.desk.inbox) < n:
            loop.exec()

    def test_the_same_file_keeps_its_id(self):
        self.assertEqual(song_id(self.moon), song_id(_entry("Moon River", dance="TG")))
        self.assertNotEqual(song_id(self.moon), song_id(self.samba))
        self.assertEqual(len(song_id(self.moon)), 10)

    def test_guests_get_the_library_and_what_is_playing(self):
        self._start()
        rows = json.loads(self._server().catalog_json())["songs"]
        self.assertIn([song_id(self.samba), "Senorita", "Someone", dance_name("SA", "SA")], rows)
        self.assertEqual(self._server().now(), {
            "dance": "Slow Waltz", "title": "Moon River",
            "next": [["Tango", "Hernando's Hideaway",
                      path_id(Path(r"F:\music\Hernando's Hideaway.mp3"))],
                     ["Samba", "Senorita", song_id(self.samba)]]})
        st = self.desk.status()
        self.assertTrue(st["running"])
        self.assertEqual(st["code"], self._server().code)

    def test_the_page_hears_when_the_title_ends(self):
        self.win.left = 42.0
        self._start()
        self.assertAlmostEqual(self._server().now_for("127.0.0.1")["left"], 42.0, delta=1)

    def test_a_scan_that_lands_later_reaches_the_guest_page(self):
        """Review 3.E: the catalogue was taken once, at server start. Switched
        on while the startup scan still ran, the page offered nothing until
        the server was switched off and on."""
        self.win.library.lib = None
        self._start()
        self.assertEqual(json.loads(self._server().catalog_json())["songs"], [])
        self.win.library.lib = types.SimpleNamespace(entries=[self.moon, self.samba])
        self.win._guest_library_changed()
        ids = [row[0] for row in json.loads(self._server().catalog_json())["songs"]]
        self.assertCountEqual(ids, [song_id(self.moon), song_id(self.samba)])

    def test_a_scan_without_a_guest_server_starts_nothing(self):
        self.win._guest_library_changed()
        self.assertIsNone(self.desk.server)

    def test_a_request_lands_in_the_inbox_and_counts_up(self):
        self._start()
        self.assertEqual(self._post({"song": song_id(self.moon)}), 204)
        self.assertEqual(self._post({"text": "Dancing Queen"}), 204)
        self._wait_for_inbox(2)
        self.assertEqual(self._post({"song": song_id(self.moon)}), 409,
                         "the same phone asked for the same title twice")
        self.assertEqual(self._post({"song": song_id(self.moon)}, "0123456789abcdef" * 2), 204)
        self.assertEqual(self._post({"text": "dancing queen"}), 204)
        loop = QEventLoop()
        QTimer.singleShot(2000, loop.quit)
        self.desk.changed.connect(
            lambda: sum(i["count"] for i in self.desk.inbox) >= 4 and loop.quit())
        if sum(i["count"] for i in self.desk.inbox) < 4:
            loop.exec()
        self.assertEqual([(i.get("entry"), i.get("text"), i["count"]) for i in self.desk.inbox],
                         [(self.moon, None, 2), (None, "Dancing Queen", 2)])
        self.app.processEvents()
        self.assertTrue(any(song_label(self.moon) in line for line in self.desk.log),
                        list(self.desk.log))

    def test_the_inbox_has_a_ceiling_and_keeps_what_came_first(self):
        """Every distinct wish is a row: a phone typing new words in a loop
        would grow the inbox (and the 📨 window's list) without end. Full, a
        new wish is turned away; what is there still counts up."""
        cap = main_guest.INBOX_MAX
        with mock.patch.object(main_guest, "show_toast"):
            for i in range(cap + 50):
                self.desk._on_arrived({"text": f"wish {i}"})
            self.desk._on_arrived({"text": "wish 0"})
        self.assertEqual(len(self.desk.inbox), cap)
        self.assertEqual(self.desk.inbox[0], {**self.desk.inbox[0], "text": "wish 0",
                                              "count": 2})
        self.assertEqual(self.desk.inbox[-1]["text"], f"wish {cap - 1}")

    def test_a_full_inbox_says_so_once_not_per_request(self):
        """A flood turned away must not become a flood in session.log."""
        cap = main_guest.INBOX_MAX
        with mock.patch.object(main_guest, "show_toast"), \
                self.assertLogs(main_guest.log, "WARNING") as said:
            for i in range(cap + 50):
                self.desk._on_arrived({"text": f"wish {i}"})
            self.desk.drop(self.desk.inbox[0])          # room again…
            for i in range(cap + 50, cap + 60):         # …and full again
                self.desk._on_arrived({"text": f"wish {i}"})
        self.assertEqual(len(said.output), 2, said.output)

    def test_taking_puts_the_title_on_the_wishlist(self):
        self.desk._catalog()
        self.desk._on_arrived({"song": song_id(self.moon)})
        self.desk._on_arrived({"text": "Something Latin"})
        self.assertTrue(self.desk.take(self.desk.inbox[0]))
        self.assertEqual(self.win.wishlist.entries, [self.moon])
        self.assertEqual([i.get("text") for i in self.desk.inbox], ["Something Latin"])
        self.assertFalse(self.desk.take(self.desk.inbox[0]))   # words: nothing to take
        self.desk.drop(self.desk.inbox[0])
        self.assertEqual(self.desk.inbox, [])

    def test_a_title_on_the_wishlist_already_is_not_added_twice(self):
        self.desk._catalog()
        self.win.wishlist.entries.append(self.moon)
        self.desk._on_arrived({"song": song_id(self.moon)})
        self.assertFalse(self.desk.take(self.desk.inbox[0]))
        self.assertEqual(self.win.wishlist.entries, [self.moon])
        self.assertEqual(self.desk.inbox, [])

    def test_the_catalog_names_only_the_dances_the_library_filter_has(self):
        """Background, fanfares, jingles and stray tag genres are no dance a
        guest can filter by; a social dance known only by its genre is."""
        self.win.library.lib.entries = [
            self.samba,
            _entry("Lounge", dance="", other_genre="Background"),
            _entry("Tusch", dance="", other_genre="Fanfare/Tusch"),
            _entry("Hit", dance="", tag_genre="Pop"),
            _entry("Fox", dance="", other_genre="Discofox")]
        dances = {title: dance for _id, title, _artist, dance in self.desk._catalog()}
        self.assertEqual(dances, {"Senorita": "Samba", "Lounge": "", "Tusch": "",
                                  "Hit": "", "Fox": "Discofox"})

    def test_an_arrival_is_told_to_the_guest_page_at_once(self):
        """Not at the next tick: the page reads "Your requests" right after."""
        self.desk._catalog()
        with mock.patch.object(self.desk, "_publish_now") as told:
            self.desk.arrived.emit({"song": song_id(self.moon), "guest": "g1"})
        told.assert_called_once()

    def test_unknown_titles_are_ignored(self):
        self.desk._catalog()
        self.desk._on_arrived({"song": "nothere"})
        self.assertEqual(self.desk.inbox, [])

    def test_the_badge_counts_what_waits_and_opens_the_window(self):
        self._start()
        badge = self.desk.badge
        if badge is None:
            self.fail("no badge")
        self.assertFalse(badge.isHidden())
        self.assertEqual(badge.text(), "")
        self.desk._on_arrived({"song": song_id(self.moon)})
        self.desk._on_arrived({"song": song_id(self.moon)})
        self.assertEqual(badge.text().strip(), "2")
        with mock.patch.object(self.win, "open_guest_window") as opened:
            badge.click()
        opened.assert_called_once_with()
        self.desk.set_running(False)
        self.assertFalse(badge.isHidden())       # requests still wait
        self.desk.drop(self.desk.inbox[0])
        self.assertTrue(badge.isHidden())

    @windows_fonts
    def test_the_badges_envelope_is_centred_and_the_pill_no_taller(self):
        """Owner's report, 2026-12-20: the 📨 sat low in its pill (the emoji
        is drawn small, on the text's baseline). The same emoji, cut to what
        it draws, is the pill's icon, which the button centres; a painted
        icon made the pill taller, which it must not be."""
        self._start()
        badge = self.desk.badge
        if badge is None:
            self.fail("no badge")
        self.assertFalse(badge.icon().isNull())
        plain = main_guest.QPushButton("📨")
        plain.setStyleSheet(badge.styleSheet())
        self.addCleanup(plain.deleteLater)
        shown = max(badge.sizeHint().height(), badge.minimumHeight())   # what a layout gives it
        self.assertEqual(shown, plain.sizeHint().height())
        self.assertLessEqual(badge.sizeHint().width(), plain.sizeHint().width())

    def test_clicking_the_badge_again_closes_the_open_window(self):
        """Marcel 2026-12-20: the badge opens the window and, while it is
        open, closes it again."""
        self._start()
        open_dlg = mock.Mock(**{"isVisible.return_value": True})
        self.desk.dialog = open_dlg
        self.addCleanup(setattr, self.desk, "dialog", None)
        with mock.patch.object(self.win, "open_guest_window") as opened:
            self.desk.badge.click()
        open_dlg.close.assert_called_once_with()
        opened.assert_not_called()
        self.desk.set_running(False)

    def test_a_new_request_flashes_the_badge_and_says_what_came(self):
        self._start()
        badge = self.desk.badge
        if badge is None:
            self.fail("no badge")
        calm = badge.styleSheet()
        with mock.patch.object(main_guest, "show_toast") as toast:
            self.desk._on_arrived({"song": song_id(self.moon)})
            self.desk._on_arrived({"text": "Dancing Queen"})
        self.assertEqual([c.args[1] for c in toast.call_args_list],
                         ["📨 Guest request: " + song_label(self.moon),
                          "📨 Guest wish: Dancing Queen"])
        self.assertTrue(self.desk.flash.isActive())
        self.desk.flash.timeout.emit()
        lit = badge.styleSheet()
        self.desk.flash.timeout.emit()
        self.assertNotEqual(lit, badge.styleSheet())
        self.win.open_guest_window()             # seen: the badge calms down
        self.assertFalse(self.desk.flash.isActive())
        self.assertEqual(badge.styleSheet(), calm)

    def test_a_flashing_badge_ends_with_its_window(self):
        """The desk had no parent: its flash timer outlived the window and
        restyled a deleted badge every tick, an exception in every later test
        of that process."""
        win = _Window([self.moon])
        desk = win.guest_desk()
        desk._sync_badge()
        with mock.patch.object(main_guest, "show_toast"):
            desk._on_arrived({"text": "Dancing Queen"})
        self.assertTrue(desk.flash.isActive())
        win.deleteLater()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        escaped = []
        with mock.patch("sys.excepthook", lambda *exc: escaped.append(exc[1])):
            QTest.qWait(main_guest.FLASH_MS * 3)
        self.assertEqual(escaped, [])

    def test_nothing_flashes_while_the_inbox_is_open(self):
        self._start()
        dlg = self.win.open_guest_window()
        self.addCleanup(dlg.close)
        with mock.patch.object(main_guest, "show_toast") as toast:
            self.desk._on_arrived({"song": song_id(self.moon)})
        toast.assert_not_called()
        self.assertFalse(self.desk.flash.isActive())

    def test_a_wish_is_shown_as_the_text_it_is(self):
        """R6: the toast label took a guest's '<b>' or '<img>' as markup."""
        self._start()
        self.desk._on_arrived({"text": '<b>big</b> <img src="x.png">'})
        lbl = getattr(self.win, "_toast_lbl")
        self.assertEqual(lbl.textFormat(), Qt.TextFormat.PlainText)
        self.assertIn('<b>big</b> <img src="x.png">', lbl.text())

    def test_stop_closes_the_server(self):
        self._start()
        srv = self._server()
        self.desk.set_running(False)
        self.assertIsNone(self.desk.server)
        self.assertFalse(srv.running)
        self.assertFalse(self.desk.status()["running"])

    def test_a_new_code_reaches_the_server(self):
        self._start()
        old = self._server().code
        self.desk.new_code()
        self.assertNotEqual(self._server().code, old)

    def test_reset_counts_reaches_the_server_and_the_log(self):
        self._start()
        srv = self._server()
        srv.set_title_cap(1)
        self.assertEqual(self._post({"song": song_id(self.moon)}), 204)
        self.assertEqual(self._post({"song": song_id(self.samba)}), 409)
        self.desk.reset_counts()
        self.assertEqual(self._post({"song": song_id(self.samba)}), 204)
        self.assertIn("count", self.desk.log[-1])

    def test_a_second_fetch_while_one_runs_starts_no_second_download(self):
        """Review 2026-11-29: the 📱 and the 📨 window both fetch through this
        desk, and two downloads wrote the same .part file."""
        import threading
        release, calls = threading.Event(), []

        def download(dest, progress=None):
            calls.append(dest)
            release.wait(5)
            return Path(dest) / "cloudflared.exe"
        done = []
        self.desk.fetch_done.connect(lambda path, error: done.append(path))
        with mock.patch.object(main_guest.tn, "download", side_effect=download):
            self.desk.fetch_cloudflared()
            self.desk.fetch_cloudflared()
            release.set()
            loop = QEventLoop()
            self.desk.fetch_done.connect(loop.quit)
            QTimer.singleShot(5000, loop.quit)
            loop.exec()
            self.app.processEvents()
            self.desk.fetch_cloudflared()     # done: a later fetch runs again
            QTimer.singleShot(5000, loop.quit)
            loop.exec()
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(done), 2)

    def test_a_download_failing_otherwise_still_reports_and_frees_the_fetch(self):
        """A cut-off response raises IncompleteRead, no OSError: the thread
        died with `fetching` left True, and no later ask fetched again."""
        done = []
        self.desk.fetch_done.connect(lambda path, error: done.append((path, error)))
        loop = QEventLoop()
        self.desk.fetch_done.connect(loop.quit)
        with mock.patch.object(main_guest.tn, "download",
                               side_effect=http.client.IncompleteRead(b"")):
            self.desk.fetch_cloudflared()
            QTimer.singleShot(5000, loop.quit)
            loop.exec()
        self.assertFalse(self.desk.fetching)
        self.assertEqual(len(done), 1)
        self.assertEqual(done[0][0], "")

    def test_a_failed_download_logs_its_traceback(self):
        """R8: an exception nobody expected is only found from its traceback."""
        loop = QEventLoop()
        self.desk.fetch_done.connect(loop.quit)
        with mock.patch.object(main_guest.tn, "download",
                               side_effect=http.client.IncompleteRead(b"")), \
                self.assertLogs(main_guest.log, "WARNING") as logs:
            self.desk.fetch_cloudflared()
            QTimer.singleShot(5000, loop.quit)
            loop.exec()
        self.assertIsNotNone(logs.records[-1].exc_info)

    def test_a_taken_port_is_reported_not_raised(self):
        self._start()
        self.win._settings["guest_port"] = self._server().port
        other = GuestDesk(self.win)
        real = main_guest.gs.GuestServer
        local = lambda *a, **k: real(*a, **{**k, "host": "127.0.0.1"})  # noqa: E731
        with mock.patch.object(main_guest.gs, "GuestServer", side_effect=local):
            other.set_running(True)
        self.assertIsNone(other.server)
        self.assertIn("⚠", other.log[-1])


class GuestMineTest(unittest.TestCase):
    """📨 "Your requests" on the guest page without the auto mode: what each
    guest asked for, and what the DJ did with it."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.moon = _entry("Moon River")
        self.samba = _entry("Senorita", dance="SA")
        self.tango = _entry("Hernando", dance="TG")
        self.win = _Window([self.moon, self.samba, self.tango])
        self.addCleanup(self.win.deleteLater)
        self.desk = self.win.guest_desk()
        self.desk._catalog()
        self.toast = mock.patch.object(main_guest, "show_toast")
        self.toast.start()
        self.addCleanup(self.toast.stop)

    def _ask(self, guest, song=None, text=""):
        req = {"guest": guest, "text": text}
        if song is not None:
            req["song"] = song_id(song)
        self.desk._on_arrived(req)

    def test_a_request_shows_on_its_guest_page_as_with_the_dj(self):
        self._ask("g1", self.moon)
        self._ask("g1", text="Dancing Queen")
        self.assertEqual(self.desk.wish_feedback(), {"g1": [
            {"title": "Moon River", "song": song_id(self.moon), "state": "inbox"},
            {"title": "Dancing Queen", "state": "inbox"}]})

    def test_a_title_two_guests_asked_for_shows_on_both_pages(self):
        self._ask("g1", self.moon)
        self._ask("g2", self.moon)
        told = self.desk.wish_feedback()
        self.assertEqual(told["g1"], [{"title": "Moon River", "song": song_id(self.moon), "state": "inbox"}])
        self.assertEqual(told["g2"], told["g1"])
        self.assertEqual(self.desk.inbox[0]["count"], 2)

    def test_taken_and_dropped_stay_on_the_page_with_what_happened(self):
        self._ask("g1", self.moon)
        self._ask("g1", self.samba)
        self.desk.take(self.desk.inbox[0])
        self.desk.drop(self.desk.inbox[0])
        self.assertEqual(self.desk.inbox, [])
        self.assertEqual(self.desk.wish_feedback(), {"g1": [
            {"title": "Moon River", "song": song_id(self.moon), "state": "taken"},
            {"title": "Senorita", "song": song_id(self.samba), "state": "dropped"}]})

    def test_a_title_played_tonight_reads_played(self):
        self._ask("g1", self.moon)
        self.desk.take(self.desk.inbox[0])
        self.win.played.played_paths.add(str(self.moon.path))
        self.assertEqual(self.desk.wish_feedback(),
                         {"g1": [{"title": "Moon River", "song": song_id(self.moon), "state": "played"}]})

    def _in_list(self, *rows, playing=-1):
        """The deck holds `rows` ((entry, round) or None for a header), the
        row `playing` on air."""
        self.win.played.row_meta = RunningOrder(
            [None if r is None else Row(entry=r[0], round_name=r[1]) for r in rows])
        self.win.played.current_play_row = playing

    def test_a_taken_title_put_into_a_playing_list_reads_scheduled_and_where(self):
        """Marcel 2026-12-20: on the wishlist is not yet planned; once the DJ
        puts it into the list, the guest sees that, where and how soon."""
        self._ask("g1", self.moon)
        self.desk.take(self.desk.inbox[0])
        self._in_list(None, (self.samba, "Round 1"), None, (self.moon, "Round 2"), playing=1)
        self.assertEqual(self.desk.wish_feedback(), {"g1": [
            {"title": "Moon River", "song": song_id(self.moon), "state": "scheduled",
             "in": 1, "where": "Round 2"}]})

    def test_a_scheduled_title_in_a_list_not_playing_counts_from_its_start(self):
        """Owner's request, 2026-12-20: with the list only loaded, nothing on
        air yet, the guest still learns how soon: the titles before it."""
        self._ask("g1", self.moon)
        self.desk.take(self.desk.inbox[0])
        self._in_list(None, (self.samba, "Round 1"), None, (self.moon, "Final"))
        self.assertEqual(self.desk.wish_feedback(), {"g1": [
            {"title": "Moon River", "song": song_id(self.moon), "state": "scheduled",
             "in": 1, "where": "Final"}]})

    def test_first_in_a_list_not_playing_is_up_next(self):
        self._ask("g1", self.moon)
        self.desk.take(self.desk.inbox[0])
        self._in_list((self.moon, "Final"))
        self.assertEqual(self.desk.wish_feedback()["g1"][0]["in"], 0)

    def _lengths(self, secs, limit=0):
        """Each title `secs` long; the list plays `limit` seconds of each."""
        for e in (self.moon, self.samba, self.tango):
            e.duration = secs
        self.win.played.short_secs_cb = lambda dance, rnd="": limit

    def test_a_scheduled_title_says_about_how_many_minutes(self):
        """Owner's request, 2026-12-20: beside "in about N songs", a time:
        what is left of the title on air plus each title between."""
        self._ask("g1", self.moon)
        self.desk.take(self.desk.inbox[0])
        self._lengths(200, limit=90)
        self.win.span = (1.0, 30.0, 60.0)
        self._in_list((self.samba, "R1"), (self.tango, "R1"), (self.moon, "R1"), playing=0)
        said = self.desk.wish_feedback()["g1"][0]
        self.assertEqual((said["in"], said["min"]), (2, 2))    # 60 s + 90 s

    def test_with_nothing_on_air_the_minutes_count_from_the_start(self):
        self._ask("g1", self.moon)
        self.desk.take(self.desk.inbox[0])
        self._lengths(150)
        self._in_list((self.samba, "R1"), (self.tango, "R1"), (self.moon, "R1"))
        self.assertEqual(self.desk.wish_feedback()["g1"][0]["min"], 5)

    def test_a_title_of_unknown_length_between_leaves_the_minutes_out(self):
        self._ask("g1", self.moon)
        self.desk.take(self.desk.inbox[0])
        self._lengths(0)
        self._in_list((self.samba, "R1"), (self.moon, "R1"))
        self.assertNotIn("min", self.desk.wish_feedback()["g1"][0])

    def test_up_next_has_no_minutes(self):
        self._ask("g1", self.moon)
        self.desk.take(self.desk.inbox[0])
        self._lengths(150)
        self._in_list((self.moon, "R1"))
        self.assertNotIn("min", self.desk.wish_feedback()["g1"][0])

    def test_a_scheduled_title_on_air_reads_playing(self):
        self._ask("g1", self.moon)
        self.desk.take(self.desk.inbox[0])
        self._in_list((self.moon, "Round 1"), playing=0)
        self.assertEqual(self.desk.wish_feedback()["g1"][0]["state"], "playing")

    def test_asked_titles_are_known_to_the_presenter_until_turned_down(self):
        """Owner's request, 2026-12-20: the presenter marks a coming title a
        guest asked for; a title the DJ turned down is no request any more."""
        self._ask("g1", self.moon)
        self._ask("g2", self.samba)
        self._ask("g2", text="Dancing Queen")
        self.desk.take(self.desk.inbox[0])
        self.assertEqual(self.desk.asked_paths(), {str(self.moon.path), str(self.samba.path)})
        self.desk.drop(self.desk.inbox[0])
        self.assertEqual(self.desk.asked_paths(), {str(self.moon.path)})

    def test_a_new_code_and_reset_counts_forget_what_was_answered(self):
        for reset in (self.desk.new_code, self.desk.reset_counts):
            self._ask("g1", self.moon)
            self._ask("g1", self.samba)
            self.desk.drop(self.desk.inbox[0])
            reset()
            # What still waits stays in the inbox and on the page.
            self.assertEqual(self.desk.wish_feedback(),
                             {"g1": [{"title": "Senorita", "song": song_id(self.samba), "state": "inbox"}]})
            self.desk.drop(self.desk.inbox[0])
            reset()

    def test_nobody_asked_is_nothing_to_tell(self):
        self.desk._on_arrived({"song": song_id(self.moon)})
        self.assertEqual(self.desk.wish_feedback(), {})

    def test_a_dismiss_reason_reaches_the_guest(self):
        self._ask("g1", self.moon)
        self.desk.drop(self.desk.inbox[0], "played")
        self.assertEqual(self.desk.wish_feedback(), {"g1": [
            {"title": "Moon River", "song": song_id(self.moon), "state": "dropped", "reason": "played"}]})

    def test_a_reason_in_words_is_cleaned_and_passed_on(self):
        self._ask("g1", text="Dancing Queen")
        self.desk.drop(self.desk.inbox[0], "other", "  Too  fast\nfor   now " + "x" * 300)
        said = self.desk.wish_feedback()["g1"][0]
        self.assertEqual(said["reason"], "other")
        self.assertTrue(said["note"].startswith("Too fast for now x"))
        self.assertLessEqual(len(said["note"]), 120)

    def test_other_without_words_is_no_reason(self):
        self._ask("g1", self.moon)
        self.desk.drop(self.desk.inbox[0], "other", "   ")
        self.assertEqual(self.desk.wish_feedback(), {"g1": [
            {"title": "Moon River", "song": song_id(self.moon), "state": "dropped"}]})


class GuestWithdrawTest(unittest.TestCase):
    """Owner's request, 2026-12-19: a guest takes back a request that still
    sits with the DJ."""

    setUpClass = GuestMineTest.__dict__["setUpClass"]
    setUp = GuestMineTest.setUp
    _ask = GuestMineTest._ask

    def _back(self, guest, song=None, text=""):
        req = {"guest": guest, "text": text}
        if song is not None:
            req["song"] = song_id(song)
        self.desk._on_withdrawn(req)

    def test_a_guest_takes_back_a_title_in_the_inbox(self):
        self.desk.server = mock.Mock()
        self.addCleanup(setattr, self.desk, "server", None)
        self._ask("g1", self.moon)
        self._back("g1", self.moon)
        self.assertEqual((self.desk.inbox, self.desk.wish_feedback()), ([], {}))
        self.desk.server.release.assert_called_once_with("g1", song_id(self.moon))
        self.assertIn("↩", self.desk.log[-1])

    def test_a_written_wish_is_taken_back_by_its_words(self):
        self._ask("g1", text="Dancing Queen")
        self._back("g1", text="dancing queen")
        self.assertEqual(self.desk.inbox, [])

    def test_a_title_two_guests_asked_for_stays_for_the_other(self):
        self._ask("g1", self.moon)
        self._ask("g2", self.moon)
        self._back("g1", self.moon)
        self.assertEqual([(i["guests"], i["count"]) for i in self.desk.inbox], [(["g2"], 1)])

    def test_another_guests_or_an_answered_title_stays(self):
        self._ask("g1", self.moon)
        self._ask("g1", self.samba)
        self.desk.take(self.desk.inbox[1])
        self._back("g2", self.moon)
        self._back("g1", self.samba)
        self.assertEqual([i["entry"] for i in self.desk.inbox], [self.moon])
        self.assertEqual([i["state"] for i in self.desk.answered], ["taken"])


class GuestDialogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.moon = _entry("Moon River")
        self.win = _Window([self.moon])
        self.addCleanup(self.win.deleteLater)
        self.desk = self.win.guest_desk()
        self.desk._catalog()
        self.dlg = GuestDialog(self.desk)
        self.addCleanup(self.dlg.deleteLater)

    def test_a_requested_title_reads_dance_artist_and_title(self):
        """Marcel: "show me for find title in the inbox more information artist
        and title and dance" — the guest picked it by all three."""
        self.assertEqual(song_label(self.moon), f"{dance_name('LW')} — Someone – Moon River")
        self.assertEqual(song_label(_entry("Moon River", artist="")),
                         f"{dance_name('LW')} — Moon River")

    def test_the_qr_code_holds_the_event_code(self):
        self.assertEqual(guest_qr_url("http://192.168.1.20:8766", "ABC234"),
                         "http://192.168.1.20:8766/#e=ABC234")

    @windows_fonts
    def test_the_event_code_stays_whole_beside_its_buttons(self):
        """Marcel: "the event code for the guest request screen is not completly
        visible" — opened closed, the window was sized for "—"; Start brought a
        code the two buttons beside it then cut off."""
        self.dlg.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        self.dlg.show()
        QApplication.processEvents()
        widest = {**self.desk.status(), "running": True, "code": "W" * 6}
        with mock.patch.object(self.desk, "status", return_value=widest):
            self.dlg.refresh()
        QApplication.processEvents()
        self.assertGreaterEqual(self.dlg.code.width(), self.dlg.code.sizeHint().width())

    def test_rows_read_when_what_and_how_often(self):
        self.desk._on_arrived({"song": song_id(self.moon)})
        self.desk._on_arrived({"song": song_id(self.moon)})
        self.desk._on_arrived({"text": "Dancing Queen"})
        items = self.desk.inbox
        self.assertEqual(inbox_row(items[0]), f"{items[0]['at']}  {song_label(self.moon)}  ×2")
        self.assertEqual(inbox_row(items[1]), f"{items[1]['at']}  💬 Dancing Queen")
        self.assertEqual(self.dlg.inbox.count(), 2)

    def test_a_row_names_the_guests_who_gave_a_name(self):
        """Owner's request, 2026-12-20: the name a guest gave goes with the
        request; the same name twice is named once."""
        self.desk._on_arrived({"song": song_id(self.moon), "guest": "a", "name": "Anna"})
        self.desk._on_arrived({"song": song_id(self.moon), "guest": "b", "name": "Tom"})
        self.desk._on_arrived({"song": song_id(self.moon), "guest": "c", "name": "anna"})
        self.desk._on_arrived({"text": "Dancing Queen", "guest": "d"})
        items = self.desk.inbox
        self.assertEqual(inbox_row(items[0]),
                         f"{items[0]['at']}  {song_label(self.moon)}  ×3  👤 Anna, Tom")
        self.assertEqual(inbox_row(items[1]), f"{items[1]['at']}  💬 Dancing Queen")

    def test_only_titles_go_to_the_wishlist(self):
        self.desk._on_arrived({"song": song_id(self.moon)})
        self.desk._on_arrived({"text": "Dancing Queen"})
        self.dlg.inbox.setCurrentRow(1)
        self.assertFalse(self.dlg.take_btn.isEnabled())
        self.assertTrue(self.dlg.drop_btn.isEnabled())
        self.dlg.inbox.setCurrentRow(0)
        self.assertTrue(self.dlg.take_btn.isEnabled())
        self.dlg.take_btn.click()
        self.assertEqual(self.win.wishlist.entries, [self.moon])
        self.assertEqual(self.dlg.inbox.count(), 1)
        self.dlg.inbox.setCurrentRow(0)
        self._dismiss("No reason")
        self.assertEqual(self.dlg.inbox.count(), 0)
        self.assertFalse(self.dlg.drop_btn.isEnabled())

    def _dismiss(self, text, while_open=lambda: None):
        menu = self.dlg.drop_btn.menu()
        menu.aboutToShow.emit()   # as a click on the button opens it
        while_open()
        next(a for a in menu.actions() if a.text() == text).trigger()

    def test_dismiss_offers_the_reasons_a_guest_is_told(self):
        texts = [a.text() for a in self.dlg.drop_btn.menu().actions() if a.text()]
        self.assertEqual(texts, ["Not suitable for this event", "Wrong dance or tempo for now",
                                 "Already played tonight", "Not in the library", "Other…",
                                 "No reason"])

    def test_a_picked_reason_goes_with_the_dismissed_request(self):
        self.desk._on_arrived({"song": song_id(self.moon), "guest": "g1"})
        self.dlg.inbox.setCurrentRow(0)
        self._dismiss("Already played tonight")
        self.assertEqual(self.desk.answered[0]["reason"], "played")

    def test_other_asks_for_the_words(self):
        self.desk._on_arrived({"song": song_id(self.moon), "guest": "g1"})
        self.dlg.inbox.setCurrentRow(0)
        with mock.patch("player.dialogs.guest_dialog.QInputDialog.getText",
                        return_value=("Ask me after the break", True)):
            self._dismiss("Other…")
        self.assertEqual((self.desk.answered[0]["reason"], self.desk.answered[0]["note"]),
                         ("other", "Ask me after the break"))

    def _three_wishes(self) -> list:
        for n, text in enumerate(("first", "second", "third"), start=1):
            self.desk._on_arrived({"text": text, "guest": f"g{n}"})
        self.assertEqual(len(self.desk.inbox), 3)
        return list(self.desk.inbox)

    def test_a_request_withdrawn_while_a_reason_is_typed_costs_no_other_guest(self):
        first, second, third = self._three_wishes()
        self.dlg.inbox.setCurrentRow(1)

        def typing(*_a):
            self.desk._on_withdrawn({"text": "first", "guest": "g1"})
            return "Ask me after the break", True

        with mock.patch("player.dialogs.guest_dialog.QInputDialog.getText", typing):
            self._dismiss("Other…")
        self.assertEqual(self.desk.inbox, [third])
        self.assertEqual(second.get("note"), "Ask me after the break")

    def test_the_request_itself_withdrawn_while_typing_dismisses_nothing(self):
        first, second, third = self._three_wishes()
        self.dlg.inbox.setCurrentRow(1)

        def typing(*_a):
            self.desk._on_withdrawn({"text": "second", "guest": "g2"})
            return "Ask me after the break", True

        with mock.patch("player.dialogs.guest_dialog.QInputDialog.getText", typing):
            self._dismiss("Other…")
        self.assertEqual(self.desk.inbox, [first, third])

    def test_a_request_withdrawn_under_the_open_menu_costs_no_other_guest(self):
        """Followup F15: the reason went to the request that moved up."""
        for reason in ("Already played tonight", "Other…"):
            with self.subTest(reason), mock.patch(
                    "player.dialogs.guest_dialog.QInputDialog.getText",
                    return_value=("Ask me after the break", True)):
                self.desk.inbox.clear()
                self.dlg.refresh()
                first, _second, third = self._three_wishes()
                self.dlg.inbox.setCurrentRow(1)
                self._dismiss(reason, lambda: self.desk._on_withdrawn(
                    {"text": "second", "guest": "g2"}))
                self.assertEqual(self.desk.inbox, [first, third])

    def test_the_selection_stays_on_its_request_when_one_above_goes(self):
        self._three_wishes()
        self.dlg.inbox.setCurrentRow(1)
        self.desk._on_withdrawn({"text": "first", "guest": "g1"})
        self.assertIn("second", self.dlg.inbox.currentItem().text())

    def test_other_cancelled_keeps_the_request(self):
        self.desk._on_arrived({"song": song_id(self.moon), "guest": "g1"})
        self.dlg.inbox.setCurrentRow(0)
        with mock.patch("player.dialogs.guest_dialog.QInputDialog.getText",
                        return_value=("", False)):
            self._dismiss("Other…")
        self.assertEqual(len(self.desk.inbox), 1)

    def test_the_reset_button_resets_the_counts(self):
        with mock.patch.object(self.desk, "reset_counts") as reset:
            dlg = GuestDialog(self.desk)
            self.addCleanup(dlg.deleteLater)
            dlg.reset_btn.setEnabled(True)   # as while requests are open
            dlg.reset_btn.click()
        reset.assert_called_once()

    def test_closed_shows_no_code(self):
        self.assertFalse(self.dlg.new_code_btn.isEnabled())
        self.assertFalse(self.dlg.reset_btn.isEnabled())
        self.assertIn("—", self.dlg.code.text())


class _FakeTunnel:
    """A Tunnel without cloudflared: the test plays its address and its end."""

    def __init__(self, binary, port, on_url, on_line=None, on_exit=None):
        self.port = port
        self.on_url = on_url
        self.on_exit = on_exit
        self.stopped = False

    def start(self):
        pass

    def stop(self):
        self.stopped = True


class GuestTunnelTest(unittest.TestCase):
    """🌐 Tunnel mode: the public address first, gone again when cloudflared ends."""

    URL = "https://moon-river-tango-waltz.trycloudflare.com"

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.moon = _entry("Moon River")
        self.win = _Window([self.moon])
        self.addCleanup(self.win.deleteLater)
        self.desk = self.win.guest_desk()
        self.addCleanup(self.win._guest_shutdown)
        self.tunnels = []

        def make(*a, **k):
            t = _FakeTunnel(*a, **k)
            self.tunnels.append(t)
            return t
        real = main_guest.gs.GuestServer
        local = lambda *a, **k: real(*a, **{**k, "host": "127.0.0.1"})  # noqa: E731
        for patch in (mock.patch.object(main_guest.gs, "GuestServer", side_effect=local),
                      mock.patch.object(main_guest.tn, "Tunnel", side_effect=make),
                      mock.patch.object(main_guest.tn, "find_cloudflared",
                                        return_value=Path("cloudflared.exe"))):
            patch.start()
            self.addCleanup(patch.stop)
        saving = mock.patch.object(main_guest, "save_settings")
        self.saved = saving.start()
        self.addCleanup(saving.stop)

    def _open_in_tunnel_mode(self):
        self.win._settings["guest_mode"] = "tunnel"
        self.desk.set_running(True)
        self.assertEqual(len(self.tunnels), 1)
        return self.tunnels[0]

    def test_wifi_mode_starts_no_tunnel(self):
        self.desk.set_running(True)
        self.assertEqual(self.tunnels, [])
        self.assertEqual(self.desk.status()["mode"], "wifi")

    def test_a_saved_relay_mode_falls_back_to_wifi(self):
        """Marcel: "remove that option. so only give wifi or cloudflare tunnel"
        — a setting saved by an older version still opens, on the Wi-Fi."""
        self.win._settings["guest_mode"] = "relay"
        self.desk.set_running(True)
        self.assertEqual(self.tunnels, [])
        self.assertEqual(self.desk.status()["mode"], "wifi")
        dlg = GuestDialog(self.desk)
        self.addCleanup(dlg.deleteLater)
        self.assertEqual([dlg.mode.itemData(i) for i in range(dlg.mode.count())],
                         ["wifi", "tunnel"])

    def test_the_public_address_comes_first(self):
        t = self._open_in_tunnel_mode()
        self.assertEqual(t.port, self.desk.status()["port"])
        self.assertTrue(self.desk.status()["waiting"])
        self.assertEqual(self.desk.server.tunnel_host, "")
        t.on_url(self.URL)
        self.assertEqual(self.desk.server.tunnel_host,
                         "moon-river-tango-waltz.trycloudflare.com")
        st = self.desk.status()
        self.assertFalse(st["waiting"])
        self.assertEqual(st["public"], self.URL)
        self.assertEqual(st["urls"][0], self.URL)
        self.assertIn(self.URL, self.desk.log[-1])

    def test_an_ended_tunnel_takes_its_address_along(self):
        t = self._open_in_tunnel_mode()
        t.on_url(self.URL)
        t.on_exit(1)
        self.assertEqual(self.desk.server.tunnel_host, "")
        st = self.desk.status()
        self.assertTrue(st["running"])          # the Wi-Fi way stays open
        self.assertEqual(st["public"], "")
        self.assertNotIn(self.URL, st["urls"])
        self.assertIn("⚠", self.desk.log[-1])

    def test_a_stopped_tunnel_is_not_heard_any_more(self):
        t = self._open_in_tunnel_mode()
        self.desk.set_running(False)
        self.assertTrue(t.stopped)
        t.on_url(self.URL)
        t.on_exit(1)
        self.assertEqual(self.desk.public_url, "")
        self.assertNotIn("⚠", self.desk.log[-1])

    def test_no_cloudflared_leaves_the_wifi_way_open(self):
        self.win._settings["guest_mode"] = "tunnel"
        with mock.patch.object(main_guest.tn, "find_cloudflared", return_value=None):
            self.desk.set_running(True)
        self.assertTrue(self.desk.status()["running"])
        self.assertEqual(self.tunnels, [])
        self.assertIn("cloudflared", self.desk.log[-1])

    def test_a_tunnel_that_cannot_start_is_reported(self):
        self.win._settings["guest_mode"] = "tunnel"
        with mock.patch.object(_FakeTunnel, "start", side_effect=OSError("access denied")):
            self.desk.set_running(True)
        self.assertIsNone(self.desk.tunnel)
        self.assertIn("access denied", self.desk.log[-1])

    def test_a_new_mode_is_saved_and_restarts_the_server(self):
        self.desk.set_running(True)
        before = self.desk.server
        self.desk.set_mode("tunnel")
        self.assertEqual(self.win._settings["guest_mode"], "tunnel")
        self.saved.assert_called_once_with(self.win._settings)
        self.assertIsNotNone(self.desk.server)
        self.assertIsNot(self.desk.server, before)
        self.assertEqual(len(self.tunnels), 1)
        self.desk.set_mode("bogus")
        self.assertEqual(self.desk.mode(), "tunnel")

    def test_the_window_picks_the_mode_and_shows_the_public_address(self):
        dlg = GuestDialog(self.desk)
        self.addCleanup(dlg.deleteLater)
        self.assertEqual(dlg.mode.currentData(), "wifi")
        dlg.mode.setCurrentIndex(dlg.mode.findData("tunnel"))
        self.assertEqual(self.win._settings["guest_mode"], "tunnel")
        self.assertIn("mobile data", dlg.hint.text())
        dlg.toggle_btn.click()
        self.assertIn("Cloudflare", dlg.status.text())
        self.tunnels[0].on_url(self.URL)
        self.assertEqual(dlg.addr.currentText(), self.URL)
        self.assertNotIn("Cloudflare", dlg.status.text())

    def test_no_code_while_the_tunnel_connects(self):
        """Marcel: "if i switch the connection method with the server running the
        qr code is lazily replaced, it should show that we are reconnecting so
        the user doesn't copy a wrong qr code"."""
        self.win._settings["guest_mode"] = "tunnel"
        dlg = GuestDialog(self.desk)
        self.addCleanup(dlg.deleteLater)
        dlg.toggle_btn.click()
        self.assertTrue(dlg.qr.pixmap().isNull())
        self.assertIn("Connecting", dlg.qr.text())
        self.tunnels[0].on_url(self.URL)
        self.assertFalse(dlg.qr.pixmap().isNull())
        self.assertIn(self.URL, dlg.link.text())

    def test_switching_the_way_hides_the_old_code_at_once(self):
        dlg = GuestDialog(self.desk)
        self.addCleanup(dlg.deleteLater)
        dlg.toggle_btn.click()
        self.assertFalse(dlg.qr.pixmap().isNull())
        dlg.mode.setCurrentIndex(dlg.mode.findData("tunnel"))
        self.assertTrue(dlg.qr.pixmap().isNull())
        self.assertIn("Connecting", dlg.qr.text())

    def _toggle_without_cloudflared(self, answer):
        self.win._settings["guest_mode"] = "tunnel"
        dlg = GuestDialog(self.desk)
        self.addCleanup(dlg.deleteLater)
        box = remote_dialog.QMessageBox
        with mock.patch.object(main_guest.tn, "find_cloudflared", return_value=None), \
                mock.patch.object(box, "question", return_value=answer) as asked, \
                mock.patch.object(box, "information") as told, \
                mock.patch.object(box, "warning") as warned:
            dlg.toggle_btn.click()
        asked.assert_called_once()
        return told, warned

    def test_without_cloudflared_no_says_where_to_put_it(self):
        told, _warned = self._toggle_without_cloudflared(remote_dialog.QMessageBox.StandardButton.No)
        told.assert_called_once()
        self.assertIn(remote_dialog.CLOUDFLARED_PAGE, told.call_args.args[2])
        self.assertIsNone(self.desk.server)

    def test_without_cloudflared_yes_downloads_then_opens(self):
        fetch = lambda: self.desk.fetch_done.emit(r"C:\data\cloudflared.exe", "")  # noqa: E731
        with mock.patch.object(self.desk, "fetch_cloudflared", side_effect=fetch):
            self._toggle_without_cloudflared(remote_dialog.QMessageBox.StandardButton.Yes)
        self.assertIsNotNone(self.desk.server)

    def test_a_failed_download_is_shown(self):
        fetch = lambda: self.desk.fetch_done.emit("", "connection reset")  # noqa: E731
        box = remote_dialog.QMessageBox
        texts, by_hand = [], remote_dialog._install_by_hand
        with mock.patch.object(self.desk, "fetch_cloudflared", side_effect=fetch),                 mock.patch.object(remote_dialog, "_install_by_hand",
                                  side_effect=lambda e: texts.append(by_hand(e)) or texts[-1]),                 mock.patch.object(box, "exec") as shown:
            self._toggle_without_cloudflared(box.StandardButton.Yes)
        shown.assert_called_once()
        self.assertIn("connection reset", texts[0])
        self.assertIn(remote_dialog.CLOUDFLARED_PAGE, texts[0])
        self.assertIsNone(self.desk.server)


class _FakePresenter:
    """The presenter screen as far as the guests use it: the code it shows."""

    def __init__(self):
        self.shown = []

    def set_guest_qr(self, modules):
        self.shown.append(modules)


class GuestPresenterQrTest(unittest.TestCase):
    """🖥 The code on the presenter screen, for as long as guests can ask."""

    URL = GuestTunnelTest.URL
    # Set by GuestTunnelTest.setUp, borrowed for its patches.
    win: Any
    desk: GuestDesk
    tunnels: list
    saved: Any

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        GuestTunnelTest.setUp(cast(Any, self))
        self.screen = _FakePresenter()
        cast(Any, self.win).presenter = self.screen

    def _code(self):
        srv = self.desk.server
        return srv.code if srv is not None else ""

    def test_closed_shows_no_code(self):
        self.assertEqual(self.desk._presenter_link(), "")

    def test_open_shows_the_page_with_its_event_code(self):
        self.desk.set_running(True)
        link = self.desk._presenter_link()
        self.assertEqual(link, guest_qr_url(self.desk.status()["urls"][0], self._code()))
        self.assertIsNotNone(self.screen.shown[-1])
        self.desk.new_code()
        self.assertTrue(self.desk._presenter_link().endswith(self._code()))
        self.desk.set_running(False)
        self.assertIsNone(self.screen.shown[-1])

    def test_no_code_on_the_screen_while_connecting(self):
        self.win._settings["guest_mode"] = "tunnel"
        self.desk.set_running(True)
        self.assertEqual(self.desk._presenter_link(), "")
        self.assertIsNone(self.screen.shown[-1])
        self.tunnels[0].on_url(self.URL)
        self.assertEqual(self.desk._presenter_link(), guest_qr_url(self.URL, self._code()))
        self.assertIsNotNone(self.screen.shown[-1])

    def test_the_public_address_takes_over_when_it_arrives(self):
        self.win._settings["guest_mode"] = "tunnel"
        self.desk.set_running(True)
        self.desk.pick_address(self.desk.status()["urls"][0])   # a LAN one, picked before
        self.tunnels[0].on_url(self.URL)
        self.assertEqual(self.desk._presenter_link(), guest_qr_url(self.URL, self._code()))

    def test_the_address_picked_in_the_window_is_the_one_shown(self):
        self.desk.set_running(True)
        dlg = GuestDialog(self.desk)
        self.addCleanup(dlg.deleteLater)
        dlg.addr.addItem("http://10.0.0.7:8766")
        dlg.addr.setCurrentIndex(dlg.addr.count() - 1)
        self.desk.status = lambda: {**GuestDesk.status(self.desk),
                                    "urls": ["http://192.168.1.20:8766", "http://10.0.0.7:8766"]}
        dlg._show_code()
        self.assertEqual(self.desk._presenter_link(),
                         guest_qr_url("http://10.0.0.7:8766", self._code()))

    def test_the_window_switches_it_off_and_on(self):
        self.desk.set_running(True)
        dlg = GuestDialog(self.desk)
        self.addCleanup(dlg.deleteLater)
        self.assertTrue(dlg.on_presenter.isChecked())
        dlg.on_presenter.click()
        self.assertFalse(self.win._settings["guest_qr_presenter"])
        self.assertEqual(self.desk._presenter_link(), "")
        self.assertIsNone(self.screen.shown[-1])
        self.saved.assert_called()
        dlg.on_presenter.click()
        self.assertIsNotNone(self.screen.shown[-1])

    def test_no_presenter_screen_is_no_trouble(self):
        cast(Any, self.win).presenter = None
        self.desk.set_running(True)
        self.desk.sync_presenter()


if __name__ == "__main__":
    unittest.main()
