"""Tests for the pure helpers behind the playing-mode desk features: the
audible-play-length arithmetic, the spoken next-dance announcement and the
recorded clips it is made from."""
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gui.decks.running_order import Row, RunningOrder
from planner import i18n, terms
from player.audio import announce
from player.audio.announce import (
    DanceAnnouncer,
    announce_clips,
    announce_text,
    clip_bounds,
    clip_genders,
    clip_language,
    parse_bounds,
    pick_clip_gender,
)
from player.window.main_pause import PauseMusicMixin, PauseMusicWindowMixin
from shared.audio.playback import (
    audible_played_secs,
    note_tempo_change,
    rewind_tempo_history,
    tempo_shift_secs,
)


class _PauseHost(PauseMusicMixin, PauseMusicWindowMixin):
    """Both halves of the pause on one fake: the desk is its own window."""

    win = property(lambda self: self)


class AudiblePlayedSecsTest(unittest.TestCase):

    def test_plain_position_is_identity(self):
        self.assertAlmostEqual(audible_played_secs(45_000, 0, 1.0), 45.0)

    def test_skipped_intro_does_not_count_as_played(self):
        # 8 s of leading silence were jumped over: at file position 1:53 the
        # floor has heard exactly the 1:45 of music the play length promises.
        self.assertAlmostEqual(audible_played_secs(113_000, 8_000, 1.0), 105.0)

    def test_tempo_rate_stretches_file_time(self):
        # At +16 % the file runs faster than the clock, so 105 wall-clock
        # seconds of dancing cost 121.8 s of track.
        self.assertAlmostEqual(audible_played_secs(121_800, 0, 1.16), 105.0,
                               places=3)

    def test_offset_and_rate_combine(self):
        self.assertAlmostEqual(
            audible_played_secs(121_800 + 8_000, 8_000, 1.16), 105.0, places=3)

    def test_position_before_offset_is_zero_not_negative(self):
        self.assertEqual(audible_played_secs(3_000, 8_000, 1.0), 0.0)

    def test_zero_rate_does_not_divide_by_zero(self):
        # A rate of 0 is never a real playback rate — treat it as normal speed
        # rather than blowing up or returning an absurd number.
        self.assertAlmostEqual(audible_played_secs(1_000, 0, 0.0), 1.0)

    def test_none_rate_is_treated_as_normal_speed(self):
        self.assertAlmostEqual(audible_played_secs(30_000, 0, None), 30.0)


class TempoShiftTest(unittest.TestCase):
    """A tempo moved mid-title: what was danced so far stays danced. The
    log's Sofia went to −16 % at 1:18.9 and the cut fired a second later,
    because the whole 1:18.9 was suddenly read as slowed music."""

    # ===== Acceptance criteria =====

    def test_slowing_down_late_does_not_cut_the_title_short(self):
        shift = tempo_shift_secs(78_889, 0, 1.0, 0.84)
        self.assertAlmostEqual(
            audible_played_secs(78_889, 0, 0.84, shift), 78.889, places=3)

    def test_speeding_up_late_does_not_stretch_the_title(self):
        shift = tempo_shift_secs(60_000, 0, 1.0, 1.16)
        self.assertAlmostEqual(
            audible_played_secs(60_000, 0, 1.16, shift), 60.0, places=3)

    # ===== Core behavior =====

    def test_the_music_after_the_change_counts_at_the_new_tempo(self):
        shift = tempo_shift_secs(60_000, 0, 1.0, 0.84)
        # 8.4 s of file at 0.84 are 10 s on the floor.
        self.assertAlmostEqual(
            audible_played_secs(68_400, 0, 0.84, shift), 70.0, places=3)

    def test_two_changes_add_up(self):
        shift = tempo_shift_secs(30_000, 0, 1.0, 0.84)
        shift += tempo_shift_secs(38_400, 0, 0.84, 1.16)
        self.assertAlmostEqual(
            audible_played_secs(38_400 + 11_600, 0, 1.16, shift), 50.0,
            places=3)

    def test_a_skipped_intro_still_does_not_count(self):
        shift = tempo_shift_secs(18_000, 8_000, 1.0, 1.16)
        self.assertAlmostEqual(
            audible_played_secs(18_000, 8_000, 1.16, shift), 10.0, places=3)

    # ===== Coverage and null checks =====

    def test_a_change_before_the_music_starts_shifts_nothing(self):
        self.assertEqual(tempo_shift_secs(0, 0, 1.0, 0.84), 0.0)
        self.assertEqual(tempo_shift_secs(3_000, 8_000, 1.0, 0.84), 0.0)

    def test_the_same_rate_shifts_nothing(self):
        self.assertEqual(tempo_shift_secs(50_000, 0, 0.9, 0.9), 0.0)


