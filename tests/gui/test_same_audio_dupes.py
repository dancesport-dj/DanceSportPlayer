#!/usr/bin/env python3
"""Tests for ♊ the same audio twice in one list, wherever the file lies.

Run:  py -m unittest tests.gui.test_same_audio_dupes -v

The library lives on C: and on F:, and the DB knows both copies carry the very
same audio. A path-only "already in this list?" let the F: copy of a title in
next to its C: twin. Whatever the path, a title whose audio is already in the
list must not be added again — and a list that arrives holding such a pair
(an .m3u written before) is offered a clean-up, as is any list on demand.
"""
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import MethodType, SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_sameaudio_"))

from PySide6.QtCore import QObject, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from gui.dialogs.drop_duplicates_dialog import ADD, REMOVE_HELD, REMOVE_NEW, LateTwinsDialog
from gui.table.playlist_table import PlaylistTable
from planner.models import MusicEntry, RoundConfig
from planner.music import audio_cache, cache_writer
from planner.music.chroma_match import Chroma
from tests.db_support import use_scratch_db
from tests.planner.music.test_cache_writer import _HeldWriter
from tests.qt_test_support import reap_widget, stub_window_startup

AUDIO = bytes(range(256)) * 2048          # 512 KB of "music"


def _synchsafe_bytes(n: int) -> bytes:
    return bytes(((n >> 21) & 0x7f, (n >> 14) & 0x7f, (n >> 7) & 0x7f, n & 0x7f))


def _mp3(audio: bytes = AUDIO, tag: int = 0) -> bytes:
    """[ID3v2 tag of `tag` bytes] + audio — an edited tag changes the bytes only."""
    if not tag:
        return audio
    return b"ID3\x04\x00\x00" + _synchsafe_bytes(tag) + b"T" * tag + audio


