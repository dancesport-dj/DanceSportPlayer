"""📜 The play log: what actually ran, grouped into evenings, as a CSV report."""
import contextlib
import csv
import datetime as dt
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from planner.playing import play_log
from planner.playlist.planned import path_key
from tests.db_support import use_scratch_db


def at(day, hh, mm, ss=0):
    return dt.datetime(2026, 10, day, hh, mm, ss)


class PlayLogTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_play_log_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        use_scratch_db(self, self.dir / "scratch.db")

    def play(self, when, title, dance="LW", length=180.0, list_name="Deck A",
             composer=""):
        play_log.record(when, Path(rf"C:\music\{title}.mp3"), "Artist " + title,
                        title, dance, list_name, length, composer=composer)

    def test_an_evening_past_midnight_stays_one_evening(self):
        self.play(at(3, 20, 0), "a")
        self.play(at(3, 23, 50), "b")
        self.play(at(4, 0, 40), "c")
        self.play(at(4, 19, 0), "d")      # 18 h later: the next evening
        got = play_log.evenings()
        self.assertEqual([(e.start, e.end, e.count) for e in got],
                         [(at(4, 19, 0), at(4, 19, 0), 1),
                          (at(3, 20, 0), at(4, 0, 40), 3)])
        self.assertEqual([p.title for p in play_log.plays(got[1])], ["a", "b", "c"])

    def test_the_night_the_clocks_go_back_keeps_order_and_gaps(self):
        # B21, Marcel 2026-12-04: store the time with its UTC offset. 02:50
        # summer time is 00:50 UTC; 02:10 winter time, 20 min later, 01:10 UTC.
        summer, winter = dt.timezone(dt.timedelta(hours=2)), dt.timezone(dt.timedelta(hours=1))
        self.play(dt.datetime(2026, 10, 25, 2, 50, tzinfo=summer), "before", length=1800.0)
        self.play(dt.datetime(2026, 10, 25, 2, 10, tzinfo=winter), "after", length=200.0)
        plays = play_log.plays(play_log.evenings()[0])
        self.assertEqual([p.title for p in plays], ["before", "after"])
        self.assertEqual(play_log.durations(plays), [1200.0, 200.0])
        out = self.dir / "dst.csv"
        play_log.to_csv(plays, out)
        rows = list(csv.reader(out.open(encoding="utf-8-sig"), delimiter=";"))[1:]
        self.assertEqual([(r[1], r[7]) for r in rows], [("02:50:00", "20:00"),
                                                         ("02:10:00", "3:20")])

    def test_a_play_is_stored_with_its_utc_offset(self):
        self.play(dt.datetime(2026, 10, 25, 2, 10, tzinfo=dt.timezone(dt.timedelta(hours=1))), "a")
        self.play(at(3, 20, 0), "local")     # a time without one is the local time
        from planner.music.db import db
        stamps = [r[0] for r in db().execute("SELECT started_at FROM play_log ORDER BY id")]
        self.assertEqual(stamps[0], "2026-10-25T02:10:00+01:00")
        self.assertRegex(stamps[1], r"^2026-10-03T20:00:00[+-]\d\d:\d\d$")

    def test_plays_logged_before_the_offset_still_count(self):
        from planner.music.db import db
        db().execute("INSERT INTO play_log (started_at, path, artist, title, dance, list_name,"
                     " length) VALUES ('2026-10-03T20:00:00', 'C:/m/old.mp3', 'O', 'old',"
                     " 'LW', 'Deck A', 180.0)")
        self.play(at(3, 20, 3), "new")
        (evening,) = play_log.evenings()
        self.assertEqual((evening.start, evening.end, evening.count),
                         (at(3, 20, 0), at(3, 20, 3), 2))
        self.assertEqual([p.title for p in play_log.plays(evening)], ["old", "new"])
        self.assertEqual(play_log.last_heard()[path_key(Path("C:/m/old.mp3"))], at(3, 20, 0))
        play_log.delete(evening)
        self.assertEqual(play_log.evenings(), [])

    def test_the_same_play_is_logged_once(self):
        self.play(at(3, 20, 0), "a")
        self.play(at(3, 20, 0), "a")
        self.assertEqual(play_log.evenings()[0].count, 1)

    def test_duration_is_the_gap_to_the_next_title_at_most_the_track(self):
        self.play(at(3, 20, 0, 0), "cut", length=180.0)    # cut at 1:30
        self.play(at(3, 20, 1, 30), "pause", length=100.0)  # 10 min break after
        self.play(at(3, 20, 11, 30), "last", length=95.5)
        plays = play_log.plays(play_log.evenings()[0])
        self.assertEqual(play_log.durations(plays), [90.0, 100.0, 95.5])

    def test_a_pad_played_over_a_title_does_not_cut_it_short(self):
        self.play(at(3, 20, 0, 0), "song", length=180.0)
        self.play(at(3, 20, 1, 0), "Tusch", length=12.0, list_name=play_log.CARTWALL_LIST)
        self.play(at(3, 20, 3, 0), "next", length=100.0)
        plays = play_log.plays(play_log.evenings()[0])
        # The song ran to the next title, not to where the pad fired; the pad
        # ran as long as it was heard.
        self.assertEqual(play_log.durations(plays), [180.0, 12.0, 100.0])

    def test_the_lists_of_an_evening_in_order_of_appearance(self):
        self.play(at(3, 20, 0), "a", list_name="Deck A")
        self.play(at(3, 20, 1), "b", list_name=play_log.CARTWALL_LIST)
        self.play(at(3, 20, 2), "c", list_name="Deck A")
        self.play(at(3, 20, 3), "d", list_name="Wishlist 1")
        self.play(at(3, 20, 4), "e", list_name="")
        plays = play_log.plays(play_log.evenings()[0])
        self.assertEqual(play_log.list_names(plays), ["Deck A", "Cartwall", "Wishlist 1"])

    def test_the_csv_of_one_list_keeps_the_durations_of_the_whole_evening(self):
        self.play(at(3, 20, 0, 0), "song", length=180.0, list_name="Deck A")
        self.play(at(3, 20, 1, 0), "Tusch", length=12.0, list_name=play_log.CARTWALL_LIST)
        self.play(at(3, 20, 3, 0), "next", length=100.0, list_name="Deck A")
        out = self.dir / "deck.csv"
        play_log.to_csv(play_log.plays(play_log.evenings()[0]), out, only_list="Deck A")
        with out.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f, delimiter=";"))
        self.assertEqual([r[3] for r in rows[1:]], ["song", "next"])
        self.assertEqual([r[7] for r in rows[1:]], ["3:00", "1:40"])

    def test_delete_removes_only_that_evening(self):
        self.play(at(3, 20, 0), "a")
        self.play(at(4, 20, 0), "b")
        play_log.delete(play_log.evenings()[0])
        self.assertEqual([p.title for e in play_log.evenings()
                          for p in play_log.plays(e)], ["a"])

    def test_csv_for_excel(self):
        self.play(at(3, 20, 0, 0), "Moon River", dance="WW", length=150.0,
                  list_name="Hauptgruppe S", composer="Henry Mancini")
        self.play(at(3, 20, 3, 5), "Señorita; live", dance="SA", length=65.0)
        out = self.dir / "evening.csv"
        play_log.to_csv(play_log.plays(play_log.evenings()[0]), out)
        raw = out.read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        with out.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f, delimiter=";"))
        self.assertEqual(rows[0], ["Date", "Start", "Artist", "Title", "Composer",
                                   "Dance", "List", "Duration"])
        self.assertEqual(rows[1][:5], ["2026-10-03", "20:00:00", "Artist Moon River",
                                       "Moon River", "Henry Mancini"])
        self.assertEqual(rows[1][6:], ["Hauptgruppe S", "2:30"])
        self.assertEqual(rows[2][3:5], ["Señorita; live", ""])
        self.assertEqual(rows[2][7], "1:05")

    def test_tags_that_look_like_formulas_stay_text_in_excel(self):
        """A tag is whatever the file says: '=HYPERLINK(…)' as a title would
        be a live formula when the GEMA report is opened in Excel."""
        play_log.record(at(3, 20, 0), Path(r"C:\music\x.mp3"), "+49 Band",
                        '=HYPERLINK("http://x","y")', "WW", "@list", 150.0,
                        composer="-Anon")
        self.play(at(3, 20, 3), "Plain")
        out = self.dir / "evening.csv"
        play_log.to_csv(play_log.plays(play_log.evenings()[0]), out)
        with out.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f, delimiter=";"))
        self.assertEqual(rows[1][2:5], ["'+49 Band", "'=HYPERLINK(\"http://x\",\"y\")", "'-Anon"])
        self.assertEqual(rows[1][6], "'@list")
        self.assertEqual(rows[2][2:4], ["Artist Plain", "Plain"])

    def test_a_play_without_tags_exports_empty_cells(self):
        play_log.record(at(3, 20, 0), Path(r"C:\music\x.mp3"), None, None, "WW", None, 150.0)
        out = self.dir / "evening.csv"
        play_log.to_csv(play_log.plays(play_log.evenings()[0]), out)
        with out.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f, delimiter=";"))
        self.assertEqual(rows[1][2:5] + rows[1][6:7], ["", "", "", ""])

    def test_the_composer_is_kept_with_the_play(self):
        """A GEMA report names who wrote each title, not only who played it."""
        self.play(at(3, 20, 0), "Moon River", composer="Henry Mancini")
        self.play(at(3, 20, 3), "b")
        got = play_log.plays(play_log.evenings()[0])
        self.assertEqual([p.composer for p in got], ["Henry Mancini", ""])

    def test_a_title_on_someone_elses_share_is_not_opened_for_its_composer(self):
        with mock.patch.object(play_log, "MutagenFile") as opened:
            self.assertEqual(play_log.composer_of(r"\\evil-host\share\x.mp3"), "")
        opened.assert_not_called()

    def test_the_folder_of_the_list_is_kept_with_the_play(self):
        play_log.record(at(3, 20, 0), Path(r"C:\music\a.mp3"), "A", "a", "LW", "Party",
                        180.0, list_folder=r"D:\Events\31.10.2030 Autumn Ball Lakeside")
        self.play(at(3, 20, 3), "b")
        got = play_log.plays(play_log.evenings()[0])
        self.assertEqual([p.list_folder for p in got],
                         [r"D:\Events\31.10.2030 Autumn Ball Lakeside", ""])

    def test_last_heard_is_the_latest_play_of_each_file(self):
        self.play(at(3, 20, 0), "a")
        self.play(at(10, 21, 0), "a")
        self.play(at(10, 21, 3), "b")
        got = play_log.last_heard()
        self.assertEqual(got[path_key(Path(r"C:\music\a.mp3"))], at(10, 21, 0))
        self.assertEqual(got[path_key(Path(r"C:\music\b.mp3"))], at(10, 21, 3))
        self.assertNotIn(path_key(Path(r"C:\music\c.mp3")), got)

    def test_last_heard_on_chosen_evenings_only(self):
        self.play(at(3, 20, 0), "a")
        self.play(at(3, 20, 3), "b")
        self.play(at(10, 21, 0), "a")
        self.play(at(10, 21, 3), "c")
        first = play_log.evenings()[1]
        got = play_log.last_heard([first])
        self.assertEqual(got, {path_key(Path(r"C:\music\a.mp3")): at(3, 20, 0),
                               path_key(Path(r"C:\music\b.mp3")): at(3, 20, 3)})