class TempoRewindTest(unittest.TestCase):
    """A seek back past a tempo change: the tempo history after the new
    position never happened. Kept, a −16 % at 1:00 then a seek to the start
    read 0:00 floor time for the first 9.6 s (the shift is negative), and
    the title ran that much longer; +16 % then back cut it short."""

    @staticmethod
    def changed(position_ms, old, new, marks=(), shift=0.0, offset_ms=0):
        return note_tempo_change(list(marks), shift, position_ms, offset_ms, old, new)

    # ===== Acceptance criteria =====

    def test_a_seek_to_the_start_after_slowing_down_counts_from_zero(self):
        marks, shift = self.changed(60_000, 1.0, 0.84)
        marks, shift = rewind_tempo_history(marks, shift, 0, 0, 0.84)
        self.assertAlmostEqual(audible_played_secs(0, 0, 0.84, shift), 0.0)
        # 8.4 s of file at 0.84 are 10 s on the floor, from the start.
        self.assertAlmostEqual(audible_played_secs(8_400, 0, 0.84, shift), 10.0)

    def test_a_seek_back_after_speeding_up_keeps_the_music_before_it(self):
        marks, shift = self.changed(60_000, 1.0, 1.16)
        marks, shift = rewind_tempo_history(marks, shift, 30_000, 0, 1.16)
        # The first 30 s were danced at 1.0; from there on it is 1.16.
        self.assertAlmostEqual(audible_played_secs(30_000, 0, 1.16, shift), 30.0)
        self.assertAlmostEqual(audible_played_secs(41_600, 0, 1.16, shift), 40.0)

    # ===== Core behavior =====

    def test_playing_on_leaves_the_history_alone(self):
        marks, shift = self.changed(60_000, 1.0, 0.84)
        self.assertEqual(rewind_tempo_history(marks, shift, 75_000, 0, 0.84),
                         (marks, shift))

    def test_a_seek_back_between_two_changes_undoes_only_the_later(self):
        marks, shift = self.changed(30_000, 1.0, 0.84)
        marks, shift = self.changed(50_000, 0.84, 1.16, marks, shift)
        marks, shift = rewind_tempo_history(marks, shift, 40_000, 0, 1.16)
        # 30 s at 1.0, then 10 s of file at 0.84.
        self.assertAlmostEqual(audible_played_secs(40_000, 0, 1.16, shift),
                               30 + 10 / 0.84, places=3)
        self.assertEqual(len(marks), 2)

    def test_a_second_seek_back_further_still_undoes_the_rest(self):
        marks, shift = self.changed(60_000, 1.0, 0.84)
        marks, shift = rewind_tempo_history(marks, shift, 40_000, 0, 0.84)
        marks, shift = rewind_tempo_history(marks, shift, 10_000, 0, 0.84)
        # Never played at 0.84 before 40 s: the first 10 s were at 1.0.
        self.assertAlmostEqual(audible_played_secs(10_000, 0, 0.84, shift), 10.0)

    def test_a_skipped_intro_still_does_not_count_after_a_seek(self):
        marks, shift = self.changed(30_000, 1.0, 0.84, offset_ms=8_000)
        marks, shift = rewind_tempo_history(marks, shift, 18_000, 8_000, 0.84)
        self.assertAlmostEqual(audible_played_secs(18_000, 8_000, 0.84, shift), 10.0)

    # ===== Coverage and null checks =====

    def test_the_position_reported_just_after_a_change_is_not_a_seek(self):
        """The backend may report a few ms before the change point after it."""
        marks, shift = self.changed(60_000, 1.0, 0.84)
        self.assertEqual(rewind_tempo_history(marks, shift, 59_900, 0, 0.84),
                         (marks, shift))

    def test_no_history_is_nothing_to_rewind(self):
        self.assertEqual(rewind_tempo_history([], 0.0, 1_000, 0, 1.0), ([], 0.0))


class _HallLanguage(unittest.TestCase):
    """Restores the screen language and the German-terms switch."""

    def setUp(self):
        real_lang, real_terms = i18n.active_language(), terms.english_terms
        self.addCleanup(i18n.set_active, real_lang)
        self.addCleanup(setattr, terms, "english_terms", real_terms)
        self.addCleanup(setattr, terms, "german_kept", terms.german_kept)

    def hall(self, lang, german_terms=False):
        i18n.set_active(lang)
        terms.apply_settings({"german_dance_terms": german_terms})


class AnnounceTextTest(_HallLanguage):

    def setUp(self):
        super().setUp()
        self.hall("de")

    def test_german_dance_name(self):
        self.assertEqual(announce_text("LW"), "Nächster Tanz: Langsamer Walzer")

    def test_lowercase_code_is_accepted(self):
        self.assertEqual(announce_text("rb"), "Nächster Tanz: Ruhmba")

    def test_names_are_spelled_the_way_a_german_voice_reads_them(self):
        # Not how the dance is written — how it has to be written to come out
        # right. The voice spelled 'Chachacha' letter by letter.
        self.assertEqual(announce_text("SF"), "Nächster Tanz: Slowfox")
        self.assertEqual(announce_text("QS"), "Nächster Tanz: Quickstep")
        self.assertEqual(announce_text("JI"), "Nächster Tanz: Jive")
        self.assertEqual(announce_text("CC"), "Nächster Tanz: Tscha Tscha")

    def test_every_name_is_spoken_german(self):
        # One voice on the microphone, foreign dance names included.
        self.assertEqual(announce.spoken_name("JI"), ("Jive", "de"))
        self.assertEqual(announce.spoken_name("LW"), ("Langsamer Walzer", "de"))

    def test_over_the_music_drops_the_framing(self):
        self.assertEqual(announce_text("WW", now=True), "Wiener Walzer")

    def test_the_heat_follows_the_dance(self):
        # German calls the heat "Gruppe", like the screen and the clip.
        self.assertEqual(announce_text("LW", heat=3),
                         "Nächster Tanz: Langsamer Walzer, Gruppe 3")

    def test_heat_suffix_only_when_asked(self):
        self.assertEqual(announce_text("WW"), "Nächster Tanz: Wiener Walzer")
        self.assertEqual(announce_text("WW", heat=0), "Nächster Tanz: Wiener Walzer")

    def test_a_practice_evening_hears_only_the_heat(self):
        self.assertEqual(announce_text("LW", heat=1, heat_only=True), "Gruppe 1")
        self.assertEqual(announce_text("LW", now=True, heat=2, heat_only=True),
                         "Gruppe 2")

    def test_heat_only_without_a_heat_names_the_dance(self):
        self.assertEqual(announce_text("LW", heat_only=True),
                         "Nächster Tanz: Langsamer Walzer")

    def test_unknown_code_falls_back_to_the_code(self):
        self.assertEqual(announce_text("XX"), "Nächster Tanz: XX")

    def test_missing_code_still_says_something(self):
        self.assertEqual(announce_text(""), "Nächster Tanz: Tanz")


