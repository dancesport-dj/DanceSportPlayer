"""CartwallWidget as a whole, on its own — no MainWindow, no audio.

Text is asserted, never rendering: the offscreen QPA has no fonts, so a
screenshot of this page is tofu. What matters here is that the grid has the
right shape, that a pad edit reaches the model, and that the wall never loses a
pad when the operator resizes it mid-tournament. The pads on their own (the
pad widget, its dialogs and editors) are in tests.player.test_cartwall_pads.
"""
import contextlib
import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_cartui_"))

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QStyleOptionToolButton, QToolButton, QWidgetItem

from planner.playing import cartwall as pc
from player.widgets import cart_pad as cp
from player.widgets import cart_pages
from player.widgets import cartwall as gc
from shared import ask
from shared.widgets import ClickableLabel
from tests.qt_test_support import reap_widget, settle_wall_checks

app = QApplication.instance() or QApplication(sys.argv)

# A file that really exists — a pad whose sample is missing is painted grey, so
# the colour tests would otherwise all be testing the "⚠ gone" style.
SAMPLE = os.path.join(tempfile.mkdtemp(prefix="dp_cartfx_"), "tusch.mp3")
open(SAMPLE, "wb").close()


def _dbl_click():
    return QMouseEvent(QMouseEvent.Type.MouseButtonDblClick, QPointF(2, 2),
                       QPointF(2, 2), Qt.MouseButton.LeftButton,
                       Qt.MouseButton.LeftButton,
                       Qt.KeyboardModifier.NoModifier)


@contextlib.contextmanager
def _typed_text(text, ok=True):
    """Stand in for QInputDialog.getText — a modal exec() never returns here."""
    real = cart_pages.QInputDialog.getText
    cart_pages.QInputDialog.getText = staticmethod(lambda *a, **kw: (text, ok))
    try:
        yield
    finally:
        cart_pages.QInputDialog.getText = real


@contextlib.contextmanager
def _answer(yes: bool):
    """Stand in for QMessageBox.question — modal, so never let one really open."""
    real = ask.QMessageBox.question
    button = (ask.QMessageBox.StandardButton.Yes if yes
              else ask.QMessageBox.StandardButton.No)
    ask.QMessageBox.question = staticmethod(lambda *a, **kw: button)
    try:
        yield
    finally:
        ask.QMessageBox.question = real


class _WallCase(unittest.TestCase):
    """A fresh cartwall widget per test."""

    def setUp(self):
        self.w = gc.CartwallWidget()

    def tearDown(self):
        self.w.deleteLater()

    def _pad_widget(self, row, col):
        return self.w.buttons[(self.w.current_page(), row, col)]


class WallGridTest(_WallCase):
    """The grid and its pages — resizing must never lose a pad."""

    def test_a_fresh_wall_is_the_default_grid(self):
        cols, rows = pc.DEFAULT_GRID
        self.assertEqual(len(self.w.buttons), cols * rows)

    def test_every_offered_grid_size_builds(self):
        for grid in pc.GRID_SIZES:
            self.w.set_wall(grid, [pc.blank_page()])
            self.assertEqual(len(self.w.buttons), grid[0] * grid[1])

    def test_the_grid_combo_offers_two_by_seven(self):
        row = pc.GRID_SIZES.index((2, 7))
        self.assertEqual(self.w.size_box.itemText(row), "2 × 7")
        self.w._on_size_picked(row)
        self.assertEqual(self.w.grid(), (2, 7))
        self.assertEqual(len(self.w.buttons), 14)

    def test_shrinking_the_grid_keeps_every_pad(self):
        pages = [pc.Page(pads={(r, c): pc.CartPad(path=f"{r}_{c}.mp3")
                               for r in range(6) for c in range(8)})]
        self.w.set_wall((8, 6), pages)
        self.w._on_size_picked(pc.GRID_SIZES.index((4, 4)))
        self.assertEqual(self.w.grid(), (4, 4))
        self.assertEqual(pc.pad_count(self.w.pages()), 48)
        self.assertEqual(len(self.w.buttons), 16)

    def test_growing_the_grid_leaves_every_pad_where_it_was(self):
        pages = [pc.Page(pads={(3, 3): pc.CartPad(path="corner.mp3")})]
        self.w.set_wall((4, 4), pages)
        self.w._on_size_picked(pc.GRID_SIZES.index((8, 6)))
        self.assertEqual(self.w.pages()[0].pads[(3, 3)].path, "corner.mp3")

    # ── taps ─────────────────────────────────────────────────────────────────
    def test_an_assigned_pad_reports_its_key_and_an_empty_one_says_nothing(self):
        seen = []
        self.w.padClicked.connect(seen.append)
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(1, 1): pc.CartPad(path="a.mp3")})])
        self._pad_widget(1, 1).tapped.emit((0, 1, 1))
        self.assertEqual(seen, [(0, 1, 1)])
        # An empty pad opens the file chooser instead of firing; the signal it
        # would fire is simply never emitted.
        self.assertIsNone(self._pad_widget(0, 0).pad())

    # ── pages ────────────────────────────────────────────────────────────────
    def test_paging_past_the_end_does_nothing(self):
        """▶ turns pages, ➕ makes them. A nav that quietly conjures a page when
        you overshoot is how a wall collects pages nobody asked for."""
        self.w.set_wall(pc.DEFAULT_GRID, [pc.blank_page()])
        self.w.step_page(1)
        self.assertEqual(len(self.w.pages()), 1)
        self.assertEqual(self.w.current_page(), 0)
        self.w._add_page()
        self.assertEqual(self.w.current_page(), 1)
        self.w.step_page(-1)
        self.assertEqual(self.w.current_page(), 0)

    def test_a_page_is_shown_by_its_number(self):
        self.w.set_wall(pc.DEFAULT_GRID, [pc.blank_page() for _ in range(3)])
        changed = []
        self.w.changed.connect(lambda: changed.append(True))
        self.w.show_page(2)
        self.assertEqual(self.w.current_page(), 2)
        self.assertEqual(changed, [True], "the page shown is saved with the wall")

    def test_a_page_the_wall_does_not_have_is_not_shown(self):
        self.w.set_wall(pc.DEFAULT_GRID, [pc.blank_page() for _ in range(2)])
        self.w.show_page(3)
        self.assertEqual(self.w.current_page(), 0)

    def test_a_fresh_wall_already_has_a_second_page(self):
        self.assertEqual(len(self.w.pages()), pc.DEFAULT_PAGES)

    def test_page_one_cannot_be_paged_off_the_front(self):
        self.w.step_page(-1)
        self.assertEqual(self.w.current_page(), 0)

    def _two_pages(self):
        self.w.set_wall(pc.DEFAULT_GRID, [
            pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE, label="One")}),
            pc.Page(pads={(1, 1): pc.CartPad(path=SAMPLE, label="Two")})])

    def test_a_page_turn_restyles_each_pad_at_most_once(self):
        """Every page turn threw the pads away and built new ones, each styled
        about five times over: the turn stuttered on a big wall."""
        self._two_pages()
        styled = []
        real = cp.CartPadButton.setStyleSheet

        def count(button, sheet):
            styled.append(button)
            real(button, sheet)

        with mock.patch.object(cp.CartPadButton, "setStyleSheet", count):
            self.w.step_page(1)
        self.assertLessEqual(len(styled), len(self.w.buttons))

    def test_a_page_turn_shows_the_other_pages_pads_on_the_same_cells(self):
        self._two_pages()
        self.w.step_page(1)
        self.assertIsNone(self._pad_widget(0, 0).pad())
        self.assertEqual(self._pad_widget(1, 1).pad().label, "Two")
        self.assertEqual(self._pad_widget(1, 1).key(), (1, 1, 1))
        self.w.step_page(-1)
        self.assertEqual(self._pad_widget(0, 0).pad().label, "One")
        self.assertEqual(self._pad_widget(0, 0).key(), (0, 0, 0))

    def test_a_pad_sounding_on_the_page_left_behind_does_not_light_the_next(self):
        self._two_pages()
        self.w.set_playing((0, 0, 0), True)
        self.w.step_page(1)
        self.assertFalse(self._pad_widget(0, 0).playing)
        self.w.step_page(-1)
        self.assertTrue(self._pad_widget(0, 0).playing)

    # ── missing files ────────────────────────────────────────────────────────
    def test_a_pad_whose_file_is_gone_is_marked_not_removed(self):
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path="X:\\gone.mp3")})])
        settle_wall_checks(self.w)   # the file is looked for off the GUI thread
        button = self._pad_widget(0, 0)
        self.assertTrue(button._missing)
        self.assertTrue(button._title.text().startswith("⚠"))
        self.assertIsNotNone(self.w.pad_at((0, 0, 0)))


