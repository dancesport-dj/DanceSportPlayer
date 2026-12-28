"""▶ The cartwall pad queue: Ctrl+click pads into a list that plays itself.

Run:  py -m unittest tests.player.test_cartwall_queue -v

The order lives ON the pad (`CartPad.queue`, 0 = not queued), so every move,
swap, page move, turn or resize carries it along without a line of rekeying,
and clearing a pad takes it out of the queue with it.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_cart_queue_"))

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from planner.playing import cartwall as pc
from planner.playing.cartwall import CartPad, Page
from player.audio import cart_voices
from player.audio.between_dances import BetweenDances
from player.widgets import cart_edit, cart_pages
from player.widgets import cart_pad as cp
from player.widgets import cartwall as gc
from player.window.main_cartwall import CartwallMixin
from tests.player.test_cartwall_voices import _factory, _pad, _VoiceCase
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication(sys.argv)


def _wall(*cells) -> list[Page]:
    """One page, a 🎶 pad per (row, col) named after its cell: only those
    may be queued."""
    return [Page(pads={cell: CartPad(path=f"{cell[0]}{cell[1]}.mp3", background=True)
                       for cell in cells}), pc.blank_page()]


class OnlyBackgroundTest(unittest.TestCase):
    """Marcel 2026-12-06: "only background tagged music can be put into a
    queue so the play and stop functions correctly". A title starting
    holds or stops a 🎶 pad; a jingle in the run would play on under it."""

    # ===== Acceptance criteria =====

    def test_a_pad_without_background_cannot_join_the_queue(self):
        pages = _wall((0, 0))
        pages[0].pads[(0, 0)].background = False
        self.assertFalse(pc.toggle_queue(pages, 0, (0, 0)))
        self.assertEqual(pages[0].pads[(0, 0)].queue, 0)
        self.assertEqual(pc.queued(pages), [])

    def test_a_queued_pad_that_lost_background_drops_out_of_the_run(self):
        """An old wall, or 🎶 unticked later in the pad dialog."""
        pages = _wall((0, 0), (0, 1))
        pc.toggle_queue(pages, 0, (0, 0))
        pc.toggle_queue(pages, 0, (0, 1))
        pages[0].pads[(0, 0)].background = False
        self.assertEqual([c for _p, c, _pad in pc.queued(pages)], [(0, 1)])
        self.assertEqual(pc.queue_next(pages, 0)[:2], (0, (0, 1)))

    # ===== Core behavior =====

    def test_such_a_pad_can_still_be_taken_out(self):
        pages = _wall((0, 0))
        pad = pages[0].pads[(0, 0)]
        pad.queue, pad.background = 1, False
        self.assertFalse(pc.toggle_queue(pages, 0, (0, 0)))
        self.assertEqual(pad.queue, 0)


class ToggleTest(unittest.TestCase):

    def test_order_is_the_order_of_the_clicks(self):
        pages = _wall((0, 0), (0, 1), (1, 0))
        for cell in ((1, 0), (0, 0), (0, 1)):
            self.assertTrue(pc.toggle_queue(pages, 0, cell))
        self.assertEqual([c for _p, c, _pad in pc.queued(pages)],
                         [(1, 0), (0, 0), (0, 1)])
        self.assertEqual(pc.queue_ranks(pages),
                         {(0, (1, 0)): 1, (0, (0, 0)): 2, (0, (0, 1)): 3})

    def test_a_second_click_takes_it_out_and_closes_the_gap(self):
        pages = _wall((0, 0), (0, 1), (1, 0))
        for cell in ((0, 0), (0, 1), (1, 0)):
            pc.toggle_queue(pages, 0, cell)
        self.assertFalse(pc.toggle_queue(pages, 0, (0, 1)))
        self.assertEqual(pages[0].pads[(0, 1)].queue, 0)
        self.assertEqual(pc.queue_ranks(pages),
                         {(0, (0, 0)): 1, (0, (1, 0)): 2})

    def test_back_in_goes_to_the_end(self):
        pages = _wall((0, 0), (0, 1))
        pc.toggle_queue(pages, 0, (0, 0))
        pc.toggle_queue(pages, 0, (0, 1))
        pc.toggle_queue(pages, 0, (0, 0))
        pc.toggle_queue(pages, 0, (0, 0))
        self.assertEqual(pc.queue_ranks(pages),
                         {(0, (0, 1)): 1, (0, (0, 0)): 2})

    def test_an_empty_cell_is_not_queued(self):
        pages = _wall((0, 0))
        self.assertFalse(pc.toggle_queue(pages, 0, (1, 1)))
        self.assertEqual(pc.queued(pages), [])

    def test_the_queue_spans_pages(self):
        pages = _wall((0, 0))
        pages[1].pads[(0, 0)] = CartPad(path="p2.mp3", background=True)
        pc.toggle_queue(pages, 1, (0, 0))
        pc.toggle_queue(pages, 0, (0, 0))
        self.assertEqual([(p, c) for p, c, _pad in pc.queued(pages)],
                         [(1, (0, 0)), (0, (0, 0))])

    def test_a_full_volume_bed_joins_at_the_bed_volume(self):
        # Marcel: "if i have 3 backgroudn items in list queue and add a 4 it
        # doent get the 50% value" - only a 🎶 pad still at 100 % is turned down.
        pages = _wall((0, 0), (0, 1))
        pages[0].pads[(0, 1)].volume = 0.8
        for cell in ((0, 0), (0, 1)):
            pc.toggle_queue(pages, 0, cell, bed_volume=0.5)
        self.assertEqual(pages[0].pads[(0, 0)].volume, 0.5)
        self.assertEqual(pages[0].pads[(0, 1)].volume, 0.8)   # set by hand

    def test_taking_a_bed_out_leaves_its_volume(self):
        pages = _wall((0, 0))
        pad = pages[0].pads[(0, 0)]
        pad.background = True
        pad.queue = 1
        self.assertFalse(pc.toggle_queue(pages, 0, (0, 0), bed_volume=0.5))
        self.assertEqual(pad.volume, 1.0)


class NextTest(unittest.TestCase):

    def setUp(self):
        self.pages = _wall((0, 0), (0, 1), (1, 0))
        for cell in ((0, 0), (0, 1), (1, 0)):
            pc.toggle_queue(self.pages, 0, cell)

    def nxt(self, cell):
        return pc.queue_next(self.pages, self.pages[0].pads[cell].queue)[:2]

    def test_the_next_one_in_click_order(self):
        self.assertEqual(self.nxt((0, 0)), (0, (0, 1)))
        self.assertEqual(self.nxt((0, 1)), (0, (1, 0)))

    def test_after_the_last_it_wraps_to_the_first(self):
        self.assertEqual(self.nxt((1, 0)), (0, (0, 0)))

    def test_a_single_queued_pad_follows_itself(self):
        pages = _wall((0, 0), (0, 1))
        pc.toggle_queue(pages, 0, (0, 1))
        pos = pages[0].pads[(0, 1)].queue
        self.assertEqual(pc.queue_next(pages, pos)[:2], (0, (0, 1)))

    def test_the_running_pad_taken_out_still_hands_on_to_its_follower(self):
        pos = self.pages[0].pads[(0, 1)].queue
        pc.toggle_queue(self.pages, 0, (0, 1))
        self.assertEqual(pc.queue_next(self.pages, pos)[:2], (0, (1, 0)))

    def test_the_running_pad_cleared_still_hands_on_to_its_follower(self):
        pos = self.pages[0].pads[(1, 0)].queue
        pc.clear_pad(self.pages, 0, (1, 0))
        self.assertEqual(pc.queue_next(self.pages, pos)[:2], (0, (0, 0)))

    def test_nothing_queued_is_none(self):
        self.assertIsNone(pc.queue_next(_wall((0, 0)), 0))


class TheQueueFollowsThePadTest(unittest.TestCase):

    def setUp(self):
        self.pages = _wall((0, 0), (0, 1), (1, 1))
        pc.toggle_queue(self.pages, 0, (0, 1))
        pc.toggle_queue(self.pages, 0, (0, 0))

    def order(self, pages=None):
        return [pad.path for _p, _c, pad in pc.queued(pages or self.pages)]

    def test_a_swap_keeps_the_order_with_the_pads(self):
        pc.move_pad(self.pages, 0, (0, 0), 0, (0, 1))
        self.assertEqual(self.order(), ["01.mp3", "00.mp3"])

    def test_a_move_to_another_page_keeps_it_queued(self):
        pc.move_to_page(self.pages, [(0, (0, 1))], 1, (2, 2))
        self.assertEqual(self.order(), ["01.mp3", "00.mp3"])
        self.assertEqual(pc.queued(self.pages)[0][0], 1)

    def test_turning_the_wall_keeps_it(self):
        _grid, pages = pc.transpose((2, 2), self.pages)
        self.assertEqual(self.order(pages), ["01.mp3", "00.mp3"])

    def test_a_cleared_pad_leaves_the_queue(self):
        pc.clear_pad(self.pages, 0, (0, 1))
        self.assertEqual(self.order(), ["00.mp3"])

    def test_it_is_saved_and_read_back(self):
        doc = pc.load_doc(pc.dump_doc((2, 2), self.pages, 0))
        self.assertEqual(self.order(doc.pages), ["01.mp3", "00.mp3"])

    def test_a_pad_that_is_not_queued_writes_nothing_extra(self):
        doc = pc.dump_doc((2, 2), self.pages, 0)
        self.assertNotIn("queue", doc["pages"][0]["pads"]["1,1"])

    def test_a_junk_number_in_the_file_is_not_queued(self):
        for junk in ("x", -3, None, 2.5j):
            pad = pc.load_doc({"version": pc.CARTWALL_VERSION, "pages": [
                {"pads": {"0,0": {"path": "a.mp3", "queue": junk}}}]}).pages[0].pads[(0, 0)]
            self.assertEqual(pad.queue, 0, junk)


class PadEndedTest(_VoiceCase):
    """padEnded is the queue's cue: only a pad that ran out on its own."""

    def setUp(self):
        super().setUp()
        self.ended = []
        self.v.padEnded.connect(self.ended.append)

    def test_a_pad_that_runs_out_says_so(self):
        self.v.fire((0, 0, 0), _pad())
        self._end_of_media(self._voice((0, 0, 0)))
        self.assertEqual(self.ended, [(0, 0, 0)])
        self.assertEqual(self._live(), [])   # its voice is free for the next one

    def test_a_looping_pad_never_runs_out(self):
        self.v.fire((0, 0, 0), _pad(loop=True))
        self._end_of_media(self._voice((0, 0, 0)))
        self.assertEqual(self.ended, [])

    def test_a_queued_loop_edited_while_it_plays_still_runs_out(self):
        key = (0, 0, 0)
        host = mock.Mock(cart_voices=self.v)
        host.cartwall.queue_run.return_value = (key, 1)
        self.v.fire(key, _pad(loop=False))   # the run strips the 🔁, as _cart_run_from does
        CartwallMixin._on_cart_pad_refreshed(host, key, _pad(loop=True, volume=0.5))
        self._end_of_media(self._voice(key))
        self.assertEqual(self.ended, [key])   # the queue goes on to the next pad

    def test_a_stopped_pad_did_not_run_out(self):
        self.v.fire((0, 0, 0), _pad())
        self.v.stop((0, 0, 0))
        self._end_of_media(self._voice((0, 0, 0)))   # the tail of its fade
        self._drain_fades()
        self.assertEqual(self.ended, [])

    def test_a_file_that_cannot_play_did_not_run_out(self):
        from PySide6.QtMultimedia import QMediaPlayer
        self.v.fire((0, 0, 0), _pad())
        self._voice((0, 0, 0)).player.mediaStatusChanged.emit(
            QMediaPlayer.MediaStatus.InvalidMedia)
        self.assertEqual(self.ended, [])