class EnglishAnnounceTextTest(_HallLanguage):
    """An English hall hears the synthesiser in English, as long as nobody
    asked for the German dance terms."""

    def test_an_english_hall_hears_an_english_sentence(self):
        self.hall("en")
        self.assertEqual(announce_text("LW", heat=2),
                         "Next dance: Slow Waltz, Heat 2")

    def test_every_name_is_spoken_english(self):
        self.hall("en")
        self.assertEqual(announce.spoken_name("JI"), ("Jive", "en"))

    def test_english_names_are_written_plainly(self):
        # The German respellings ("Tscha Tscha", "Ruhmba") are for a German voice.
        self.hall("en")
        self.assertEqual(announce_text("CC", now=True), "ChaCha")
        self.assertEqual(announce_text("RB", now=True), "Rumba")
        self.assertEqual(announce_text("FORRO", now=True), "Forro")

    def test_missing_code_still_says_something_in_english(self):
        self.hall("en")
        self.assertEqual(announce_text(""), "Next dance: Dance")

    def test_the_german_dance_terms_keep_the_synthesiser_german(self):
        self.hall("en", german_terms=True)
        self.assertEqual(announce_text("LW"), "Nächster Tanz: Langsamer Walzer")


class AnnounceClipsTest(_HallLanguage):
    """The recorded announcement: which voice reads it and which files play."""

    def setUp(self):
        super().setUp()
        self.hall("de")
        self.root = Path(tempfile.mkdtemp(prefix="dp_announcements_"))
        for gender in ("female", "male"):
            folder = self.root / "german" / gender
            folder.mkdir(parents=True)
            for name in ("next_dance", "LW", "SL", "SB", "JV",
                         "heat", "1", "2", "3"):
                (folder / f"{name}.mp3").write_bytes(b"")

    def names(self, *args, **kw):
        return [p.name for p in announce_clips(*args, root=self.root, **kw)]

    def test_the_lead_in_plays_before_the_dance(self):
        self.assertEqual(self.names("LW", "female"),
                         ["next_dance.mp3", "LW.mp3"])

    def test_over_the_music_the_dance_is_already_running(self):
        # "Nächster Tanz" would be a lie over the first bars — same rule the
        # spoken sentence follows.
        self.assertEqual(self.names("LW", "female", now=True), ["LW.mp3"])

    def test_the_voice_picks_the_folder(self):
        self.assertEqual(announce_clips("LW", "male", root=self.root)[0].parent.name,
                         "male")

    def test_a_spelled_out_social_dance_finds_its_short_clip(self):
        self.assertEqual(self.names("SALSA", "female")[-1], "SL.mp3")

    def test_samba_and_jive_play_the_clips_named_like_the_desk(self):
        # The planner's codes are SA and JI, the desk shows SB and JV.
        self.assertEqual(self.names("SA", "female")[-1], "SB.mp3")
        self.assertEqual(self.names("JI", "male")[-1], "JV.mp3")

    def test_lowercase_code_is_accepted(self):
        self.assertEqual(self.names("lw", "female")[-1], "LW.mp3")

    def test_a_dance_never_recorded_leaves_it_to_the_synthesiser(self):
        self.assertEqual(self.names("QS", "female"), [])

    def test_a_voice_never_recorded_leaves_it_to_the_synthesiser(self):
        self.assertEqual(self.names("LW", "child"), [])

    def test_without_a_lead_in_the_dance_is_named_alone(self):
        (self.root / "german" / "female" / "next_dance.mp3").unlink()
        self.assertEqual(self.names("LW", "female"), ["LW.mp3"])

    def test_the_heat_is_called_after_the_dance(self):
        self.assertEqual(self.names("LW", "female", heat=3),
                         ["next_dance.mp3", "LW.mp3", "heat.mp3", "3.mp3"])

    def test_over_the_music_the_heat_still_follows_the_dance(self):
        self.assertEqual(self.names("LW", "female", now=True, heat=2),
                         ["LW.mp3", "heat.mp3", "2.mp3"])

    def test_no_heat_asked_for_means_no_heat_called(self):
        self.assertEqual(self.names("LW", "female"),
                         ["next_dance.mp3", "LW.mp3"])

    def test_heat_only_plays_just_the_heat(self):
        # Marcel: "it only says Gruppe 1 not the dance for practice".
        self.assertEqual(self.names("LW", "female", heat=1, heat_only=True),
                         ["heat.mp3", "1.mp3"])
        self.assertEqual(self.names("LW", "female", now=True, heat=3,
                                    heat_only=True),
                         ["heat.mp3", "3.mp3"])

    def test_heat_only_needs_no_clip_of_the_dance(self):
        self.assertEqual(self.names("QS", "female", heat=2, heat_only=True),
                         ["heat.mp3", "2.mp3"])

    def test_heat_only_without_a_heat_to_say_calls_the_dance(self):
        self.assertEqual(self.names("LW", "female", heat_only=True),
                         ["next_dance.mp3", "LW.mp3"])
        self.assertEqual(self.names("LW", "female", heat=9, heat_only=True),
                         ["next_dance.mp3", "LW.mp3"])

    def test_a_heat_beyond_the_recorded_numbers_keeps_the_dance(self):
        # Only 1-8 were recorded. Calling "Heat" into nothing would be worse
        # than leaving the number out.
        self.assertEqual(self.names("LW", "female", heat=9),
                         ["next_dance.mp3", "LW.mp3"])

    def test_without_a_heat_clip_the_number_is_dropped_too(self):
        (self.root / "german" / "female" / "heat.mp3").unlink()
        self.assertEqual(self.names("LW", "female", heat=3),
                         ["next_dance.mp3", "LW.mp3"])

    def test_installed_voices_are_the_folders_that_are_there(self):
        self.assertEqual(clip_genders(self.root), ("female", "male"))
        (self.root / "german" / "male").rename(self.root / "german" / "kid")
        self.assertEqual(clip_genders(self.root), ("female",))

    def test_nothing_installed_at_all(self):
        self.assertEqual(clip_genders(self.root / "nope"), ())


