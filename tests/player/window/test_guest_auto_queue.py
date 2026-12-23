#!/usr/bin/env python3
"""📨 Auto mode: a title a guest asks for goes into the party list by itself.

Run:  py -m pytest tests/player/window/test_guest_auto_queue.py -q

Marcel, 2026-12-17: with the 📨 window's auto mode on, a library title a guest
asks for replaces a planned title of its dance in the party list on the 🤸
panel, one ↶ Undo step, and the guest hears where it is. What does not fit
(free text, a dance without a round) stays in the inbox as before. Where
exactly a wish goes is planner/playlist/guest_queue.py's, tested in
tests/planner/playlist/test_guest_queue.py; here the desk around it.

A real MainWindow on screen offscreen, as the panel is the window's.
"""

import os
import tempfile
import unittest
import wave
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_gauto_"))

from PySide6.QtWidgets import QApplication

from planner.models import MusicEntry
from planner.music.library import MusicLibrary
from player.window.main_guest import TITLES_PER_GUEST, song_id
from tests.qt_test_support import reap_widget, stub_window_startup

ROUNDS = ("LW TG QS", "SA CC JI", "LW TG QS", "SA CC JI")
GUEST = "192.168.1.20"


class GuestAutoQueueTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings

        cls.qs_dir = tempfile.mkdtemp(prefix="dp_gauto_qs_")
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat,
                          QSettings.Scope.UserScope, cls.qs_dir)
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)
        cls.dir = Path(tempfile.mkdtemp(prefix="dp_gauto_music_"))

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, self.win)
        self.lib = MusicLibrary()
        self.win.library.lib = self.lib
        self.win.show()
        self.app.processEvents()
        self.planned = [self.song(code, f"planned {i}")
                        for i, code in enumerate(" ".join(ROUNDS).split())]
        self.party = self.win._deckset.warmup_table
        self.party.load_warmup(list(self.planned), "Party", "", "", False,
                               self.win._play_on_desk, None)
        self.app.processEvents()
        self.desk = self.win.guest_desk()
        self.desk.set_auto(True)

    def song(self, dance: str, title: str) -> MusicEntry:
        e = MusicEntry(path=self.dir / f"{title}.mp3", title=title, dance=dance,
                       duration=180)
        self.lib.entries.append(e)
        return e

    def ask(self, entry, guest: str = GUEST):
        self.desk._catalog()          # the server's catalogue, as on start
        self.desk._on_arrived({"song": song_id(entry), "guest": guest})
        self.app.processEvents()      # the slot repaint runs deferred

    def titles(self) -> list[str]:
        return [m.entry.title for _r, m in self.party.row_meta.numbered()]

    # ===== Acceptance criteria =====

    def test_a_requested_title_replaces_a_planned_one_of_its_dance(self):
        self.ask(self.song("TG", "wished tango"))
        titles = self.titles()
        self.assertEqual(titles[1], "wished tango")
        self.assertEqual(len(titles), len(self.planned) + 1)
        self.assertEqual(titles[-1], "planned 1")    # the tango it replaced: at the end
        self.assertEqual(self.desk.inbox, [])

    def cue_first_title(self):
        """The first title in the player and held, as before ▶ at an event.
        A real file of its own: the player turns a missing one down, some time
        after the load, and holds this one open until the window goes."""
        first = self.planned[0].path = self.dir / f"{self._testMethodName}.wav"
        with wave.open(str(first), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(8000)
            f.writeframes(bytes(16000))
        desk = self.win._acting_desk()
        desk._load_track(first, False)
        self.party.cue_row(self.party.row_meta.numbered()[0][0])
        self.assertTrue(desk.cued)

    def test_a_first_title_only_cued_is_not_on_air(self):
        """The list loaded, nothing started: only the first title is fixed, as
        ▶ plays it. Counted as on air it also fixed the second one, and the
        guest's tango went two rounds on (found by a test that was red once
        under load, 2026-12-23)."""
        self.cue_first_title()
        self.ask(self.song("TG", "wished tango"))
        self.assertEqual(self.titles()[1], "wished tango")

    def test_a_wish_only_cued_does_not_read_as_playing_on_the_phone(self):
        self.cue_first_title()
        self.ask(self.planned[0])
        said = self.desk.wish_feedback()[GUEST]
        self.assertEqual([(i["state"], i["in"]) for i in said], [("planned", 0)])

    def marked(self) -> list[str]:
        """The titles whose row wears the 📨 wish icon."""
        from shared.columns import COL_TITLE
        return [m.entry.title for r, m in self.party.row_meta.numbered()
                if not self.party.item(r, COL_TITLE).icon().isNull()]

    def test_a_placed_wish_wears_the_letter_icon_in_the_list(self):
        """Owner's request, 2026-12-20: a title the auto mode put into the
        party list shows the presenter's letter icon, so it reads as a wish."""
        self.assertEqual(self.marked(), [])
        self.ask(self.song("TG", "wished tango"))
        self.assertEqual(self.marked(), ["wished tango"])
        self.party.reload_warmup(rebuild=True)       # a rebuild keeps it
        self.assertEqual(self.marked(), ["wished tango"])

    def tinted(self) -> list[str]:
        """The titles whose row has the wish tint (under a ↶ flash still
        running, the brush the row goes back to)."""
        from gui.table.table_row_fill import C_WISH_BG
        from shared.columns import COL_TITLE
        own = self.party._brush_before_flash
        return [m.entry.title for r, m in self.party.row_meta.numbered()
                if own(self.party.item(r, COL_TITLE)).color() == C_WISH_BG]

    def test_a_placed_wish_row_is_tinted(self):
        """Owner's request, 2026-12-20: beside the icon, the whole row of a
        wish stands out in its own colour (not the 📌 lila)."""
        from gui.table.table_row_fill import C_PIN_BG, C_WISH_BG
        self.assertNotEqual(C_WISH_BG, C_PIN_BG)
        self.assertEqual(self.tinted(), [])
        wish = self.song("TG", "rose tango")
        wish.path.touch()          # a missing file's own red would cover the tint
        self.addCleanup(wish.path.unlink)
        self.ask(wish)
        self.assertEqual(self.tinted(), ["rose tango"])
        self.party.reload_warmup(rebuild=True)       # a rebuild keeps it
        self.assertEqual(self.tinted(), ["rose tango"])

    def test_the_replacement_is_one_undo_step(self):
        steps = self.win.undo_timeline.undo_count
        self.ask(self.song("TG", "wished tango"))
        self.assertEqual(self.win.undo_timeline.undo_count, steps + 1)
        self.win._undo()
        self.app.processEvents()
        self.assertEqual(self.titles(), [e.title for e in self.planned])

    def test_free_text_stays_in_the_inbox(self):
        self.desk._on_arrived({"text": "more salsa please", "guest": GUEST})
        self.assertEqual([i.get("text") for i in self.desk.inbox], ["more salsa please"])
        self.assertEqual(self.titles(), [e.title for e in self.planned])

    def test_a_title_without_a_round_for_it_stays_in_the_inbox(self):
        salsa = self.song("SALSA", "wished salsa")
        self.ask(salsa)
        self.assertEqual([i.get("entry") for i in self.desk.inbox], [salsa])
        self.assertEqual(self.titles(), [e.title for e in self.planned])

    def test_a_title_without_a_round_is_told_to_the_guest_once(self):
        """Owner's report, 2026-12-20: "Your requests" showed it twice."""
        salsa = self.song("SALSA", "wished salsa")
        self.ask(salsa)
        self.assertEqual([w["title"] for w in self.desk.wish_feedback()[GUEST]],
                         ["wished salsa"])

    def test_switched_off_waiting_titles_are_told_to_the_guest_once(self):
        for i in range(3):        # two Standard rounds: the third waits
            self.ask(self.song("TG", f"tango {i}"), guest=f"10.0.0.{i}")
        self.desk.set_auto(False)
        self.assertEqual([w["title"] for w in self.desk.wish_feedback()["10.0.0.2"]],
                         ["tango 2"])

    def test_the_guest_hears_where_the_title_is(self):
        quick = self.song("QS", "wished quick")
        self.ask(quick)
        self.assertEqual(self.desk.wish_feedback(),
                         {GUEST: [{"title": "wished quick", "song": song_id(quick),
                                   "state": "queued", "in": 2, "min": 6}]})   # LW, TG before it

    def test_a_title_without_a_round_is_taken_back_from_queue_and_inbox(self):
        """Owner's request, 2026-12-19: a guest takes back a request."""
        salsa = self.song("SALSA", "wished salsa")
        self.ask(salsa)
        self.desk._on_withdrawn({"song": song_id(salsa), "guest": GUEST})
        self.assertEqual((self.desk.inbox, self.desk.queue.wishes), ([], []))
        self.assertEqual(self.desk.wish_feedback(), {})

    def test_a_waiting_title_is_taken_back_and_the_list_keeps_the_others(self):
        first, second = self.song("TG", "first tango"), self.song("TG", "second tango")
        quick = self.song("QS", "a quick")
        self.ask(first, "g1")
        self.ask(second, "g1")
        self.ask(quick, "g2")       # guests in turn: g2's first before g1's second
        self.assertEqual([q.state for q in self.desk.queue.wishes], ["queued", "waiting", "queued"])
        self.desk._on_withdrawn({"song": song_id(second), "guest": "g1"})
        self.assertEqual([q.wish.entry for q in self.desk.queue.wishes], [first, quick])
        self.assertEqual([t for t in self.titles() if not t.startswith("planned")],
                         ["first tango", "a quick"])
        self.assertEqual(len(self.titles()), len(self.planned) + 2)

    def test_auto_mode_caps_the_titles_per_guest_on_the_server(self):
        self.desk.set_running(True)
        self.addCleanup(self.desk.stop)
        if self.desk.server is None:
            self.skipTest("no free port for the guest server")
        self.assertEqual(self.desk.server.title_cap, TITLES_PER_GUEST)
        self.desk.set_auto(False)
        self.assertEqual(self.desk.server.title_cap, 0)

    # ===== Core behavior =====

    def test_with_auto_mode_off_a_title_goes_to_the_inbox(self):
        self.desk.set_auto(False)
        tango = self.song("TG", "wished tango")
        self.ask(tango)
        self.assertEqual([i.get("entry") for i in self.desk.inbox], [tango])
        self.assertEqual(self.titles(), [e.title for e in self.planned])

    def test_switching_auto_mode_off_hands_waiting_titles_to_the_inbox(self):
        for i in range(3):        # two Standard rounds: the third waits
            self.ask(self.song("TG", f"tango {i}"), guest=f"10.0.0.{i}")
        self.assertEqual(self.desk.inbox, [])
        self.desk.set_auto(False)
        self.assertEqual([i["entry"].title for i in self.desk.inbox], ["tango 2"])

    def test_auto_mode_is_remembered(self):
        self.assertTrue(self.win._settings["guest_auto_queue"])
        self.desk.set_auto(False)
        self.assertFalse(self.win._settings["guest_auto_queue"])

    def test_a_party_list_loaded_with_its_own_rounds_takes_a_title_too(self):
        """Owner's report, 2026-12-20: the party list in the 🤸 panel was a
        loaded running order (rounds 'Vorrunde', '1. Zwischenrunde', each
        mixing Standard, Latin and Discofox). A quickstep on air, a guest's
        jive stayed in the inbox; it goes to the jive of its round now."""
        codes = ["LW", "TG", "QS", "CC", "RB", "JI", "DISCOFOX"]
        order = [self.song(c, f"{r} {c}") for r in ("pre", "inter") for c in codes]
        sections = {str(e.path): ("Vorrunde" if i < 7 else "1. Zwischenrunde")
                    for i, e in enumerate(order)}
        self.party.load_player_list(order, "Party", self.win._play_on_desk, None,
                                    sections=sections)
        self.app.processEvents()
        rows = [r for r, _m in self.party.row_meta.numbered()]
        self.party.current_play_row = rows[2]          # the quickstep on air
        jive = self.song("JI", "wished jive")
        self.ask(jive)
        self.assertEqual(self.desk.inbox, [])
        self.assertEqual(self.titles()[5], "wished jive")
        self.assertEqual(self.titles()[-1], "pre JI")

    def test_a_title_moved_to_the_end_leaves_its_round(self):
        """Owner's report, 2026-12-20: the guest's quickstep played as
        "Gruppe 1" — the quickstep it replaced, moved to the end, still
        counted in the same Vorrunde, so the round held two. The moved title
        goes under a strip of its own; its old round has one quickstep again."""
        from shared.columns import COL_HEAT
        codes = ["LW", "TG", "QS", "CC", "RB", "JI"]
        order = [self.song(c, f"{r} {c}") for r in ("pre", "inter") for c in codes]
        sections = {str(e.path): ("Vorrunde" if i < 6 else "1. Zwischenrunde")
                    for i, e in enumerate(order)}
        self.party.load_player_list(order, "Party", self.win._play_on_desk, None,
                                    sections=sections)
        self.app.processEvents()
        self.ask(self.song("QS", "wished quickstep"))
        rows = self.party.row_meta.numbered()
        self.assertEqual([m.entry.title for _r, m in rows][2], "wished quickstep")
        self.assertEqual([m.entry.title for _r, m in rows][-1], "pre QS")
        self.assertEqual(self.party.item(rows[2][0], COL_HEAT).text(), "")
        self.assertNotEqual(self.party.round_at(rows[-1][0]), "Vorrunde")
        self.assertNotEqual(self.party.round_at(rows[-1][0]), "1. Zwischenrunde")

    def test_a_planned_title_far_ahead_swaps_rounds_with_a_nearer_one(self):
        """Owner's request, 2026-12-20: a jive planned in round 10 with round
        5 on air comes within the next three; the two jives swap places, and
        in a loaded running order their rounds too."""
        codes = ["LW", "TG", "QS", "CC", "RB", "JI"]
        names = [f"Runde {n}" for n in range(1, 7)]
        order = [self.song(c, f"{n} {c}") for n in names for c in codes]
        sections = {str(e.path): names[i // 6] for i, e in enumerate(order)}
        self.party.load_player_list(order, "Party", self.win._play_on_desk, None,
                                    sections=sections)
        self.app.processEvents()
        rows = [r for r, _m in self.party.row_meta.numbered()]
        self.party.current_play_row = rows[6]          # Runde 2 on air
        self.ask(order[35])                            # the jive of Runde 6
        titles = self.titles()            # the rest of Runde 2 may take it
        self.assertEqual((titles[11], titles[35]), ("Runde 6 JI", "Runde 2 JI"))
        self.assertEqual(len(titles), 36)
        rows = [r for r, _m in self.party.row_meta.numbered()]
        self.assertEqual(self.party.round_at(rows[11]), "Runde 2")
        self.assertEqual(self.party.round_at(rows[35]), "Runde 6")
        self.assertEqual(self.desk.inbox, [])

    def test_a_swapped_out_title_another_wish_replaces_leaves_its_round(self):
        """Review 2026-12-22 PG1: once the title brought nearer is on air, the
        one it swapped with may go to the end for the next wish, and stands
        under the strip of the titles put aside, not in its round again."""
        from shared.columns import COL_HEAT
        codes = ["LW", "TG", "QS", "CC", "RB", "JI"]
        names = [f"Runde {n}" for n in range(1, 7)]
        order = [self.song(c, f"{n} {c}") for n in names for c in codes]
        sections = {str(e.path): names[i // 6] for i, e in enumerate(order)}
        self.party.load_player_list(order, "Party", self.win._play_on_desk, None,
                                    sections=sections)
        self.app.processEvents()
        rows = [r for r, _m in self.party.row_meta.numbered()]
        self.party.current_play_row = rows[6]
        self.ask(order[35])                       # the jive of Runde 6 to Runde 2
        rows = [r for r, _m in self.party.row_meta.numbered()]
        self.party.current_play_row = rows[29]    # it was played; Runde 5 ends
        self.ask(self.song("JI", "wished jive"), "192.168.1.21")
        titles = self.titles()
        self.assertEqual((titles[35], titles[-1]), ("wished jive", "Runde 2 JI"))
        rows = [r for r, _m in self.party.row_meta.numbered()]
        self.assertEqual(self.party.round_at(rows[11]), "Runde 2")
        self.assertEqual(self.party.round_at(rows[35]), "Runde 6")
        self.assertEqual(self.party.item(rows[35], COL_HEAT).text(), "")
        self.assertNotIn(self.party.round_at(rows[-1]), names)

    def test_without_a_party_list_a_title_goes_to_the_inbox(self):
        self.party.load_warmup([], "Party", "", "", False, self.win._play_on_desk, None)
        tango = self.song("TG", "wished tango")
        self.ask(tango)
        self.assertEqual([i.get("entry") for i in self.desk.inbox], [tango])


if __name__ == "__main__":
    unittest.main()