class _ScratchDbTest(unittest.TestCase):
    """A real AudioCache over a throw-away DB, and files on two 'drives'."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_sameaudio_f_"))
        use_scratch_db(self, self.dir / "scratch.db")
        self.cache = audio_cache.AudioCache()

    def file(self, drive: str, name: str, data: bytes = _mp3()) -> Path:
        p = self.dir / drive / f"{name}.mp3"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p

    @staticmethod
    def entry(path: Path, dance: str = "LW") -> MusicEntry:
        return MusicEntry(path=path, title=path.stem, dance=dance, bpm=None)

    def table(self) -> PlaylistTable:
        t = PlaylistTable()
        self.addCleanup(reap_widget, t)
        t.cache = self.cache
        t.resize(700, 400)
        return t

    def static_deck(self, heats) -> PlaylistTable:
        """A one-round static deck of `heats` (lists of entries, None = empty)."""
        dances = ["LW"] if all(len(h) == 1 for h in heats) else ["LW", "PD"]
        t = self.table()
        t.load({"Vorrunde": [list(h) for h in heats]}, dances,
               [RoundConfig(name="Vorrunde", heats=len(heats), tier="early")],
               "S", play_cb=None, suggester=None, use_timbre=False)
        return t

    def songs(self, t) -> list[str]:
        return [str(e.path) for e in t.row_meta.entries()]


class AddIsRefusedTest(_ScratchDbTest):
    """A copy of a planned title never gets in, whichever way it is added."""

    def test_the_static_deck_asks_about_the_copy_from_the_other_drive(self):
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)")
        t = self.static_deck([[self.entry(c)], [None]])
        empty = next(r for r, m in enumerate(t.row_meta)
                     if m and not m.theme and m.entry is None)
        t._entry_for = lambda p: self.entry(Path(p))
        t._ask_held_drop = mock.Mock(
            side_effect=lambda _title, _lines, _choices, done: done(""))
        self.assertFalse(t._replace_row_with_path(empty, f))
        self.assertEqual(self.songs(t), [str(c)])
        t._ask_held_drop.assert_called_once()

    def test_the_player_list_refuses_the_copy_from_the_other_drive(self):
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)")
        t = self.table()
        t.load_player_list([self.entry(c)], "Order", play_cb=None)
        t._resolve_drop_entries = lambda files: [self.entry(Path(p)) for p in files]
        self.assertEqual(t._insert_warmup_files([f], t.rowCount()), 0)
        self.assertEqual(self.songs(t), [str(c)])

    def test_the_wishlist_refuses_the_copy_from_the_other_drive(self):
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)")
        t = self.table()
        t.load_wishlist([self.entry(c)], play_cb=None, suggester=None)
        t._resolve_drop_entries = lambda files: [self.entry(Path(p)) for p in files]
        self.assertEqual(t.insert_drop_files([f], t.rowCount()), 0)
        self.assertEqual(self.songs(t), [str(c)])

    def answer(self, answers):
        """Stands in for the Replace / Add too / Skip dialog: `answers` (or None =
        Cancel) is what the user picks, whatever is asked."""
        patcher = mock.patch.object(PlaylistTable, "_ask_drop_duplicates",
                                    return_value=answers)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def wishlist_with(self, *held):
        t = self.table()
        t.load_wishlist([self.entry(p) for p in held], play_cb=None, suggester=None)
        t._resolve_drop_entries = lambda files: [self.entry(Path(p)) for p in files]
        return t

    def player_list_with(self, *held):
        t = self.table()
        t.load_player_list([self.entry(p) for p in held], "Order", play_cb=None)
        t._resolve_drop_entries = lambda files: [self.entry(Path(p)) for p in files]
        return t

    def two_pairs(self):
        other = _mp3(bytes(reversed(AUDIO)))
        c1, c2 = self.file("C", "A (LW 1)"), self.file("C", "B (LW 2)", other)
        f1, f2 = self.file("F", "A (LW 1)"), self.file("F", "B (LW 2)", other)
        return c1, c2, f1, f2

    def test_two_copies_in_one_drop_are_asked_about_before_anything_is_added(self):
        c1, c2, f1, f2 = self.two_pairs()
        t = self.wishlist_with(c1, c2)
        ask = self.answer(["skip", "skip"])
        self.assertEqual(t.insert_drop_files([f1, f2], t.rowCount()), 0)
        ask.assert_called_once()
        pairs = ask.call_args.args[0]
        self.assertEqual([(str(p[0].path), str(p[1].path), p[2]) for p in pairs],
                         [(str(f1), str(c1), True), (str(f2), str(c2), True)])
        self.assertEqual(self.songs(t), [str(c1), str(c2)])

    def test_add_too_puts_the_copies_in(self):
        c1, c2, f1, f2 = self.two_pairs()
        t = self.wishlist_with(c1, c2)
        self.answer(["add", "add"])
        self.assertEqual(t.insert_drop_files([f1, f2], t.rowCount()), 2)
        self.assertEqual(self.songs(t), [str(c1), str(c2), str(f1), str(f2)])

    def test_replace_swaps_the_held_file_for_the_dropped_one(self):
        c1, c2, f1, f2 = self.two_pairs()
        t = self.wishlist_with(c1, c2)
        self.answer(["replace", "skip"])
        self.assertEqual(t.insert_drop_files([f1, f2], t.rowCount()), 1)
        self.assertEqual(self.songs(t), [str(c2), str(f1)])

    def test_a_title_that_left_while_the_question_was_open_stays_out(self):
        """The box does not stop the player: a finished title can be taken out
        of the list behind it, and the answer put it back in."""
        for kind in (self.wishlist_with, self.player_list_with):
            with self.subTest(kind.__name__):
                c1, c2, f1, f2 = self.two_pairs()
                c3 = self.file("C", "C (LW 3)", AUDIO[7:] + AUDIO[:7])
                t = kind(c1, c2, c3)

                def leaves(_pairs, t=t, first=c1):
                    t.drop_title_rows({r for r, m in t.row_meta.numbered()
                                       if m.entry.path == first})
                    return ["skip", "add"]
                insert = (t.insert_drop_files if t.flat_mode else t._insert_warmup_files)
                with mock.patch.object(t, "_ask_drop_duplicates", side_effect=leaves):
                    self.assertEqual(insert([f1, f2], t.row_meta.song_rows()[2]), 1)
                self.assertEqual(self.songs(t), [str(c2), str(f2), str(c3)])

    def test_cancel_adds_nothing_of_the_drop(self):
        c1, c2, f1, _f2 = self.two_pairs()
        new = self.file("F", "Fly Me (LW 3)", AUDIO[::-1])
        t = self.wishlist_with(c1, c2)
        self.answer(None)
        self.assertEqual(t.insert_drop_files([f1, new], t.rowCount()), 0)
        self.assertEqual(self.songs(t), [str(c1), str(c2)])

    def test_a_drop_that_added_nothing_only_says_held_when_it_was(self):
        """Cancel and an unreadable file were reported as "Already in the list"."""
        c1, c2, f1, f2 = self.two_pairs()
        drop = mock.Mock()
        drop.modifiers.return_value = Qt.KeyboardModifier.NoModifier
        for answers, readable, says in ((["skip", "skip"], True, True),
                                        (None, True, False), (None, False, False)):
            with self.subTest(answers=answers, readable=readable):
                t = self.player_list_with(c1, c2)
                if not readable:
                    t._resolve_drop_entries = lambda files: []
                t._wishlist_droppables = lambda _e, files=(f1, f2): list(files)
                t._drop_index = lambda _e, t=t: t.rowCount()
                with mock.patch.object(t, "_ask_drop_duplicates", return_value=answers), \
                        mock.patch("gui.table.table_drop_rows.show_toast") as toast:
                    t._drop_static(drop, -1)
                self.assertEqual(toast.called, says)

    def test_a_player_list_drop_is_asked_and_can_add_too(self):
        c1, c2, f1, f2 = self.two_pairs()
        t = self.player_list_with(c1, c2)
        ask = self.answer(["add", "skip"])
        self.assertEqual(t._insert_warmup_files([f1, f2], t.rowCount()), 1)
        ask.assert_called_once()
        self.assertEqual(self.songs(t), [str(c1), str(c2), str(f1)])

    def test_a_player_list_replace_leaves_the_old_file_out(self):
        c1, c2, f1, f2 = self.two_pairs()
        t = self.player_list_with(c1, c2)
        self.answer(["skip", "replace"])
        self.assertEqual(t._insert_warmup_files([f1, f2], t.rowCount()), 1)
        self.assertEqual(self.songs(t), [str(c1), str(f2)])

    def test_one_copy_among_others_is_asked_about_alone(self):
        c1 = self.file("C", "A (LW 1)")
        c2 = self.file("C", "B (LW 2)", _mp3(bytes(reversed(AUDIO))))
        f1 = self.file("F", "A (LW 1)")
        t = self.wishlist_with(c1)
        ask = self.answer(["skip"])
        self.assertEqual(t.insert_drop_files([f1, c2], t.rowCount()), 1)
        self.assertEqual(len(ask.call_args.args[0]), 1)
        self.assertEqual(self.songs(t), [str(c1), str(c2)])

    def test_the_very_file_the_list_holds_is_not_offered_to_keep_twice(self):
        """Review 2026-12-07: in a multi-drop "Keep both" was offered for the
        file the list already holds; a list takes a file once, so it went
        without a word while the count and the focus said it was added."""
        c1 = self.file("C", "A (LW 1)")
        c2 = self.file("C", "B (LW 2)", _mp3(bytes(reversed(AUDIO))))
        t = self.wishlist_with(c1)
        ask = self.answer([])
        self.assertEqual(t.insert_drop_files([c1, c2], t.rowCount()), 1)
        self.assertEqual(ask.call_args.args[0], [])
        self.assertEqual([str(e.path) for e in t.drop_added], [str(c2)])
        self.assertEqual(self.songs(t), [str(c1), str(c2)])

    def test_one_exact_copy_alone_is_refused_quietly(self):
        c1 = self.file("C", "A (LW 1)")
        f1 = self.file("F", "A (LW 1)")
        t = self.wishlist_with(c1)
        ask = self.answer(["add"])
        self.assertEqual(t.insert_drop_files([f1], t.rowCount()), 0)
        ask.assert_not_called()
        self.assertEqual(self.songs(t), [str(c1)])

    def test_a_retagged_renamed_copy_is_a_sure_duplicate(self):
        """Tags edited on one drive only: the bytes differ, the audio does not.
        A different file name as well leaves nothing but the audio to go by."""
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "01 Moon River", _mp3(tag=300))
        t = self.static_deck([[self.entry(c)], [None]])
        dup = t._find_duplicate(self.entry(f))
        self.assertIsNotNone(dup)
        self.assertEqual(dup[0], "hard")

    def test_different_audio_under_the_same_name_stays_a_question(self):
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)", AUDIO[::-1])
        t = self.static_deck([[self.entry(c)], [None]])
        dup = t._find_duplicate(self.entry(f))
        self.assertEqual(dup[0] if dup else None, "soft")

    def test_a_cut_edit_of_a_planned_title_is_a_question(self):
        """'…_cut' is its own encode — no bytes in common, the same song all the same."""
        c = self.file("C", "1-14 A New Life (TG 32)")
        f = self.file("F", "1-14 A New Life (TG 32)_cut", AUDIO[::-1])
        t = self.static_deck([[self.entry(c, "TG")], [None]])
        dup = t._find_duplicate(self.entry(f, "TG"))
        self.assertEqual(dup[0] if dup else None, "soft")

    def test_a_different_title_is_added(self):
        c = self.file("C", "Moon River (LW 29)")
        other = self.file("F", "Fly Me (LW 29)", AUDIO[::-1])
        t = self.table()
        t.load_player_list([self.entry(c)], "Order", play_cb=None)
        t._resolve_drop_entries = lambda files: [self.entry(Path(p)) for p in files]
        self.assertEqual(t._insert_warmup_files([other], t.rowCount()), 1)


class _FakeFpcalcTest(_ScratchDbTest):
    """fpcalc stood in for: `words` holds what each file name reads as, and
    `fingerprinted` what was read, in order."""

    RNG = __import__("numpy").random.default_rng(7)
    SONG = RNG.integers(0, 2 ** 32, 600, dtype="uint64").astype("uint32")
    OTHER = RNG.integers(0, 2 ** 32, 600, dtype="uint64").astype("uint32")

    def setUp(self):
        super().setUp()
        self.words = {}
        self.fingerprinted = []

        def fake(_fpcalc, path, on_proc=None):
            self.fingerprinted.append(Path(path).name)
            words = self.words.get(Path(path).name)
            return None if words is None else Chroma(150.0, words)
        for target, value in (
                ("gui.table.table_dupes.find_fpcalc", lambda: "fpcalc"),
                ("gui.table.table_dupes.fingerprint_file", fake)):
            patcher = mock.patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def twin_files(self):
        """C: the planned title; F: a cut of it under a name nothing like it."""
        c = self.file("C", "Friends and Lovers (LW 1)")
        f = self.file("F", "Track 07 (LW 1)", AUDIO[::-1])
        self.words[c.name] = self.SONG
        self.words[f.name] = self.SONG[60:540]      # starts 7 s late, ends early
        return c, f


class ChromaOnDropTest(_FakeFpcalcTest):
    """A drop reads the Chromaprints silently: a cut or re-encoded copy whose name
    shares nothing with the planned title still counts as that title."""

    def test_a_drop_reads_the_fingerprints_without_asking(self):
        c, f = self.twin_files()
        t = self.static_deck([[self.entry(c)], [None]])
        t._prime_chroma([self.entry(f), self.entry(c)])
        self.assertCountEqual(self.fingerprinted, [c.name, f.name])
        t._prime_chroma([self.entry(f), self.entry(c)])      # stored now
        self.assertEqual(len(self.fingerprinted), 2)

    def test_a_cut_under_another_name_is_a_possible_duplicate_of_the_deck(self):
        c, f = self.twin_files()
        t = self.static_deck([[self.entry(c)], [None]])
        self.assertIsNone(t._find_duplicate(self.entry(f)))      # nothing read yet
        t._prime_chroma([self.entry(f), self.entry(c)])
        dup = t._find_duplicate(self.entry(f))
        self.assertEqual(dup[0] if dup else None, "soft")

    def test_a_drop_compares_with_the_fingerprints_it_just_read(self):
        """P2 rest (Marcel, 2026-12-04): the Chromaprints the drop reads are
        put from the GUI thread, so they wait in the writer's queue; the
        comparison right after must still see them."""
        c, f = self.twin_files()
        t = self.static_deck([[self.entry(c)], [None]])
        writer = _HeldWriter()
        posted = []
        real_post = writer.post
        writer.post = lambda sql, *args: posted.append(sql) or real_post(sql, *args)
        with mock.patch.object(cache_writer, "CACHE_WRITER", writer):
            t._prime_chroma([self.entry(f), self.entry(c)])
            dup = t._find_duplicate(self.entry(f))
        self.assertEqual(sum("chroma_fps" in sql for sql in posted), 2)
        self.assertEqual(dup[0] if dup else None, "soft")

    def test_another_song_is_no_duplicate(self):
        c, _f = self.twin_files()
        g = self.file("F", "Moon River (LW 2)", AUDIO[::-1])
        self.words[g.name] = self.OTHER
        t = self.static_deck([[self.entry(c)], [None]])
        t._prime_chroma([self.entry(g), self.entry(c)])
        self.assertIsNone(t._find_duplicate(self.entry(g)))

    def test_a_cut_dropped_on_a_wishlist_can_replace_the_song(self):
        c, f = self.twin_files()
        t = self.table()
        t.load_wishlist([self.entry(c)], play_cb=None, suggester=None)
        t._resolve_drop_entries = lambda files: [self.entry(Path(p)) for p in files]
        with mock.patch.object(PlaylistTable, "_ask_drop_duplicates",
                               return_value=["replace"]) as ask:
            self.assertEqual(t.insert_drop_files([f], t.rowCount()), 1)
        pairs = ask.call_args.args[0]
        self.assertEqual([(str(p[1].path), p[2]) for p in pairs], [(str(c), False)])
        self.assertEqual(self.songs(t), [str(f)])

    def test_a_drop_on_an_empty_wishlist_reads_no_fingerprint(self):
        """Marcel, 2026-12-17: "if list is empty we dont need to check before"."""
        _c, f = self.twin_files()
        t = self.table()
        t.load_wishlist([], play_cb=None, suggester=None)
        t._resolve_drop_entries = lambda files: [self.entry(Path(p)) for p in files]
        self.assertEqual(t.insert_drop_files([f], 0), 1)
        self.assertEqual(self.fingerprinted, [])

    def test_a_drop_on_an_empty_player_list_reads_no_fingerprint(self):
        _c, f = self.twin_files()
        t = self.table()
        t.load_player_list([], "Order", play_cb=None)
        t._resolve_drop_entries = lambda files: [self.entry(Path(p)) for p in files]
        self.assertEqual(t._insert_warmup_files([f], 0), 1)
        self.assertEqual(self.fingerprinted, [])

    def test_a_cut_version_by_name_is_caught_in_free_order_without_chroma(self):
        """'... Cut Version' is no '_cut' the title key strips, but the Check
        duplicates rule clusters the two titles; so does the drop."""
        c = self.file("C", "Friends and Lovers (SW 12)")
        f = self.file("F", "Friends and Lovers Cut Version (SW 12)", AUDIO[::-1])
        t = self.table()
        t.load_player_list([self.entry(c, "SW")], "Order", play_cb=None)
        t._resolve_drop_entries = lambda files: [self.entry(Path(p), "SW") for p in files]
        with mock.patch("gui.table.table_dupes.find_fpcalc", lambda: None), \
                mock.patch.object(PlaylistTable, "_ask_drop_duplicates",
                                  return_value=["skip"]) as ask:
            self.assertEqual(t._insert_warmup_files([f], t.rowCount()), 0)
        ask.assert_called_once()
        self.assertEqual(self.songs(t), [str(c)])

    def static_plan(self, t, f, answers):
        t._entry_for = lambda p: self.entry(Path(p))
        with mock.patch.object(PlaylistTable, "_ask_drop_duplicates",
                               return_value=answers) as ask:
            return t._static_drop_plan([f]), ask

    def test_a_cut_dropped_on_a_static_deck_can_replace_the_song(self):
        c, f = self.twin_files()
        t = self.static_deck([[self.entry(c)], [None]])
        plan, ask = self.static_plan(t, f, ["replace"])
        ask.assert_called_once()
        self.assertEqual(plan[0], [])
        self.assertEqual(len(plan[1]), 1)
        self.assertEqual(self.songs(t), [str(f)])

    def test_a_cut_on_a_static_deck_can_be_added_too(self):
        c, f = self.twin_files()
        t = self.static_deck([[self.entry(c)], [None]])
        plan, _ask = self.static_plan(t, f, ["add"])
        self.assertEqual(plan, ([f], [], True))
        self.assertEqual(self.songs(t), [str(c)])

    def test_a_cut_on_a_static_deck_can_be_skipped(self):
        c, f = self.twin_files()
        t = self.static_deck([[self.entry(c)], [None]])
        plan, _ask = self.static_plan(t, f, ["skip"])
        self.assertEqual(plan, ([], [], False))
        self.assertEqual(self.songs(t), [str(c)])

    def test_cancelling_the_static_question_places_nothing(self):
        c, f = self.twin_files()
        t = self.static_deck([[self.entry(c)], [None]])
        plan, _ask = self.static_plan(t, f, None)
        self.assertIsNone(plan)
        self.assertEqual(self.songs(t), [str(c)])

    def test_a_cancelled_resolve_places_only_the_titles_it_read(self):
        """Review 2026-11-29: Cancel on the 'Adding tracks' dialog brought the
        resolve back short, but every dropped path went on to be placed, the
        unread ones without the duplicate question."""
        c, f = self.twin_files()
        later = self.file("F", "Later Song (LW 30)", AUDIO[::-1])
        t = self.static_deck([[self.entry(c)], [None], [None]])
        t._entries_for_paths = lambda paths: [self.entry(Path(paths[0]))]
        with mock.patch.object(PlaylistTable, "_ask_drop_duplicates",
                               return_value=["add"]):
            plan = t._static_drop_plan([f, later])
        self.assertEqual(plan, ([f], [], True))

    def test_one_exact_copy_on_a_static_deck_keeps_the_held_title_question(self):
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)")
        t = self.static_deck([[self.entry(c)], [None]])
        plan, ask = self.static_plan(t, f, ["add"])
        self.assertEqual(plan, ([f], [], False))
        ask.assert_not_called()

    def progress_dialogs(self):
        """Every progress dialog the table builds from now on."""
        from PySide6.QtWidgets import QProgressDialog
        made = []

        class _Recording(QProgressDialog):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                made.append(self)
        patcher = mock.patch("gui.table.table_dupes.QProgressDialog", _Recording)
        patcher.start()
        self.addCleanup(patcher.stop)
        return made

    def test_the_comparing_dialog_has_a_title_of_its_own(self):
        # Without one the window is named after the process: "python".
        made = self.progress_dialogs()
        files = [self.file("C", f"Song {n} (LW {n})") for n in range(4)]
        for f in files:
            self.words[f.name] = self.SONG
        t = self.table()
        t.DROP_PROGRESS_AFTER = 0
        t._prime_chroma([self.entry(f) for f in files])
        self.assertEqual(len(made), 1)
        self.assertEqual(made[0].windowTitle(), "Comparing recordings")

    def test_a_multi_file_drop_builds_one_comparing_dialog(self):
        # Held titles fpcalc cannot read stay unprimed; asked per dropped file,
        # each one would bring its own dialog.
        made = self.progress_dialogs()
        held = [self.file("C", f"Held {n} (LW {n})") for n in range(3)]
        dropped = [self.file("F", f"New {n} (LW {n + 10})", AUDIO[::-1]) for n in range(3)]
        t = self.static_deck([[self.entry(h)] for h in held] + [[None]])
        t._entry_for = lambda p: self.entry(Path(p))
        t.DROP_PROGRESS_AFTER = 0
        with mock.patch.object(PlaylistTable, "_ask_drop_duplicates", return_value=[]):
            t._static_drop_plan(dropped)
        self.assertEqual(len(made), 1)

    def test_one_slow_title_gets_the_bar_while_it_is_still_read(self):
        """Marcel, 2026-12-02: "moving titles ... can lag", "if it takes longer
        than a progress dialog should be shown". One title is reason enough:
        the bar goes by the time, not the count, and is up before fpcalc is done."""
        made = self.progress_dialogs()
        c, f = self.twin_files()
        saw_bar = []

        def slow(_fpcalc, path, on_proc=None):
            deadline = time.monotonic() + 3
            while not made and time.monotonic() < deadline:
                time.sleep(0.01)
            saw_bar.append(bool(made))
            return Chroma(150.0, self.words[Path(path).name])
        t = self.static_deck([[self.entry(c)], [None]])
        self.cache.put_chroma(c, self.SONG, 150.0)
        t.DROP_PROGRESS_AFTER = 0
        with mock.patch("gui.table.table_dupes.fingerprint_file", slow):
            t._prime_chroma([self.entry(f), self.entry(c)])
        self.assertEqual(saw_bar, [True])

    def test_cancel_skips_the_comparison_and_keeps_the_drop_going(self):
        made = self.progress_dialogs()
        c, f = self.twin_files()
        release = threading.Event()
        self.addCleanup(release.set)

        def stuck(_fpcalc, path, on_proc=None):
            release.wait(5)
            return Chroma(150.0, self.words[Path(path).name])
        t = self.static_deck([[self.entry(c)], [None]])
        t.DROP_PROGRESS_AFTER = 0
        cancel_soon = QTimer()
        cancel_soon.setInterval(20)
        cancel_soon.timeout.connect(lambda: made and made[0].cancel())
        cancel_soon.start()
        self.addCleanup(cancel_soon.stop)
        started = time.monotonic()
        with mock.patch("gui.table.table_dupes.fingerprint_file", stuck):
            t._prime_chroma([self.entry(f), self.entry(c)])
        self.assertLess(time.monotonic() - started, 4, "the drop waited for fpcalc")
        self.assertIsNone(self.cache.get_chroma(f))

    def test_without_fpcalc_nothing_is_read_and_nothing_breaks(self):
        c, f = self.twin_files()
        t = self.static_deck([[self.entry(c)], [None]])
        with mock.patch("gui.table.table_dupes.find_fpcalc", lambda: None):
            t._prime_chroma([self.entry(f), self.entry(c)])
        self.assertEqual(self.fingerprinted, [])
        self.assertIsNone(t._find_duplicate(self.entry(f)))


class LateRecordingCheckTest(_FakeFpcalcTest):
    """In the main window a drop does not wait for fpcalc (Marcel, 2026-12-17):
    the titles go in at once, the Chromaprints are read in the background, and
    a recording twin found then is reported, with an offer to remove one."""

    def setUp(self):
        super().setUp()
        self.reads = []

    def with_background(self, t):
        """The table stands in for its window (a bare table is its own)."""
        t.can_read_chroma_later = lambda: True
        t.read_chroma_later = lambda paths, done: self.reads.append((list(paths), done))
        return t

    def read_in_background(self):
        """What the window's reader does: fpcalc, put on record, `done()`."""
        for paths, done in self.reads:
            for path in paths:
                words = self.words.get(Path(path).name)
                if words is not None:
                    self.cache.put_chroma(Path(path), words, 150.0)
            cache_writer.CACHE_WRITER.flush()
            done()

    def wishlist_with_cut(self, offered):
        """[C] in a wishlist, F (a cut of C under another name) dropped on it."""
        c, f = self.twin_files()
        t = self.with_background(self.table())
        t.load_wishlist([self.entry(c)], play_cb=None, suggester=None)
        t._resolve_drop_entries = lambda files: [self.entry(Path(p)) for p in files]
        t._offer_late_twins = offered.append
        return t, c, f

    # ===== Acceptance criteria =====

    def test_the_drop_adds_at_once_without_reading_a_fingerprint(self):
        offered = []
        t, c, f = self.wishlist_with_cut(offered)
        self.assertEqual(t.insert_drop_files([f], t.rowCount()), 1)
        self.assertEqual(self.songs(t), [str(c), str(f)])
        self.assertEqual(self.fingerprinted, [])
        self.assertEqual(sorted(Path(p).name for p in self.reads[0][0]),
                         sorted([c.name, f.name]))

    def test_a_recording_twin_found_afterwards_is_offered(self):
        offered = []
        t, c, f = self.wishlist_with_cut(offered)
        t.insert_drop_files([f], t.rowCount())
        self.read_in_background()
        self.assertEqual([(str(a.path), str(b.path)) for a, b, _s in offered[0]],
                         [(str(f), str(c))])

    def test_remove_the_new_one_takes_the_dropped_title_out(self):
        offered = []
        t, c, f = self.wishlist_with_cut(offered)
        t.insert_drop_files([f], t.rowCount())
        self.read_in_background()
        t._apply_late_twins(offered[0], [REMOVE_NEW])
        self.assertEqual(self.songs(t), [str(c)])

    def test_remove_the_one_in_the_list_keeps_the_dropped_title(self):
        offered = []
        t, c, f = self.wishlist_with_cut(offered)
        t.insert_drop_files([f], t.rowCount())
        self.read_in_background()
        t._apply_late_twins(offered[0], [REMOVE_HELD])
        self.assertEqual(self.songs(t), [str(f)])

    # ===== Core behavior =====

    def test_a_title_playing_by_the_time_of_the_answer_stays(self):
        """The window does not block: the music goes on behind it, and taking
        the title out would stop it (follow-up F4)."""
        offered = []
        t, c, f = self.wishlist_with_cut(offered)
        t.insert_drop_files([f], t.rowCount())
        self.read_in_background()
        t.play_cb = mock.Mock()
        t.current_play_row = 0
        t._apply_late_twins(offered[0], [REMOVE_HELD])
        t.play_cb.assert_not_called()
        self.assertEqual(self.songs(t), [str(c), str(f)])
        self.assertEqual(t.current_play_row, 0)

    def test_keep_both_is_the_default(self):
        c, f = self.twin_files()
        dlg = LateTwinsDialog(None, [(self.entry(f), self.entry(c), False)])
        self.addCleanup(reap_widget, dlg)
        self.assertEqual(dlg.choices(), [ADD])

    def test_a_title_twin_asked_about_at_the_drop_is_not_offered_again(self):
        """Same title, so the drop asked; "Keep both" there is the answer."""
        c, _f = self.twin_files()
        g = self.file("G", "Friends and Lovers (LW 1)", AUDIO[1::2] * 2)
        self.words[g.name] = self.SONG[60:540]
        offered = []
        t = self.with_background(self.table())
        t.load_wishlist([self.entry(c)], play_cb=None, suggester=None)
        t._resolve_drop_entries = lambda files: [self.entry(Path(p)) for p in files]
        t._offer_late_twins = offered.append
        with mock.patch.object(PlaylistTable, "_ask_drop_duplicates",
                               return_value=["add"]) as ask:
            self.assertEqual(t.insert_drop_files([g], t.rowCount()), 1)
        ask.assert_called_once()
        self.read_in_background()
        self.assertEqual(offered, [])

    def test_the_report_waits_while_a_question_is_open(self):
        offered = []
        t, _c, f = self.wishlist_with_cut(offered)
        t.LATE_CHECK_WAIT_MS = 10
        t.insert_drop_files([f], t.rowCount())
        with mock.patch.object(QApplication, "activeModalWidget", return_value=t):
            self.read_in_background()
            QTest.qWait(50)
            self.assertEqual(offered, [])
        QTest.qWait(50)
        self.assertEqual(len(offered), 1)

    def test_another_song_is_not_offered(self):
        c, _f = self.twin_files()
        g = self.file("F", "Moon River (LW 2)", AUDIO[::-1])
        self.words[g.name] = self.OTHER
        offered = []
        t = self.with_background(self.table())
        t.load_wishlist([self.entry(c)], play_cb=None, suggester=None)
        t._resolve_drop_entries = lambda files: [self.entry(Path(p)) for p in files]
        t._offer_late_twins = offered.append
        t.insert_drop_files([g], t.rowCount())
        self.read_in_background()
        self.assertEqual(offered, [])

    def test_the_window_reads_in_the_background_and_stores_the_result(self):
        from gui.window import main_dupes
        from gui.window.drop_probes import DropProbes
        c, _f = self.twin_files()

        class _Win(QObject):
            pass
        win = _Win()
        self.addCleanup(win.deleteLater)
        win.library = SimpleNamespace(cache=self.cache, drop_chroma=DropProbes())
        win._store_chroma = MethodType(main_dupes.DuplicateCheckMixin._store_chroma, win)
        win._read_chroma_on = MethodType(main_dupes.DuplicateCheckMixin._read_chroma_on, win)
        done = []
        with mock.patch.object(main_dupes, "find_fpcalc", lambda: "fpcalc"), \
                mock.patch.object(main_dupes, "fingerprint_file",
                                  lambda _fp, path, on_proc=None: Chroma(150.0, self.words[path.name])):
            main_dupes.DuplicateCheckMixin.read_chroma_later(win, [c], lambda: done.append(1))
            deadline = time.monotonic() + 5
            while not done and time.monotonic() < deadline:
                QTest.qWait(20)
        self.assertEqual(done, [1])
        self.assertIsNotNone(self.cache.get_chroma(c))

    def prefill_window(self):
        """A stand-in window with the prefill of main_dupes, fpcalc faked, and
        one shared prefill thread shut down after the test."""
        from gui.window import main_dupes
        from gui.window.drop_probes import DropProbes

        class _Win(QObject):
            pass
        win = _Win()
        self.addCleanup(win.deleteLater)
        from gui.window.library_service import LibraryService
        win.library = SimpleNamespace(cache=self.cache, drop_chroma=DropProbes(),
                                      chroma_prefill=None, prefill_stopped=False)
        win.library.stop_prefill = MethodType(LibraryService.stop_prefill, win.library)
        self.addCleanup(lambda: win.library.chroma_prefill
                        and win.library.chroma_prefill.shutdown(wait=True))
        win.can_read_chroma_later = lambda: True
        for name in ("_store_chroma", "_read_chroma_on", "_prefill_batch", "_prefill_chroma"):
            setattr(win, name, MethodType(getattr(main_dupes.DuplicateCheckMixin, name), win))
        batch, win.chain_ended = win._prefill_batch, False

        def next_batch(paths):
            win.chain_ended = not paths   # the last batch's end hands on nothing
            batch(paths)
        win._prefill_batch = next_batch
        read = []

        def fake(_fp, path, on_proc=None):
            read.append(path.name)
            return Chroma(150.0, self.words[path.name])
        # One title a batch, so the second rides the chain of batches.
        for name, value in (("find_fpcalc", lambda: "fpcalc"),
                            ("fingerprint_file", fake),
                            ("PREFILL_BATCH", 1)):
            patcher = mock.patch.object(main_dupes, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        return win, read

    def run_prefill(self, win, paths):
        """Load a list holding `paths` into `win` and wait for the end of its
        batches and for the writer to have them on record. The minute only
        ends a hang."""
        table = SimpleNamespace(row_meta=SimpleNamespace(
            entries=lambda: [None] + [SimpleNamespace(path=p) for p in paths]))
        win._prefill_chroma(table)
        hung = time.monotonic() + 60
        while not win.chain_ended or any(self.cache.get_chroma(p) is None for p in paths):
            self.assertLess(time.monotonic(), hung, "the prefill hangs")
            QTest.qWait(20)

    def test_a_loaded_list_gets_the_chromaprints_it_lacks(self):
        c, f = self.twin_files()
        win, read = self.prefill_window()
        self.run_prefill(win, [c, f])
        self.assertIsNotNone(self.cache.get_chroma(c))
        self.assertIsNotNone(self.cache.get_chroma(f))
        self.assertEqual(sorted(read), sorted([c.name, f.name]))

    def test_the_prefill_never_waits_for_the_writer(self):
        # Nothing reads its results at once, and a flush blocks the GUI
        # thread up to 2 s a batch while the writer lags, as in a scan (and
        # in a full suite run, where the second batch missed the wait).
        c, f = self.twin_files()
        win, _read = self.prefill_window()
        writer = cache_writer.CACHE_WRITER
        with mock.patch.object(writer, "flush", wraps=writer.flush) as flush:
            self.run_prefill(win, [c, f])
        flush.assert_not_called()
        self.assertIsNotNone(self.cache.get_chroma(f))

    def test_a_batch_that_ends_after_the_quit_starts_no_next_one(self):
        # The monkey walk, 2026-12-21: the window closed (stop_prefill) while
        # a list's first batch was still being read; its end handed the rest
        # to the pool that was shut down, and submit raised RuntimeError.
        c, f = self.twin_files()
        win, read = self.prefill_window()
        win._prefill_batch([c, f])
        win.library.stop_prefill()
        win._prefill_batch([f])   # what the first batch's end calls
        self.assertNotIn(f.name, read)

        c, f = self.twin_files()
        self.cache.put_chroma(c, self.SONG, 150.0)
        cache_writer.CACHE_WRITER.flush(2.0)
        win, read = self.prefill_window()
        self.run_prefill(win, [c, f])
        self.assertIsNotNone(self.cache.get_chroma(f))
        self.assertEqual(read, [f.name])


class CleanupTest(_ScratchDbTest):
    """🧹 Remove the earlier copies of every title the list holds twice — the
    better title sits later in the rounds, so the last identical copy stays."""

    def setUp(self):
        super().setUp()
        import gui.table.table_remove as tr  # where remove_duplicate_titles lives
        self.toasts = []
        real = tr.show_toast
        tr.show_toast = lambda _w, text, **kw: self.toasts.append(text)
        self.addCleanup(setattr, tr, "show_toast", real)

    def ask(self, t, answer=True, keep=None):
        """Stand in for both questions: the plain Yes/No over identical copies, and
        the per-title choice — `keep(group)` returns the row to keep (None: all),
        `keep` itself None cancels that dialog."""
        t.asked = None
        t.groups = None

        def confirm(title, text):
            t.asked = text
            return answer
        t.confirm_delete = confirm

        def choose(identical, groups):
            t.asked = "choice"
            t.groups = groups
            t.group_paths = [[str(t.row_meta[r].entry.path) for r in g] for g in groups]
            if keep is None:
                return None
            gone = {r for r, _first in identical}
            for g in groups:
                kept = keep(g)
                if kept is not None:
                    gone |= {r for r in g if r != kept}
            return gone
        t._ask_which_duplicates = choose

    def test_the_player_list_loses_the_earlier_copy(self):
        c = self.file("C", "Moon River (LW 29)")
        other = self.file("C", "Fly Me (LW 29)", AUDIO[::-1])
        f = self.file("F", "Moon River (LW 29)")
        t = self.table()
        t.load_player_list([self.entry(c), self.entry(other), self.entry(f)],
                           "Order", play_cb=None)
        self.ask(t)
        self.assertEqual(t.remove_duplicate_titles(), 1)
        self.assertEqual(self.songs(t), [str(other), str(f)])
        self.assertIn("Moon River", t.asked)

    def test_a_theme_list_loses_the_earlier_copy(self):
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)")
        t = self.table()
        t.load_theme([self.entry(c), self.entry(f)], "Movies", None, None)
        self.ask(t)
        self.assertEqual(t.remove_duplicate_titles(), 1)
        self.assertEqual(self.songs(t), [str(f)])

    def test_of_three_identical_copies_only_the_last_stays(self):
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)")
        d = self.file("D", "Moon River (LW 29)")
        t = self.table()
        t.load_player_list([self.entry(c), self.entry(f), self.entry(d)],
                           "Order", play_cb=None)
        self.ask(t)
        self.assertEqual(t.remove_duplicate_titles(), 2)
        self.assertEqual(self.songs(t), [str(d)])

    def test_a_deck_empties_the_slot_of_the_earlier_copy(self):
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)")
        t = self.static_deck([[self.entry(c)], [self.entry(f)]])
        self.ask(t)
        self.assertEqual(t.remove_duplicate_titles(), 1)
        self.assertEqual(self.songs(t), [str(f)])

    def test_for_another_file_of_the_same_title_the_user_picks_the_one_to_keep(self):
        """A '_cut' edit or a re-encode shares no audio key, only the title — two
        recordings, so which one stays is the user's call, here the later one."""
        c = self.file("C", "1-14 A New Life (TG 32)")
        f = self.file("F", "1-14 A New Life (TG 32)_cut", AUDIO[::-1])
        t = self.table()
        t.load_player_list([self.entry(c, "TG"), self.entry(f, "TG")], "Order", play_cb=None)
        self.ask(t, keep=lambda group: group[1])
        self.assertEqual(t.remove_duplicate_titles(), 1)
        self.assertEqual(self.songs(t), [str(f)])
        self.assertEqual(len(t.groups), 1)
        self.assertEqual(len(t.groups[0]), 2)

    def test_keeping_all_of_a_title_still_drops_the_identical_copy(self):
        """Which identical byte copy goes doesn't matter, so by default it goes."""
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)")
        new = self.file("C", "1-14 A New Life (TG 32)", AUDIO[::-1])
        cut = self.file("F", "1-14 A New Life (TG 32)_cut", AUDIO[1:] + b"x")
        t = self.table()
        t.load_player_list([self.entry(c), self.entry(new, "TG"), self.entry(f),
                            self.entry(cut, "TG")], "Order", play_cb=None)
        self.ask(t, keep=lambda group: None)
        self.assertEqual(t.remove_duplicate_titles(), 1)
        self.assertEqual(self.songs(t), [str(new), str(f), str(cut)])

    def test_keeping_the_identical_copies_keeps_them(self):
        """The chooser's own Keep all for the identical copies: nothing goes."""
        from gui.dialogs import duplicate_titles_dialog as dtd
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)")
        new = self.file("C", "1-14 A New Life (TG 32)", AUDIO[::-1])
        cut = self.file("F", "1-14 A New Life (TG 32)_cut", AUDIO[1:] + b"x")
        t = self.table()
        t.load_player_list([self.entry(c), self.entry(new, "TG"), self.entry(f),
                            self.entry(cut, "TG")], "Order", play_cb=None)

        class _Kept:
            def __init__(self, *a, **k):
                pass

            def exec(self):
                return dtd.QDialog.DialogCode.Accepted

            def removed_rows(self):
                return set()

            def keeps_identical(self):
                return True

            def deleteLater(self):
                pass
        with mock.patch.object(dtd, "DuplicateTitlesDialog", _Kept):
            self.assertEqual(t.remove_duplicate_titles(), 0)
        self.assertEqual(len(self.songs(t)), 4)

    def test_the_title_choice_offers_the_copy_that_stays(self):
        """A New Life, its _cut, then the very same _cut again: the first _cut goes
        as an identical copy, so the choice is between A New Life and the last _cut."""
        new = self.file("C", "1-14 A New Life (TG 32)", AUDIO[::-1])
        cut_c = self.file("C", "1-14 A New Life (TG 32)_cut")
        cut_f = self.file("F", "1-14 A New Life (TG 32)_cut")
        t = self.table()
        t.load_player_list([self.entry(new, "TG"), self.entry(cut_c, "TG"),
                            self.entry(cut_f, "TG")], "Order", play_cb=None)
        self.ask(t, keep=lambda group: None)
        self.assertEqual(t.remove_duplicate_titles(), 1)
        self.assertEqual(t.group_paths, [[str(new), str(cut_f)]])
        self.assertEqual(self.songs(t), [str(new), str(cut_f)])

    def test_a_title_whose_first_file_has_a_later_identical_copy(self):
        """Moon River, another file of it, then the first file again: the choice
        lists the other file and the last copy, in list order."""
        c = self.file("C", "Moon River (LW 29)")
        edit = self.file("C", "Moon River (LW 29)_cut", AUDIO[::-1])
        f = self.file("F", "Moon River (LW 29)")
        t = self.table()
        t.load_player_list([self.entry(c), self.entry(edit), self.entry(f)],
                           "Order", play_cb=None)
        self.ask(t, keep=lambda group: group[0])
        self.assertEqual(t.remove_duplicate_titles(), 2)
        self.assertEqual(t.group_paths, [[str(edit), str(f)]])
        self.assertEqual(self.songs(t), [str(edit)])

    def test_cancelling_the_choice_removes_nothing(self):
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)")
        new = self.file("C", "1-14 A New Life (TG 32)", AUDIO[::-1])
        cut = self.file("F", "1-14 A New Life (TG 32)_cut", AUDIO[1:] + b"x")
        t = self.table()
        t.load_player_list([self.entry(c), self.entry(f), self.entry(new, "TG"),
                            self.entry(cut, "TG")], "Order", play_cb=None)
        self.ask(t, keep=None)
        self.assertEqual(t.remove_duplicate_titles(), 0)
        self.assertEqual(len(self.songs(t)), 4)
        self.assertEqual(t.asked, "choice")

    def test_a_copy_whose_dance_is_unknown_still_counts(self):
        """'1-18 Amame Otra Vez (Love Me Again)_cut' names no dance, and a file
        outside the library has none on record — no dance is no counter-evidence."""
        cut = self.file("C", "1-18 Amame Otra Vez (Love Me Again)_cut")
        orig = self.file("F", "1-18 Amame Otra Vez (Love Me Again)", AUDIO[::-1])
        t = self.table()
        t.load_player_list([self.entry(cut, None), self.entry(orig, "TG")], "Order",
                           play_cb=None)
        self.ask(t, keep=lambda group: group[0])
        self.assertEqual(t.remove_duplicate_titles(), 1)
        self.assertEqual(self.songs(t), [str(cut)])

    def test_the_same_title_in_another_dance_is_another_song(self):
        """'Candela' as a Cha Cha and 'Candela' as a Rumba are two songs."""
        cc = self.file("C", "Candela (CC 30)")
        rb = self.file("F", "Candela (RB 25)", AUDIO[::-1])
        t = self.table()
        t.load_player_list([self.entry(cc, "CC"), self.entry(rb, "RB")], "Order", play_cb=None)
        self.ask(t)
        self.assertEqual(t.remove_duplicate_titles(), 0)
        self.assertIsNone(t.asked)

    def test_a_paso_may_come_round_again_in_a_deck(self):
        """ALLOW_REPEAT: the Paso is danced more than once by design."""
        c = self.file("C", "Espana Cani (PD 60)")
        f = self.file("F", "Espana Cani (PD 60)")
        t = self.static_deck([[self.entry(c, "PD")], [self.entry(f, "PD")]])
        self.ask(t)
        self.assertEqual(t.remove_duplicate_titles(), 0)
        self.assertIsNone(t.asked)

    def test_the_wishlist_loses_the_earlier_copy(self):
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)")
        t = self.table()
        t.load_wishlist([self.entry(c), self.entry(f)], play_cb=None, suggester=None)
        self.ask(t)
        self.assertEqual(t.remove_duplicate_titles(), 1)
        self.assertEqual(self.songs(t), [str(f)])

    def test_saying_no_keeps_both(self):
        c = self.file("C", "Moon River (LW 29)")
        f = self.file("F", "Moon River (LW 29)")
        t = self.table()
        t.load_player_list([self.entry(c), self.entry(f)], "Order", play_cb=None)
        self.ask(t, answer=False)
        self.assertEqual(t.remove_duplicate_titles(), 0)
        self.assertEqual(len(self.songs(t)), 2)
        self.assertIsNotNone(t.asked, "removed without asking")

    def test_a_clean_list_asks_nothing_and_says_so(self):
        c = self.file("C", "Moon River (LW 29)")
        t = self.table()
        t.load_player_list([self.entry(c)], "Order", play_cb=None)
        self.ask(t)
        self.assertEqual(t.remove_duplicate_titles(), 0)
        self.assertIsNone(t.asked)
        self.assertTrue(any("No duplicate" in s for s in self.toasts), self.toasts)

    def test_on_load_a_clean_list_stays_quiet(self):
        c = self.file("C", "Moon River (LW 29)")
        t = self.table()
        t.load_player_list([self.entry(c)], "Order", play_cb=None)
        self.ask(t)
        self.assertEqual(t.remove_duplicate_titles(on_load=True), 0)
        self.assertEqual(self.toasts, [])