class BilingualClipsTest(unittest.TestCase):
    """One clip folder per language. German was recorded first and stands in
    for every clip another language does not have yet."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="dp_announcements_"))
        for name in ("next_dance", "LW", "TG", "heat", "3"):
            self.clip("german", name)
        for name in ("LW", "heat"):
            self.clip("english", name)

    def clip(self, language, name, gender="female"):
        folder = self.root / language / gender
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.mp3").write_bytes(b"")

    def played(self, *args, **kw):
        return [f"{p.parent.parent.name}/{p.name}"
                for p in announce_clips(*args, root=self.root, **kw)]

    def test_an_english_clip_wins_over_the_german_one(self):
        self.assertEqual(self.played("LW", "female", now=True, language="english"),
                         ["english/LW.mp3"])

    def test_a_clip_english_lacks_comes_from_german(self):
        self.assertEqual(self.played("TG", "female", language="english"),
                         ["german/next_dance.mp3", "german/TG.mp3"])

    def test_the_fallback_is_per_clip(self):
        self.assertEqual(self.played("LW", "female", heat=3, language="english"),
                         ["german/next_dance.mp3", "english/LW.mp3",
                          "english/heat.mp3", "german/3.mp3"])

    def test_german_never_reaches_into_the_english_folder(self):
        self.assertEqual(self.played("LW", "female", now=True, language="german"),
                         ["german/LW.mp3"])

    def test_a_voice_recorded_in_english_only_is_installed_for_english(self):
        self.clip("english", "LW", gender="male")
        self.assertEqual(clip_genders(self.root, language="english"),
                         ("female", "male"))
        self.assertEqual(clip_genders(self.root, language="german"), ("female",))

    def test_a_voice_with_no_english_clips_speaks_its_german_ones(self):
        # The Windows voice is no stand-in any more (Marcel: "it is really
        # bad"): a recorded German clip beats a synthesised English one.
        self.clip("german", "LW", gender="male")
        self.assertEqual(clip_genders(self.root, language="english"),
                         ("female", "male"))
        self.assertEqual(self.played("LW", "male", now=True, language="english"),
                         ["german/LW.mp3"])

    def test_no_english_clips_at_all_play_the_german_set(self):
        root = Path(tempfile.mkdtemp(prefix="dp_announcements_"))
        (root / "german" / "female").mkdir(parents=True)
        (root / "german" / "female" / "LW.mp3").write_bytes(b"")
        (root / "english").mkdir()
        (root / "english" / "README.md").write_text("no clips yet")
        self.assertEqual(clip_genders(root, language="english"), ("female",))
        self.assertEqual([p.parent.parent.name for p in
                          announce_clips("LW", "female", root=root,
                                         language="english")], ["german"])


class ClipLanguageTest(unittest.TestCase):
    """Which language the clips are taken from: the one the screen names the
    dances in (planner.terms)."""

    def setUp(self):
        real_lang, real_terms = i18n.active_language(), terms.english_terms
        self.addCleanup(i18n.set_active, real_lang)
        self.addCleanup(setattr, terms, "english_terms", real_terms)
        self.addCleanup(setattr, terms, "german_kept", terms.german_kept)

    def test_an_english_screen_announces_in_english(self):
        i18n.set_active("en")
        terms.apply_settings({})
        self.assertEqual(clip_language(), "english")

    def test_the_german_dance_terms_switch_keeps_the_announcement_german(self):
        i18n.set_active("en")
        terms.apply_settings({"german_dance_terms": True})
        self.assertEqual(clip_language(), "german")

    def test_a_german_screen_announces_in_german(self):
        i18n.set_active("de")
        terms.apply_settings({})
        self.assertEqual(clip_language(), "german")

    def test_a_hall_without_its_own_voice_is_announced_in_english(self):
        """Spanish, Dutch, Russian: no recorded clips, no sentence table and
        no voice on the PC — the international English names it is."""
        terms.apply_settings({})
        with mock.patch.object(terms, "hall_language", return_value="es"):
            self.assertEqual(clip_language(), "english")
            self.assertEqual(announce.spoken_name("LW"), ("Slow Waltz", "en"))
            self.assertTrue(announce_text("TG").startswith("Next dance:"))


class _Deck:
    """Just enough of a PlaylistTable for the heat lookup: the row metas and
    which ─── strip each row hangs under."""

    def __init__(self, metas, headers=None):
        self.row_meta = RunningOrder(metas)
        self.row_round_hdr = dict(headers or {})
        self.current_play_row = -1


class _Panel:
    def __init__(self, on=True):
        self.on = on

    def announce_heat(self):
        return self.on

    def announce_heat_only(self):
        return False


class HeatOfRowTest(unittest.TestCase):
    """Which heat the announcement calls. A generated grid states it; every
    other list — a running order, a party set, an imported .m3u — has it read
    off the order of the rows."""

    def setUp(self):
        self.win = _PauseHost()
        self.win.play_panel = _Panel()

    def flat(self, dances, headers=None):
        return _Deck([Row(dance=d) for d in dances], headers)

    def test_a_generated_grid_states_its_own_heat(self):
        deck = _Deck([Row(dance="SA", round_name="Vorrunde", h_idx=2)])
        self.assertEqual(self.win._heat_of(deck, 0), 3)

    def test_three_sambas_in_a_row_are_heats_one_two_three(self):
        deck = self.flat(["SA", "SA", "SA"])
        self.assertEqual([self.win._heat_of(deck, r) for r in range(3)],
                         [1, 2, 3])

    def test_each_dance_counts_its_own_heats(self):
        # A Vorrunde runs LW SA LW SA — two heats of each, not four of one.
        deck = self.flat(["LW", "SA", "LW", "SA"])
        self.assertEqual([self.win._heat_of(deck, r) for r in range(4)],
                         [1, 1, 2, 2])

    def test_the_next_round_starts_counting_again(self):
        # Rows 0-1 hang under the Vorrunde strip, rows 2-3 under the Finale's.
        deck = self.flat(["SA", "SA", "SA", "SA"],
                         {0: 0, 1: 0, 2: 5, 3: 5})
        self.assertEqual([self.win._heat_of(deck, r) for r in range(4)],
                         [1, 2, 1, 2])

    def test_a_row_with_no_dance_has_no_heat(self):
        self.assertIsNone(self.win._heat_of(self.flat([""]), 0))

    def test_a_strip_row_has_no_heat(self):
        self.assertIsNone(self.win._heat_of(_Deck([None]), 0))

    def test_nothing_is_called_when_the_operator_didnt_ask(self):
        self.win.play_panel = _Panel(on=False)
        self.assertIsNone(self.win._heat_of(self.flat(["SA"]), 0))

    def test_no_deck_and_no_row_are_survived(self):
        self.assertIsNone(self.win._heat_of(None, -1))
        self.assertIsNone(self.win._heat_of(self.flat(["SA"]), 7))


class ClipTrimTest(unittest.TestCase):
    """Where a clip's spoken word really starts and ends (parse_bounds), so the
    announcement doesn't sit through the studio silence around every fragment."""

    def probe(self, duration: str, *spans) -> str:
        return f"  Duration: {duration}\n" + "".join(
            f"[silencedetect] silence_start: {s}\n"
            + (f"[silencedetect] silence_end: {e} | silence_duration: 1\n"
               if e is not None else "")
            for s, e in spans)

    def bounds(self, duration: str, *spans):
        return parse_bounds(self.probe(duration, *spans))

    def test_the_silence_around_the_word_is_cut_off(self):
        # 0.0-0.4 silence, word, 1.5-2.0 silence. The pre-roll is kept ahead of
        # the word, 30 ms of decay after it.
        self.assertEqual(self.bounds("00:00:02.00", (0.0, 0.4), (1.5, 2.0)),
                         (400 - announce.PREROLL_MS, 1530))

    def test_the_word_keeps_silence_ahead_for_the_backend_to_start_in(self):
        """Qt's FFmpeg backend drops up to ~30 ms of audio somewhere in the
        first 80 ms after a start or a seek. Seeking right up to the word put
        that hole into its first syllable — the "e-eins" stutter."""
        start, _ = self.bounds("00:00:02.00", (0.0, 0.4), (1.5, 2.0))
        self.assertGreaterEqual(400 - start, 100)

    def test_the_lead_outlasts_the_hole_at_a_call_start(self):
        """A clip started after a few seconds of quiet gets one more hole, ~2
        ms, 150-178 ms after its start (9 calls in 96 on the loopback)."""
        self.assertGreater(announce.PREROLL_MS, 178)

    def test_the_breath_between_words_stays_as_it_was(self):
        """Heard between two words: the gap, the lead ahead of the next one and
        the decay after the last. A longer lead is taken out of the gap."""
        self.assertEqual(announce.CLIP_GAP_MS + announce.PREROLL_MS
                         + announce.TRIM_PAD_MS, 240)

    def test_the_lead_silence_is_measured_from_the_head(self):
        self.assertEqual(announce.lead_silence_ms(
            self.probe("00:00:02.00", (0.0, 0.4), (1.5, 2.0))), 400)

    def test_a_click_inside_the_lead_does_not_end_it(self):
        # A lone sample above the floor splits the silence in two (seen on the
        # treated female "sechs"); the word still starts at the second's end.
        text = self.probe("00:00:01.00", (0.0, 0.066), (0.0668, 0.12))
        self.assertEqual(announce.lead_silence_ms(text), 120)
        self.assertEqual(parse_bounds(text)[0], max(0, 120 - announce.PREROLL_MS))

    def test_a_word_from_the_first_sample_has_no_lead(self):
        self.assertEqual(announce.lead_silence_ms(
            self.probe("00:00:02.00", (0.8, 0.9))), 0)
        self.assertEqual(announce.lead_silence_ms(""), 0)

    def test_a_clip_that_ends_silent_is_still_cut(self):
        # ffmpeg leaves the last silence_start unclosed on such a file.
        self.assertEqual(self.bounds("00:00:02.00", (1.5, None)), (0, 1530))

    def test_a_pause_inside_the_word_is_left_alone(self):
        # "West Coast Swing" breathes in the middle — that is the announcement.
        self.assertEqual(self.bounds("00:00:02.00", (0.8, 0.9)), (0, 2000))

    def test_a_clip_with_no_silence_plays_whole(self):
        self.assertEqual(self.bounds("00:00:01.00"), (0, 1000))

    def test_a_probe_that_found_only_silence_plays_the_clip_whole(self):
        # Better a slow announcement than a clipped one.
        self.assertEqual(self.bounds("00:00:02.00", (0.0, 1.95)), (0, 2000))

    def test_output_without_a_duration_is_no_answer_at_all(self):
        self.assertIsNone(parse_bounds("[silencedetect] silence_start: 0.0\n"))
        self.assertIsNone(parse_bounds(""))

    def test_an_unprobed_clip_plays_whole(self):
        self.assertEqual(clip_bounds(Path("never-measured.mp3")), (0, None))


