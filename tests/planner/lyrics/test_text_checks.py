#!/usr/bin/env python3
"""📝 What a transcript says about a track: swear words (listed and masked),
themes, instrumental, the loop guard and the language hint.

Run:  py -m unittest tests.planner.lyrics.test_text_checks -v

The thresholds were set on the lyrics spike's real transcripts (2026-11-30);
the texts here are synthetic.
"""
import tempfile
import unittest
from pathlib import Path

from planner.lyrics import text_checks as tc

SONG = ["We dance all night under the stars", "hold my hand and sing along",
        "the city lights are calling us", "we never stop until the sun"]


class KidFlagTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_one_listed_swear_word_marks_the_track_not_suitable(self):
        d = tc.derive(SONG + ["you are a bitch"], "en", 0.9, name="song.mp3")
        self.assertEqual(d["profanity"], 1)
        self.assertIs(d["kid_unsuitable"], True)

    def test_a_clean_track_is_never_called_suitable(self):
        """Whisper masks and mishears swear words, so no hit is no proof."""
        d = tc.derive(SONG, "en", 0.9, name="song.mp3")
        self.assertIsNone(d["kid_unsuitable"])

    def test_an_explicit_marker_in_the_name_marks_it(self):
        d = tc.derive(SONG, "en", 0.9, name="Song (Explicit).mp3")
        self.assertIs(d["kid_unsuitable"], True)

    def test_an_uncertain_language_still_finds_english_swearing(self):
        """Blurred Lines (language 39 % sure) and Yeah 3x ("detected" as Korean
        from one word) lost their real hits when an unsure language set no flag."""
        d = tc.derive(SONG + ["you are a bitch"], "en", 0.38, name="song.mp3")
        self.assertTrue(d["lang_uncertain"])
        self.assertEqual(d["profanity"], 1)
        self.assertIs(d["kid_unsuitable"], True)
        self.assertNotIn("themes", d)

    def test_a_language_without_lists_still_finds_english_swearing(self):
        d = tc.derive(SONG + ["tell them shut the fuck up"], "ko", 0.35, name="song.mp3")
        self.assertIs(d["kid_unsuitable"], True)

    def test_an_uncertain_clean_track_carries_no_flags(self):
        d = tc.derive(SONG, "en", 0.38, name="song.mp3")
        self.assertIsNone(d["kid_unsuitable"])

    def test_a_language_the_app_gave_is_never_uncertain(self):
        d = tc.derive(SONG, "de", None, name="x.mp3")
        self.assertFalse(d["lang_uncertain"])

    # ===== Core behavior =====
    def test_each_language_finds_its_own_list(self):
        cases = {"de": "du bist ein arschloch", "es": "eres un gilipollas",
                 "ru": "ну ты и сука", "en": "what the fuck"}
        for lang, line in cases.items():
            with self.subTest(lang=lang):
                self.assertTrue(tc.profanity_hits(line, lang))

    def test_russian_stems_find_the_inflected_forms(self):
        self.assertTrue(tc.profanity_hits("это полный пиздец", "ru"))
        self.assertTrue(tc.profanity_hits("бля, опять", "ru"))
        self.assertTrue(tc.profanity_hits("блядь", "ru"))

    def test_the_ordinary_words_of_the_lists_are_left_out(self):
        """A hammer, a shell, hell, "the other one": no reason to keep a song from kids."""
        self.assertEqual(tc.profanity_hits("el martillo y la concha del infierno", "es"), [])
        self.assertEqual(tc.profanity_hits("другой, какая разница", "ru"), [])
        self.assertEqual(tc.profanity_hits("nackt im regen", "de"), [])

    def test_english_swearing_counts_in_another_language_too(self):
        self.assertTrue(tc.profanity_hits("bailamos toda la noche, motherfucker", "es"))

    def test_a_whole_word_is_not_found_inside_another(self):
        self.assertEqual(tc.profanity_hits("a classic assessment", "en"), [])

    def test_the_plural_of_a_listed_word_is_a_hit(self):
        """Right Round: "watchin' they asses go" was no hit. Ass is a maybe
        word now, so the plural rule is checked on both lists."""
        self.assertEqual(tc.profanity_hits("watchin they bitches go", "en"), ["bitches"])
        self.assertEqual(tc.maybe_hits("watchin they asses go", "en"), ["asses"])

    def test_ordinary_lyrics_words_of_the_english_list_are_no_hit(self):
        """Marcel 2026-12-01: Aladdin's "poof", and "suck", "Tainted Love",
        "tied up" flagged songs no one would keep from kids."""
        for line in ("and poof, what do you know", "this town sucks", "suck it up",
                     "sometimes I feel I've got to run away, tainted love",
                     "I'm all tied up with you"):
            with self.subTest(line=line):
                self.assertEqual(tc.profanity_hits(line, "en"), [])

    def test_negro_counts_only_in_english_lyrics_of_a_sure_language(self):
        """In Spanish it is the colour black ("vestido negro"); the English
        list runs on every language, so it hit Latin tracks."""
        self.assertEqual(tc.derive(SONG + ["call me negro"], "en", 0.9, name="x.mp3")["profanity"], 1)
        for lang, prob in (("es", 0.9), ("es", 0.3), ("en", 0.3), ("ko", 0.9)):
            with self.subTest(lang=lang, prob=prob):
                d = tc.derive(SONG + ["con su vestido negro"], lang, prob, name="x.mp3")
                self.assertEqual(d["profanity"], 0)

    def test_sex_is_a_theme_not_a_swear_word(self):
        """Marcel: sex is a "maybe". It counts for the sexual theme, but alone
        no longer marks a track: "Senorita, sexy" was heard as "san yorita sex"."""
        self.assertEqual(tc.profanity_hits("san yorita sex, sexy, sexual", "en"), [])
        self.assertEqual(tc.theme_counts("my number sex, so sexy", "en"), {"sexual": 2})


class MaybeFlagTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_one_sex_word_sets_the_maybe_flag_not_the_kid_flag(self):
        """Marcel: "flag it with a different flag"."""
        d = tc.derive(SONG + ["san yorita sexy"], "es", 0.9, name="song.mp3")
        self.assertIs(d["kid_maybe"], True)
        self.assertEqual(d["maybe"], 1)
        self.assertIsNone(d["kid_unsuitable"])

    def test_an_uncertain_language_still_finds_the_english_sex_words(self):
        d = tc.derive(SONG + ["my number sex"], "it", 0.2, name="song.mp3")
        self.assertIs(d["kid_maybe"], True)

    def test_a_mild_word_is_a_maybe_not_a_no(self):
        """Marcel 2026-12-01: shit, ass, butt, damn, crap go to maybe; the
        hard words stay a no."""
        for line in ("oh shit", "kick your ass", "shake that butt", "damn it",
                     "god damn", "what a load of crap"):
            with self.subTest(line=line):
                d = tc.derive(SONG + [line], "en", 0.9, name="song.mp3")
                self.assertEqual((d["profanity"], d["kid_maybe"], d["kid_unsuitable"]),
                                 (0, True, None))

    def test_a_clean_track_has_no_maybe(self):
        self.assertIsNone(tc.derive(SONG, "en", 0.9, name="song.mp3")["kid_maybe"])

    # ===== Core behavior =====
    def test_the_track_language_has_its_own_maybe_words(self):
        self.assertEqual(tc.maybe_hits("только секс", "ru"), ["секс"])

    def test_both_flags_can_be_set(self):
        d = tc.derive(SONG + ["sexy bitch"], "en", 0.9, name="song.mp3")
        self.assertIs(d["kid_unsuitable"], True)
        self.assertIs(d["kid_maybe"], True)


