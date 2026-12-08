#!/usr/bin/env python3
"""📝🤖 The AI's kid check of a transcript: Jev through OpenRouter's Decisions
API. The request carries the text only, the answers come back as
probabilities, and a refused or failed question is no verdict.

Run:  py -m unittest tests.planner.lyrics.test_ai_check -v

No request leaves the machine: urlopen is a fake that keeps what it was sent.
"""
import io
import json
import os
import tempfile
import unittest
import unittest.mock
import urllib.error
from pathlib import Path

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_aicheck_"))

from planner.lyrics import ai_check, store
from tests.db_support import use_scratch_db


def _noul(p):
    return {"type": "noul", "noul": p}


class FakeOpen:
    """urlopen that answers `reply` (a dict) or raises `error`."""

    def __init__(self, reply=None, error=None):
        self.reply, self.error, self.sent = reply, error, []

    def __call__(self, req, timeout=None, context=None):
        self.sent.append(req)
        if self.error is not None:
            raise self.error
        return io.BytesIO(json.dumps(self.reply).encode("utf-8"))


def _http(code):
    return urllib.error.HTTPError(ai_check.DECISIONS_URL, code, "no", {}, io.BytesIO(b"{}"))


ANSWERS = {"answers": {"profanity": _noul(0.9), "sexual": _noul(0.2),
                       "drugs": {"type": "refusal"}, "violence": _noul(0.01)}}


class AskTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_the_answers_come_back_as_probabilities(self):
        got = ai_check.ask("k", "you are a bitch", "Cha One", urlopen=FakeOpen(ANSWERS))
        self.assertEqual(got, {"profanity": 0.9, "sexual": 0.2, "drugs": None,
                               "violence": 0.01})

    def test_the_text_and_the_title_are_sent(self):
        """Marcel 2026-12-06: "ask jev should do both". A path stays home."""
        fake = FakeOpen(ANSWERS)
        ai_check.ask("k", "[Music]", "2-10 Naked (RB 24)_cut", urlopen=fake)
        body = json.loads(fake.sent[0].data)
        self.assertEqual(body["state"], {"title": "2-10 Naked (RB 24)_cut",
                                         "lyrics": "[Music]"})
        self.assertTrue(all("`title`" in q for q in ai_check.QUESTIONS.values()))
        self.assertEqual(body["model"], ai_check.MODEL)
        self.assertEqual(set(body["questions"]), set(ai_check.QUESTIONS))

    def test_one_question_over_the_threshold_marks_the_track(self):
        self.assertIs(ai_check.unsuitable({"profanity": 0.9, "sexual": 0.1}), True)
        self.assertEqual(ai_check.reasons({"profanity": 0.9, "sexual": 0.1}), ["profanity"])

    def test_low_answers_never_clear_a_track(self):
        self.assertIsNone(ai_check.unsuitable({"profanity": 0.1, "sexual": 0.0}))

    # ===== Core behavior =====
    def test_a_bad_key_or_no_credits_stops_the_run(self):
        for code in (401, 402, 429):
            with self.subTest(code=code), self.assertRaises(ai_check.AiCheckStop):
                ai_check.ask("k", "x", "Cha One", urlopen=FakeOpen(error=_http(code)))

    def test_a_server_error_fails_one_track_only(self):
        with self.assertRaises(ai_check.AiCheckError) as caught:
            ai_check.ask("k", "x", "Cha One", urlopen=FakeOpen(error=_http(502)))
        self.assertNotIsInstance(caught.exception, ai_check.AiCheckStop)

    def test_a_reply_cut_short_fails_one_track_only(self):
        """http.client's IncompleteRead is no OSError: it ended the whole pass."""
        import http.client
        with self.assertRaises(ai_check.AiCheckError):
            ai_check.ask("k", "x", "Cha One",
                         urlopen=FakeOpen(error=http.client.IncompleteRead(b"{")))

    def test_a_long_transcript_is_cut(self):
        fake = FakeOpen(ANSWERS)
        ai_check.ask("k", "ая" * 40_000, "Cha One", urlopen=fake)
        sent = json.loads(fake.sent[0].data)["state"]["lyrics"]
        self.assertLessEqual(len(sent.encode("utf-8")), ai_check.MAX_BYTES)

    def test_the_key_is_used_only_when_switched_on_and_from_openrouter(self):
        from planner.generate import ai
        on = {"api_key": "sk-or-x", "base_url": ai.DEFAULT_API_BASE, "lyrics_check": True}
        cases = [(on, "sk-or-x"), ({**on, "lyrics_check": False}, None),
                 ({**on, "base_url": "https://api.mammouth.ai/v1"}, None),
                 ({**on, "api_key": ""}, None)]
        for cfg, want in cases:
            with self.subTest(cfg=cfg), \
                    unittest.mock.patch.object(ai, "load_openrouter_config", return_value=cfg), \
                    unittest.mock.patch.object(ai_check, "jev_key", return_value=None):
                self.assertEqual(ai_check.configured_key(), want)

    def test_an_own_jev_key_works_next_to_another_hosts_chat_key(self):
        """Marcel 2026-11-30: the chat runs on a Mammouth key, Jev needs OpenRouter's."""
        from planner.generate import ai
        cfg = {"api_key": "mammouth-key", "base_url": "https://api.mammouth.ai/v1",
               "lyrics_check": True}
        for check, want in ((True, "sk-or-jev"), (False, None)):
            with self.subTest(lyrics_check=check), \
                    unittest.mock.patch.object(ai, "load_openrouter_config",
                                               return_value={**cfg, "lyrics_check": check}), \
                    unittest.mock.patch.object(ai_check, "jev_key", return_value="sk-or-jev"):
                self.assertEqual(ai_check.configured_key(), want)

    def test_the_jev_key_is_kept_in_the_credential_store_under_its_own_name(self):
        with unittest.mock.patch.object(ai_check.secret_store, "put", return_value=True) as put:
            self.assertTrue(ai_check.save_jev_key("sk-or-jev"))
        put.assert_called_once_with(ai_check.JEV_KEY_NAME, "sk-or-jev")
        with unittest.mock.patch.object(ai_check.secret_store, "delete", return_value=True) as gone:
            self.assertTrue(ai_check.save_jev_key(""))
        gone.assert_called_once_with(ai_check.JEV_KEY_NAME)

    # ===== Coverage and null checks =====
    def test_an_answer_without_answers_is_an_error(self):
        with self.assertRaises(ai_check.AiCheckError):
            ai_check.ask("k", "x", "Cha One", urlopen=FakeOpen({"error": "x"}))

    def test_no_known_answer_is_no_verdict(self):
        self.assertIsNone(ai_check.unsuitable({"profanity": None}))


class StoreTest(unittest.TestCase):

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_aicheck_db_")) / "s.db")

    # ===== Core behavior =====
    def test_the_answers_are_kept_with_their_model(self):
        store.put_ai("fp1", ai_check.MODEL, {"profanity": 0.9})
        self.assertEqual(store.ai_all(), {"fp1": (ai_check.MODEL, {"profanity": 0.9})})

    def test_a_new_transcript_keeps_the_check(self):
        store.put_ai("fp1", ai_check.MODEL, {"profanity": 0.9})
        store.put("fp1", store.Lyrics(text="new", model="m"))
        self.assertIn("fp1", store.ai_all())


if __name__ == "__main__":
    unittest.main()