class WallRunningTest(_WallCase):
    """What a running pad shows: the countdown, the light, the band."""

    # ── playing feedback ─────────────────────────────────────────────────────
    def test_the_countdown_text_follows_the_tick(self):
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3")})])
        button = self._pad_widget(0, 0)
        self.assertEqual(button.time.text(), "--:--")
        self.w.set_playing((0, 0, 0), True)
        self.w.set_remaining((0, 0, 0), 93_000, 0.5)
        self.assertEqual(button.time.text(), "01:33")

    def test_a_loop_pad_shows_infinity_rather_than_counting_down(self):
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path="bed.mp3",
                                                          loop=True)})])
        self.w.set_playing((0, 0, 0), True)
        self.w.set_remaining((0, 0, 0), 4_000, 0.1)
        self.assertEqual(self._pad_widget(0, 0).time.text(), "∞")

    def test_a_playing_pad_stays_lit_across_a_grid_change(self):
        self.w.set_wall((8, 6),
                        [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3")})])
        self.w.set_playing((0, 0, 0), True)
        self.w._on_size_picked(pc.GRID_SIZES.index((4, 4)))
        self.assertTrue(self._pad_widget(0, 0).playing)

    def test_the_transport_is_dead_while_nothing_plays(self):
        self.assertFalse(self.w.stop_btn.isEnabled())
        self.w.set_active(1)
        self.assertTrue(self.w.stop_btn.isEnabled())
        self.w.set_active(0)
        self.assertFalse(self.w.stop_btn.isEnabled())

    def test_the_transport_button_reports_out(self):
        stopped = []
        self.w.stopAll.connect(lambda: stopped.append(True))
        self.w.set_active(1)
        self.w.stop_btn.click()
        self.assertEqual(stopped, [True])

    # ── the playing animation ────────────────────────────────────────────────
    def test_the_played_share_is_kept_for_the_progress_band(self):
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3")})])
        button = self._pad_widget(0, 0)
        self.w.set_playing((0, 0, 0), True)
        self.w.set_remaining((0, 0, 0), 5_000, 0.4)
        self.assertAlmostEqual(button.frac, 0.4)
        # Stopping wipes it, or the next fire would start half-washed.
        self.w.set_playing((0, 0, 0), False)
        self.assertEqual(button.frac, 0.0)

    def test_a_fading_pad_blinks_and_stops_when_it_is_gone(self):
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3")})])
        button = self._pad_widget(0, 0)
        self.w.set_playing((0, 0, 0), True)
        self.w.set_fading((0, 0, 0), True)
        self.assertTrue(button.blink.isActive())
        self.w.set_playing((0, 0, 0), False)
        self.assertFalse(button.blink.isActive())

    def test_a_fading_pad_pulses_on_after_a_page_turn_and_back(self):
        self.w.set_wall(pc.DEFAULT_GRID, [
            pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3")}),
            pc.Page(pads={(0, 0): pc.CartPad(path="b.mp3")})])
        self.w.set_playing((0, 0, 0), True)
        self.w.set_fading((0, 0, 0), True)
        self.w.show_page(1)
        self.assertFalse(self._pad_widget(0, 0).fading)
        self.w.show_page(0)
        self.assertTrue(self._pad_widget(0, 0).fading)
        self.w.show_page(1)
        self.w.set_playing((0, 0, 0), False)    # it ended out of sight
        self.w.set_playing((0, 0, 0), True)
        self.w.show_page(0)
        self.assertFalse(self._pad_widget(0, 0).fading)

    def test_a_fading_pad_pulses_softly_instead_of_flickering(self):
        """A tester found the hard 160 ms flip flickery: the pad's colour now
        swells in and out over a breath, in small steps, without restyling."""
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path=SAMPLE, colour="#b23b3b")})])
        button = self._pad_widget(0, 0)
        self.w.set_playing((0, 0, 0), True)
        self.w.set_fading((0, 0, 0), True)
        sheet = button.styleSheet()
        alphas = [button._pulse_alpha()]
        for _ in range(cp.PULSE_MS // button.blink.interval()):
            button._flash()
            alphas.append(button._pulse_alpha())
            self.assertEqual(button.styleSheet(), sheet)
        steps = [abs(a - b) for a, b in zip(alphas, alphas[1:], strict=False)]
        self.assertGreaterEqual(len(steps), 20)   # 500 ms in 25 ms steps
        self.assertLess(max(steps), 70)
        self.assertGreater(max(alphas), 150)
        self.assertEqual(alphas[0], 0)
        self.w.set_fading((0, 0, 0), False)
        self.assertEqual(button._pulse_alpha(), 0)


class WallColourTest(_WallCase):
    """Pad colours: picked, defaulted, and readable either way."""

    def test_the_context_menu_colour_lands_on_the_pad_and_is_persisted(self):
        seen = []
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])
        self.w.changed.connect(lambda: seen.append(True))
        self.w._on_colour((0, 0, 0), "#b23b3b")
        self.assertEqual(self.w.pad_at((0, 0, 0)).colour, "#b23b3b")
        self.assertEqual(seen, [True])
        self.assertIn("#b23b3b", self._pad_widget(0, 0).styleSheet())

    def test_the_wall_default_colour_reaches_pads_that_have_none(self):
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path=SAMPLE),
            (0, 1): pc.CartPad(path=SAMPLE, colour="#2f8f4e")})])
        # Not white: white is already the standard, so it would prove nothing.
        self.w.set_default_colour("#c8871a")
        self.assertEqual(self.w.default_colour(), "#c8871a")
        self.assertIn("#c8871a", self._pad_widget(0, 0).styleSheet())
        self.assertIn("#2f8f4e", self._pad_widget(0, 1).styleSheet())

    def test_a_white_pad_gets_dark_text_and_an_olive_one_light_text(self):
        self.assertEqual(cp._text_on("#ffffff"), "#2b3038")
        self.assertEqual(cp._text_on("#8a8a2b"), "#ffffff")

    def test_the_wall_default_survives_being_reloaded(self):
        self.w.set_wall((4, 4), [pc.blank_page()], 0, "#7a3fbf")
        self.assertEqual(self.w.default_colour(), "#7a3fbf")


