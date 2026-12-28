#!/usr/bin/env python3
"""Click-through: Ctrl+Z / Ctrl+Y take back every change, and bring it again.

Run:  py -m unittest tests.gui.test_click_undo_round_trips -v

The manual promises it for every change (docs/manual/03-playlists.md, "Ctrl + Z
/ Ctrl + Y undo and redo every change"). The undo mechanism has tests of its
own (tests/gui/window/test_undo_timeline.py); these walk the edits that had no
round trip yet on a real MainWindow: do the change, Ctrl+Z gives the state
before, Ctrl+Y the state after.
"""

import unittest
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from shared.columns import COL_TITLE

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.monkey_support import ClickThrough

CTRL = Qt.KeyboardModifier.ControlModifier


class UndoRoundTripClickTest(ClickThrough):
    """Ctrl+Z / Ctrl+Y over the edits of a party list, a drop and a deck in play."""

    # ── the desk ────────────────────────────────────────────────────────────

    def party(self):
        """A competition training list in the 🤸 panel, as the window's own
        loader builds it: slots in heats, so Del asks which way."""
        win = self.win
        win.warmup_opts = {"mode": "competition", "competition": {
            "style": "Latin", "dance_class": "S", "dances": ["CC", "SA"],
            "heats": 3, "rounds": 2, "final_heats": 1}}
        win._on_warmup_done([e for e in win.library.lib.entries if e.dance][:12])
        return win._deckset.warmup_table

    @staticmethod
    def slots(table) -> list:
        """Every slot of `table` in order, the empty ones as None: titles alone
        cannot tell a slot that stayed empty from one that went."""
        return [m.entry.title if m.entry else None
                for m in table.row_meta if m and not m.theme]

    def desk(self) -> tuple:
        """What an undo step has to bring back: the deck, the first wishlist
        and the 🤸 panel."""
        decks = self.win._deckset
        return (self.slots(decks.table), self.titles(decks.wishlists[0]),
                self.slots(decks.warmup_table))

    # ── the steps ───────────────────────────────────────────────────────────

    def one_step_later(self, steps: int):
        """The edit landed as one ↶ step. The slot repaints and the change
        report run deferred: without the wait, Ctrl+Z would take back the step
        before the edit and the test would pass on the wrong step."""
        self.assertTrue(self.wait_until(
            lambda: self.win.undo_timeline.undo_count == steps + 1),
            f"{self.win.undo_timeline.undo_count - steps} undo steps, not one")

    def undo(self):
        # Ctrl+Z is the window's shortcut: a box that was answered or a click
        # in another list can leave the main window inactive.
        self.win.activateWindow()
        self.wait_until(self.win.isActiveWindow, 1000)
        self.key(Qt.Key.Key_Z, CTRL)

    def redo(self):
        self.key(Qt.Key.Key_Y, CTRL)

    def assert_round_trip(self, before: tuple, after: tuple):
        self.assertNotEqual(after, before, "the edit changed nothing")
        self.undo()
        self.assertEqual(self.desk(), before, "Ctrl+Z")
        self.redo()
        self.assertEqual(self.desk(), after, "Ctrl+Y")

    def remove_from_party(self, op, panel, button: str):
        """Del on the third title of the panel, answered with `button`."""
        self.click_cell(panel, self.song_rows(panel)[2], COL_TITLE)
        op.answer(lambda w: getattr(w, "windowTitle", lambda: "")() == "Remove song",
                  lambda box: next(b for b in box.buttons()
                                   if b.text() == button).click())
        self.key(Qt.Key.Key_Delete, widget=panel)

    def drop_held_title(self, choice: str):
        """A wishlist holds a title the deck has in its first heat; it is
        dragged onto the same dance in the second heat, and the "Already in
        this list" box is answered with `choice`. Returns the desk before."""
        deck = self.win._deckset.table
        wish = self.win._deckset.wishlists[0]
        held_row, target_row = self.same_dance_rows(deck)
        wish.load_wishlist([self.entry_at(held_row)], self.win._play_on_desk, None)
        before = self.desk()
        steps = self.win.undo_timeline.undo_count
        self.drag(wish, 0, deck, target_row)
        self.assertTrue(self.wait_until(
            lambda: deck.held_box is not None and deck.held_box.isVisible()),
            "the drop asked nothing")
        QTest.mouseClick(next(b for b in deck.held_box.buttons() if b.text() == choice),
                         Qt.MouseButton.LeftButton)
        self.one_step_later(steps)
        return before

    def same_dance_rows(self, deck) -> tuple[int, int]:
        """Two rows of one dance in different heats; not a Paso Doble, which
        may repeat and so is never asked about."""
        by_dance = {}
        for row in self.song_rows(deck):
            dance = deck.row_meta[row].dance
            if dance != "PD":
                by_dance.setdefault(dance, []).append(row)
        rows = next(rows for rows in by_dance.values() if len(rows) > 1)
        return rows[0], rows[1]

    def recorded_ids(self) -> list:
        """The row ids the current step holds, list by list."""
        decks, step = self.win._deckset, self.win.undo_timeline.current
        rows = self.win.undo_timeline.rows_of(step)
        return [[uid for uid, *_ in rows[id(t)]] for t in decks.all_tables]

    def add_to(self, panel, late):
        """`late` in front of the third title, as a drop puts it there."""
        titles, ids = panel.row_meta.entries(), panel.row_meta.song_ids()
        panel.reload_warmup([*titles[:2], late, *titles[2:]],
                            ids=[*ids[:2], None, *ids[2:]])

    def re_roll(self, deck, row: int):
        """↺ on `row` brings a title the deck does not hold."""
        fresh = next(e for e in self.win.library.lib.entries
                     if str(e.path) not in deck.row_meta.paths())
        with mock.patch.object(deck.suggester, "regenerate", lambda *_a, **_k: fresh):
            deck._regen(row)

    def fill_wishlist(self, wish):
        wish.load_wishlist(self.win.library.lib.entries[:3], wish.play_cb,
                           self.win.suggester)
        self.win._autosave_playlist()

    def ids_now(self) -> list:
        return [t.row_meta.song_ids() for t in self.win._deckset.all_tables]

    # ===== Acceptance criteria =====

    def test_every_step_holds_the_row_ids_of_its_lists(self):
        """The waiting title is found by its row id after an undo, so a step
        must not name other ids than the lists it was taken from."""
        with self.clicking():
            self.generate(rounds="2-1")
            panel = self.party()
            deck, one, two = self.win._deckset.table, *self.win._deckset.wishlists[:2]
            late = next(e for e in self.win.library.lib.entries
                        if str(e.path) not in panel.row_meta.paths())
            first, second = self.same_dance_rows(deck)
            edits = {
                "added": lambda: self.add_to(panel, late),
                "deleted": lambda: panel.drop_title_rows([self.song_rows(panel)[1]]),
                "sorted": lambda: panel._sort_flat_by_column(COL_TITLE),
                "swapped": lambda: deck._swap_song_rows(first, second),
                "↺": lambda: self.re_roll(deck, first),
                "slot emptied": lambda: deck.drop_title_rows([second]),
                "wishlist": lambda: self.fill_wishlist(one),
                "wishlists traded": lambda: self.win._swap_wishlists(one, two),
            }
            for name, edit in edits.items():
                steps = self.win.undo_timeline.undo_count
                edit()
                self.one_step_later(steps)
                with self.subTest(name):
                    before = self.ids_now()
                    self.assertEqual(self.recorded_ids(), before)
                    self.win._undo()
                    self.win._redo()
                    self.assertEqual(self.ids_now(), before)

    def test_two_copies_keep_their_row_ids_next_to_emptied_slots(self):
        """The undo drops the emptied slots of a 🤸 list and numbers the rest
        anew: the first copy must not get the number, and so the id, of the
        second."""
        with self.clicking():
            panel = self.party()
            titles, ids = panel.row_meta.entries(), panel.row_meta.song_ids()
            panel.reload_warmup([*titles[:7], titles[5], *titles[8:]],
                                ids=[*ids[:7], None, *ids[8:]])
            rows = self.song_rows(panel)
            panel.drop_title_rows(rows[:2])
            before = panel.row_meta.song_ids()
            panel.drop_title_rows([rows[-1]])
            self.win._undo()
            self.assertEqual(panel.row_meta.song_ids(), before)

    def test_remove_with_slot_is_undone_and_redone(self):
        with self.clicking() as op:
            panel = self.party()
            before = self.desk()
            steps = self.win.undo_timeline.undo_count
            self.remove_from_party(op, panel, "Remove with slot")
            self.one_step_later(steps)
            self.assert_round_trip(before, self.desk())

    def test_keep_slot_is_undone(self):
        """Only the undo half: the redo loses the empty slot (the 🤸 snapshot
        keeps paths only) and is kept out until that is decided."""
        with self.clicking() as op:
            panel = self.party()
            before = self.desk()
            steps = self.win.undo_timeline.undo_count
            self.remove_from_party(op, panel, "Keep slot")
            self.one_step_later(steps)
            self.assertIn(None, self.desk()[2], "Keep slot left no empty slot")
            self.undo()
            self.assertEqual(self.desk(), before)

    def test_swap_from_the_held_drop_box_is_undone_and_redone(self):
        with self.clicking():
            self.generate(rounds="2-1")
            before = self.drop_held_title("Swap")
            self.assert_round_trip(before, self.desk())

    def test_replace_from_the_held_drop_box_is_undone_and_redone(self):
        with self.clicking():
            self.generate(rounds="2-1")
            before = self.drop_held_title("Replace")
            after = self.desk()
            self.assertIn(None, after[0], "Replace left the old slot filled")
            self.assert_round_trip(before, after)

    def test_a_party_panel_title_sent_to_the_end_is_undone_and_redone(self):
        with self.clicking():
            panel = self.party()
            before = self.desk()
            steps = self.win.undo_timeline.undo_count
            self.click_cell(panel, self.song_rows(panel)[0], COL_TITLE)
            self.key(Qt.Key.Key_End, Qt.KeyboardModifier.AltModifier, widget=panel)
            self.one_step_later(steps)
            self.assert_round_trip(before, self.desk())

    def test_a_deck_edit_in_playing_mode_is_undone_and_redone(self):
        with self.clicking():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            before = self.desk()
            steps = self.win.undo_timeline.undo_count
            self.click_cell(self.win._deckset.table, self.song_rows()[2], COL_TITLE)
            self.key(Qt.Key.Key_Delete)
            self.one_step_later(steps)
            self.assert_round_trip(before, self.desk())

    # ===== Core behavior =====

    def test_an_undo_in_playing_mode_keeps_the_running_title_on_air(self):
        """_apply_env: an undo mid-heat must not stop the floor."""
        with self.clicking():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            table = self.win._deckset.table
            first = self.song_rows()[0]
            self.play_row(first)
            playing = self.entry_at(first).path
            steps = self.win.undo_timeline.undo_count
            self.click_cell(table, self.song_rows()[2], COL_TITLE)
            self.key(Qt.Key.Key_Delete)
            self.one_step_later(steps)
            self.undo()
            self.assertEqual(table.current_play_row, first)
            self.assertEqual(self.entry_at(first).path, playing)


if __name__ == "__main__":
    unittest.main()