def _samples(*names) -> dict[str, str]:
    """Real files: a pad whose sample is gone is skipped by the run."""
    folder = tempfile.mkdtemp(prefix="dp_cart_queue_fx_")
    out = {}
    for name in names:
        out[name] = os.path.join(folder, f"{name}.mp3")
        open(out[name], "wb").close()
    return out


class _QueueWallCase(unittest.TestCase):
    """A 2 × 2 wall with 🎶 pads a, b, c on its first page."""

    def setUp(self):
        self.files = _samples("a", "b", "c")
        page = Page(pads={(0, 0): CartPad(path=self.files["a"], background=True),
                          (0, 1): CartPad(path=self.files["b"], background=True),
                          (1, 0): CartPad(path=self.files["c"], background=True)})
        self.w = gc.CartwallWidget()
        self.addCleanup(reap_widget, self.w)
        self.w.set_wall((2, 2), [page])
        self.saved = []
        self.w.changed.connect(lambda: self.saved.append(1))

    def button(self, key):
        return self.w.buttons[key]

    def ctrl_click(self, key):
        QTest.mouseClick(self.button(key), Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.ControlModifier)

    def badge(self, key):
        lbl = self.button(key).queue_lbl
        if lbl.isHidden():
            return ""
        text = lbl.text()   # ▶ and ≡ are pictures: read them back as the glyph
        for glyph in "▶≡":
            text = text.replace(cp.queue_mark_html(glyph), glyph)
        return text