class WallKeyTest(_WallCase):
    """Ctrl+1…9 on the slots, and a pad's own key over them."""

    def test_the_first_nine_slots_carry_ctrl_1_to_ctrl_9(self):
        keys = sorted(s.key().toString() for s in self.w.shortcuts)
        self.assertEqual(keys, sorted(pc.SLOT_KEYS))
        self.assertEqual(self._pad_widget(0, 0).shortcut, "Ctrl+1")

    def test_a_slot_key_fires_the_pad_that_sits_there(self):
        seen = []
        self.w.padClicked.connect(seen.append)
        self.w.set_wall((4, 4),
                        [pc.Page(pads={(0, 1): pc.CartPad(path="a.mp3")})])
        for shortcut in self.w.shortcuts:
            if shortcut.key().toString() == "Ctrl+2":
                shortcut.activated.emit()
        self.assertEqual(seen, [(0, 0, 1)])

    def test_a_key_pressed_right_after_a_rebuild_fires_the_pad(self):
        """Review 2026-11-29: the replaced shortcuts only went at the next
        deferred delete, and until then the key was ambiguous between them
        and the new ones, so it fired nothing."""
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        # A key no other test's wall binds: walls of earlier tests may still
        # be alive in this process, and their slot keys are application-wide.
        wall = [pc.Page(pads={(0, 1): pc.CartPad(path="a.mp3",
                                                 shortcut="Ctrl+Alt+F11")})]
        self.w.show()
        self.w.set_wall((4, 4), wall)
        # An application shortcut only fires for the active window, and a
        # just-shown one is not active until the event loop has run. Waited
        # for before the rebuild, so its deferred delete is still pending.
        self.w.activateWindow()
        self.assertTrue(QTest.qWaitForWindowActive(self.w))
        seen = []
        self.w.padClicked.connect(seen.append)
        self.w.set_wall((4, 4), wall)       # the rebuild, nothing deleted yet
        QTest.keyClick(self.w, Qt.Key.Key_F11, Qt.KeyboardModifier.ControlModifier
                       | Qt.KeyboardModifier.AltModifier)
        self.assertEqual(seen, [(0, 0, 1)])

    def test_a_pad_with_its_own_key_keeps_it_and_drops_the_slot_default(self):
        self.w.set_wall((4, 4), [pc.Page(pads={
            (0, 0): pc.CartPad(path="a.mp3", shortcut="Ctrl+2")})])
        keys = sorted(s.key().toString() for s in self.w.shortcuts)
        self.assertEqual(keys.count("Ctrl+2"), 1)
        self.assertEqual(self._pad_widget(0, 0).shortcut, "Ctrl+2")
        # Ctrl+2's own slot now has no key at all — the pad took it.
        self.assertEqual(self._pad_widget(0, 1).shortcut, "")

    def test_a_pad_key_on_another_page_still_works(self):
        self.w.set_wall((4, 4), [pc.blank_page(), pc.Page(pads={
            (3, 3): pc.CartPad(path="far.mp3", shortcut="Ctrl+Shift+F")})])
        seen = []
        self.w.padClicked.connect(seen.append)
        for shortcut in self.w.shortcuts:
            if shortcut.key().toString() == "Ctrl+Shift+F":
                shortcut.activated.emit()
        self.assertEqual(seen, [(1, 3, 3)])