class PickClipGenderTest(unittest.TestCase):

    def test_the_asked_for_voice_wins(self):
        self.assertEqual(pick_clip_gender("male", ("female", "male")), "male")

    def test_mixed_draws_one_of_them_to_start_with(self):
        random.seed(0)
        drawn = {pick_clip_gender("random", ("female", "male"))
                 for _ in range(30)}
        self.assertEqual(drawn, {"female", "male"})

    def test_mixed_takes_the_other_voice_next(self):
        self.assertEqual(
            pick_clip_gender("random", ("female", "male"), "female"), "male")
        self.assertEqual(
            pick_clip_gender("random", ("female", "male"), "male"), "female")

    def test_mixed_with_one_voice_installed_keeps_using_it(self):
        self.assertEqual(
            pick_clip_gender("random", ("female",), "female"), "female")

    def test_a_voice_that_was_never_recorded_takes_what_is_there(self):
        # The wrong gender still beats the robot.
        self.assertEqual(pick_clip_gender("male", ("female",)), "female")

    def test_nothing_recorded_means_nothing_to_pick(self):
        self.assertIsNone(pick_clip_gender("female", ()))
        self.assertIsNone(pick_clip_gender("female", None))


class _ClipRunBase(_HallLanguage):
    """An announcer with two recorded clips and no Qt player behind it."""

    def setUp(self):
        super().setUp()
        self.hall("de")
        root = Path(tempfile.mkdtemp(prefix="dp_announcements_"))
        (root / "german" / "female").mkdir(parents=True)
        for name in ("next_dance", "LW"):
            (root / "german" / "female" / f"{name}.mp3").write_bytes(b"")
        self.real_dir = announce.CLIP_DIR
        announce.CLIP_DIR = root
        self.addCleanup(setattr, announce, "CLIP_DIR", self.real_dir)

        self.ducked = []
        self.played = []
        self.ann = DanceAnnouncer(on_speaking=self.ducked.append)
        self.ann._clip_engine = lambda: object()   # no real player in a test
        self.ann._start_clip = self._start_clip
        # The media statuses, standing in for QMediaPlayer.MediaStatus.
        self.ann.clip_end = "end"
        self.ann.clip_loaded = "loaded"
        self.ann.clip_ready = ("loaded", "buffered")

    def _start_clip(self, path):
        """What the real one does, minus the Qt player: a fresh token and a
        fragment that has not ended yet."""
        self.played.append(path.name)
        self.ann.token += 1
        self.ann.clip_seeked = False
        self.ann.clip_over = False
        self.ann.clip_playing = False