class PadQueueClickTest(_QueueWallCase):

    def test_only_a_background_pad_offers_the_queue_in_its_tooltip(self):
        self.assertIn("into the ▶ queue", self.button((0, 0, 0)).toolTip())
        pad = self.w.pad_at((0, 0, 0))
        pad.background = False
        self.button((0, 0, 0)).set_pad(pad)
        self.assertNotIn("▶ queue", self.button((0, 0, 0)).toolTip())

    def test_ctrl_click_on_a_jingle_says_why_and_queues_nothing(self):
        self.w.pad_at((0, 0, 0)).background = False
        with mock.patch.object(gc.QToolTip, "showText") as tip:
            self.ctrl_click((0, 0, 0))
        self.assertEqual(self.badge((0, 0, 0)), "")
        self.assertEqual(self.saved, [])
        self.assertIn("Only background pads", tip.call_args.args[1])

    def test_ctrl_click_queues_and_numbers_without_firing(self):
        fired = []
        self.w.padClicked.connect(fired.append)
        self.ctrl_click((0, 1, 0))
        self.ctrl_click((0, 0, 0))
        self.assertEqual(fired, [])
        self.assertEqual(self.badge((0, 1, 0)), "≡ 1")
        self.assertEqual(self.badge((0, 0, 0)), "≡ 2")
        self.assertEqual(self.badge((0, 0, 1)), "")
        self.assertTrue(self.saved)        # the queue is kept in cartwall.json

    def test_the_queue_edge_is_a_deeper_blue_than_a_running_pad(self):
        # Marcel: orange read too close to ✏'s amber — a queued pad must not
        # look like part of the edit, so it is blue, deeper than "running".
        self.ctrl_click((0, 0, 0))
        accent = cp.QUEUE_ACCENT
        self.assertIn(f"2px solid {accent}", self.button((0, 0, 0)).styleSheet())
        r, g, b = (int(accent[i:i + 2], 16) for i in (1, 3, 5))
        self.assertGreater(b, max(r, g))
        band = "#{:02x}{:02x}{:02x}".format(*cp.PLAYED_BAND[:3])
        self.assertLess(cp._luma(accent), cp._luma(band))
        self.assertLess(cp._luma(accent), cp._luma(cp.PLAY_BORDER))

    def test_a_full_volume_bed_ctrl_clicked_in_gets_the_bed_volume(self):
        bed = self.w.pad_at((0, 0, 0))
        bed.background = True
        self.w.set_background_volume(0.3)
        refreshed = []
        self.w.padRefreshed.connect(lambda key, pad: refreshed.append(key))
        self.ctrl_click((0, 0, 0))
        self.assertEqual(bed.volume, 0.3)
        self.assertEqual(refreshed, [(0, 0, 0)])    # a playing bed hears it
        self.assertIn("30%", self.button((0, 0, 0))._title.text())

    def test_a_second_ctrl_click_takes_it_out(self):
        self.ctrl_click((0, 0, 0))
        self.ctrl_click((0, 0, 1))
        self.ctrl_click((0, 0, 0))
        self.assertEqual(self.badge((0, 0, 0)), "")
        self.assertEqual(self.badge((0, 0, 1)), "≡ 1")

    def test_a_plain_click_still_fires(self):
        fired = []
        self.w.padClicked.connect(fired.append)
        QTest.mouseClick(self.button((0, 0, 0)), Qt.MouseButton.LeftButton)
        self.assertEqual(fired, [(0, 0, 0)])

    def test_ctrl_click_on_an_empty_pad_does_nothing(self):
        self.ctrl_click((0, 1, 1))
        self.assertEqual(pc.queued(self.w.pages()), [])
        self.assertEqual(self.saved, [])

    def test_in_edit_mode_the_badge_stays(self):
        """Marcel 2026-12-06: "if we are in edit mode of cartwall we need to
        also see background badges/queue icons"."""
        self.ctrl_click((0, 0, 0))
        self.w._set_edit(True)
        self.assertEqual(self.badge((0, 0, 0)), "≡ 1")
        self.assertIn(f"2px solid {cp.QUEUE_ACCENT}", self.button((0, 0, 0)).styleSheet())

    def test_in_edit_mode_ctrl_click_still_selects(self):
        self.ctrl_click((0, 0, 0))
        self.w._set_edit(True)
        self.ctrl_click((0, 0, 1))
        self.assertEqual(self.w.selection(), {(0, 0, 1)})
        self.assertEqual(self.w.pad_at((0, 0, 1)).queue, 0)

    def test_the_badge_survives_a_page_turn(self):
        self.ctrl_click((0, 0, 1))
        self.w.step_page(1)
        self.w.step_page(-1)
        self.assertEqual(self.badge((0, 0, 1)), "≡ 1")

    def test_the_running_pad_shows_its_play_mark(self):
        self.ctrl_click((0, 0, 0))
        self.w.set_playing((0, 0, 0), True)
        self.w.set_queue_run((0, 0, 0), self.w.pad_at((0, 0, 0)).queue)
        self.assertEqual(self.badge((0, 0, 0)), "▶ 1")
        self.w.end_queue_run()
        self.assertEqual(self.badge((0, 0, 0)), "≡ 1")