class WallOwnSlotKeyTest(_WallCase):
    """A wall whose slots were remapped away from Ctrl+1…9."""

    def test_a_walls_own_slot_keys_are_what_the_slots_answer_to(self):
        self.w.set_wall((4, 4), [pc.blank_page()], slot_keys=("F5", "F6"))
        keys = sorted(s.key().toString() for s in self.w.shortcuts)
        self.assertEqual(keys, ["F5", "F6"])
        self.assertEqual(self._pad_widget(0, 0).shortcut, "F5")
        self.assertEqual(self._pad_widget(0, 1).shortcut, "F6")
        self.assertEqual(self._pad_widget(0, 2).shortcut, "")

    def test_a_remapped_slot_key_fires_the_pad_that_sits_there(self):
        seen = []
        self.w.padClicked.connect(seen.append)
        self.w.set_wall((4, 4),
                        [pc.Page(pads={(0, 1): pc.CartPad(path="a.mp3")})],
                        slot_keys=("F5", "F6"))
        for shortcut in self.w.shortcuts:
            if shortcut.key().toString() == "F6":
                shortcut.activated.emit()
        self.assertEqual(seen, [(0, 0, 1)])

    def test_a_wall_that_brings_no_keys_gets_the_standard_ones(self):
        self.w.set_wall((4, 4), [pc.blank_page()])
        self.assertEqual(self.w.slot_keys(), pc.SLOT_KEYS)

    def test_a_pad_key_still_wins_over_a_remapped_slot_key(self):
        self.w.set_wall((4, 4), [pc.Page(pads={
            (0, 0): pc.CartPad(path="a.mp3", shortcut="F6")})],
            slot_keys=("F5", "F6"))
        keys = sorted(s.key().toString() for s in self.w.shortcuts)
        self.assertEqual(keys.count("F6"), 1)
        self.assertEqual(self._pad_widget(0, 1).shortcut, "")


class WallShortcutsDialogWiringTest(_WallCase):
    """What the ⌨ Keys window hands back, applied to the wall. The window
    itself belongs to MainWindow — it holds the desk keys too."""

    def _wall_with_a_pad(self):
        self.w.set_wall((4, 4), [pc.Page(pads={
            (0, 0): pc.CartPad(path=SAMPLE, label="Tusch")})])

    def test_ok_applies_both_layers_and_saves_once(self):
        self._wall_with_a_pad()
        seen = []
        self.w.changed.connect(lambda: seen.append(True))
        self.w.apply_keys({(0, 0, 0): "F9"}, ("F5", "F6"))
        self.assertEqual(self.w.slot_keys(), ("F5", "F6"))
        self.assertEqual(self.w.pages()[0].pads[(0, 0)].shortcut, "F9")
        self.assertEqual(len(seen), 1)      # one rebuild, however much changed

    def test_changing_nothing_saves_nothing(self):
        self._wall_with_a_pad()
        seen = []
        self.w.changed.connect(lambda: seen.append(True))
        self.w.apply_keys({(0, 0, 0): ""}, pc.SLOT_KEYS)
        self.assertEqual(seen, [])

    def test_the_pad_menu_asks_for_the_keys_window(self):
        seen = []
        self.w.keysRequested.connect(lambda: seen.append(True))
        self._pad_widget(0, 0).shortcuts_requested.emit()
        self.assertEqual(seen, [True])

    def test_a_keys_button_only_while_editing(self):
        """Next to ✏: setting keys is building the wall, not playing it."""
        seen = []
        self.w.keysRequested.connect(lambda: seen.append(True))
        self.assertTrue(self.w.keys_btn.isHidden())
        self.w._set_edit(True)
        self.assertFalse(self.w.keys_btn.isHidden())
        self.w.keys_btn.click()
        self.assertEqual(seen, [True])
        self.w._set_edit(False)
        self.assertTrue(self.w.keys_btn.isHidden())

    def test_a_new_pad_key_reaches_a_running_voice(self):
        """padRefreshed is how a live voice hears about an edit."""
        self._wall_with_a_pad()
        seen = []
        self.w.padRefreshed.connect(lambda key, pad: seen.append((key, pad)))
        self.w.apply_keys({(0, 0, 0): "F9"}, pc.SLOT_KEYS)
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0][0], (0, 0, 0))
        self.assertEqual(seen[0][1].shortcut, "F9")
        self.assertEqual(seen[0][1].label, "Tusch")   # nothing else disturbed


