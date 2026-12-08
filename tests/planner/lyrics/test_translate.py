#!/usr/bin/env python3
"""🌐 A transcript in English: Google Translate (deep-translator), MyMemory
when Google refuses. Marcel 2026-12-01: "use deep translator with
GoogleTranslator for free translate but make it ecplicit on button like
"online translate" to EN", "can we have a fallback translator?", and on the
library's own error texts: "we should wrap it for our users".

Run:  py -m unittest tests.planner.lyrics.test_translate -v

No request leaves the machine: GoogleTranslator is a fake that keeps what it
was asked, and requests.get (MyMemory) a mock.
"""
import unittest
from unittest import mock

import requests
from deep_translator.exceptions import RequestError, TooManyRequests, TranslationNotFound

from planner.lyrics import translate


class FakeGoogle:
    """GoogleTranslator that answers each piece in capitals, or raises `error`."""
    error = None
    made: list = []
    pieces: list = []

    def __init__(self, source, target):
        FakeGoogle.made.append((source, target))

    def translate(self, text):
        if FakeGoogle.error is not None:
            raise FakeGoogle.error
        FakeGoogle.pieces.append(text)
        return text.upper()


def mymemory_answer(text="I LOVE YOU", status=200, http=200):
    """What MyMemory's /get sends back: HTTP 200 also when it refuses, the
    real status in responseStatus and its complaint as the "translation"."""
    resp = mock.Mock(status_code=http)
    resp.json.return_value = {"responseData": {"translatedText": text},
                              "responseStatus": status}
    return resp