class OverriddenLoopTest(_QueueWallCase):
    """Marcel: a queued pad still showed ∞ and 🔁 though the run plays it
    once — what the queue overrides is struck through in red. The thin
    strike was hard to see on a pad, so it is a bold red ✕ on the 🔁 now:
    painted over it, not set beside it.

    Only with a second pad in the queue, see LoneQueueTest."""

    def setUp(self):
        super().setUp()
        self.w.set_wall((2, 2), [Page(pads={
            (0, 0): CartPad(path=self.files["a"], loop=True, background=True),
            (0, 1): CartPad(path=self.files["b"], background=True)})])
        self.ctrl_click((0, 0, 1))

    def title(self):
        return self.button((0, 0, 0))._title.text()

    def test_a_queued_loop_is_crossed_out_in_red(self):
        self.ctrl_click((0, 0, 0))
        self.assertIn(cp.loop_overridden_html(), self.title())
        self.assertIn("<img src='data:image/png;base64,", self.title())
        # One mark, not a 🔁 with a ✕ next to it.
        self.assertNotIn("🔁", self.title())
        self.assertNotIn("✕", self.title())
        self.assertNotIn("<s ", self.title())
        self.assertIn("plays once", self.button((0, 0, 0)).toolTip())

    def test_the_cross_lies_on_the_loop(self):
        """Red where the ✕'s strokes cross, at the 🔁's centre, and the 🔁
        itself drawn under it."""
        img = cp.loop_overridden_image()
        mid = img.pixelColor(img.width() // 2, img.height() // 2)
        self.assertGreater(mid.red(), 180)
        self.assertLess(mid.green(), 90)
        other = {(c.red() // 32, c.green() // 32, c.blue() // 32)
                 for x in range(img.width()) for y in range(img.height())
                 if (c := img.pixelColor(x, y)).alpha() > 200
                 and not (c.red() > 180 and c.green() < 90)}
        self.assertTrue(other, "the 🔁 is under the ✕")

    def test_out_of_the_queue_it_is_a_plain_loop_again(self):
        self.ctrl_click((0, 0, 0))
        self.ctrl_click((0, 0, 0))
        self.assertIn(" 🔁", self.title())
        self.assertNotIn("<img", self.title())

    def test_in_edit_mode_the_loop_stays_struck(self):
        """The queue badge shows in ✏ too, so does what the queue overrides."""
        self.ctrl_click((0, 0, 0))
        self.w._set_edit(True)
        self.assertIn(cp.loop_overridden_html(), self.title())

    def test_the_run_counts_the_looping_pad_down(self):
        btn = self.button((0, 0, 0))
        btn.set_playing(True)
        btn.set_remaining(5000, 0.5)
        self.assertEqual(btn.time.text(), "∞")
        self.ctrl_click((0, 0, 0))
        self.w.set_queue_run((0, 0, 0), self.w.pad_at((0, 0, 0)).queue)
        btn.set_remaining(5000, 0.5)
        self.assertEqual(btn.time.text(), cp.fmt_ms(5000))


class LoneQueueTest(_QueueWallCase):
    """Marcel's list, 8.2: "show the red X on the endless icon only if the queue
    has more than 1 element. With only one element, that element is still playing
    endlessly." A lone queued pad follows itself, so the ✕ would be a lie."""

    def setUp(self):
        super().setUp()
        self.w.set_wall((2, 2), [Page(pads={
            (0, 0): CartPad(path=self.files["a"], loop=True, background=True),
            (0, 1): CartPad(path=self.files["b"], background=True)})])
        self.btn = self.button((0, 0, 0))

    def title(self):
        return self.btn._title.text()

    def test_alone_in_the_queue_the_loop_stays_a_plain_loop(self):
        self.ctrl_click((0, 0, 0))
        self.assertIn(" 🔁", self.title())
        self.assertNotIn("<img", self.title())

    def test_alone_the_tooltip_does_not_promise_one_play(self):
        self.ctrl_click((0, 0, 0))
        self.assertNotIn("plays once", self.btn.toolTip())
        self.assertIn("place 1", self.btn.toolTip())

    def test_alone_it_shows_endless_while_it_runs(self):
        self.ctrl_click((0, 0, 0))
        self.btn.set_playing(True)
        self.w.set_queue_run((0, 0, 0), self.w.pad_at((0, 0, 0)).queue)
        self.btn.set_remaining(5000, 0.5)
        self.assertEqual(self.btn.time.text(), "∞")

    def test_a_second_pad_joining_brings_the_cross(self):
        self.ctrl_click((0, 0, 0))
        self.ctrl_click((0, 0, 1))
        self.assertIn(cp.loop_overridden_html(), self.title())

    def test_the_second_pad_leaving_takes_it_away(self):
        self.ctrl_click((0, 0, 0))
        self.ctrl_click((0, 0, 1))
        self.ctrl_click((0, 0, 1))
        self.assertNotIn("<img", self.title())
        self.assertIn(" 🔁", self.title())


class PadEditQueueTest(_QueueWallCase):

    def test_editing_a_queued_pad_keeps_its_place(self):
        self.ctrl_click((0, 0, 1))
        pad = self.w.pad_at((0, 0, 1))

        class _Dlg:
            def __init__(self, *_a, **_kw):
                self.previewVolume = self.previewFire = mock.Mock()

            def exec(self):
                return cart_edit.QDialog.DialogCode.Accepted

            def pad(self):
                return CartPad(path=pad.path, label="new", background=True)

            def batch(self):
                return {}

        with mock.patch.object(cart_edit, "CartPadDialog", _Dlg):
            self.w._on_edit((0, 0, 1))
        self.assertEqual(self.w.pad_at((0, 0, 1)).label, "new")
        self.assertEqual(self.badge((0, 0, 1)), "≡ 1")


class _Status:
    def __init__(self):
        self.text = ""

    def showMessage(self, text, *_a):
        self.text = text


class _Desk(CartwallMixin):
    """Just enough window for the wall's fire path, on a stub voice pool."""

    # The window and its one desk in one.
    desks = property(lambda self: [self])

    def _acting_desk(self):
        return self

    def __init__(self, wall):
        me: Any = self
        me._settings = {}
        me.cartwall = wall
        me.cart_voices = cart_voices.CartVoices(voices=4, factory=_factory)
        me.cart_voices.set_level(1.0)
        me.cart_voices.padStopped.connect(self._on_cart_pad_stopped)
        me.cart_voices.padEnded.connect(self._on_cart_pad_ended)
        me.cart_voices.padFailed.connect(self._on_cart_pad_failed)
        me.cart_voices.bedsBack.connect(self._on_beds_back)
        wall.padCleared.connect(me.cart_voices.stop)
        wall.padClicked.connect(self._on_pad_clicked)
        wall.stopAll.connect(self._on_cart_stop_all)
        status = _Status()
        me.statusBar = lambda: status

    def _refresh_wake_lock(self):
        """The ☀ hold lives in DesktopMixin, not on this wall."""


class QueueRunTest(_QueueWallCase):

    def setUp(self):
        super().setUp()
        self.desk: Any = _Desk(self.w)
        self.v = self.desk.cart_voices
        self.addCleanup(self.v.shutdown)
        for key in ((0, 0, 1), (0, 1, 0), (0, 0, 0)):   # b, c, a
            self.ctrl_click(key)

    def tap(self, key):
        QTest.mouseClick(self.button(key), Qt.MouseButton.LeftButton)

    def playing(self):
        return sorted(self.v.playing_keys())

    def run_out(self, key):
        voice = self.v._voice_for(key)
        self.assertIsNotNone(voice, f"{key} is not playing")
        _VoiceCase._end_of_media(voice)

    def test_a_tap_on_a_queued_pad_plays_the_queue_on_from_it(self):
        self.tap((0, 1, 0))                      # c
        self.assertEqual(self.playing(), [(0, 1, 0)])
        self.run_out((0, 1, 0))
        self.assertEqual(self.playing(), [(0, 0, 0)])   # then a
        self.run_out((0, 0, 0))
        self.assertEqual(self.playing(), [(0, 0, 1)])   # wraps to b
        self.assertEqual(self.badge((0, 0, 1)), "▶ 1")

    def test_a_second_queued_pad_tapped_fades_the_first_out(self):
        # Marcel: "If one plays I can play another and both plays. Since it is
        # a queue it should only play one. So the other must fade out".
        self.tap((0, 0, 1))                      # b
        self.tap((0, 1, 0))                      # c
        self.assertFalse(self.v.is_playing((0, 0, 1)))   # fading out
        self.assertTrue(self.v.is_playing((0, 1, 0)))
        self.assertEqual(self.w.queue_run()[0], (0, 1, 0))

    def test_a_pad_outside_the_queue_is_not_faded_by_a_queued_tap(self):
        self.ctrl_click((0, 0, 0))               # a out of the queue
        self.tap((0, 0, 0))
        self.tap((0, 1, 0))                      # c, queued
        self.assertTrue(self.v.is_playing((0, 0, 0)))

    def test_a_queued_pad_s_loop_is_not_heard_inside_the_run(self):
        self.w.pad_at((0, 0, 1)).loop = True
        self.tap((0, 0, 1))
        self.assertFalse(self.v._voice_for((0, 0, 1)).pad.loop)
        self.run_out((0, 0, 1))
        self.assertEqual(self.playing(), [(0, 1, 0)])
        self.assertTrue(self.w.pad_at((0, 0, 1)).loop)   # the pad keeps its flag

    def test_a_lone_queued_pad_plays_again(self):
        self.ctrl_click((0, 1, 0))
        self.ctrl_click((0, 0, 0))
        self.tap((0, 0, 1))
        self.run_out((0, 0, 1))
        self.assertEqual(self.playing(), [(0, 0, 1)])

    def test_a_tap_on_the_running_pad_ends_the_run(self):
        self.tap((0, 0, 1))
        self.tap((0, 0, 1))
        self.assertIsNone(self.w.queue_run())
        self.run_out((0, 0, 1))                  # the tail of its fade
        self.assertEqual(self.playing(), [])

    def test_stop_all_ends_the_run(self):
        self.tap((0, 0, 1))
        self.w.stopAll.emit()
        self.assertIsNone(self.w.queue_run())

    def test_clearing_the_running_pad_ends_the_run(self):
        self.tap((0, 0, 1))
        self.w._on_clear((0, 0, 1))
        self.assertIsNone(self.w.queue_run(), "no pause would start music again")

    def test_a_file_dropped_on_the_running_pad_ends_the_run(self):
        self.tap((0, 0, 1))
        self.w._on_assigned((0, 0, 1), [self.files["a"]])
        self.assertIsNone(self.w.queue_run())

    def test_clearing_another_pad_leaves_the_run_alone(self):
        self.tap((0, 0, 1))
        self.w._on_clear((0, 1, 0))
        self.assertEqual(self.w.queue_run()[0], (0, 0, 1))

    def test_a_file_that_will_not_play_ends_the_run(self):
        self.tap((0, 0, 1))
        self.v._voice_for((0, 0, 1)).player.errorOccurred.emit(None, "no decoder")
        self.assertIsNone(self.w.queue_run())

    def test_a_pad_that_stops_the_others_ends_the_run(self):
        self.ctrl_click((0, 0, 0))               # a out of the queue…
        self.w.pad_at((0, 0, 0)).stops_others = True   # …and taking the floor
        self.tap((0, 0, 1))
        self.tap((0, 0, 0))
        self.assertIsNone(self.w.queue_run())

    def test_an_unqueued_pad_on_top_leaves_the_run_alone(self):
        self.ctrl_click((0, 0, 0))               # a out of the queue
        self.tap((0, 0, 1))
        self.tap((0, 0, 0))
        self.assertEqual(self.w.queue_run()[0], (0, 0, 1))
        self.run_out((0, 0, 0))
        self.assertEqual(self.playing(), [(0, 0, 1)])

    def test_a_missing_file_is_skipped_and_said(self):
        os.remove(self.files["c"])
        self.tap((0, 0, 1))
        self.run_out((0, 0, 1))
        self.assertEqual(self.playing(), [(0, 0, 0)])
        self.assertIn(self.files["c"], self.desk.statusBar().text)

    def test_nothing_left_to_play_stops_the_run(self):
        for name in "abc":
            os.remove(self.files[name])
        self.tap((0, 0, 1))
        self.assertEqual(self.playing(), [])
        self.assertIsNone(self.w.queue_run())

    def test_the_running_pad_taken_out_hands_on_to_its_follower(self):
        self.tap((0, 0, 1))                      # b, followed by c
        self.ctrl_click((0, 0, 1))
        self.assertEqual(self.playing(), [(0, 0, 1)])   # it plays to its end
        self.run_out((0, 0, 1))
        self.assertEqual(self.playing(), [(0, 1, 0)])


class ListenTest(_QueueWallCase):
    """▶ in the pad dialog: heard while the dialog is open."""

    def setUp(self):
        super().setUp()
        self.desk: Any = _Desk(self.w)
        self.v = self.desk.cart_voices
        self.addCleanup(self.v.shutdown)
        self.key = (0, 0, 1)

    def test_a_pad_that_already_plays_is_left_alone(self):
        self.v.fire(self.key, self.w.pad_at(self.key))
        player = self.v._voice_for(self.key).player
        player.setPosition(5000)
        self.v.last_fire.clear()
        self.desk._on_cart_preview_fire(self.key, True)
        self.assertEqual(player.position(), 5000)
        self.desk._on_cart_preview_fire(self.key, False)   # the dialog closes
        self.assertTrue(self.v.is_playing(self.key))

    def test_a_pad_the_dialog_started_stops_with_it(self):
        self.desk._on_cart_preview_fire(self.key, True)
        self.assertTrue(self.v.is_playing(self.key))
        self.desk._on_cart_preview_fire(self.key, False)
        self.assertFalse(self.v.is_playing(self.key))

    def test_a_pad_fired_again_after_the_preview_ended_plays_on(self):
        """Review 2026-12-24: the phone fires the pad while the dialog is still
        open, and closing the dialog stopped it."""
        self.desk._on_cart_preview_fire(self.key, True)
        self.v.stop(self.key)
        self.desk._on_cart_pad_stopped(self.key)
        self.v.last_fire.clear()
        self.v.fire(self.key, self.w.pad_at(self.key))
        self.desk._on_cart_preview_fire(self.key, False)
        self.assertTrue(self.v.is_playing(self.key))

    def test_a_pad_fired_again_while_it_fades_out_plays_on(self):
        """The voice comes back without ever having stopped."""
        self.desk._on_cart_preview_fire(self.key, True)
        self.v.wall_fade = 2000
        self.v.stop(self.key)
        self.v.last_fire.clear()
        self.v.fire(self.key, self.w.pad_at(self.key))
        self.desk._on_cart_preview_fire(self.key, False)
        self.assertTrue(self.v.is_playing(self.key))


class HeldPadMarkTest(_QueueWallCase):
    """⏸ A 🎶 pad paused under a title says so: in the ▶ queue the badge's
    ▶ turns into the pause mark ("⏸ 2"), outside it the mark takes the
    time's place and the time follows in grey ("⏸ 01:01").
    Marcel: "style it like the queue buttons if in queue", "the play next to
    desk icon is fine in size and style, paus should be same", "better would
    be instead and in () the time in grey", "show the length in grey,
    remove the ()"."""

    def middle(self, key):
        return self.button(key)._held_in_middle()

    def test_a_queued_pad_shows_pause_and_its_number(self):
        self.ctrl_click((0, 0, 0))
        self.w.set_queue_run((0, 0, 0), self.w.pad_at((0, 0, 0)).queue)
        self.w.set_playing((0, 0, 0), True)
        self.assertEqual(self.badge((0, 0, 0)), "▶ 1")
        self.w.set_held((0, 0, 0), True)
        self.assertEqual(
            self.badge((0, 0, 0)),
            f"{cp.held_html('#ffffff', cp.HELD_BADGE_PX, cp.HELD_BADGE_DROP)} 1")
        self.assertFalse(self.middle((0, 0, 0)),
                         "the badge says it, the middle stays the time")
        self.w.set_held((0, 0, 0), False)
        self.assertEqual(self.badge((0, 0, 0)), "▶ 1")

    def test_a_pad_outside_the_queue_shows_pause_and_its_time_in_grey(self):
        button = self.button((0, 0, 1))
        self.w.set_playing((0, 0, 1), True)
        button.set_remaining(61_000, 0.5)
        self.w.set_held((0, 0, 1), True)
        self.assertEqual(self.badge((0, 0, 1)), "")
        self.assertTrue(self.middle((0, 0, 1)))
        mark = cp.held_html(button.fg, cp.HELD_TIME_PX, cp.HELD_TIME_DROP)
        self.assertEqual(button.time.text(),
                         f"{mark} <span style='color:{cp.HELD_TIME_GREY}'>"
                         "01:01</span>")
        self.w.set_held((0, 0, 1), False)
        self.assertFalse(self.middle((0, 0, 1)))
        self.assertEqual(button.time.text(), "01:01")

    def test_the_held_time_keeps_counting_down(self):
        button = self.button((0, 0, 1))
        self.w.set_playing((0, 0, 1), True)
        self.w.set_held((0, 0, 1), True)
        button.set_remaining(59_000, 0.6)
        self.assertIn(">00:59<", button.time.text())

    def test_a_stopped_pad_drops_the_mark(self):
        self.w.set_playing((0, 0, 1), True)
        self.w.set_held((0, 0, 1), True)
        self.w.set_playing((0, 0, 1), False)
        self.assertFalse(self.middle((0, 0, 1)))

    def test_the_mark_survives_a_rebuilt_page(self):
        self.w.set_playing((0, 0, 1), True)
        self.w.set_held((0, 0, 1), True)
        self.w._rebuild()
        self.assertTrue(self.middle((0, 0, 1)))

    def test_the_mark_is_two_bars_no_wider_than_tall(self):
        self.assertIn("width='6'", cp.held_html("#ffffff", 8))

    def test_the_badge_mark_sits_as_low_as_the_play_mark(self):
        """Marcel: "pause icon in badge for queue still to high play icon and
        queue icon are lower positioned" — a clear margin above the bars
        moves the middle the badge aligns on down."""
        self.assertIn(f"height='{cp.HELD_BADGE_PX + cp.HELD_BADGE_DROP}'",
                      cp.held_html("#ffffff", cp.HELD_BADGE_PX, cp.HELD_BADGE_DROP))


class RevealTest(unittest.TestCase):
    """🎶 A background pad that starts by itself on a page not shown: the wall
    turns there and the pad's frame blinks. Marcel: "If a background track is
    triggered to play and not visible move the Cartwall to this page and make
    it visible by a short blinking frame"."""

    def setUp(self):
        files = _samples("a", "b")
        pages = [Page(pads={(0, 0): CartPad(path=files["a"])}),
                 Page(pads={(1, 1): CartPad(path=files["b"], background=True)})]
        self.w = gc.CartwallWidget()
        self.addCleanup(reap_widget, self.w)
        self.w.set_wall((2, 2), pages)

    # ===== Acceptance criteria =====

    def test_the_wall_turns_to_the_pad_s_page(self):
        self.w.reveal((1, 1, 1))
        self.assertEqual(self.w.current_page(), 1)

    def test_a_bed_coming_back_after_a_title_turns_the_wall_too(self):
        """Marcel 2026-12-06: "the auto switch … did only work on first try
        after i switch the cartwall to another page it didnt worked anymore"."""
        desk: Any = _Desk(self.w)
        voices = desk.cart_voices
        self.addCleanup(voices.shutdown)
        voices.fire((1, 1, 1), self.w.pad_at((1, 1, 1)), tapped=False)
        voices.set_music_playing(True)
        for _ in range(500):
            if not voices.bg_ramp.isActive():
                break
            voices._step_background()
        voices.set_music_playing(False)
        self.w.show_page(0)                      # the operator turned away
        voices.bg_hold.timeout.emit()
        self.assertEqual(self.w.current_page(), 1)

    def test_a_bed_coming_back_after_a_title_does_not_blink(self):
        """Marcel 2026-12-08: the blink when beds come back "can be
        misintepreted as fading in or out … we dont need it there"."""
        desk: Any = _Desk(self.w)
        voices = desk.cart_voices
        self.addCleanup(voices.shutdown)
        voices.fire((1, 1, 1), self.w.pad_at((1, 1, 1)), tapped=False)
        voices.set_music_playing(True)
        for _ in range(500):
            if not voices.bg_ramp.isActive():
                break
            voices._step_background()
        voices.set_music_playing(False)
        self.w.show_page(0)
        voices.bg_hold.timeout.emit()
        self.assertFalse(self.w.buttons[(1, 1, 1)].flashing)

    def test_the_pad_s_frame_blinks_and_stops(self):
        self.w.reveal((1, 1, 1))
        button = self.w.buttons[(1, 1, 1)]
        self.assertTrue(button.flashing)
        for _ in range(cart_pages.REVEAL_BLINKS * 2):
            self.w.reveal_timer.timeout.emit()
        self.assertFalse(button.flashing)
        self.assertFalse(self.w.reveal_timer.isActive())

    # ===== Core behavior =====

    def test_a_pad_on_the_page_shown_neither_turns_nor_blinks(self):
        self.w.reveal((0, 0, 0))
        self.assertEqual(self.w.current_page(), 0)
        self.assertFalse(self.w.buttons[(0, 0, 0)].flashing)

    def test_turning_the_page_mid_blink_leaves_no_frame_behind(self):
        """F68: the pad widgets are re-keyed on a page turn, so the blink lost
        its button and the frame stayed lit on whatever the cell held next."""
        self.w.reveal((1, 1, 1))
        button = self.w.buttons[(1, 1, 1)]
        self.w.show_page(0)
        for _ in range(cart_pages.REVEAL_BLINKS * 2):
            self.w.reveal_timer.timeout.emit()
        self.assertFalse(button.flashing)

    def test_the_flash_has_its_own_frame(self):
        self.w.reveal((1, 1, 1))
        self.assertIn(cp.FLASH_ACCENT, self.w.buttons[(1, 1, 1)].sheet)


class PauseStartsTheQueueTest(_QueueWallCase):
    """⏸ The pause between two titles starts the wall's ▶ queue of 🎶
    background pads, when it is not running. Marcel: "if we have a queue
    which is not running start it when pause song needed" — it replaces the
    pause music picked on the ▶ panel."""

    def setUp(self):
        super().setUp()
        self.desk: Any = _Desk(self.w)
        self.v = self.desk.cart_voices
        self.addCleanup(self.v.shutdown)
        for key in ((0, 0, 1), (0, 1, 0), (0, 0, 0)):   # b, c, a
            self.ctrl_click(key)
            self.w.pad_at(key).background = True

    def playing(self):
        return sorted(self.v.playing_keys())

    def on_air(self, deck, wishlists):
        from types import SimpleNamespace
        self.desk._deckset = SimpleNamespace(wishlists=wishlists)
        self.desk._engine_list = lambda: deck

    def test_a_wishlist_title_starts_no_background_pad(self):
        # Marcel: "Background starts playing from wishlist. But normally it
        # should only be from normal playlists or party".
        wish = object()
        self.on_air(wish, [wish, object()])
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [])
        self.assertIsNone(self.w.queue_run())

    def test_a_playlist_title_still_starts_them(self):
        self.on_air(object(), [object()])
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [(0, 0, 1)])

    def test_a_pause_pad_starting_by_itself_is_revealed(self):
        with mock.patch.object(self.w, "reveal") as reveal:
            self.desk._start_pause_pads()
        reveal.assert_called_once_with((0, 0, 1))

    def test_a_selected_pause_pad_is_revealed_too(self):
        self.drop_the_queue()
        self.w._on_select((0, 1, 0), False)
        with mock.patch.object(self.w, "reveal") as reveal:
            self.desk._start_pause_pads()
        reveal.assert_called_once_with((0, 1, 0))

    def test_it_starts_from_the_first_queued_pad(self):
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [(0, 0, 1)])
        self.assertEqual(self.w.queue_run()[0], (0, 0, 1))

    def test_a_running_queue_is_left_alone(self):
        QTest.mouseClick(self.button((0, 1, 0)), Qt.MouseButton.LeftButton)
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [(0, 1, 0)])

    def test_it_starts_from_the_first_background_pad(self):
        # A pad that is not 🎶 would go on playing over the next title.
        self.w.pad_at((0, 0, 1)).background = False
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [(0, 1, 0)])

    def test_a_queue_without_a_background_pad_is_not_started(self):
        for key in ((0, 0, 1), (0, 1, 0), (0, 0, 0)):
            self.w.pad_at(key).background = False
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [])
        self.assertIsNone(self.w.queue_run())

    def drop_the_queue(self):
        for key in ((0, 0, 1), (0, 1, 0), (0, 0, 0)):
            self.ctrl_click(key)

    def test_no_queue_and_nothing_selected_the_first_pad_does_not_play(self):
        # Marcel: with no queue the first background pad on the wall is not a
        # choice; only a selected one fills the pause.
        self.drop_the_queue()
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [])
        self.assertIsNone(self.w.queue_run())

    def test_no_queue_the_selected_background_pad_goes_first(self):
        self.drop_the_queue()
        self.w._on_select((0, 1, 0), False)
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [(0, 1, 0)])

    def test_a_selected_pad_without_the_tag_does_not_play(self):
        self.drop_the_queue()
        self.w.pad_at((0, 1, 0)).background = False
        self.w._on_select((0, 1, 0), False)
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [])

    def test_no_queue_and_no_background_pad_stays_silent(self):
        self.drop_the_queue()
        for key in ((0, 0, 1), (0, 1, 0), (0, 0, 0)):
            self.w.pad_at(key).background = False
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [])

    def test_a_queue_without_background_leaves_it_to_a_pad_outside(self):
        self.ctrl_click((0, 0, 0))
        self.w.pad_at((0, 0, 1)).background = False
        self.w.pad_at((0, 1, 0)).background = False
        self.w._on_select((0, 0, 0), False)
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [(0, 0, 0)])
        self.assertIsNone(self.w.queue_run())

    def test_a_pad_whose_file_is_gone_is_passed_over(self):
        self.drop_the_queue()
        self.w.pad_at((0, 0, 0)).path = self.files["a"] + ".gone"
        self.w._on_select((0, 0, 0), False)
        self.w._on_select((0, 0, 1), True)
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [(0, 0, 1)])

    def test_a_bed_already_going_is_left_alone(self):
        # Fired by hand, or held under the last title: it carries the pause.
        self.drop_the_queue()
        QTest.mouseClick(self.button((0, 1, 0)), Qt.MouseButton.LeftButton)
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [(0, 1, 0)])