class AnnouncerClipRunTest(_ClipRunBase):
    """How the clips are played one after another, and what the music does
    around them — what matters here is that the duck spans the WHOLE
    announcement, gap included."""

    def test_the_lead_in_plays_first_and_the_music_ducks_with_it(self):
        self.assertTrue(self.ann.speak("LW"))
        self.assertEqual(self.played, ["next_dance.mp3"])
        self.assertEqual(self.ducked, [True])

    def test_the_dance_follows_and_only_then_does_the_music_come_back(self):
        self.ann.speak("LW")
        self.ann._on_clip_status("end")          # lead-in over
        self.assertEqual(self.ducked, [True])    # the gap is not a way out
        self.ann._next_clip(self.ann.token)     # …after the gap
        self.assertEqual(self.played, ["next_dance.mp3", "LW.mp3"])
        self.ann._on_clip_status("end")          # dance over
        self.assertEqual(self.ducked, [True, False])

    def test_a_repeated_end_does_not_eat_the_next_fragment(self):
        # The backend reports the end twice (a stray status, or the end of a
        # clip that was already cut short). Acting on the repeat would pull the
        # dance out of the queue unheard and leave "Nächster Tanz…" alone.
        self.ann.speak("LW")
        self.ann._on_clip_status("end")
        self.ann._on_clip_status("end")
        self.ann._next_clip(self.ann.token)
        self.assertEqual(self.played, ["next_dance.mp3", "LW.mp3"])

    def test_a_tail_cut_left_over_from_the_last_fragment_is_ignored(self):
        # The cut is armed per fragment; one arriving late must not end the one
        # that is playing NOW.
        self.ann.speak("LW")
        stale = self.ann.token
        self.ann._on_clip_status("end")
        self.ann._next_clip(self.ann.token)
        self.ann._cut_tail(stale, True)
        self.assertEqual(self.ducked, [True])

    def test_a_dance_never_recorded_is_not_read_by_the_synthesiser(self):
        # A dance without a clip is left unannounced rather than read by the
        # Windows voice.
        said = []

        class _Tts:
            def say(self, text):
                said.append(text)

            def setLocale(self, _loc):
                pass

            def setVoice(self, _voice):
                pass

        self.ann.engine = lambda: _Tts()
        self.ann.tts = _Tts()
        self.assertFalse(self.ann.speak("QS"))
        self.assertEqual((said, self.played, self.ducked), ([], [], []))

    def test_a_stop_mid_announcement_drops_what_is_left(self):
        self.ann.speak("LW")
        token = self.ann.token
        self.ann.stop()
        self.assertEqual(self.ducked, [True, False])
        self.ann._next_clip(token)               # the gap timer, arriving late
        self.assertEqual(self.played, ["next_dance.mp3"])

    def test_the_watchdog_silences_what_it_gives_up_on(self):
        """A voice the engine never reported finished may still come — late,
        over the music that has just come back up. Giving up stops it."""
        stopped = []

        class _Engine:
            def __init__(self, name):
                self.name = name

            def stop(self):
                stopped.append(self.name)
        self.ann.clip_player = _Engine("clip")
        self.ann.tts = _Engine("tts")
        self.ann.speak("LW")
        token = self.ann.token
        self.ann._give_up(token)
        self.assertEqual(self.ducked, [True, False])
        self.assertEqual(sorted(stopped), ["clip", "tts"])
        self.assertNotEqual(self.ann.token, token,
                            "a gap or tail-cut timer still out is void")

    def test_a_clip_that_never_plays_lets_the_music_back_up(self):
        self.ann.speak("LW")
        self.ann._on_clip_error("ResourceError", "no such file")
        self.assertEqual(self.ducked, [True, False])

    def test_over_the_music_there_is_only_the_dance(self):
        self.ann.speak("LW", now=True)
        self.ann._on_clip_status("end")
        self.assertEqual(self.played, ["LW.mp3"])
        self.assertEqual(self.ducked, [True, False])

    def test_a_mixed_evening_alternates_the_voices(self):
        male = announce.CLIP_DIR / "german" / "male"
        male.mkdir()
        for name in ("next_dance", "LW"):
            (male / f"{name}.mp3").write_bytes(b"")
        self.ann.set_voice("random")
        voices = [self.ann._clips_for("LW", False)[0].parent.name
                  for _ in range(4)]
        self.assertEqual(voices[0::2], [voices[0]] * 2)   # she, he, she, he
        self.assertNotEqual(voices[0], voices[1])
        self.assertEqual(set(voices), {"female", "male"})

    def test_the_voice_can_be_changed_while_the_app_runs(self):
        self.ann.set_voice("male")               # nothing recorded for him
        self.assertEqual(self.ann.voice_mode, "male")
        self.ann.speak("LW")                     # falls back to the female clips
        self.assertEqual(self.played, ["next_dance.mp3"])