class LoadOffersCleanupTest(_ScratchDbTest):
    """An .m3u that arrives holding one title from both drives is asked about."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from PySide6.QtCore import QSettings
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_sameaudio_qs_"))
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        super().setUp()
        from planner.music.library import MusicLibrary
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.win.library.lib = MusicLibrary()
        self.win.library.cache = self.cache
        for t in self.win._deckset.all_tables:
            t.cache = self.cache

    def m3u(self) -> Path:
        c = self.file("C", "Moon River (LW 29)")
        other = self.file("C", "Fly Me (TG 32)", AUDIO[::-1])
        f = self.file("F", "Moon River (LW 29)")
        for p, d in ((c, "LW"), (other, "TG"), (f, "LW")):
            self.win.library.lib.entries.append(
                MusicEntry(path=p, title=p.stem, dance=d, duration=180))
        m = self.dir / "order.m3u"
        m.write_text("#EXTM3U\n" + "\n".join(map(str, (c, other, f))), encoding="utf-8")
        return m

    def answer(self, table, yes: bool):
        asked = []
        table.confirm_delete = lambda title, text: asked.append(text) or yes
        return asked

    def test_the_player_list_load_asks_and_removes(self):
        table = self.win._deckset.decks[0]
        asked = self.answer(table, True)
        self.win._load_player_list_from_m3u(table, self.m3u())
        self.assertEqual(len(asked), 1)
        self.assertEqual(len(table.row_meta.entries()), 2)

    def test_the_deck_import_asks_and_empties_the_slot(self):
        table = self.win._deckset.table
        asked = self.answer(table, True)
        self.win._import_playlist_path(str(self.m3u()))
        self.assertEqual(len(asked), 1)
        self.assertEqual(len(table.row_meta.entries()), 2)

    def test_the_eintanzen_load_asks_and_keeps_on_no(self):
        table = self.win._deckset.warmup_table
        asked = self.answer(table, False)
        self.win._load_warmup_from_m3u(table, self.m3u())
        self.assertEqual(len(asked), 1)
        self.assertEqual(len(table.row_meta.entries()), 3)

    def repeats_m3u(self) -> Path:
        """One file listed five times, another once: six track lines."""
        moon = self.file("C", "Moon River (LW 29)")
        fly = self.file("C", "Fly Me (TG 32)", AUDIO[::-1])
        for p, d in ((moon, "LW"), (fly, "TG")):
            self.win.library.lib.entries.append(
                MusicEntry(path=p, title=p.stem, dance=d, duration=180))
        m = self.dir / "repeats.m3u"
        m.write_text("#EXTM3U\n" + "\n".join(map(str, [moon, fly, moon, moon, moon, moon])),
                     encoding="utf-8")
        return m

    def test_no_keeps_every_repeat_in_the_player_list(self):
        """Marcel: "Es sollte ausnahmslos alle übernehmen, auch wenn sie 5 oder
        6 mal drin sind." The read itself dropped the repeats, so the question
        came too late for a "No" to keep them."""
        table = self.win._deckset.decks[0]
        asked = self.answer(table, False)
        self.win._load_player_list_from_m3u(table, self.repeats_m3u())
        self.assertEqual(len(asked), 1)
        self.assertEqual(len(table.row_meta.entries()), 6)

    def test_no_keeps_every_repeat_in_the_eintanzen_panel(self):
        table = self.win._deckset.warmup_table
        asked = self.answer(table, False)
        self.win._load_warmup_from_m3u(table, self.repeats_m3u())
        self.assertEqual(len(asked), 1)
        self.assertEqual(len(table.row_meta.entries()), 6)

    def test_no_keeps_every_repeat_in_the_deck_import(self):
        table = self.win._deckset.table
        asked = self.answer(table, False)
        self.win._import_playlist_path(str(self.repeats_m3u()))
        self.assertEqual(len(asked), 1)
        self.assertEqual(len(list(table.iter_planned_entries())), 6)


class ChoiceDialogTest(unittest.TestCase):
    """The per-title choice itself: one radio per file plus "Keep all"."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, play_cb=None, with_identical=True):
        from gui.dialogs.duplicate_titles_dialog import DuplicateTitlesDialog
        e = lambda name, dance="TG": MusicEntry(path=Path("C:/m") / name, title=name,
                                                 dance=dance, bpm=None)
        same = [(e("Moon River (LW 29).mp3", "LW"), e("Moon River (LW 29).mp3", "LW"))]
        dlg = DuplicateTitlesDialog(
            None,
            identical=same if with_identical else [],
            groups=[[(3, e("A New Life (TG 32).mp3")), (7, e("A New Life (TG 32)_cut.mp3"))],
                    [(4, e("Amame.mp3")), (9, e("Amame_cut.mp3")), (12, e("Amame 2.mp3"))]],
            play_cb=play_cb)
        self.addCleanup(reap_widget, dlg)
        return dlg

    def test_each_file_has_a_play_button(self):
        played = []
        dlg = self.dialog(play_cb=played.append)
        self.assertEqual(len(dlg.play_buttons), 5)
        dlg.play_buttons[1].click()
        self.assertEqual(played, [Path("C:/m") / "A New Life (TG 32)_cut.mp3"])
        self.assertEqual(dlg.play_buttons[1].text(), "■")

    def test_play_switches_and_a_second_click_stops(self):
        played = []
        dlg = self.dialog(play_cb=played.append)
        dlg.play_buttons[0].click()
        dlg.play_buttons[2].click()
        self.assertEqual(dlg.play_buttons[0].text(), "▶")
        dlg.play_buttons[2].click()
        self.assertEqual(played[-1], None)
        self.assertEqual(dlg.play_buttons[2].text(), "▶")

    def test_closing_leaves_a_title_the_desk_started_since_playing(self):
        """The phone or ⏭ Auto put another title on after the ▶ here: closing
        the dialog stopped the music on the floor (DA8)."""
        played = []
        dlg = self.dialog(play_cb=played.append)
        desk = QWidget()
        self.addCleanup(reap_widget, desk)
        desk.deck_path = lambda: Path("C:/m/on the floor.mp3")
        dlg.setParent(desk, dlg.windowFlags())
        dlg.play_buttons[3].click()
        dlg.reject()
        self.assertEqual(len(played), 1)
        self.assertIsNotNone(played[0])
        self.assertEqual(dlg.play_buttons[3].text(), "▶")

    def test_closing_the_dialog_stops_the_preview(self):
        played = []
        dlg = self.dialog(play_cb=played.append)
        dlg.play_buttons[3].click()
        dlg.reject()
        self.assertEqual(played[-1], None)

    def test_without_a_player_there_is_no_play_button(self):
        self.assertEqual(self.dialog().play_buttons, [])

    def test_nothing_is_chosen_away_by_default(self):
        self.assertEqual(self.dialog().removed_rows(), set())

    def test_picking_a_file_removes_the_others_of_its_title(self):
        dlg = self.dialog()
        dlg.radios[1][1].setChecked(True)       # keep Amame_cut
        self.assertEqual(dlg.removed_rows(), {4, 12})
        dlg.radios[0][0].setChecked(True)       # keep A New Life
        self.assertEqual(dlg.removed_rows(), {4, 12, 7})

    def test_keep_all_takes_a_choice_back(self):
        dlg = self.dialog()
        dlg.radios[0][1].setChecked(True)
        dlg.radios[0][-1].setChecked(True)      # the last radio is "Keep all"
        self.assertEqual(dlg.removed_rows(), set())

    def test_the_identical_copies_go_by_default(self):
        self.assertFalse(self.dialog().keeps_identical())

    def test_the_identical_copies_can_be_kept_too(self):
        # A tester: "Wenn die erste Auswahl selektiert wird (drin lassen)
        # werden doppelte Titel trotzdem entfernt".
        dlg = self.dialog()
        dlg.identical_keep.setChecked(True)
        self.assertTrue(dlg.keeps_identical())

    def test_the_button_says_remove_while_the_identical_copies_go(self):
        self.assertEqual(self.dialog().apply_btn.text(), "🧹  Remove")

    def test_the_button_says_apply_when_nothing_is_removed(self):
        # Keep all everywhere: Apply closes the dialog, it removes nothing.
        dlg = self.dialog()
        dlg.identical_keep.setChecked(True)
        self.assertEqual(dlg.apply_btn.text(), "Apply")
        self.assertEqual(self.dialog(with_identical=False).apply_btn.text(), "Apply")

    def test_the_button_follows_the_choice(self):
        dlg = self.dialog(with_identical=False)
        dlg.radios[1][1].setChecked(True)
        self.assertEqual(dlg.apply_btn.text(), "🧹  Remove")
        dlg.radios[1][-1].setChecked(True)      # back to Keep all
        self.assertEqual(dlg.apply_btn.text(), "Apply")

    def test_enter_applies(self):
        # Marcel: "make default focus on Apply not Cancel button".
        dlg = self.dialog()
        dlg.show()
        self.app.processEvents()
        self.assertTrue(dlg.apply_btn.isDefault())
        self.assertIs(dlg.focusWidget(), dlg.apply_btn)

    def test_the_files_are_named_with_their_folder(self):
        from PySide6.QtWidgets import QRadioButton
        texts = [b.text() for b in self.dialog().findChildren(QRadioButton)]
        self.assertTrue(any("A New Life (TG 32)_cut.mp3" in s for s in texts), texts)
        self.assertTrue(any("C:" in s for s in texts), texts)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class DropDuplicatesDialogKeysTest(unittest.TestCase):
    """S / R / E / B set the choice of the row that has the focus."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_s_r_w_mark_the_focused_row_and_tab_moves_on(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        from gui.dialogs.drop_duplicates_dialog import DropDuplicatesDialog
        ent = MusicEntry(path=Path("x/a.mp3"), title="a", dance="LW", bpm=None)
        dlg = DropDuplicatesDialog(None, [(ent, ent, False), (ent, ent, True)])
        self.addCleanup(dlg.deleteLater)
        dlg.show()
        first, second = dlg.combos
        self.assertEqual(dlg.choices(), ["skip", "skip"])
        with mock.patch.object(first, "focusNextChild") as advance:
            QTest.keyClick(first, Qt.Key.Key_R)
        advance.assert_called_once()
        QTest.keyClick(second, Qt.Key.Key_E)
        self.assertEqual(dlg.choices(), ["replace", "add"])
        QTest.keyClick(second, Qt.Key.Key_S)
        QTest.keyClick(second, Qt.Key.Key_B)
        self.assertEqual(dlg.choices(), ["replace", "add"])
        QTest.keyClick(second, Qt.Key.Key_S)
        self.assertEqual(dlg.choices(), ["replace", "skip"])
        from PySide6.QtCore import QEvent
        from PySide6.QtGui import QFocusEvent
        QApplication.sendEvent(first, QFocusEvent(QEvent.Type.FocusIn))
        outline = dlg.keys.outlines[dlg.keys.rows[first]]
        self.assertFalse(outline.isHidden())
        self.assertEqual(dlg.keys.rows[first].styleSheet(), "")
        QApplication.sendEvent(first, QFocusEvent(QEvent.Type.FocusOut))
        self.assertTrue(outline.isHidden())