class EndlessPadHoldsThePauseTest(_QueueWallCase):
    """🔁 An endless pad started by hand outside the queue is the pause music:
    the ▶ queue does not start over it, and comes next once it is stopped."""

    def setUp(self):
        super().setUp()
        self.files.update(_samples("d"))
        page = Page(pads={(0, 0): CartPad(path=self.files["a"], queue=1, background=True),
                          (0, 1): CartPad(path=self.files["b"], queue=2, background=True),
                          (1, 0): CartPad(path=self.files["c"]),
                          (1, 1): CartPad(path=self.files["d"], loop=True)})
        self.w.set_wall((2, 2), [page])
        self.desk: Any = _Desk(self.w)
        self.v = self.desk.cart_voices
        self.addCleanup(self.v.shutdown)
        self.desk._between = BetweenDances()
        self.desk._between.pending = (None, 0, Path("next.mp3"))   # type: ignore[assignment]
        QTest.mouseClick(self.button((0, 1, 1)), Qt.MouseButton.LeftButton)

    def playing(self):
        return sorted(self.v.playing_keys())

    def test_the_queue_does_not_start_over_it(self):
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [(0, 1, 1)])
        self.assertIsNone(self.w.queue_run())

    def test_the_queue_is_next_once_it_is_stopped(self):
        self.desk._start_pause_pads()
        self.v.stop((0, 1, 1))
        self.v._finish_fade(self.v._voice_for((0, 1, 1)))
        self.assertEqual(self.playing(), [(0, 0, 0)])
        self.assertEqual(self.w.queue_run()[0], (0, 0, 0))

    def fade_out(self, key):
        self.v._finish_fade(self.v._voice_for(key))

    def test_its_own_tap_brings_the_queue(self):
        QTest.mouseClick(self.button((0, 1, 1)), Qt.MouseButton.LeftButton)
        self.fade_out((0, 1, 1))
        self.assertEqual(self.playing(), [(0, 0, 0)])

    def test_stop_all_brings_silence_not_the_queue(self):
        self.w.stopAll.emit()
        self.fade_out((0, 1, 1))
        self.assertEqual(self.playing(), [])
        self.assertIsNone(self.w.queue_run())

    def test_a_pad_that_stops_the_others_has_the_floor_alone(self):
        self.w.pad_at((0, 1, 0)).stops_others = True
        QTest.mouseClick(self.button((0, 1, 0)), Qt.MouseButton.LeftButton)
        self.fade_out((0, 1, 1))
        self.assertEqual(self.playing(), [(0, 1, 0)])

    def test_after_a_stop_all_a_new_tap_and_stop_bring_the_queue_again(self):
        self.w.stopAll.emit()
        self.v.last_fire.clear()       # not the second half of a double-click
        QTest.mouseClick(self.button((0, 1, 1)), Qt.MouseButton.LeftButton)   # back up
        QTest.mouseClick(self.button((0, 1, 1)), Qt.MouseButton.LeftButton)   # and down
        self.fade_out((0, 1, 1))
        self.assertEqual(self.playing(), [(0, 0, 0)])

    def test_stopped_with_no_pause_running_the_queue_stays_off(self):
        self.desk._start_pause_pads()
        self.desk._between.pending = None
        self.v.stop((0, 1, 1))
        self.v._finish_fade(self.v._voice_for((0, 1, 1)))
        self.assertEqual(self.playing(), [])


