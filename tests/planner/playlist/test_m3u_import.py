"""Tests for planner.playlist.m3u: export → import round-trip of the structured grid,
the marker-less heuristic import (round-robin / grouped layouts, trailing
backup variants) and the round-name → tier mapping."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from planner.models import MusicEntry
from planner.music.library import MusicLibrary
from planner.playlist.m3u import export_m3u
from planner.playlist.m3u_bundle import m3u_track_sizes
from planner.playlist.m3u_import import (
    IMPORT_EXTINF_RE,
    dance_from_header,
    grid_from_running_order,
    import_playlist_m3u,
    m3u_marker_rounds,
    m3u_marker_rounds_in_order,
    resolve_import_path,
    round_tiers,
    running_order_rounds,
    tier_for_round_name,
)
from planner.playlist.playlist_text import playlist_line_path


def _e(name, dance, bpm=None, duration=120):
    return MusicEntry(path=Path(rf"C:\music\{name}.mp3"), title=name,
                      dance=dance, bpm=bpm, duration=duration)


def _lib(*entries):
    """A library of just `entries` (make_external_entry is never hit — the
    paths don't exist)."""
    lib = MusicLibrary()
    lib.entries = list(entries)
    return lib


def _write_m3u(lines) -> Path:
    p = Path(tempfile.mkdtemp(prefix="dp_m3u_")) / "test.m3u"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


class TierForRoundNameTest(unittest.TestCase):

    def test_mappings(self):
        self.assertEqual(tier_for_round_name("Finale"), "final")
        self.assertEqual(tier_for_round_name("Semifinale"), "semi")
        self.assertEqual(tier_for_round_name("Halbfinale"), "semi")
        self.assertEqual(tier_for_round_name("Viertelfinale"), "early")
        self.assertEqual(tier_for_round_name("Vorrunde"), "early")
        self.assertEqual(tier_for_round_name("1. Zwischenrunde"), "early")

    def test_an_early_round_with_final_in_its_name_is_no_final(self):
        """Review B18: 'final' anywhere in the name made the import's round a
        final, while the final checks already knew these are early rounds."""
        for name in ("Quarterfinal", "Quarter-Final", "1/4 Finale", "1/8 Final",
                     "Achtelfinale", "Eighth final"):
            with self.subTest(name=name):
                self.assertEqual(tier_for_round_name(name), "early")
        self.assertEqual(tier_for_round_name("1/2 Finale"), "semi")
        self.assertEqual(round_tiers(["Vorfinale", "Zwischenrunde", "Finale"]),
                         ["pre_semi", "semi", "final"])


class RoundTiersTest(unittest.TestCase):
    """Tiers of an IMPORTED playlist are counted back from the final, exactly as
    `rounds_from_pattern` counts them for a typed '6-3-2-1'."""

    def test_the_round_before_the_final_is_the_semifinal(self):
        """Read off the names alone there was no semifinal in a three-round
        import: 'Zwischenrunde' says nothing, so it came in as an early round."""
        self.assertEqual(round_tiers(["Vorrunde", "Zwischenrunde", "Finale"]),
                         ["pre_semi", "semi", "final"])

    def test_the_ladder_reaches_back_four_rounds(self):
        self.assertEqual(
            round_tiers(["Vorrunde", "1. Zwischenrunde", "2. Zwischenrunde",
                          "3. Zwischenrunde", "Semifinale", "Finale"]),
            ["early", "early", "early", "pre_semi", "semi", "final"])

    def test_a_name_that_says_which_round_it_is_wins(self):
        """A file whose rounds are named out of position keeps its own word for
        it — a Viertelfinale is an early round wherever it stands."""
        self.assertEqual(round_tiers(["Achtelfinale", "Viertelfinale", "Finale"]),
                         ["early", "early", "final"])

    def test_nameless_rounds_still_get_the_ladder(self):
        self.assertEqual(round_tiers(["Runde 1", "Runde 2", "Runde 3"]),
                         ["pre_semi", "semi", "final"])

    def test_a_single_round_is_the_final(self):
        self.assertEqual(round_tiers(["Finale"]), ["final"])


class StructuredRoundTripTest(unittest.TestCase):
    """A grid exported by export_m3u re-imports to the identical grid."""

    def setUp(self):
        self.lw = [_e(f"lw30 - Waltz {i}", "LW", bpm=30) for i in range(3)]
        self.tg = [_e(f"tg33 - Tango {i}", "TG", bpm=33) for i in range(2)]
        self.playlist = {
            "Vorrunde": [[self.lw[0], self.tg[0]], [self.lw[1], self.tg[1]]],
            "Finale": [[self.lw[2], None]],   # TG final slot left unfilled
        }
        out = Path(tempfile.mkdtemp(prefix="dp_m3u_")) / "roundtrip.m3u"
        export_m3u(self.playlist, ["LW", "TG"], "roundtrip", dance_class="S",
                   out_path=out)
        self.res = import_playlist_m3u(out, _lib(*self.lw, *self.tg), None)

    def test_structure_detected(self):
        self.assertTrue(self.res["structured"])
        self.assertEqual(self.res["dances"], ["LW", "TG"])
        self.assertEqual([r.name for r in self.res["rounds"]],
                         ["Vorrunde", "Finale"])
        self.assertEqual([r.tier for r in self.res["rounds"]],
                         ["semi", "final"])   # the round before the final

    def test_grid_identical(self):
        def paths(pl):
            return {rn: [[e.path if e else None for e in h] for h in heats]
                    for rn, heats in pl.items()}
        self.assertEqual(paths(self.res["playlist"]), paths(self.playlist))

    def test_counts(self):
        self.assertEqual(self.res["missing"], 0)
        self.assertEqual(self.res["unknown"], 0)
        self.assertEqual(self.res["total"], 5)

    def test_library_entries_are_reused(self):
        self.assertIs(self.res["playlist"]["Vorrunde"][0][0], self.lw[0])

    def test_a_round_header_that_comes_back_is_kept_apart(self):
        """A hand-merged file with the same round header twice: the second
        block overwrote the first in the grid, so its tracks were gone while
        the round list still named it twice (review 2026-10-22, P1)."""
        one = Path(tempfile.mkdtemp(prefix="dp_m3u_")) / "one.m3u"
        two = Path(tempfile.mkdtemp(prefix="dp_m3u_")) / "two.m3u"
        export_m3u({"Finale": [[self.lw[0]]]}, ["LW"], "one", out_path=one)
        export_m3u({"Finale": [[self.lw[1]]]}, ["LW"], "two", out_path=two)
        merged = _write_m3u(one.read_text(encoding="utf-8").splitlines()
                            + two.read_text(encoding="utf-8").splitlines())
        res = import_playlist_m3u(merged, _lib(*self.lw), None)
        self.assertEqual([r.name for r in res["rounds"]],
                         ["Finale", "Finale (2)"])
        self.assertIs(res["playlist"]["Finale"][0][0], self.lw[0])
        self.assertIs(res["playlist"]["Finale (2)"][0][0], self.lw[1])

    def test_vanished_file_becomes_ghost_with_detected_dance(self):
        out = Path(tempfile.mkdtemp(prefix="dp_m3u_")) / "ghost.m3u"
        export_m3u({"Finale": [[self.lw[0]]]}, ["LW"], "ghost", out_path=out)
        res = import_playlist_m3u(out, _lib(), None)   # library doesn't know it
        self.assertEqual(res["missing"], 1)
        ghost = res["playlist"]["Finale"][0][0]
        self.assertEqual(ghost.path, self.lw[0].path)
        self.assertEqual(ghost.dance, "LW")


class HeuristicImportTest(unittest.TestCase):
    """Marker-less M3Us: dances from filenames, rounds from dance-set passes."""

    @staticmethod
    def _import(names):
        lines = ["#EXTM3U"]
        for n in names:
            lines += [f"#EXTINF:120,{n}", rf"C:\music\{n}.mp3"]
        return import_playlist_m3u(_write_m3u(lines), _lib(), None)

    def test_round_robin_passes_become_rounds(self):
        res = self._import(["lw30 - Waltz A", "tg33 - Tango A",
                            "lw30 - Waltz B", "tg33 - Tango B"])
        self.assertFalse(res["structured"])
        self.assertEqual(res["dances"], ["LW", "TG"])
        self.assertEqual([r.name for r in res["rounds"]],
                         ["Vorrunde", "Finale"])
        self.assertEqual([len(h) for h in res["playlist"].values()], [1, 1])

    def test_grouped_blocks_become_heats(self):
        # One pass with two songs per dance block → a single 2-heat round.
        res = self._import(["lw30 - Waltz A", "lw30 - Waltz B",
                            "tg33 - Tango A", "tg33 - Tango B"])
        self.assertEqual([r.name for r in res["rounds"]], ["Finale"])
        self.assertEqual(len(res["playlist"]["Finale"]), 2)

    def test_trailing_extra_song_becomes_backup(self):
        # A lone extra Tango after the final is an alternative, not a new round
        # and not an empty-celled second heat.
        res = self._import(["lw30 - Waltz A", "tg33 - Tango A",
                            "lw30 - Waltz B", "tg33 - Tango B",
                            "tg33 - Tango C"])
        self.assertEqual([r.name for r in res["rounds"]],
                         ["Vorrunde", "Finale"])
        self.assertEqual(len(res["playlist"]["Finale"]), 1)
        (slot, extras), = res["backups"].items()
        self.assertEqual(slot, ("Finale", 0, 1))   # under the last TG heat
        self.assertEqual([e.title for e in extras], ["tg33 - Tango C"])
        self.assertEqual(res["total"], 5)   # 4 grid slots + 1 backup


class ImportAccountingTest(unittest.TestCase):
    """Where the tracks the file listed ended up.

    The import dialog counts every path line while it works, then reports the
    songs the grid holds — and an operator watching 500 go by and reading 282
    afterwards has no way of knowing whether the rest were duplicates, lines the
    reader choked on, or tracks quietly left out. So the result carries the
    file's own count and the two ways a track can fail to reach the grid."""

    @staticmethod
    def _import(names, paths=None):
        lines = ["#EXTM3U"]
        for i, n in enumerate(names):
            path = paths[i] if paths else rf"C:\music\{n}.mp3"
            lines += [f"#EXTINF:120,{n}", path]
        return import_playlist_m3u(_write_m3u(lines), _lib(), None)

    def test_a_clean_list_imports_every_track_it_lists(self):
        res = self._import(["lw30 - Waltz A", "tg33 - Tango A",
                            "lw30 - Waltz B", "tg33 - Tango B"])
        self.assertEqual(res["raw"], 4)
        self.assertEqual(res["total"], 4)
        self.assertEqual(res["dupes"], 0)
        self.assertEqual(res["dropped"], 0)

    def test_a_file_listed_twice_is_counted_as_a_duplicate(self):
        """UltraMixer exports and merged lists repeat paths; the tracks still
        come in, but the file listed more than it holds and says so."""
        names = ["lw30 - Waltz A", "tg33 - Tango A",
                 "lw30 - Waltz A", "tg33 - Tango A"]
        res = self._import(names)
        self.assertEqual(res["raw"], 4)
        self.assertEqual(res["dupes"], 2)

    def test_the_same_path_written_differently_is_still_a_duplicate(self):
        res = self._import(["lw30 - Waltz A", "lw30 - Waltz A"],
                           paths=[r"C:\music\lw30 - Waltz A.mp3",
                                  r'"C:\MUSIC\LW30 - WALTZ A.mp3"'])
        self.assertEqual(res["dupes"], 1)

    def test_the_same_file_by_another_route_is_a_duplicate(self):
        # Review 12-07 F60: the count compared the line's text, not the file.
        res = self._import(["lw30 - Waltz A", "lw30 - Waltz A"],
                           paths=[r"C:\music\lw30 - Waltz A.mp3",
                                  "C:/music/./LW/../lw30 - Waltz A.mp3"])
        self.assertEqual(res["dupes"], 1)

    def test_a_track_of_no_known_dance_is_missing_from_the_grid_not_the_count(self):
        res = self._import(["lw30 - Waltz A", "tg33 - Tango A",
                            "Some Party Song", "lw30 - Waltz B",
                            "tg33 - Tango B"])
        self.assertEqual(res["raw"], 5)
        self.assertEqual(res["unknown"], 1)
        self.assertEqual(res["dropped"], 0)
        self.assertEqual(res["raw"] - res["unknown"], res["total"])

    def test_the_numbers_add_up(self):
        """raw - unknown - dropped == total, whichever way a track fell out."""
        for names in (["lw30 - Waltz A", "tg33 - Tango A"],
                      ["lw30 - Waltz A", "Party", "tg33 - Tango A",
                       "lw30 - Waltz B", "tg33 - Tango B", "tg33 - Tango C"],
                      ["Party A", "Party B", "lw30 - Waltz A"]):
            with self.subTest(names=names):
                res = self._import(names)
                self.assertEqual(
                    res["raw"] - res["unknown"] - res["dropped"], res["total"])

    def test_an_exported_grid_accounts_for_itself_too(self):
        lw = [_e(f"lw30 - Waltz {i}", "LW", bpm=30) for i in range(2)]
        out = Path(tempfile.mkdtemp(prefix="dp_m3u_")) / "acct.m3u"
        export_m3u({"Vorrunde": [[lw[0]]], "Finale": [[lw[1]]]}, ["LW"], "acct",
                   out_path=out)
        res = import_playlist_m3u(out, _lib(*lw), None)
        self.assertTrue(res["structured"])
        self.assertEqual(res["raw"], 2)
        self.assertEqual(res["total"], 2)
        self.assertEqual(res["dropped"], 0)


class RunningOrderRoundsTest(unittest.TestCase):
    """The rounds behind a FLAT running order — what heads the ─── strips of a
    player-only install. The order is only cut, never regrouped: it is the list
    the evening is played from."""

    def rounds(self, *dances):
        return running_order_rounds([_e(f"{d} {i}", d)
                                     for i, d in enumerate(dances)])

    def test_a_round_robin_order_is_cut_into_named_rounds(self):
        got = self.rounds("LW", "TG", "LW", "TG")
        self.assertEqual([n for n, _ in got], ["Vorrunde", "Finale"])
        self.assertEqual([[e.title for e in seg] for _, seg in got],
                         [["LW 0", "TG 1"], ["LW 2", "TG 3"]])

    def test_a_grouped_order_is_cut_the_same_way(self):
        """Each round listing all its heats of a dance in one block."""
        got = self.rounds("LW", "LW", "TG", "TG", "LW", "TG")
        self.assertEqual([n for n, _ in got], ["Vorrunde", "Finale"])
        self.assertEqual([len(seg) for _, seg in got], [4, 2])

    def test_three_passes_get_the_three_round_names(self):
        self.assertEqual([n for n, _ in self.rounds("LW", "TG", "LW", "TG",
                                                    "LW", "TG")],
                         ["Vorrunde", "Zwischenrunde", "Finale"])

    def test_a_single_pass_names_nothing(self):
        """One round over the whole list says nothing a strip could show."""
        self.assertEqual(self.rounds("LW", "TG", "WW"), [])

    def test_an_evening_of_passes_is_read_as_a_warm_up_list(self):
        """More passes than a tournament has rounds — that is no draw but a
        warm-up or a party list, and it is cut into the rounds those are built
        from instead of being left nameless."""
        got = self.rounds(*(["LW", "TG"] * 8))
        self.assertEqual([n for n, _ in got],
                         [f"Standardrunde {n}" for n in range(1, 9)])
        self.assertEqual([[e.title for e in seg] for _, seg in got][0],
                         ["LW 0", "TG 1"])

    def test_a_warm_up_list_alternates_its_sections(self):
        """Standard and Latin rounds take turns, each numbered in its own
        section — what the 🤸 panel has always shown."""
        got = self.rounds(*(["LW", "TG", "CC", "SA"] * 8))
        self.assertEqual([n for n, _ in got][:6],
                         ["Standardrunde 1", "Lateinrunde 1",
                          "Standardrunde 2", "Lateinrunde 2",
                          "Standardrunde 3", "Lateinrunde 3"])

    def test_asked_for_a_competition_only_a_warm_up_list_names_nothing(self):
        """The 🤸 panel has its own warm-up cut and only wants to know whether
        the file is a competition running order instead."""
        entries = [_e(f"{d} {i}", d)
                   for i, d in enumerate(["LW", "TG"] * 8)]
        self.assertEqual(running_order_rounds(entries, warmup=False), [])


class GridFromRunningOrderTest(unittest.TestCase):
    """A flat running order read back into a round/heat grid — the way out of a
    deck's free order. Nothing is re-sorted: the songs, their order and the
    rounds they are shown in are what the grid is built from."""

    def order(self, *dances):
        return [_e(f"{d} {i}", d) for i, d in enumerate(dances)]

    def test_the_rounds_it_is_told_are_the_rounds_it_builds(self):
        res = grid_from_running_order(
            self.order("LW", "TG", "LW", "TG"),
            ["Vorrunde", "Vorrunde", "Endrunde", "Endrunde"])
        self.assertEqual([r.name for r in res["rounds"]], ["Vorrunde", "Endrunde"])
        self.assertEqual([e.title for e in res["playlist"]["Endrunde"][0]],
                         ["LW 2", "TG 3"])

    def test_tracks_past_the_last_name_stay_in_that_round(self):
        """L19: names saved before the list grew were zipped against it, and
        every track past the last name fell out of the grid — which the caller
        then blamed on the tracks having no dance."""
        res = grid_from_running_order(
            self.order("LW", "TG", "LW", "TG"),
            ["Vorrunde", "Vorrunde", "Endrunde"])
        self.assertEqual(res["total"], 4)
        self.assertEqual([e.title for e in res["playlist"]["Endrunde"][0]],
                         ["LW 2", "TG 3"])

    def test_without_names_the_rounds_are_worked_out(self):
        """Same heuristic as importing a marker-less .m3u."""
        res = grid_from_running_order(self.order("LW", "TG", "LW", "TG"))
        self.assertEqual([r.name for r in res["rounds"]], ["Vorrunde", "Finale"])

    def test_a_round_that_comes_back_is_kept_apart(self):
        """Two stretches called the same thing are two rounds, not one — a dict
        key would have quietly swallowed the first."""
        res = grid_from_running_order(
            self.order("LW", "TG", "LW"), ["Vorrunde", "Finale", "Vorrunde"])
        self.assertEqual([r.name for r in res["rounds"]],
                         ["Vorrunde", "Finale", "Vorrunde (2)"])

    def test_a_track_of_no_known_dance_is_counted_not_hidden(self):
        entries = self.order("LW", "TG")
        entries.append(MusicEntry(path=Path(r"C:\music\x.mp3"), title="x"))
        res = grid_from_running_order(entries)
        self.assertEqual(res["unknown"], 1)
        self.assertEqual(res["total"], 2)

    def test_an_evening_of_passes_names_its_warm_up_rounds(self):
        """'Runde 1…16' said nothing the deck could use; the rounds an Eintanzen
        list was actually built from do."""
        res = grid_from_running_order(self.order(*(["LW", "TG", "CC", "SA"] * 8)))
        self.assertEqual([r.name for r in res["rounds"]][:4],
                         ["Standardrunde 1", "Lateinrunde 1",
                          "Standardrunde 2", "Lateinrunde 2"])
        self.assertEqual([e.title for e in res["playlist"]["Standardrunde 1"][0]
                          if e is not None], ["LW 0", "TG 1"])
        self.assertEqual(res["total"], 32)   # every track keeps its place

    def test_a_list_of_nothing_danceable_builds_no_grid(self):
        res = grid_from_running_order(
            [MusicEntry(path=Path(r"C:\music\x.mp3"), title="x")])
        self.assertEqual(res["dances"], [])
        self.assertEqual(res["total"], 0)


class MarkerRoundsTest(unittest.TestCase):
    """Rounds read straight from the markers this app writes into its exports —
    exact names ('Endrunde', not a guessed 'Finale') and exact boundaries."""

    def test_every_track_gets_the_round_it_was_exported_under(self):
        lw = [_e(f"lw30 - Waltz {i}", "LW", bpm=30) for i in range(2)]
        out = Path(tempfile.mkdtemp(prefix="dp_m3u_")) / "marked.m3u"
        export_m3u({"Vorrunde": [[lw[0]]], "Endrunde": [[lw[1]]]}, ["LW"],
                   "marked", dance_class="S", out_path=out)
        self.assertEqual(m3u_marker_rounds(out),
                         {str(lw[0].path).lower(): "Vorrunde",
                          str(lw[1].path).lower(): "Endrunde"})

    def test_the_ordered_reading_keeps_a_track_played_twice(self):
        """A paso doble played again in the final is two lines in the file, and
        each line has its own round — which a path→round map cannot say."""
        lw = _e("lw30 - Waltz", "LW", bpm=30)
        out = Path(tempfile.mkdtemp(prefix="dp_m3u_")) / "twice.m3u"
        export_m3u({"Vorrunde": [[lw]], "Finale": [[lw]]}, ["LW"], "twice",
                   dance_class="S", out_path=out)
        self.assertEqual([name for _p, name in m3u_marker_rounds_in_order(out)],
                         ["Vorrunde", "Finale"])
        self.assertEqual(m3u_marker_rounds(out),
                         {str(lw.path).lower(): "Vorrunde"})   # first one wins

    def test_a_plain_m3u_carries_none(self):
        p = _write_m3u(["#EXTM3U", r"C:\music\lw30 - Waltz.mp3"])
        self.assertEqual(m3u_marker_rounds(p), {})

    def test_a_bare_name_is_keyed_by_the_file_next_to_the_playlist(self):
        """BUG_REVIEW B6.1: keyed as the bare name, its round never matched
        the path `read_m3u_tracks` gives the same line."""
        p = _write_m3u(["#EXTM3U", "# ══ Vorrunde (1 Heat) ══", "lw30 - Waltz.mp3"])
        self.assertEqual(m3u_marker_rounds_in_order(p),
                         [(str(p.parent / "lw30 - Waltz.mp3").lower(), "Vorrunde")])

    def test_an_unreadable_file_carries_none(self):
        self.assertEqual(m3u_marker_rounds(Path("nope") / "gone.m3u"), {})


class DanceFromHeaderTest(unittest.TestCase):
    """Review #122: a section header of a social dance names that dance."""

    def test_social_dances_are_found(self):
        for name, code in (("Tango Argentino", "TANGOARG"), ("Salsa", "SALSA"),
                           ("Discofox", "DISCOFOX"), ("Bachata", "BACHATA"),
                           ("West Coast Swing", "WCS"), ("Kizomba", "KIZOMBA"),
                           ("Forró", "FORRO"), ("Boogie Woogie", "BW"),
                           ("Line Dance", "LD")):
            self.assertEqual(dance_from_header(name), code, name)

    def test_the_competition_dances_stay(self):
        self.assertEqual(dance_from_header("Tango"), "TG")
        self.assertEqual(dance_from_header("Waltz"), "LW")
        self.assertEqual(dance_from_header("Walzer"), "LW")
        self.assertEqual(dance_from_header("Wiener Walzer"), "WW")
        self.assertEqual(dance_from_header("Cha-Cha"), "CC")


class StrayTrackDanceTest(unittest.TestCase):
    """Review #117: the EXTINF label names the dance of a track with no header."""

    def test_the_label_places_a_track_whose_tags_do_not(self):
        lib = _lib(MusicEntry(path=Path(r"C:\music	rack.mp3"), title="Song"))
        p = _write_m3u(["#EXTM3U", "# ══ Vorrunde (1 Heat) ══",
                        "#EXTINF:120,Song [Samba]", r"C:\music	rack.mp3"])
        res = import_playlist_m3u(p, lib, None)
        self.assertEqual(res["unknown"], 0)


class ResolveAndLineTest(unittest.TestCase):

    def test_a_real_file_without_a_cache_is_found(self):
        """Review #123: a file that is there is not a ghost for want of a cache."""
        d = Path(tempfile.mkdtemp(prefix="dp_m3u_"))
        f = d / "Song.mp3"
        f.write_bytes(b"ID3")
        _ent, found, _hit = resolve_import_path(str(f), _lib(), None, "Song")
        self.assertTrue(found)

    def test_file_urls_are_paths(self):
        """Review #135: file:///C:/x.mp3 is not relative to the playlist."""
        base = Path("D:/lists")
        self.assertEqual(playlist_line_path("file:///C:/m/x%20y.mp3", base),
                         Path("C:/m/x y.mp3"))

    def test_a_file_url_with_a_raw_hash_or_question_mark_keeps_its_name(self):
        """Not every tool writes %23 and %3F."""
        for line, want in (("file:///C:/M/Song #1.mp3", "C:/M/Song #1.mp3"),
                           ("file:///C:/M/Why%20me?.mp3", "C:/M/Why me?.mp3"),
                           ("file:///C:/M/Song %231.mp3", "C:/M/Song #1.mp3")):
            self.assertEqual(playlist_line_path(line, None), Path(want), line)

    def test_a_file_url_keeps_its_network_host(self):
        for line, want in (("file://nas/music/a.mp3", "//nas/music/a.mp3"),
                           ("file:////nas/music/a.mp3", "//nas/music/a.mp3"),
                           ("file://localhost/C:/m/a.mp3", "C:/m/a.mp3"),
                           ("file://C:/m/a.mp3", "C:/m/a.mp3")):
            self.assertEqual(playlist_line_path(line, Path("D:/lists")), Path(want), line)

    def test_a_file_url_from_another_pc_is_decoded_before_the_search(self):
        """The search folders and the title got the raw line, %20 and all."""
        remapper = mock.Mock()
        remapper.remap.return_value = None
        ent, found, _hit = resolve_import_path(
            "file:///Q:/m/Song%20x.mp3", _lib(), None, "", remapper)
        self.assertEqual(Path(remapper.remap.call_args.args[0]), Path("Q:/m/Song x.mp3"))
        self.assertEqual((ent.title, found), ("Song x", False))

    def test_a_file_url_on_a_foreign_host_is_not_looked_up(self):
        with mock.patch("planner.music.paths._is_file", return_value=False) as looked_up:
            _ent, found, _hit = resolve_import_path(
                "file://nas/music/a.mp3", _lib(), None, "Song")
        looked_up.assert_not_called()
        self.assertFalse(found)

    def test_a_nul_in_a_line_sizes_as_zero(self):
        """Review #135: a NUL in a path line raises ValueError, not OSError."""
        p = _write_m3u(["#EXTM3U", "bad\x00name.mp3"])
        self.assertEqual(m3u_track_sizes(p), [0])

    def test_extinf_with_a_float_duration_or_attributes(self):
        """Review #134: both forms still give the title."""
        for line in ("#EXTINF:120.5,Song [T29]", '#EXTINF:-1 tvg-id="x",Song [T29]'):
            m = IMPORT_EXTINF_RE.match(line)
            self.assertIsNotNone(m, line)
            self.assertEqual(m.group(2), "Song [T29]")

    def test_a_line_separator_in_a_title_is_not_a_line_break(self):
        """Review #134: only \n ends a line of an m3u."""
        p = _write_m3u(["#EXTM3U", "#EXTINF:120,Song\u2028Evil.mp3", "x.mp3"])
        self.assertEqual(len(m3u_track_sizes(p)), 1)


if __name__ == "__main__":
    unittest.main()