class WallShapeTest(unittest.TestCase):
    """The wall turns to match the edge it is docked on."""

    def setUp(self):
        self.w = gc.CartwallWidget()

    def tearDown(self):
        self.w.deleteLater()

    def test_a_fresh_wall_is_tall_for_the_right_hand_dock(self):
        self.assertTrue(pc.is_portrait(self.w.grid()))

    def test_a_top_dock_turns_the_wall_and_the_pads_come_along(self):
        self.w.set_wall((2, 8), [pc.Page(pads={
            (7, 0): pc.CartPad(path="bottom-left.mp3")})])
        self.w.set_portrait(False)
        self.assertEqual(self.w.grid(), (8, 2))
        self.assertEqual(self.w.pad_at((0, 0, 7)).path, "bottom-left.mp3")
        self.w.set_portrait(True)       # back to the side dock
        self.assertEqual(self.w.grid(), (2, 8))
        self.assertEqual(self.w.pad_at((0, 7, 0)).path, "bottom-left.mp3")

    def test_a_sounding_pad_stays_lit_where_the_turn_puts_it(self):
        self.w.set_wall((2, 8), [pc.Page(pads={
            (7, 0): pc.CartPad(path="bottom-left.mp3")})])
        self.w.set_playing((0, 7, 0), True)
        moved = []
        self.w.padsMoved.connect(moved.append)
        self.w.set_portrait(False)
        self.assertEqual(self.w.live, {(0, 0, 7)})
        self.assertTrue(self.w.buttons[(0, 0, 7)].playing)
        self.assertEqual(moved, [{(0, 7, 0): (0, 0, 7)}])

    def test_a_sounding_pad_a_smaller_grid_relocates_stays_lit(self):
        self.w.set_wall((8, 6), [pc.Page(pads={
            (5, 7): pc.CartPad(path="corner.mp3")})])
        self.w.set_playing((0, 5, 7), True)
        moved = []
        self.w.padsMoved.connect(moved.append)
        self.w._on_size_picked(pc.GRID_SIZES.index((4, 4)))
        (new,) = [k for k in self.w.buttons
                  if (p := self.w.pad_at(k)) and p.path == "corner.mp3"]
        self.assertEqual(self.w.live, {new})
        self.assertEqual(moved, [{(0, 5, 7): new}])

    def test_a_sounding_pad_packed_onto_page_1_stays_lit(self):
        """BUG_REVIEW B2.1: the bed's voice stayed on page 2, so a tap on its
        new cell started a second copy."""
        self.w.set_wall((2, 8), [pc.blank_page(), pc.Page(pads={
            (0, 0): pc.CartPad(path="bed.mp3")})])
        self.w.set_playing((1, 0, 0), True)
        moved = []
        self.w.padsMoved.connect(moved.append)
        self.w._pack_one_page()
        self.assertEqual(self.w.pad_at((0, 0, 0)).path, "bed.mp3")
        self.assertEqual(self.w.live, {(0, 0, 0)})
        self.assertTrue(self.w.buttons[(0, 0, 0)].playing)
        self.assertEqual(moved, [{(1, 0, 0): (0, 0, 0)}])

    def test_a_turn_with_nothing_on_the_wall_moves_nothing(self):
        moved = []
        self.w.padsMoved.connect(moved.append)
        self.w.set_wall((2, 8), [pc.blank_page()])
        self.w.set_portrait(False)
        self.assertEqual(moved, [])

    def test_a_wall_already_the_right_way_round_is_left_alone(self):
        seen = []
        self.w.changed.connect(lambda: seen.append(True))
        self.w.set_portrait(True)
        self.assertEqual(seen, [])

    def test_shrinking_the_grid_leaves_no_stretch_on_the_empty_columns(self):
        """QGridLayout never drops a column, so a stale stretch would hold open
        a gap the pads cannot fill."""
        self.w.set_wall((8, 4), [pc.blank_page()])
        self.w.set_wall((2, 8), [pc.blank_page()])
        self.assertEqual(
            [self.w.grid_lyt.columnStretch(c)
             for c in range(self.w.grid_lyt.columnCount())][:8],
            [1, 1, 0, 0, 0, 0, 0, 0])


class WallFileTest(unittest.TestCase):
    """'add export and import option of cartwall config besides the auto save'."""

    def setUp(self):
        self.w = gc.CartwallWidget()
        self.path = os.path.join(tempfile.mkdtemp(prefix="dp_cartio_"),
                                 f"wall{pc.WALL_SUFFIX}")

    def tearDown(self):
        self.w.deleteLater()

    def test_a_wall_survives_the_round_trip(self):
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE, label="Tusch",
                                                  volume=0.25, loop=True,
                                                  fade_ms=1500)})]
        pc.write_wall(self.path, pc.dump_doc((4, 4), pages, 0, "#c8871a"))
        doc = pc.read_wall(self.path)
        self.assertTrue(doc.ok)
        self.assertEqual(doc.grid, (4, 4))
        self.assertEqual(doc.colour, "#c8871a")
        self.assertEqual(doc.pages[0].pads[(0, 0)], pages[0].pads[(0, 0)])

    def test_a_file_that_is_not_a_wall_is_refused(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write('{"version": 999}')
        self.assertFalse(pc.read_wall(self.path)[4])

    def test_a_file_that_is_not_even_json_is_refused(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write("#EXTM3U\n")
        self.assertFalse(pc.read_wall(self.path)[4])
        self.assertFalse(pc.read_wall(self.path + ".nope")[4])

    def test_an_import_silences_the_old_walls_pads_and_ends_its_queue(self):
        """The fanfare on (0,0,0) kept sounding under the imported wall's own
        (0,0,0), whose tap then stopped it instead of firing, and a running
        queue went on with a key into the new wall (BUG_REVIEW B2.4)."""
        pc.write_wall(self.path, pc.dump_doc(
            (4, 4), [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE, label="New")})],
            0, "#c8871a"))
        key = (0, 0, 0)
        self.w.set_playing(key, True)
        self.w.set_queue_run(key, 1)
        stops = []
        self.w.stopAll.connect(lambda: stops.append(1))
        with mock.patch.object(ask, "open_file", return_value=self.path), _answer(True):
            self.w._import_wall()
        self.assertEqual(self.w.pad_at(key).label, "New")
        self.assertEqual(stops, [1])
        self.assertIsNone(self.w.queue_run())

    def test_the_wall_menu_offers_both(self):
        actions = [a.text() for a in self.w.file_menu.actions()]
        self.assertTrue(any("Export" in a for a in actions), actions)
        self.assertTrue(any("Import" in a for a in actions), actions)

    def test_the_folder_button_keeps_no_room_for_a_menu_arrow(self):
        """A button with its menu attached draws a ⌄ on its right and keeps
        room for it even when the ⌄ is styled away — the 🗂 sat left of the
        middle of a button that itself lined up with the rest."""
        opt = QStyleOptionToolButton()
        self.w.file_btn.initStyleOption(opt)
        self.assertFalse(opt.features & QStyleOptionToolButton.ToolButtonFeature.HasMenu)

    def test_the_folder_button_shows_its_menu_arrow_on_the_right(self):
        """'add the down arrow right side in the middle': a ▾ after the 🗂,
        in the text, so it sits on the glyph's line and not in Qt's corner."""
        self.assertEqual(self.w.file_btn.text(), "🗂▾")

    def test_the_menu_arrow_costs_the_tool_row_no_width(self):
        """Marcel: 'with the new dir icon with the arrow in the cartwall it is
        broken in a new line'. The tool row flows, so every pixel the ▾ adds
        can push the button onto a second row. It keeps a bare 🗂's width."""
        bare = QToolButton()
        bare.setText("🗂")
        bare.setAutoRaise(True)
        # What the flow layout sizes the button by, fixed width included.
        self.assertLessEqual(QWidgetItem(self.w.file_btn).sizeHint().width(),
                             bare.sizeHint().width())

    def test_a_click_on_the_folder_button_opens_the_menu(self):
        self.w.show()
        self.addCleanup(self.w.file_menu.hide)
        self.w.file_btn.click()
        self.assertTrue(self.w.file_menu.isVisible())


