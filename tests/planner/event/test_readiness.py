#!/usr/bin/env python3
"""🚦 Event readiness: the checks that already exist, as one pre-flight.

Run:  py -m unittest tests.planner.event.test_readiness -v

Before an event, the DJ wants one answer: will tonight's lists play? Missing
files (or a whole drive that is not plugged in), tracks the 🔊 equalizer has no
loudness for, tracks the 🔇 skip has no silence probe for, Paso Dobles without
highlights and duplicates across the decks were each a separate check. The
readiness report runs them together and grades each green, yellow or red.
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from planner.event import readiness
from planner.event.readiness import FAIL, OK, WARN, readiness_findings


class _Cache:
    """Only what the report asks of the AudioCache."""

    def __init__(self, lufs=(), silences=(), pd=()):
        self.lufs, self.silences, self.pd = set(lufs), set(silences), set(pd)

    def get_lufs(self, path, touch_disk=True):
        return -14.0 if str(path) in self.lufs else None

    def get_silences(self, path, touch_disk=True):
        return [] if str(path) in self.silences else None

    def get_pd_highlights(self, path):
        return [10.0, None, 60.0] if str(path) in self.pd else None


class ReadinessTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_ready_"))
        self.addCleanup(shutil.rmtree, self.dir, True)

    def track(self, name, dance="LW"):
        p = self.dir / f"{name}.mp3"
        p.write_bytes(b"ID3")
        return (p, dance)

    def by_key(self, findings):
        return {f.key: f for f in findings}

    def test_a_fully_prepared_evening_is_green(self):
        lw, pd = self.track("Valse"), self.track("Espana", "PD")
        everything = {str(lw[0]), str(pd[0])}
        found = readiness_findings(
            [lw, pd], _Cache(everything, everything, {str(pd[0])}),
            {"within": [], "cross": []})
        self.assertEqual({f.level for f in found}, {OK})
        self.assertEqual(readiness.overall(found), OK)

    def test_a_missing_file_is_red_and_fixed_by_the_path_fixer(self):
        gone = (self.dir / "Gone.mp3", "TG")
        f = self.by_key(readiness_findings([gone], _Cache(), {}))["files"]
        self.assertEqual((f.level, f.fix), (FAIL, "paths"))
        self.assertIn("Gone", f.detail)

    @unittest.skipUnless(sys.platform == "win32", "drive letters are Windows'")
    def test_an_unplugged_drive_is_named(self):
        # A drive letter that cannot exist on any machine.
        gone = (Path("Ω:/tanzcds/standardcd/LW/Valse.mp3"), "LW")
        f = self.by_key(readiness_findings([gone, gone], _Cache(), {}))["files"]
        self.assertEqual(f.level, FAIL)
        self.assertIn("Ω:", f.detail)

    @unittest.skipUnless(sys.platform == "win32", "drive letters are Windows'")
    def test_a_missing_file_on_a_connected_drive_is_named_beside_the_unplugged_one(self):
        # Review 12-07 F55: the drive line counted it in and hid its name.
        unplugged = (Path("Ω:/tanzcds/standardcd/LW/Valse.mp3"), "LW")
        gone = (self.dir / "Gone.mp3", "TG")
        f = self.by_key(readiness_findings([unplugged, gone], _Cache(), {}))["files"]
        self.assertEqual((f.level, f.count), (FAIL, 2))
        self.assertIn("1 titles live there", f.detail)
        self.assertIn("Gone", f.detail)

    def test_tracks_off_the_referenzpfad_are_yellow_like_the_path_fixer_says(self):
        """Marcel: the line said "every title is where the list says" while
        🧭 Fix paths reported 93 valid tracks not on the Referenzpfad."""
        ref = self.dir / "tanzcds"
        (ref / "LW").mkdir(parents=True)
        (ref / "LW" / "Valse.mp3").write_bytes(b"ID3")
        (self.dir / "LW").mkdir()
        elsewhere = self.dir / "LW" / "Valse.mp3"
        elsewhere.write_bytes(b"ID3")
        lonely = self.track("Treat You Better B")
        on_ref = (ref / "LW" / "Valse.mp3", "LW")
        found = readiness_findings([(elsewhere, "LW"), lonely, on_ref], _Cache(), {},
                                   reference_root=str(ref))
        f = self.by_key(found)["files"]
        self.assertEqual((f.level, f.fix, f.count), (WARN, "paths", 2))
        self.assertIn("Reference path", f.detail)
        self.assertIn("Treat You Better B", f.detail)

    def test_without_a_referenzpfad_present_files_stay_green(self):
        f = self.by_key(readiness_findings([self.track("Valse")], _Cache(), {}))["files"]
        self.assertEqual(f.level, OK)

    def test_unmeasured_tracks_are_yellow_with_their_fix(self):
        lw = self.track("Valse")
        f = self.by_key(readiness_findings([lw], _Cache(), {}))
        self.assertEqual((f["loudness"].level, f["loudness"].fix), (WARN, "loudness"))
        self.assertEqual((f["silences"].level, f["silences"].fix), (WARN, "silences"))
        self.assertEqual(f["loudness"].count, 1)

    def test_only_paso_dobles_need_highlights(self):
        lw, pd = self.track("Valse"), self.track("Espana", "PD")
        f = self.by_key(readiness_findings([lw, pd], _Cache(), {}))["pd"]
        self.assertEqual((f.level, f.count, f.fix), (WARN, 1, "pd"))

    def test_without_paso_dobles_the_highlights_are_green(self):
        f = self.by_key(readiness_findings([self.track("Valse")], _Cache(), {}))["pd"]
        self.assertEqual(f.level, OK)

    def test_a_missing_file_is_not_also_counted_as_unmeasured(self):
        gone = (self.dir / "Gone.mp3", "PD")
        f = self.by_key(readiness_findings([gone], _Cache(), {}))
        self.assertEqual((f["loudness"].count, f["silences"].count, f["pd"].count),
                         (0, 0, 0))

    def test_each_track_counts_once(self):
        lw = self.track("Valse")
        f = self.by_key(readiness_findings([lw, lw, lw], _Cache(), {}))["loudness"]
        self.assertEqual(f.count, 1)

    def test_duplicates_are_yellow_and_open_the_resolve_dialog(self):
        rec = {"title": "Valse"}
        report = {"within": [{"file": "A", "clusters": [{"members": [rec, rec]}]}],
                  "cross": [{"file_a": "A", "file_b": "B",
                             "exact": [(rec, rec)], "similar": [(rec, rec)]}]}
        f = self.by_key(readiness_findings([self.track("Valse")], _Cache(), report))
        self.assertEqual((f["duplicates"].level, f["duplicates"].count,
                          f["duplicates"].fix), (WARN, 3, "duplicates"))

    def test_nothing_to_play_is_yellow(self):
        found = readiness_findings([], _Cache(), {})
        self.assertEqual([(f.key, f.level) for f in found], [("empty", WARN)])

    def test_without_a_cache_the_measurements_are_unknown(self):
        f = self.by_key(readiness_findings([self.track("Valse")], None, {}))
        self.assertNotIn("loudness", f)
        self.assertIn("files", f)

    def test_the_worst_light_wins(self):
        found = readiness_findings([(self.dir / "Gone.mp3", "LW")], _Cache(), {})
        self.assertEqual(readiness.overall(found), FAIL)

    def test_the_music_check_is_left_out_when_it_did_not_run(self):
        found = readiness_findings([self.track("Valse")], None, {})
        self.assertNotIn("music", self.by_key(found))

    def test_a_clean_music_check_is_green(self):
        found = self.by_key(readiness_findings([self.track("Valse")], None, {},
                                               music=([], [])))
        self.assertEqual((found["music"].level, found["music"].fix), (OK, None))

    def test_music_problems_are_yellow_and_open_the_report(self):
        titles = ["Moon", "Sun", "Star", "Comet"]
        found = self.by_key(readiness_findings(
            [self.track("Valse")], None, {}, music=(titles, ["Deck A"])))
        music = found["music"]
        self.assertEqual((music.level, music.count, music.fix), (WARN, 5, "music"))
        self.assertIn("4 titles with a tempo or length problem: Moon, Sun, Star, …",
                      music.detail)
        self.assertIn("1 playlists with uneven rounds or heats: Deck A", music.detail)


class DeskFindingsTest(unittest.TestCase):
    """The desk around the music: the sound outputs, the 🎛 controller and
    whether the machine stays awake through an hour nobody touches it."""

    def test_every_chosen_output_plugged_in_is_green(self):
        f = readiness.outputs_finding([], False)
        self.assertEqual((f.key, f.level, f.fix), ("outputs", OK, None))

    def test_an_unplugged_music_card_is_red_and_names_it(self):
        f = readiness.outputs_finding([("music", "Out 1/2 (USB)")], False)
        self.assertEqual((f.level, f.count, f.fix), (FAIL, 1, "outputs"))
        self.assertIn("🎵  Music: Out 1/2 (USB) is not connected", f.detail)

    def test_an_unplugged_pre_listen_card_is_only_yellow(self):
        """Without its card the preview plays on the system default — the
        hall still hears the right thing."""
        f = readiness.outputs_finding([("cue", "Headphones")], False)
        self.assertEqual((f.level, f.fix), (WARN, "outputs"))
        self.assertIn("Headphones", f.detail)

    def test_pre_listen_on_the_music_output_is_yellow(self):
        f = readiness.outputs_finding([], True)
        self.assertEqual((f.level, f.count, f.fix), (WARN, 1, "outputs"))
        self.assertIn("refused", f.detail)

    def test_pre_listen_sharing_the_music_output_is_yellow_not_red(self):
        """Marcel: warn, "orange level not red": the hall hears every
        preview, but the evening still plays."""
        f = readiness.outputs_finding([], False, cue_shared=True)
        self.assertEqual((f.level, f.count, f.fix), (WARN, 1, "outputs"))
        self.assertIn("same output as the music", f.detail)

    def test_both_problems_are_listed_and_the_worst_wins(self):
        f = readiness.outputs_finding([("cartwall", "Out 3/4")], True)
        self.assertEqual((f.level, f.count), (FAIL, 2))
        self.assertIn("Out 3/4", f.detail)
        self.assertIn("refused", f.detail)

    def test_a_rehearsal_profile_left_on_is_red_and_names_it(self):
        """Everything on the headphones: the hall would hear nothing."""
        f = readiness.outputs_finding([], False, rehearsal="Evening prep")
        self.assertEqual((f.level, f.count, f.fix), (FAIL, 1, "outputs"))
        self.assertIn("Evening prep", f.detail)
        self.assertIn("hall hears nothing", f.detail)

    def test_no_rehearsal_profile_adds_no_line(self):
        f = readiness.outputs_finding([], False, rehearsal=None)
        self.assertEqual(f.level, OK)

    def test_the_rehearsal_line_comes_first_among_the_problems(self):
        f = readiness.outputs_finding([("cue", "Headphones")], False, rehearsal="Prep")
        self.assertEqual((f.level, f.count), (FAIL, 2))
        self.assertTrue(f.detail.splitlines()[0].startswith("🔇"))

    def test_no_controller_set_up_leaves_its_line_out(self):
        self.assertIsNone(readiness.controller_finding("", False))

    def test_a_connected_controller_is_green(self):
        f = readiness.controller_finding("nanoKONTROL2", True)
        self.assertEqual((f.key, f.level, f.fix), ("controller", OK, None))
        self.assertIn("nanoKONTROL2", f.detail)

    def test_a_missing_controller_is_only_yellow(self):
        """Not every evening needs one, so it never turns the report red."""
        f = readiness.controller_finding("nanoKONTROL2", False)
        self.assertEqual((f.level, f.fix), (WARN, "controller"))
        self.assertIn("nanoKONTROL2", f.detail)

    def test_keep_awake_on_is_green(self):
        f = readiness.awake_finding(True)
        self.assertEqual((f.key, f.level, f.fix), ("awake", OK, None))

    def test_keep_awake_off_is_yellow_with_a_fix(self):
        f = readiness.awake_finding(False)
        self.assertEqual((f.level, f.fix), (WARN, "awake"))

    def test_mains_power_is_green(self):
        f = readiness.power_finding((True, 43))
        self.assertEqual((f.key, f.level, f.fix), ("power", OK, None))

    def test_a_battery_is_yellow_and_says_how_full(self):
        f = readiness.power_finding((False, 43))
        self.assertEqual((f.key, f.level, f.fix), ("power", WARN, None))
        self.assertIn("43 %", f.detail)

    def test_a_battery_that_does_not_say_how_full_still_warns(self):
        f = readiness.power_finding((False, None))
        self.assertEqual(f.level, WARN)
        self.assertNotIn("%", f.detail)

    def test_power_nobody_can_tell_leaves_its_line_out(self):
        self.assertIsNone(readiness.power_finding(None))


class KidsFindingTest(unittest.TestCase):
    """🧒 A Kinder or Junioren round with a title not for kids, or one whose
    lyrics nobody has checked yet."""

    # ===== Acceptance criteria =====
    def test_a_flagged_title_in_a_kids_round_is_yellow_and_named(self):
        f = readiness.kids_finding(3, [Path("Rude Song.mp3")], [])
        self.assertEqual((f.key, f.level, f.count), ("kids", WARN, 1))
        self.assertIn("Rude Song", f.detail)

    def test_maybe_and_not_for_kids_are_named_apart(self):
        """Marcel 2026-12-07: "also maybe and not suited should be seperat in
        the comment x titles not for kids"."""
        rude, mild = Path("Rude Song.mp3"), Path("Mild Song.mp3")
        f = readiness.kids_finding(3, [rude, mild], [], maybe=[mild])
        not_for_kids, maybe = f.detail.split("\n")
        self.assertIn("Rude Song", not_for_kids)
        self.assertNotIn("Mild Song", not_for_kids)
        self.assertIn("maybe", maybe)
        self.assertIn("Mild Song", maybe)
        self.assertEqual(f.count, 2)

    def test_only_maybes_leave_the_not_for_kids_sentence_out(self):
        mild = Path("Mild Song.mp3")
        f = readiness.kids_finding(3, [mild], [], maybe=[mild])
        self.assertTrue(f.detail.startswith("1 titles maybe not for kids"))

    def test_titles_without_a_transcript_are_yellow_and_counted(self):
        f = readiness.kids_finding(3, [], [Path("a.mp3"), Path("b.mp3")])
        self.assertEqual((f.level, f.count), (WARN, 2))
        self.assertIn("2 of 3", f.detail)

    def test_clean_kids_rounds_are_green(self):
        self.assertEqual(readiness.kids_finding(3, [], []).level, OK)

    # ===== Coverage and null checks =====
    def test_no_kids_round_leaves_the_line_out(self):
        self.assertIsNone(readiness.kids_finding(0, [], []))