class TitleWordTest(unittest.TestCase):
    """The title is read against the same lists as the lyrics: Naked (RB 24)
    came out as "[Music]" × 16 and counted as fine for kids (Marcel
    2026-12-06: "if kids valid read the music title too, so naked could be
    flagged")."""

    MUSIC = ["[Music]"] * 16

    # ===== Acceptance criteria =====
    def test_a_maybe_word_in_the_title_of_an_instrumental_is_a_maybe(self):
        d = tc.derive(self.MUSIC, "en", 0.64, name="vlt / 2-10 Naked (RB 24)_cut",
                      title="2-10 Naked (RB 24)_cut")
        self.assertIs(d["instrumental"], True)
        self.assertEqual((d["kid_maybe"], d["kid_unsuitable"], d["title_maybe"]),
                         (True, None, 1))

    def test_a_maybe_word_in_the_title_of_a_sung_track_is_a_maybe(self):
        d = tc.derive(SONG, "en", 0.9, name="x", title="01 Naked (LW 28)")
        self.assertEqual((d["kid_maybe"], d["maybe"], d["title_maybe"]), (True, 0, 1))

    # ===== Core behavior =====
    def test_a_swear_word_in_the_title_is_a_no_counted_apart_from_the_lyrics(self):
        """Apart: the lyrics' counts say what was heard, and Jev may clear a
        misheard word, never one the title prints."""
        d = tc.derive(SONG, "en", 0.9, name="x", title="Bitch Better Have My Money")
        self.assertEqual((d["kid_unsuitable"], d["profanity"], d["title_swear"]),
                         (True, 0, 1))

    def test_the_folders_are_not_read_as_the_title(self):
        """A folder "Sexy Latin" would flag every title in it."""
        d = tc.derive(SONG, "en", 0.9, name="Sexy Latin / x / Song", title="Song")
        self.assertIsNone(d["kid_maybe"])

    def test_the_title_is_recorded(self):
        d = tc.derive(SONG, "en", 0.9, name="x", title="01 Naked (LW 28)")
        self.assertEqual(d["title"], "01 Naked (LW 28)")

    def test_naked_in_the_lyrics_is_a_maybe_too(self):
        d = tc.derive(SONG + ["dancing naked in the rain"], "en", 0.9, name="x", title="Rain")
        self.assertEqual((d["kid_maybe"], d["maybe"]), (True, 1))

    def test_an_old_row_reads_the_title_its_files_have_here(self):
        """The title was not stored before: rederive is handed the file
        names this database knows for the fingerprint."""
        old = {"lang": "en", "lang_prob": 0.64, "instrumental": True, "kid_unsuitable": None}
        new = tc.rederived(old, "\n".join(self.MUSIC), ["2-10 Naked (RB 24)_cut"])
        self.assertEqual((new["kid_maybe"], new["title"]), (True, "2-10 Naked (RB 24)_cut"))

    def test_a_recorded_title_is_kept_where_no_file_names_it(self):
        """A transcript merged from the Mac has no file here."""
        old = {"lang": "en", "lang_prob": 0.9, "title": "Naked", "rules": "old"}
        self.assertIs(tc.rederived(old, "\n".join(SONG))["kid_maybe"], True)

    def test_every_name_of_the_same_file_is_read(self):
        """One recording, two names: "Rumba  James Arthur - Naked" and "x"."""
        old = {"lang": "en", "lang_prob": 0.9}
        new = tc.rederived(old, "\n".join(SONG), ["x", "Rumba  James Arthur - Naked"])
        self.assertEqual(new["title_maybe"], 1)

    # ===== Coverage and null checks =====
    def test_no_title_is_no_title_hit(self):
        d = tc.derive(SONG, "en", 0.9, name="x")
        self.assertEqual((d["title"], d["title_maybe"], d["title_swear"]), ("", 0, 0))


class MaskedWordTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_each_masked_form_is_a_hit(self):
        for word in ("f***", "a***ole", "sh*t", "б***", "Sch***e", "mier**", "motherf*****"):
            with self.subTest(word=word):
                self.assertEqual(tc.masked_hits(f"oh {word} yeah"), [word])

    def test_a_bullet_line_is_no_hit(self):
        for line in ("*", "***", "* * *", "** **", "- * -"):
            with self.subTest(line=line):
                self.assertEqual(tc.masked_hits(line), [])

    def test_a_sound_wrapped_in_asterisks_is_no_hit(self):
        """Whisper writes sounds as "*Ouoh oh oh oh oh*": the closing asterisk
        made "oh*" a masked word in 18 places of Marcel's library."""
        self.assertEqual(tc.masked_hits("*Ouoh oh oh oh oh*"), [])
        self.assertEqual(tc.masked_hits("*sigh* what the f*ck"), ["f*ck"])

    def test_a_masked_word_marks_the_track_not_suitable(self):
        d = tc.derive(SONG + ["what the f*** is this"], "en", 0.9, name="x.mp3")
        self.assertEqual(d["masked"], 1)
        self.assertIs(d["kid_unsuitable"], True)

    # ===== Coverage and null checks =====
    def test_a_lone_asterisk_after_a_digit_is_no_hit(self):
        self.assertEqual(tc.masked_hits("4* hotel"), [])


class RederiveTest(unittest.TestCase):
    """A stored transcript derived again from its text when the lists or the
    rules changed: the stored flags went stale with every list edit."""

    # ===== Acceptance criteria =====
    def test_an_old_row_with_a_mild_word_becomes_a_maybe(self):
        old = {"lang": "en", "lang_prob": 0.9, "profanity": 1, "masked": 0,
               "kid_unsuitable": True, "kid_maybe": None}
        new = tc.rederived(old, "\n".join(SONG + ["oh shit"]))
        self.assertEqual((new["kid_unsuitable"], new["kid_maybe"]), (None, True))
        self.assertEqual(new["rules"], tc.RULES_STAMP)

    def test_a_flag_only_the_file_name_explains_is_kept(self):
        """The name is not stored: a row flagged without a word was flagged
        for its "Explicit"."""
        old = {"lang": "en", "lang_prob": 0.9, "profanity": 0, "masked": 0,
               "kid_unsuitable": True}
        new = tc.rederived(old, "\n".join(SONG))
        self.assertEqual((new["kid_unsuitable"], new["explicit_name"]), (True, True))

    def test_counts_the_new_text_no_longer_has_are_dropped(self):
        """Review 12-07 F47: a transcript that turned instrumental, or whose
        language turned uncertain, kept the old swear count and themes."""
        old = {"lang": "en", "lang_prob": 0.9, "profanity": 2, "masked": 1,
               "maybe": 1, "themes": {"love": 3}, "kid_unsuitable": True}
        new = tc.rederived(old, "\n".join(["[Music]"] * 16))
        self.assertEqual({k for k in ("profanity", "masked", "maybe", "themes") if k in new},
                         set())
        uncertain = tc.rederived({**old, "lang_prob": 0.1}, "\n".join(SONG))
        self.assertNotIn("themes", uncertain)

    def test_a_row_under_todays_rules_is_left_alone(self):
        d = tc.derive(SONG, "en", 0.9, name="x.mp3")
        self.assertIsNone(tc.rederived(d, "\n".join(SONG)))

    # ===== Core behavior =====
    def test_derive_records_the_rules_and_the_explicit_name(self):
        d = tc.derive(SONG, "en", 0.9, name="Song (Explicit).mp3")
        self.assertEqual((d["rules"], d["explicit_name"]), (tc.RULES_STAMP, True))
        self.assertIs(tc.derive(SONG, "en", 0.9, name="x.mp3")["explicit_name"], False)

    def test_a_recorded_explicit_name_is_used_not_inferred(self):
        """A song named Explicit that also swears keeps its flag when the
        word goes off the lists."""
        old = {"lang": "en", "lang_prob": 0.9, "profanity": 1, "masked": 0,
               "kid_unsuitable": True, "explicit_name": True}
        self.assertIs(tc.rederived(old, "\n".join(SONG + ["oh shit"]))["kid_unsuitable"], True)

    def test_the_stamp_ignores_line_endings(self):
        """The Mac's checkout has LF, Windows' CRLF: a database merged between
        them must not look stale on the other side."""
        lf, crlf = (Path(tempfile.mkdtemp(prefix="dp_lists_")) for _ in range(2))
        (lf / "en.txt").write_bytes(b"# head\nfoo\nbar baz\n")
        (crlf / "en.txt").write_bytes(b"# head\r\nfoo\r\nbar baz\r\n")
        self.assertEqual(tc.rules_stamp(lf), tc.rules_stamp(crlf))

    def test_a_list_edit_changes_the_stamp(self):
        before, after = (Path(tempfile.mkdtemp(prefix="dp_lists_")) for _ in range(2))
        (before / "en.txt").write_bytes(b"foo\n")
        (after / "en.txt").write_bytes(b"foo\nbar\n")
        self.assertNotEqual(tc.rules_stamp(before), tc.rules_stamp(after))

    # ===== Coverage and null checks =====
    def test_a_row_without_text_is_derived_as_instrumental(self):
        new = tc.rederived({"lang": "en", "lang_prob": 0.9}, "")
        self.assertIs(new["instrumental"], True)


class ThemeTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_christmas_needs_two_hits(self):
        one = tc.theme_counts("a sleigh in the night", "en")
        two = tc.theme_counts("jingle bells, a sleigh in the night", "en")
        self.assertEqual(tc.themes_present(one), [])
        self.assertEqual(tc.themes_present(two), ["christmas"])

    def test_the_counts_are_stored_per_track(self):
        d = tc.derive(SONG + ["stille nacht, heilige nacht", "weihnachtszeit"], "de", 0.99,
                      name="x.mp3")
        self.assertEqual(d["themes"]["christmas"], 3)

    # ===== Core behavior =====
    def test_a_theme_is_counted_in_the_track_language_only(self):
        """The English "die" is the German article: Atemlos is no violent song."""
        self.assertNotIn("violence", tc.theme_counts("die nacht, die liebe, die sterne", "de"))

    def test_a_prefix_finds_the_inflected_forms(self):
        self.assertEqual(tc.theme_counts("navidades y navideño", "es").get("christmas"), 2)

    def test_a_phrase_may_end_in_a_prefix(self):
        self.assertEqual(tc.theme_counts("ждём деда мороза", "ru"), {})
        self.assertEqual(tc.theme_counts("дед мороза ждём", "ru").get("christmas"), 1)


class InstrumentalTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_the_name_says_instrumental_before_transcribing(self):
        for name in ("Je Veux - Jive (Instrumental).mp3", "Tango (Instr.).mp3",
                     "Hit (Karaoke Version).mp3", "song instr.mp3"):
            with self.subTest(name=name):
                self.assertTrue(tc.instrumental_by_name(name))

    def test_few_distinct_words_are_instrumental(self):
        self.assertTrue(tc.instrumental_by_text(["Music"] * 19))
        self.assertTrue(tc.instrumental_by_text(["."] * 21))
        self.assertTrue(tc.instrumental_by_text(["Thank you."]))

    def test_a_song_is_not(self):
        self.assertFalse(tc.instrumental_by_text(SONG))

    # ===== Core behavior =====
    def test_only_filler_lines_are_instrumental_even_when_long(self):
        lines = ["Music", "Thank you.", "Thanks for watching!", "♪", "música", "музыка",
                 "[Music]", "(Music)", "Musik", "..."]
        self.assertTrue(tc.instrumental_by_text(lines))

    def test_whisper_subtitle_phrases_are_filler(self):
        """What Whisper writes over music it cannot hear words in: the Sicily
        tango came out as "ДИНАМИЧНАЯ МУЗЫКА", a remix as a subtitle credit."""
        lines = ["ДИНАМИЧНАЯ МУЗЫКА", "МУЗЫКАЛЬНАЯ ЗАСТАВКА",
                 "Редактор субтитров А.Синецкая Корректор А.Егорова",
                 "Продолжение следует...", "Untertitel im Auftrag des ZDF, 2021",
                 "Untertitel der Amara.org-Community", "Subtitles by the Amara.org community",
                 "Don't forget to subscribe and please hit the bell to be notified when I upload new videos.",
                 "♪ BF-WATCH TV 2021"]
        self.assertTrue(tc.instrumental_by_text(lines))

    def test_an_uncertain_language_of_only_filler_is_instrumental(self):
        d = tc.derive(["ДИНАМИЧНАЯ МУЗЫКА", "МУЗЫКАЛЬНАЯ ЗАСТАВКА"] * 2, "ru", 0.39, name="x.mp3")
        self.assertIs(d["instrumental"], True)

    def test_an_uncertain_language_of_few_words_is_not_called_instrumental(self):
        """The explicit samba, "detected" as Russian, came out as four words."""
        d = tc.derive(["так мало", "вверх"], "ru", 0.27, name="x.mp3")
        self.assertIsNone(d["instrumental"])

    def test_a_name_without_the_words_is_not(self):
        self.assertFalse(tc.instrumental_by_name("Instructions for love.mp3"))


class LoopGuardTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_a_segment_repeating_itself_stops_the_track(self):
        self.assertTrue(tc.LoopGuard().looping("san yorita sex, " * 40))

    def test_one_line_more_than_ten_times_in_a_row_stops_it(self):
        guard = tc.LoopGuard()
        hits = [guard.looping("Stille Nacht") for _ in range(11)]
        self.assertEqual(hits, [False] * 10 + [True])

    # ===== Core behavior =====
    def test_a_chorus_over_the_whole_song_is_no_loop(self):
        guard = tc.LoopGuard()
        verses = [l for _ in range(12) for l in ("I got bad habits", "and something new")]
        self.assertFalse(any(guard.looping(line) for line in verses))

    def test_a_chorus_sung_a_few_times_in_one_segment_is_no_loop(self):
        """Whisper's own compression ratio covers its whole 30 s window, so a
        chorus in it went over 2.4 and cut I Like It Like That short."""
        self.assertFalse(tc.LoopGuard().looping("I like it like that, yeah baby, " * 4))

    def test_filler_is_no_loop(self):
        guard = tc.LoopGuard()
        self.assertFalse(any(guard.looping("Music") for _ in range(30)))


class LanguageHintTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_a_name_gives_the_language(self):
        self.assertEqual(tc.language_from_name("8. RB Polina Gagarina (russian).mp3"), "ru")
        self.assertEqual(tc.language_from_name("F:/music/Deutsch/song.mp3"), "de")
        self.assertEqual(tc.language_from_name("F:/music/Schlager/song.mp3"), "de")
        self.assertEqual(tc.language_from_name("Bachata Español.mp3"), "es")

    def test_a_tag_gives_the_language(self):
        self.assertEqual(tc.language_from_tag("ger"), "de")
        self.assertEqual(tc.language_from_tag("eng/spa"), "en")
        self.assertEqual(tc.language_from_tag("rus"), "ru")

    # ===== Coverage and null checks =====
    def test_nothing_known_gives_none(self):
        self.assertIsNone(tc.language_from_name("F:/music/song.mp3"))
        self.assertIsNone(tc.language_from_tag(None))
        self.assertIsNone(tc.language_from_tag("fra"))


if __name__ == "__main__":
    unittest.main()