class WallFadeTest(unittest.TestCase):
    """'i need a global option for fadeout time, which i can overwrite at each
    card' — the wall carries one, a pad may override it."""

    def setUp(self):
        self.w = gc.CartwallWidget()

    def tearDown(self):
        self.w.deleteLater()

    def test_a_fresh_wall_has_the_standard_fade(self):
        self.assertEqual(self.w.fade_ms(), pc.DEFAULT_FADE_MS)
        # "make cartwall default fade out 1s"; kept when every other fade-out
        # went to 3 s (2026-12-06: "keep beds at 1s, thats fine")
        self.assertEqual(self.w.fade_ms(), 1000)

    def test_setting_it_reports_out_and_saves(self):
        heard, saved = [], []
        self.w.fadeChanged.connect(heard.append)
        self.w.changed.connect(lambda: saved.append(1))
        self.w.set_fade_ms(2500)
        self.assertEqual(heard, [2500])
        self.assertEqual(len(saved), 1)
        self.w.set_fade_ms(2500)            # no change, no save
        self.assertEqual(len(saved), 1)

    def test_it_is_clamped_to_the_allowed_span(self):
        self.w.set_fade_ms(99_999)
        self.assertEqual(self.w.fade_ms(), pc.MAX_FADE_MS)
        self.w.set_fade_ms(-5)
        self.assertEqual(self.w.fade_ms(), 0)

    def test_it_survives_a_round_trip(self):
        doc = pc.dump_doc((4, 4), [pc.blank_page()], 0, "#ffffff", 3000)
        self.assertEqual(pc.load_doc(doc).fade_ms, 3000)

    def test_a_wall_saved_before_it_existed_gets_the_standard_one(self):
        doc = pc.dump_doc((4, 4), [pc.blank_page()], 0)
        doc.pop("fade_ms", None)
        self.assertEqual(pc.load_doc(doc).fade_ms, pc.DEFAULT_FADE_MS)

    def test_a_pad_resolves_against_the_wall(self):
        wall = pc.CartPad(path="a.mp3")
        own = pc.CartPad(path="a.mp3", fade_ms=0)
        self.assertEqual(pc.fade_for(wall, 2500), 2500)
        self.assertEqual(pc.fade_for(own, 2500), 0)   # a real cut, not "unset"

class EditModeClarityTest(unittest.TestCase):
    """'in edit mode stop all playback' + 'make it more clear that i can now
    edit' — the mode in which pads do not fire has to be unmistakable."""

    def setUp(self):
        self.w = gc.CartwallWidget()
        self.w.set_wall((2, 8), [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])

    def tearDown(self):
        self.w.deleteLater()

    def test_switching_to_edit_leaves_the_wall_playing(self):
        """'when i go into edit mode and change a pad setting do not stop the
        playback': a running bed is tuned while it is heard. The wall's ⏹
        still stops it (this replaces 'in edit mode stop all playback')."""
        seen = []
        self.w.stopAll.connect(lambda: seen.append(1))
        self.w.set_playing((0, 0, 0), True)
        self.w._set_edit(True)
        self.assertEqual(seen, [])
        self.assertIn((0, 0, 0), self.w.live)

    def test_a_silent_wall_is_not_told_to_stop(self):
        seen = []
        self.w.stopAll.connect(lambda: seen.append(1))
        self.w._set_edit(True)
        self.assertEqual(seen, [])

    def test_staying_in_edit_does_not_stop_it_again(self):
        seen = []
        self.w._set_edit(True)
        self.w.set_playing((0, 0, 0), True)
        self.w.stopAll.connect(lambda: seen.append(1))
        self.w._set_edit(True)
        self.assertEqual(seen, [])

    def test_the_banner_is_up_only_while_editing(self):
        self.w.show()
        self.addCleanup(self.w.hide)
        self.assertFalse(self.w.edit_lbl.isVisible())
        self.w._set_edit(True)
        self.assertTrue(self.w.edit_lbl.isVisible())
        self.assertIn("do not play", self.w.edit_lbl.text())
        self.w._set_edit(False)
        self.assertFalse(self.w.edit_lbl.isVisible())

    def test_the_wall_is_framed_while_editing(self):
        self.w._set_edit(True)
        self.assertIn(cp.EDIT_ACCENT, self.w.grid_host.styleSheet())
        self.w._set_edit(False)
        self.assertNotIn(cp.EDIT_ACCENT, self.w.grid_host.styleSheet())


