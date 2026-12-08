#!/usr/bin/env python3
"""✨📝 Ask AI on the lyrics: the filter keys a plan may use (words sung, not
for kids, theme, language), and the short lyrics line the rate turn shows.

Run:  py -m unittest tests.planner.generate.test_ask_lyrics -v

The transcripts sit in a scratch database (planner.lyrics.store); the
fingerprint of an entry is its title here. No transcript text is ever sent
to the model, only the flags.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_asklyrics_"))

from planner.generate import ask_ai, ask_plan, llm
from planner.lyrics import ai_check, store
from planner.lyrics.lookup import LyricsLookup
from tests.db_support import use_scratch_db
from tests.planner.generate.test_ask_plan import NOW, entry, titles


def _put(fp, text, lang="en", uncertain=False, kid=None, themes=None, maybe=None, profanity=0):
    store.put(fp, store.Lyrics(text=text, model="fw-small-int8-b1", derived={
        "lang": lang, "lang_prob": 0.3 if uncertain else None, "lang_uncertain": uncertain,
        "kid_unsuitable": kid, "kid_maybe": maybe, "themes": themes or {},
        "profanity": profanity}))


class AskLyricsTest(unittest.TestCase):

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_asklyrics_db_")) / "s.db")
        self.lib = [entry("SA", "Feliz"), entry("CC", "Rude"), entry("LW", "Nacht"),
                    entry("RB", "Unknown")]
        _put("Feliz", "Feliz navidad, próspero año", lang="es",
             themes={"christmas": 3, "love": 1})
        _put("Rude", "you are a bitch, shots of tequila", kid=True,
             themes={"alcohol_drugs": 2})
        _put("Nacht", "Stille Nacht, heilige Nacht", lang="de", uncertain=True)
        self.lyrics = LyricsLookup(lambda path: Path(path).stem)

    def run_filter(self, **keys):
        src = ask_plan.AskSources(favorites=self.lib, now=NOW, lyrics=self.lyrics)
        return ask_plan.run_plan([{"op": "filter", **keys}], src)

    # ===== Acceptance criteria =====
    def test_a_filter_finds_the_titles_that_sing_the_words(self):
        self.assertEqual(titles(self.run_filter(lyrics="feliz navidad")), ["Feliz"])

    def test_not_for_kids_keeps_or_drops_the_flagged_titles(self):
        self.assertEqual(titles(self.run_filter(not_for_kids=True)), ["Rude"])
        self.assertEqual(titles(self.run_filter(not_for_kids=False)), ["Feliz", "Nacht"])

    def test_for_kids_is_the_kids_column_fine_and_maybe(self):
        """Marcel 2026-12-01: "it seems not to be using the kids column if i ask
        for dacne music for kids"; "for kids" is ✅ + 🟡, as the library's
        🧒 filter ticks them, and a title nobody analysed is left out."""
        _put("Unknown", "my number sex", maybe=True)
        self.lib.append(entry("JV", "Unheard"))
        self.lyrics = LyricsLookup(lambda path: Path(path).stem)
        self.assertEqual(titles(self.run_filter(not_for_kids=False)), ["Feliz", "Nacht", "Unknown"])

    def test_a_title_the_dj_cleared_suits_kids_unanalysed(self):
        store.set_kid_override("Unknown", False)
        self.lyrics = LyricsLookup(lambda path: Path(path).stem)
        self.assertEqual(titles(self.run_filter(not_for_kids=False)), ["Feliz", "Nacht", "Unknown"])

    def test_a_transcript_stuck_in_a_loop_does_not_suit_kids(self):
        """The transcriber heard only part of it: no verdict, as in the Kids column."""
        store.put("Nacht", store.Lyrics(text="la la la", status=store.STATUS_LOOP,
                                        derived={"lang": "de"}))
        self.lyrics = LyricsLookup(lambda path: Path(path).stem)
        self.assertEqual(titles(self.run_filter(not_for_kids=False)), ["Feliz"])

    def test_the_djs_own_flag_wins(self):
        store.set_kid_override("Feliz", True)
        store.set_kid_override("Rude", False)
        self.lyrics = LyricsLookup(lambda path: Path(path).stem)
        self.assertEqual(titles(self.run_filter(not_for_kids=True)), ["Feliz"])

    def test_a_hand_cleared_flag_counts_on_the_first_question(self):
        """Review 12-07 F46: the overrides were read before they were loaded."""
        store.set_kid_override("Rude", False)
        lookup = LyricsLookup(lambda path: Path(path).stem)
        self.assertIs(lookup.kid_unsuitable(entry("CC", "Rude")), False)

    def test_a_theme_filter_needs_the_theme_counted(self):
        self.assertEqual(titles(self.run_filter(theme="christmas")), ["Feliz"])
        self.assertEqual(titles(self.run_filter(theme="love")), [])

    def test_an_uncertain_language_is_no_language(self):
        self.assertEqual(titles(self.run_filter(lyrics_lang="de")), [])
        self.assertEqual(titles(self.run_filter(lyrics_lang=["es", "en"])), ["Feliz", "Rude"])

    def test_the_plan_line_says_how_many_titles_have_lyrics(self):
        run = self.run_filter(dances=["SA", "RB"], not_for_kids=False)
        self.assertIn("Favorites · SA RB · not_for_kids False → 1 titles · lyrics known "
                      "for 1 of 2", run.lines)

    def test_the_rate_prompt_carries_the_flags_and_never_the_text(self):
        _system, user = ask_ai.build_rate_prompt("for kids", "suits kids", self.lib,
                                                 ask_ai.AskSetup(), lyrics=self.lyrics)
        self.assertIn("2: not for kids · alcohol_drugs · sung in en", user)
        self.assertIn("1: christmas · sung in es", user)
        self.assertNotIn("tequila", user)
        self.assertNotIn("Stille", user)

    def test_the_rate_prompt_says_maybe_for_a_sex_word(self):
        _put("Unknown", "my number sex", maybe=True)
        self.lyrics = LyricsLookup(lambda path: Path(path).stem)
        self.assertEqual(self.lyrics.flags(self.lib[3]),
                         "maybe not for kids (a mild or sexual word) · sung in en")

    def test_the_maybe_flag_is_not_the_kid_flag(self):
        """Only a sure flag finds a title "not for kids"; a doubt does not."""
        _put("Unknown", "my number sex", maybe=True)
        self.lyrics = LyricsLookup(lambda path: Path(path).stem)
        self.assertEqual(titles(self.run_filter(not_for_kids=True)), ["Rude"])

    def _doubt_feliz_and_unknown(self):
        _put("Unknown", "my number sex", maybe=True)
        store.put_ai("Feliz", ai_check.MODEL, {"sexual": 0.8})
        self.lyrics = LyricsLookup(lambda path: Path(path).stem)

    def test_suits_kids_puts_the_doubtful_titles_last_with_their_reason(self):
        """Marcel 2026-11-30: a maybe word or the AI's flag keeps the title, at
        the end of the list, and the hint column says why."""
        self._doubt_feliz_and_unknown()
        run = self.run_filter(not_for_kids=False)
        self.assertEqual(titles(run), ["Nacht", "Feliz", "Unknown"])
        self.assertEqual([it.kid_note for it in run.items],
                         ["", "AI: not for kids (sexual)", "maybe not for kids (a mild or sexual word)"])

    def test_the_doubtful_titles_stay_last_after_the_rating(self):
        self._doubt_feliz_and_unknown()
        run = self.run_filter(not_for_kids=False)
        for it, score in zip(run.items, (2, 5, 4), strict=True):
            it.rating = score
        self.assertEqual(titles(ask_plan.finish_plan(run, ask_plan.AskSources(favorites=[]))),
                         ["Nacht", "Feliz", "Unknown"])

    def test_the_doubtful_titles_stay_last_after_a_sort(self):
        self._doubt_feliz_and_unknown()
        src = ask_plan.AskSources(favorites=self.lib, now=NOW, lyrics=self.lyrics)
        run = ask_plan.run_plan([{"op": "filter", "not_for_kids": False},
                                 {"op": "sort", "by": "title", "desc": True}], src)
        self.assertEqual(titles(run), ["Nacht", "Unknown", "Feliz"])

    def test_a_cut_drops_the_doubtful_titles_first(self):
        self._doubt_feliz_and_unknown()
        src = ask_plan.AskSources(favorites=self.lib, now=NOW, lyrics=self.lyrics)
        run = ask_plan.run_plan([{"op": "filter", "not_for_kids": False},
                                 {"op": "limit", "n": 1}], src)
        self.assertEqual(titles(run), ["Nacht"])

    def test_the_rate_prompt_names_what_the_ai_check_found(self):
        store.put_ai("Feliz", ai_check.MODEL, {"profanity": 0.1, "sexual": 0.8})
        self.lyrics = LyricsLookup(lambda path: Path(path).stem)
        self.assertEqual(self.lyrics.flags(self.lib[0]),
                         "AI: not for kids (sexual) · christmas · sung in es")

    def test_a_swear_word_the_ai_check_clears_is_a_doubt_not_a_no(self):
        """Marcel 2026-12-01: "if our short list says yes it is profan but not
        jev than it is probably an error"."""
        _put("Rude", "you are a bitch", kid=True, profanity=1)
        store.put_ai("Rude", ai_check.MODEL, {"profanity": 0.2, "sexual": 0.1})
        self.lyrics = LyricsLookup(lambda path: Path(path).stem)
        self.assertEqual(titles(self.run_filter(not_for_kids=True)), [])
        run = self.run_filter(not_for_kids=False)
        self.assertEqual(run.items[-1].kid_note,
                         "maybe not for kids (a swear word heard, the AI check disagrees)")

    def test_an_answer_of_another_jev_version_is_not_read(self):
        """Probabilities differ between versions; the threshold fits the pinned one."""
        store.put_ai("Feliz", "typesafe/jev-1.13", {"sexual": 0.99})
        self.lyrics = LyricsLookup(lambda path: Path(path).stem)
        self.assertEqual(self.lyrics.ai_reasons(self.lib[0]), [])

    def test_the_djs_own_flag_settles_a_maybe(self):
        _put("Unknown", "my number sex", maybe=True)
        store.set_kid_override("Unknown", False)
        self.lyrics = LyricsLookup(lambda path: Path(path).stem)
        self.assertFalse(self.lyrics.kid_maybe(self.lib[3]))

    def test_the_contract_names_the_lyrics_keys(self):
        for key in ("lyrics", "not_for_kids", "theme", "lyrics_lang"):
            self.assertIn(key, ask_ai.PLAN_CONTRACT)

    # ===== Coverage and null checks =====
    def test_quotes_and_operators_from_the_model_do_not_break_the_search(self):
        self.assertEqual(titles(self.run_filter(lyrics='"feliz navidad*)')), ["Feliz"])

    def test_without_lyrics_a_lyrics_filter_finds_nothing(self):
        src = ask_plan.AskSources(favorites=self.lib, now=NOW)
        run = ask_plan.run_plan([{"op": "filter", "lyrics": "feliz"}], src)
        self.assertEqual(run.items, [])

    def test_the_rate_turn_hands_the_lyrics_on(self):
        run = ask_plan.AskRun(items=[ask_plan.AskItem(self.lib[1])], rate={"criteria": "x"})
        reply = json.dumps({"ratings": [{"n": 1, "score": 1}]})
        with mock.patch.object(llm, "_ask", return_value=(reply, "fake")) as asked:
            ask_ai.rate_items(run, "for kids", ask_ai.AskSetup(), lyrics=self.lyrics)
        self.assertIn("1: not for kids", asked.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