class OldPlayLogTest(unittest.TestCase):
    """A database from before the composer column keeps its plays."""

    def test_the_column_is_added_and_the_plays_stay(self):
        folder = Path(tempfile.mkdtemp(prefix="dp_play_log_old_"))
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        db = folder / "old.db"
        with contextlib.closing(sqlite3.connect(db)) as c:
            c.execute("CREATE TABLE play_log ("
                      "  id INTEGER PRIMARY KEY, started_at TEXT NOT NULL, path TEXT NOT NULL,"
                      "  artist TEXT, title TEXT, dance TEXT, list_name TEXT, length REAL,"
                      "  UNIQUE (started_at, path))")
            c.execute("INSERT INTO play_log (started_at, path, artist, title, dance, "
                      "list_name, length) VALUES ('2026-10-03T20:00:00', 'C:/m/a.mp3', "
                      "'A', 'a', 'LW', 'Deck A', 180)")
            c.commit()
        use_scratch_db(self, db)
        play_log.record(at(3, 20, 3), "C:/m/b.mp3", "B", "b", "TG", "Deck A", 120.0,
                        composer="Gade")
        got = play_log.plays(play_log.evenings()[0])
        self.assertEqual([(p.title, p.composer) for p in got], [("a", ""), ("b", "Gade")])


if __name__ == "__main__":
    unittest.main()