class PageNameTest(unittest.TestCase):
    """'double click on page slider should let me change the name of the page'."""

    def setUp(self):
        self.w = gc.CartwallWidget()

    def tearDown(self):
        self.w.deleteLater()

    def test_an_unnamed_page_is_numbered(self):
        self.assertIn("Page 1", self.w.page_lbl.text())

    def test_a_named_page_shows_its_name(self):
        self.w.set_wall((4, 4), [pc.Page(name="Fanfaren")])
        self.assertIn("Fanfaren", self.w.page_lbl.text())

    def test_a_name_with_markup_is_shown_as_text_not_rendered(self):
        # The name comes from the cartwall file: an <img> in it would make Qt
        # fetch whatever it points at when the wall is shown.
        name = '<img src="//host/share/x.png">'
        self.w.set_wall((4, 4), [pc.Page(name=name)])
        self.assertEqual(self.w.page_lbl.textFormat(), Qt.TextFormat.PlainText)
        self.assertIn(name, self.w.page_lbl.text())

    def test_a_locked_wall_cannot_be_renamed(self):
        """#94: the double-click is wired while ✏ is off; renaming a page is
        building the wall, so a mid-heat double-tap must do nothing."""
        self.w.set_wall((4, 4), [pc.Page(name="Fanfaren")])
        self.w.edit = False
        with mock.patch.object(cart_pages.QInputDialog, "getText",
                               return_value=("Changed", True)) as asked:
            self.w._rename_page()
        asked.assert_not_called()
        self.assertEqual(self.w._pages[0].name, "Fanfaren")

    def test_the_label_reports_a_real_double_click(self):
        """A bare label, deliberately: the wall's own is wired to the rename
        dialog, and a modal exec() in a test run never comes back."""
        label = ClickableLabel("Page 1")
        self.addCleanup(reap_widget, label)
        seen = []
        label.double_clicked.connect(lambda: seen.append(1))
        label.mouseDoubleClickEvent(_dbl_click())
        self.assertEqual(seen, [1])

    def test_renaming_writes_the_name_and_saves(self):
        self.w.edit = True   # renaming is a ✏ act
        saved = []
        self.w.changed.connect(lambda: saved.append(1))
        with _typed_text("Fanfaren"):
            self.w._rename_page()
        self.assertEqual(self.w.pages()[0].name, "Fanfaren")
        self.assertIn("Fanfaren", self.w.page_lbl.text())
        self.assertEqual(len(saved), 1)

    def test_cancelling_the_rename_changes_nothing(self):
        with _typed_text("Nope", ok=False):
            self.w._rename_page()
        self.assertEqual(self.w.pages()[0].name, "")

    def test_a_name_cannot_be_longer_than_a_pad_label(self):
        self.w.edit = True   # renaming is a ✏ act
        with _typed_text("x" * 80):
            self.w._rename_page()
        self.assertEqual(len(self.w.pages()[0].name), pc.LABEL_MAX)

    def test_the_name_is_persisted(self):
        pages = [pc.Page(name="Siegerehrung",
                         pads={(0, 0): pc.CartPad(path="a.mp3")})]
        back = pc.load_doc(pc.dump_doc((4, 4), pages, 0)).pages
        self.assertEqual(back[0].name, "Siegerehrung")


class RegridPageTest(unittest.TestCase):
    """'if they all fit on the new layout it should be kept on the page it was
    before' — a page of ceremony samples stays one page of ceremony samples."""

    def test_a_page_that_still_fits_keeps_its_own_pads(self):
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3"),
                               (5, 7): pc.CartPad(path="b.mp3")}),
                 pc.Page(pads={(5, 7): pc.CartPad(path="c.mp3")})]
        back, moved = pc.resize_grid(pages, (4, 4))
        self.assertEqual(moved, 2)
        self.assertEqual(len(back), 2)     # nothing spilled onto a third page
        self.assertEqual({p.path for p in back[0].pads.values()},
                         {"a.mp3", "b.mp3"})
        self.assertEqual({p.path for p in back[1].pads.values()}, {"c.mp3"})

    def test_a_page_that_cannot_hold_its_own_still_spills(self):
        """Never lose a pad beats never add a page."""
        pages = [pc.Page(pads={(r, c): pc.CartPad(path=f"{r}_{c}.mp3")
                               for r in range(6) for c in range(8)})]
        back, moved = pc.resize_grid(pages, (2, 2))
        self.assertEqual(moved, 44)
        self.assertEqual(pc.pad_count(back), 48)
        self.assertEqual(len(back), 12)

    def test_the_pads_that_still_fit_do_not_move_at_all(self):
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path="stay.mp3"),
                               (7, 7): pc.CartPad(path="move.mp3")})]
        back, _moved = pc.resize_grid(pages, (4, 4))
        self.assertEqual(back[0].pads[(0, 0)].path, "stay.mp3")


class RegridFileCapTest(unittest.TestCase):
    """A shrink that needs more pages than cartwall.json is read back with would
    lose every pad past them on the next start — the layout is refused instead."""

    def setUp(self):
        self.w = gc.CartwallWidget()
        self.addCleanup(reap_widget, self.w)
        # 3 full 10 × 6 pages: 180 pads, which a 2 × 2 grid needs 45 pages for.
        self.pages = [pc.Page(pads={(r, c): pc.CartPad(path=f"{p}_{r}_{c}.mp3")
                                    for r in range(6) for c in range(10)})
                      for p in range(3)]
        self.w.set_wall((10, 6), self.pages)
        self.told = []
        patcher = mock.patch.object(ask, "inform", lambda *a: self.told.append(a[2]))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_shrink_past_the_file_cap_keeps_the_wall(self):
        self.w._on_size_picked(pc.GRID_SIZES.index((2, 2)))
        self.assertEqual(self.w.grid(), (10, 6))
        self.assertEqual(self.w.size_box.currentIndex(),
                         pc.GRID_SIZES.index((10, 6)))
        back = pc.load_doc(pc.dump_doc(self.w.grid(), self.w.pages(), 0))
        self.assertEqual(pc.pad_count(back.pages), 180)
        self.assertEqual(len(self.told), 1)

    def test_a_shrink_that_fits_still_happens(self):
        self.w._on_size_picked(pc.GRID_SIZES.index((8, 6)))
        self.assertEqual(self.w.grid(), (8, 6))
        self.assertEqual(pc.pad_count(self.w.pages()), 180)
        self.assertEqual(self.told, [])