class BedOutsideTheQueueHoldsThePauseTest(_QueueWallCase):
    """🎶 A background pad that is not in the ▶ queue, playing, is the pause
    music already. Marcel: it must not also start the queue."""

    def setUp(self):
        super().setUp()
        self.files.update(_samples("d"))
        page = Page(pads={(0, 0): CartPad(path=self.files["a"], queue=1, background=True),
                          (0, 1): CartPad(path=self.files["b"], queue=2, background=True),
                          (1, 0): CartPad(path=self.files["c"]),
                          (1, 1): CartPad(path=self.files["d"], background=True)})
        self.w.set_wall((2, 2), [page])
        self.desk: Any = _Desk(self.w)
        self.v = self.desk.cart_voices
        self.addCleanup(self.v.shutdown)
        self.desk._between = BetweenDances()
        self.desk._between.pending = (None, 0, Path("next.mp3"))   # type: ignore[assignment]

    def playing(self):
        return sorted(self.v.playing_keys())

    def test_the_queue_does_not_start_beside_it(self):
        QTest.mouseClick(self.button((0, 1, 1)), Qt.MouseButton.LeftButton)
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [(0, 1, 1)])
        self.assertIsNone(self.w.queue_run())

    def test_a_plain_pad_beside_the_queue_does_not_hold_it_back(self):
        QTest.mouseClick(self.button((0, 1, 0)), Qt.MouseButton.LeftButton)
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [(0, 0, 0), (0, 1, 0)])

    def test_without_a_bed_the_queue_starts(self):
        self.desk._start_pause_pads()
        self.assertEqual(self.playing(), [(0, 0, 0)])


if __name__ == "__main__":
    unittest.main()