class AnnouncerClipEndTest(_ClipRunBase):
    """When a fragment counts as over.

    EndOfMedia is not the only way a clip ends. The Windows backend the app
    runs on never sends it for a clip that plays to its own end: it drops back
    to LoadedMedia instead. Measured on the real thing, an unmeasured clip left
    the music ducked for the full 8 s watchdog and swallowed every fragment
    after it — the first announcement of each voice in a session, every one of
    them where there is no ffmpeg to measure with.
    """

    def _play_through(self):
        """Load, buffer, and reach the end of the file the Windows way."""
        self.ann._on_clip_status("loaded")
        self.ann._on_clip_status("buffered")
        self.ann._on_clip_status("loaded")

    def test_falling_back_to_loaded_ends_the_fragment(self):
        self.ann.speak("LW", now=True)
        self._play_through()
        self.assertEqual(self.ducked, [True, False])

    def test_the_fragments_after_it_are_still_spoken(self):
        self.ann.speak("LW")                     # lead-in + dance
        self._play_through()
        self.assertEqual(self.ducked, [True])    # the gap is not a way out
        self.ann._next_clip(self.ann.token)
        self.assertEqual(self.played, ["next_dance.mp3", "LW.mp3"])
        self._play_through()
        self.assertEqual(self.ducked, [True, False])

    def test_the_loaded_a_clip_STARTS_in_is_not_an_end(self):
        # Every clip reports LoadedMedia on the way in, and some backends
        # report it twice (source set, then media opened). Ending there would
        # cut the word before it was ever heard.
        self.ann.speak("LW", now=True)
        self.ann._on_clip_status("loaded")
        self.ann._on_clip_status("loaded")
        self.assertEqual(self.ducked, [True])

    def test_end_of_media_still_ends_it(self):
        # The other backends (ffmpeg, macOS, Linux) do send it.
        self.ann.speak("LW", now=True)
        self.ann._on_clip_status("loaded")
        self.ann._on_clip_status("buffered")
        self.ann._on_clip_status("end")
        self.assertEqual(self.ducked, [True, False])

    def test_a_late_loaded_after_a_cut_tail_changes_nothing(self):
        # A measured clip is stopped by the tail cut; the LoadedMedia that the
        # stop itself produces must not pull the NEXT fragment out unheard.
        self.ann.speak("LW")
        self.ann._on_clip_status("loaded")
        self.ann._on_clip_status("buffered")
        self.ann._clip_done(self.ann.token)     # the tail cut
        self.ann._on_clip_status("loaded")
        self.ann._next_clip(self.ann.token)
        self.assertEqual(self.played, ["next_dance.mp3", "LW.mp3"])