class PageCapTest(unittest.TestCase):
    """Pages are made deliberately: ▶ turns them, ➕ creates them, and the ones
    nobody filled do not come back."""

    def test_the_nav_never_creates_a_page(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        before = len(w.pages())
        for _ in range(6):
            w.step_page(1)
        self.assertEqual(len(w.pages()), before)
        self.assertEqual(w.current_page(), before - 1)

    def test_the_add_button_appends_a_page_and_goes_to_it(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        before = len(w.pages())
        w._add_page()
        self.assertEqual(len(w.pages()), before + 1)
        self.assertEqual(w.current_page(), before)

    def test_adding_stops_at_the_cap(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        for _ in range(pc.MAX_PAGES + 4):
            w._add_page()
        self.assertEqual(len(w.pages()), pc.MAX_PAGES)
        self.assertFalse(w.add_btn.isEnabled())

    def test_the_last_page_can_never_be_removed(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        w.set_wall(pc.DEFAULT_GRID, [pc.blank_page()])
        for _ in range(3):
            w._remove_page()
        self.assertEqual(len(w.pages()), 1)
        self.assertFalse(w.rm_btn.isEnabled())

    def test_removing_a_page_drops_it_and_steps_back(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        w.set_wall(pc.DEFAULT_GRID,
                   [pc.Page(name="Fanfaren"), pc.Page(name="Gone")], page=1)
        w._remove_page()
        self.assertEqual([p.name for p in w.pages()], ["Fanfaren"])
        self.assertEqual(w.current_page(), 0)

    def test_a_page_with_pads_asks_before_it_goes(self):
        """There is no undo on the wall, and those pads were set up for a
        tournament."""
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        for answer, left in ((False, 2), (True, 1)):
            w.set_wall(pc.DEFAULT_GRID, [
                pc.blank_page(),
                pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3")})], page=1)
            with _answer(answer):
                w._remove_page()
            self.assertEqual(len(w.pages()), left)

    def test_an_empty_page_goes_without_a_question(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        w.set_wall(pc.DEFAULT_GRID, [pc.blank_page(), pc.blank_page()], page=1)
        w._remove_page()        # a real question here would hang the suite
        self.assertEqual(len(w.pages()), 1)

    def test_one_page_shows_no_arrows(self):
        """'if we have only one page you should not show the arrow left and
        right from Main, only if we have more than one page'."""
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        w.set_wall(pc.DEFAULT_GRID, [pc.Page(name="Main")])
        self.assertTrue(w.prev_btn.isHidden())
        self.assertTrue(w.next_btn.isHidden())

    def test_a_second_page_brings_the_arrows_back(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        w.set_wall(pc.DEFAULT_GRID, [pc.Page(name="Main")])
        w._add_page()
        self.assertFalse(w.prev_btn.isHidden())
        self.assertFalse(w.next_btn.isHidden())
        w._remove_page()
        self.assertTrue(w.prev_btn.isHidden())
        self.assertTrue(w.next_btn.isHidden())

    def test_the_add_button_is_edit_mode_only(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        w.show()
        self.addCleanup(w.hide)
        w._set_edit(False)
        self.assertFalse(w.add_btn.isVisible())
        self.assertFalse(w.rm_btn.isVisible())
        w._set_edit(True)
        self.assertTrue(w.add_btn.isVisible())
        self.assertTrue(w.rm_btn.isVisible())

    def test_turning_the_page_is_saved(self):
        """dump_doc stores the current page, so the turn has to reach the file —
        or the wall reopens on whichever page the last pad edit left up."""
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        saved = []
        w.changed.connect(lambda: saved.append(w.current_page()))
        w.step_page(1)
        w.step_page(-1)
        self.assertEqual(saved, [1, 0])

    def test_a_wall_full_of_empty_pages_comes_back_as_two(self):
        """An older build's resize left a page per spill. Eleven pages, eight of
        them empty, is the wall this was found on."""
        pages = [pc.Page(name="hh", pads={(0, 0): pc.CartPad(path="a.mp3")}),
                 pc.Page(pads={(0, 0): pc.CartPad(path="b.mp3")})]
        pages += [pc.blank_page() for _ in range(9)]
        doc = pc.load_doc(pc.dump_doc((2, 6), pages, 0))
        self.assertEqual(len(doc.pages), 2)
        self.assertEqual(pc.pad_count(doc.pages), 2)
        self.assertEqual(doc.pages[0].name, "hh")

    def test_pages_the_user_filled_survive_a_reload(self):
        """The counterpart to the trim: ➕ is only worth having if the page is
        still there next time."""
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path=f"{i}.mp3")})
                 for i in range(5)]
        doc = pc.load_doc(pc.dump_doc((2, 6), pages, 0))
        self.assertEqual(len(doc.pages), 5)
        self.assertEqual(pc.pad_count(doc.pages), 5)

    def test_pads_past_the_cap_move_up_when_there_is_room(self):
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path=f"{i}.mp3")})
                 for i in range(pc.MAX_PAGES + 3)]
        doc = pc.load_doc(pc.dump_doc((2, 6), pages, 0))
        self.assertEqual(len(doc.pages), pc.MAX_PAGES)
        self.assertEqual(pc.pad_count(doc.pages), pc.MAX_PAGES + 3)

    def test_a_page_that_cannot_be_packed_away_is_kept(self):
        """The cap limits what the nav CREATES. It never licenses dropping a
        pad, so a wall that is genuinely full keeps its pages."""
        full = [pc.Page(pads={(r, c): pc.CartPad(path=f"{i}_{r}_{c}.mp3")
                              for r in range(2) for c in range(2)})
                for i in range(pc.MAX_PAGES + 2)]
        doc = pc.load_doc(pc.dump_doc((2, 2), full, 0))
        self.assertEqual(len(doc.pages), pc.MAX_PAGES + 2)
        self.assertEqual(pc.pad_count(doc.pages), (pc.MAX_PAGES + 2) * 4)

    def test_the_small_grids_are_offered(self):
        for grid in ((2, 2), (2, 4), (2, 6)):
            self.assertIn(grid, pc.GRID_SIZES)

    def test_packing_onto_one_page_shows_every_pad_at_once(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        saved = []
        w.changed.connect(lambda: saved.append(1))
        w.set_wall((2, 8), [
            pc.Page(name="Fanfaren", pads={(0, 0): pc.CartPad(path="a.mp3")}),
            pc.Page(pads={(0, 0): pc.CartPad(path="b.mp3"),
                          (3, 1): pc.CartPad(path="c.mp3")})])
        w._pack_one_page()
        self.assertEqual(len(w.pages()), 1)
        self.assertEqual(pc.pad_count(w.pages()), 3)
        self.assertEqual(w.pages()[0].name, "Fanfaren")
        self.assertTrue(saved)          # the packed wall is written out


if __name__ == "__main__":
    unittest.main()