class ToEnglishTest(unittest.TestCase):

    def setUp(self):
        FakeGoogle.error = None
        FakeGoogle.made, FakeGoogle.pieces = [], []
        for target, new in (("deep_translator.GoogleTranslator", FakeGoogle),
                            ("planner.tls.use_os_certificates", mock.Mock())):
            patcher = mock.patch(target, new)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch("requests.get", return_value=mymemory_answer())
        self.mymemory = patcher.start()
        self.addCleanup(patcher.stop)

    # ===== Acceptance criteria =====
    def test_the_text_comes_back_in_english(self):
        self.assertEqual(translate.to_english("quiero robarte un beso", "es"),
                         "QUIERO ROBARTE UN BESO")
        self.assertEqual(FakeGoogle.made, [("auto", "en")])
        self.mymemory.assert_not_called()

    def test_when_google_refuses_mymemory_translates(self):
        FakeGoogle.error = TooManyRequests()
        self.assertEqual(translate.to_english("te quiero", "es"), "I LOVE YOU")
        params = self.mymemory.call_args.kwargs["params"]
        self.assertEqual(params, {"q": "te quiero", "langpair": "es|en"})

    def test_the_library_text_never_reaches_the_user(self):
        """deep-translator's own: "…per secondand up to 200k…oryou can…"."""
        FakeGoogle.error = TooManyRequests()
        self.mymemory.return_value = mymemory_answer(
            "MYMEMORY WARNING: YOU USED ALL AVAILABLE FREE TRANSLATIONS FOR TODAY", status=429)
        with self.assertRaises(translate.TranslateError) as caught:
            translate.to_english("te quiero", "es")
        self.assertEqual(str(caught.exception), translate.REFUSED)
        self.assertIn("FREE TRANSLATIONS", caught.exception.detail)

    # ===== Core behavior =====
    def test_each_kind_of_failure_has_its_own_message(self):
        """Google alone (no language known for MyMemory)."""
        for error, message in (
                (TooManyRequests(), translate.REFUSED),
                (requests.ConnectionError("no route to host"), translate.NO_CONNECTION),
                (RequestError(), translate.SERVER_ERROR),
                (TranslationNotFound("hola"), translate.NOTHING_BACK)):
            with self.subTest(type(error).__name__):
                FakeGoogle.error = error
                with self.assertRaises(translate.TranslateError) as caught:
                    translate.to_english("hola", None)
                self.assertEqual(str(caught.exception), message)
                self.assertIs(caught.exception.__cause__, error)
        self.mymemory.assert_not_called()

    def test_a_mymemory_failure_has_its_own_message_too(self):
        FakeGoogle.error = TooManyRequests()
        for answer, message in (
                (requests.ConnectionError("no route"), translate.NO_CONNECTION),
                (mymemory_answer(http=503), translate.SERVER_ERROR),
                (mymemory_answer("'AUTO' IS AN INVALID SOURCE LANGUAGE", status=403),
                 translate.SERVER_ERROR),
                (mymemory_answer(""), translate.NOTHING_BACK)):
            with self.subTest(message=message):
                self.mymemory.side_effect = answer if isinstance(answer, Exception) else None
                self.mymemory.return_value = answer
                with self.assertRaises(translate.TranslateError) as caught:
                    translate.to_english("hola", "es")
                self.assertEqual(str(caught.exception), message)

    def test_long_lyrics_go_in_pieces_cut_at_line_ends(self):
        """Google takes 5000 characters a request."""
        lines = [f"linea numero {i:04d} de la cancion" for i in range(400)]
        out = translate.to_english("\n".join(lines), "es")
        self.assertGreater(len(FakeGoogle.pieces), 1)
        self.assertTrue(all(len(p) <= translate.GOOGLE_CHARS for p in FakeGoogle.pieces))
        self.assertEqual(out, "\n".join(lines).upper())

    def test_mymemory_gets_pieces_of_its_own_size(self):
        """MyMemory takes 500 characters a request."""
        FakeGoogle.error = TooManyRequests()
        lines = [f"linea numero {i:04d}" for i in range(100)]
        translate.to_english("\n".join(lines), "es")
        sent = [c.kwargs["params"]["q"] for c in self.mymemory.call_args_list]
        self.assertGreater(len(sent), 1)
        self.assertTrue(all(len(q) <= translate.MYMEMORY_CHARS for q in sent))

    def test_every_request_has_a_time_limit(self):
        FakeGoogle.error = TooManyRequests()
        translate.to_english("hola", "es")
        self.assertEqual(self.mymemory.call_args.kwargs["timeout"], translate.TIMEOUT)

    def test_a_translation_gives_up_after_the_overall_cap(self):
        # Marcel, 2026-12-04: a 60 s cap on one translation, not 15 s per request.
        now = [0.0]

        def slow(_self, text):      # every Google piece takes 25 s
            now[0] += 25
            FakeGoogle.pieces.append(text)
            return text.upper()
        lines = [f"linea numero {i:04d} de la cancion" for i in range(800)]
        with mock.patch.object(translate, "clock", lambda: now[0]), \
                mock.patch.object(FakeGoogle, "translate", slow):
            with self.assertRaises(translate.TranslateError) as caught:
                translate.to_english("\n".join(lines), "es")
        self.assertEqual(str(caught.exception), translate.TOO_SLOW)
        self.assertEqual(len(FakeGoogle.pieces), 3, "started at 0, 25 and 50 s")
        self.mymemory.assert_not_called()

    def test_no_request_waits_past_the_overall_cap(self):
        FakeGoogle.error = TooManyRequests()
        clock = mock.Mock(side_effect=[0.0] + [52.0] * 10)
        with mock.patch.object(translate, "clock", clock):
            translate.to_english("hola", "es")
        self.assertAlmostEqual(self.mymemory.call_args.kwargs["timeout"],
                               translate.TOTAL_SECS - 52.0)

    # ===== Coverage and null checks =====
    def test_a_line_longer_than_a_request_is_cut_too(self):
        out = translate.to_english("a" * (translate.GOOGLE_CHARS + 10), "es")
        self.assertEqual(len(FakeGoogle.pieces), 2)
        self.assertEqual(out, "A" * (translate.GOOGLE_CHARS + 10))

    def test_empty_text_asks_nothing(self):
        self.assertEqual(translate.to_english("  ", "es"), "")
        self.assertEqual(FakeGoogle.pieces, [])
        self.mymemory.assert_not_called()


class GoogleTimeLimitTest(unittest.TestCase):
    """Review appendix A: deep-translator asks Google with requests.get and no
    timeout, so a stalled connection hung the translation for good."""

    def test_the_google_request_has_a_time_limit_too(self):
        page = mock.Mock(status_code=200,
                         text='<div class="result-container">I LOVE YOU</div>')
        with mock.patch("planner.tls.use_os_certificates"), \
                mock.patch("requests.get", return_value=page) as get:
            self.assertEqual(translate.to_english("te quiero", None), "I LOVE YOU")
        self.assertEqual(get.call_args.kwargs.get("timeout"), translate.TIMEOUT)


class OsCertificatesTest(unittest.TestCase):
    """A virus scanner's https check signs with a root only the system store
    has: requests (certifi) failed with CERTIFICATE_VERIFY_FAILED here."""

    def test_the_os_store_is_used_before_the_first_request(self):
        with mock.patch("planner.tls.use_os_certificates") as use, \
                mock.patch("deep_translator.GoogleTranslator", FakeGoogle):
            FakeGoogle.error = None
            translate.to_english("hola", "es")
        use.assert_called_once()


if __name__ == "__main__":
    unittest.main()
