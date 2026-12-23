"""📜 A title heard >10 s in playing mode goes into the play log, once."""
import datetime as dt
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from mutagen.id3 import ID3, TCOM, TIT2
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QApplication

from gui.decks.deck_set import DeckSet
from planner.models import MusicEntry
from planner.playing import play_counts, play_log
from planner.playing.party_stop import PartyStop
from player.audio.fade_now import FadeNow
from player.audio.playback_state import PlaybackState
from tests.db_support import use_scratch_db
from tests.player.desk_support import windowAsDesk

app = QApplication.instance() or QApplication([])

PLAYING = QMediaPlayer.PlaybackState.PlayingState
# One MPEG-1 Layer III frame header (128 kbit/s, 44.1 kHz): 417 bytes a frame.
FRAME = b"\xff\xfb\x90\x64" + b"\x00" * 413


def _tagged_mp3(path: Path, composer: str = "") -> Path:
    path.write_bytes(FRAME * 100)
    tags = ID3()
    tags.add(TIT2(encoding=3, text="Moon River"))
    if composer:
        tags.add(TCOM(encoding=3, text=composer))
    tags.save(path)
    return path


class _Media:
    def __init__(self, pos_ms):
        self.pos_ms = pos_ms

    def position(self):
        return self.pos_ms

    def playbackRate(self):
        return 1.0

    def playbackState(self):
        return PLAYING


class _Desk(windowAsDesk()):
    """Just what the played mark and the log read."""

    _big_player = None   # no player card, so no 🔁 either

    def __init__(self, playing=True):
        self.entry = MusicEntry(path=Path("/music/Moon River.mp3"), title="Moon River",
                                dance="WW", duration=150, tag_artist="Henry Mancini")
        self.table = SimpleNamespace(current_play_row=0, played_paths=set(),
                                     row_meta=[SimpleNamespace(entry=self.entry)],
                                     refresh_play_counts=lambda: None,
                                     m3u_path=None)
        self._deckset = DeckSet()
        self._deckset.all_tables = [self.table]
        self.refreshed = []
        self.lib_browser = SimpleNamespace(
            refresh_play_counts=lambda: self.refreshed.append("library"))
        self.tourney_tree = SimpleNamespace(
            refresh_play_counts=lambda: self.refreshed.append("tournaments"))
        self.player = _Media(12_000)
        self._playback = PlaybackState(path=self.entry.path, dance="WW")
        self.library = SimpleNamespace(cache=object())
        self.playing = playing
        self._between = SimpleNamespace(pending=None,
                                        xfade=SimpleNamespace(fading=False))
        self.play_panel = SimpleNamespace(stop_fade_due=lambda now, played: False,
                                          party_stop=PartyStop())
        self._fade_now = FadeNow()
        self.played_marked = False
        self.PLAYED_AFTER_MS = 10_000
        self._mix = SimpleNamespace(fade=1.0)
        self.marked = []

    def _is_playing_mode(self):
        return self.playing

    def deck(self, table):
        return SimpleNamespace(title="Hauptgruppe S")

    def _maybe_skip_silence(self):
        return False

    def _mark_path_played(self, path):
        self.marked.append(path)

    def _pd_runs_to_its_highlight(self):
        return False

    def _play_limit_secs(self):
        return 0

    def _maybe_crossfade(self):
        pass   # tests/player/test_crossfade.py

    def _set_countdown(self, text):
        pass


class PlayLogHookTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_play_hook_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        use_scratch_db(self, self.dir / "scratch.db")
        self.addCleanup(play_counts.clear)

    def logged(self, desk=None):
        """The log once `desk`'s background writer has carried out its plays
        and the count bump is back on this thread."""
        if desk is not None and getattr(desk, "play_log_writer", None) is not None:
            self.assertTrue(desk.play_log_writer.drain(10.0))
            app.processEvents()
        return [p for e in play_log.evenings() for p in play_log.plays(e)]

    def test_the_file_and_the_database_are_not_touched_on_the_gui_thread(self):
        """P2: the composer read opens the file and the INSERT may wait out a
        busy writer for seconds, right in the tick that runs the ramps."""
        desk = _Desk()
        gui = threading.current_thread()
        threads = []
        real_record = play_log.record

        def record(*args, **kw):
            threads.append(threading.current_thread())
            real_record(*args, **kw)
        def composer_of(path):
            threads.append(threading.current_thread())
            return ""
        with mock.patch.object(play_log, "composer_of", side_effect=composer_of), \
                mock.patch.object(play_log, "record", side_effect=record):
            desk._log_play(desk.entry.path)
            self.assertNotIn(gui, threads)
            got = self.logged(desk)
        self.assertEqual(len(got), 1)
        self.assertEqual(len(threads), 2)
        self.assertNotIn(gui, threads)
        self.assertEqual(play_counts.count(desk.entry.path), 1)

    def test_the_start_is_logged_with_its_utc_offset(self):
        # B21: a naive now() minus the heard time loses the fold, so in the hour
        # the clocks go back the offset came out an hour off.
        desk = _Desk()
        starts = []
        real_record = play_log.record

        def record(started, *args, **kw):
            starts.append(started)
            real_record(started, *args, **kw)
        with mock.patch.object(play_log, "record", side_effect=record):
            desk._log_play(desk.entry.path)
            self.logged(desk)
        self.assertIsNotNone(starts[0].tzinfo)
        self.assertEqual(play_counts.count(desk.entry.path), 1)

    def test_the_plays_columns_are_refreshed_back_on_the_gui_thread(self):
        desk = _Desk()
        refreshed_on = []
        desk._refresh_play_counts = lambda: refreshed_on.append(threading.current_thread())
        desk._log_play(desk.entry.path)
        self.logged(desk)
        self.assertEqual(refreshed_on, [threading.current_thread()])

    def test_the_tick_logs_a_title_once_when_it_greys(self):
        desk = _Desk()
        before = dt.datetime.now()
        desk._on_play_tick()
        desk._on_play_tick()
        after = dt.datetime.now()
        self.assertEqual(len(desk.marked), 1)
        got = self.logged(desk)
        self.assertEqual(len(got), 1)
        p = got[0]
        self.assertEqual((p.artist, p.title, p.dance, p.list_name, p.length),
                         ("Henry Mancini", "Moon River", "WW", "Hauptgruppe S", 150))
        # It started when the music did, not when it greyed. The log keeps whole
        # seconds, and these two clocks hold however slow the machine is.
        played = dt.timedelta(seconds=12)
        self.assertLessEqual(before - played - dt.timedelta(seconds=1), p.started_at)
        self.assertLessEqual(p.started_at, after - played)

    def test_the_folder_of_the_list_s_file_is_logged(self):
        """The event folder ("31.10.2030 Autumn Ball Lakeside") tells a later
        evening at the same place which titles its guests heard."""
        desk = _Desk()
        folder = Path(r"D:\Events\31.10.2030 Autumn Ball Lakeside")
        desk.table.m3u_path = folder / "Party.m3u"
        desk._on_play_tick()
        self.assertEqual(self.logged(desk)[0].list_folder, str(folder))

    def test_a_list_without_a_file_logs_no_folder(self):
        desk = _Desk()
        desk._on_play_tick()
        self.assertEqual(self.logged(desk)[0].list_folder, "")

    def test_skipped_or_resumed_ground_is_not_heard_time(self):
        """L14: the 10 s rule read the raw position, so a ↩ resume at 1:20 or
        a start past a long silent intro counted as played on the first tick.
        Both land in offset_ms, which the log's own 'heard' already uses."""
        desk = _Desk()
        desk.player.pos_ms = 85_000
        desk._playback.offset_ms = 80_000      # picked up at 1:20, 5 s heard
        desk._on_play_tick()
        self.assertEqual(desk.marked, [])
        self.assertEqual(self.logged(desk), [])
        desk.player.pos_ms = 90_500
        desk._on_play_tick()
        self.assertEqual(len(desk.marked), 1)
        # Wait for the writer: its count bump would land in the next test.
        self.assertEqual(len(self.logged(desk)), 1)

    def test_the_composer_comes_from_the_file(self):
        """No deck row knows the composer: the tag of the file that played does."""
        song = _tagged_mp3(self.dir / "Moon River.mp3", composer="Henry Mancini")
        desk = _Desk()
        desk.entry.path = song
        desk._log_play(song)
        self.assertEqual(self.logged(desk)[0].composer, "Henry Mancini")

    def test_a_file_without_a_composer_logs_none(self):
        song = _tagged_mp3(self.dir / "Moon River.mp3")
        desk = _Desk()
        desk.entry.path = song
        desk._log_play(song)
        self.assertEqual(self.logged(desk)[0].composer, "")

    def test_a_missing_file_still_logs_the_play(self):
        desk = _Desk()
        desk._log_play(Path("/music/Moon River.mp3"))
        self.assertEqual([p.composer for p in self.logged(desk)], [""])

    def test_a_logged_play_counts_in_the_plays_column(self):
        desk = _Desk()
        desk._log_play(desk.entry.path)
        self.logged(desk)
        self.assertEqual(play_counts.count(desk.entry.path), 1)

    def test_a_logged_play_shows_in_the_library_and_tournaments_too(self):
        # Marcel: "Plays Counter should aslo be available in library column
        # and in tournament column"
        desk = _Desk()
        desk._log_play(desk.entry.path)
        self.logged(desk)
        self.assertEqual(desk.refreshed, ["library", "tournaments"])

    def test_planning_mode_logs_nothing(self):
        desk = _Desk(playing=False)
        desk._log_play(Path("/music/Moon River.mp3"))
        self.assertEqual(self.logged(desk), [])

    def test_a_title_off_the_decks_still_gets_its_file_name(self):
        desk = _Desk()
        desk.table.current_play_row = -1
        desk._playback = PlaybackState(path=Path("/other/Tango Jalousie.mp3"), dance="TG")
        desk._log_play(desk._playback.path)
        p = self.logged(desk)[0]
        self.assertEqual((p.title, p.dance, p.list_name), ("Tango Jalousie", "TG", ""))


if __name__ == "__main__":
    unittest.main()