class YouthFindingTest(unittest.TestCase):
    """🧑 A Jugend round: the same check under its own label, since some
    titles flagged not for kids suit 16-18 year olds."""

    # ===== Acceptance criteria =====
    def test_a_flagged_title_in_a_jugend_round_is_yellow_under_its_own_label(self):
        f = readiness.youth_finding(3, [Path("Rude Song.mp3")], [])
        self.assertEqual((f.key, f.level, f.count), ("youth", WARN, 1))
        self.assertIn("Jugend", f.title)
        self.assertIn("Rude Song", f.detail)
        self.assertIn("check whether they fit", f.detail)

    def test_a_maybe_in_a_jugend_round_is_named_on_its_own_line(self):
        rude, mild = Path("Rude Song.mp3"), Path("Mild Song.mp3")
        f = readiness.youth_finding(3, [rude, mild], [], maybe=[mild])
        _flagged, maybe = f.detail.split("\n")
        self.assertIn("maybe", maybe)
        self.assertIn("Mild Song", maybe)
        self.assertIn("check whether they fit", maybe)

    def test_clean_jugend_rounds_are_green(self):
        self.assertEqual(readiness.youth_finding(3, [], []).level, OK)

    # ===== Core behavior =====
    def test_titles_without_a_transcript_are_counted_as_for_kids(self):
        f = readiness.youth_finding(3, [], [Path("a.mp3")])
        self.assertEqual((f.level, f.count), (WARN, 1))
        self.assertIn("1 of 3", f.detail)

    # ===== Coverage and null checks =====
    def test_no_jugend_round_leaves_the_line_out(self):
        self.assertIsNone(readiness.youth_finding(0, [], []))


if __name__ == "__main__":
    unittest.main(verbosity=2)