class SilenceProbeExitTest(unittest.TestCase):
    """#12: ffmpeg that failed half way still prints a Duration line and the
    silences it saw before dying; trimming a clip on that cuts the word."""

    def _run(self, code):
        proc = mock.Mock(returncode=code, stderr="Duration: 00:00:02.00, start")
        with mock.patch.object(announce.subprocess, "run", return_value=proc):
            return announce._silencedetect("ffmpeg", Path("clip.mp3"))

    def test_a_failed_probe_gives_nothing(self):
        self.assertIsNone(self._run(1))

    def test_a_good_probe_gives_its_stderr(self):
        self.assertIn("Duration", self._run(0))


if __name__ == "__main__":
    unittest.main()


class TempoChangingHandlerTest(unittest.TestCase):
    """The window books each tempo change the big player reports."""

    # ===== Acceptance criteria =====

    def test_a_late_slow_down_keeps_the_heard_time(self):
        from types import SimpleNamespace

        from player.audio.playback_state import PlaybackState
        from player.window.main_title_limit import TitleLimitMixin
        win = SimpleNamespace(_playback=PlaybackState(path=Path("a.mp3")))
        TitleLimitMixin._on_tempo_changing(win, 1.0, 0.84, 78_889)
        self.assertAlmostEqual(
            audible_played_secs(78_889, 0, 0.84,
                                win._playback.tempo_shift_secs),
            78.889, places=3)

    def test_the_play_tick_rewinds_the_history_after_a_seek_back(self):
        from types import SimpleNamespace

        from player.audio.playback_state import PlaybackState
        from player.window.main_title_limit import TitleLimitMixin
        player = mock.Mock(**{"position.return_value": 60_000,
                              "playbackRate.return_value": 0.84})
        win = SimpleNamespace(_playback=PlaybackState(path=Path("a.mp3")), player=player,
                              _sync_big_player_limit=mock.Mock())
        TitleLimitMixin._on_tempo_changing(win, 1.0, 0.84, 60_000)
        TitleLimitMixin._rewind_tempo(win)   # playing on: nothing to undo
        win._sync_big_player_limit.assert_not_called()
        player.position.return_value = 0   # ⏮ back to the start
        TitleLimitMixin._rewind_tempo(win)
        self.assertAlmostEqual(win._playback.tempo_shift_secs, 0.0)
        win._sync_big_player_limit.assert_called_once()   # the ⏳ cut moves back

    # ===== Coverage and null checks =====

    def test_nothing_on_the_deck_books_nothing(self):
        from types import SimpleNamespace

        from player.audio.playback_state import PlaybackState
        from player.window.main_title_limit import TitleLimitMixin
        win = SimpleNamespace(_playback=PlaybackState())
        TitleLimitMixin._on_tempo_changing(win, 1.0, 0.84, 50_000)
        self.assertEqual(win._playback.tempo_shift_secs, 0.0)
