#!/usr/bin/env python3
"""📝 The Whisper model: downloaded once into the data folder, and found there.

Run:  py -m unittest tests.planner.lyrics.test_model_fetch -v

Marcel: the player build does not bundle the model; it downloads it after
asking. So the download must never leave a file that looks finished but is
not (cancelled, cut off, wrong hash), and the transcriber must find the model
in the writable data folder as well as in a build.
"""
import hashlib
import http.client
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from planner.lyrics import model_fetch, transcriber

MODEL_FILE = transcriber.ENGINE.model_file   # a Mac has an engine of its own


class _Response(io.BytesIO):
    def __init__(self, body=b"", headers=None):
        super().__init__(body)
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()


class FetchTest(unittest.TestCase):

    def setUp(self):
        self.dest = Path(tempfile.mkdtemp(prefix="dp_whisper_dl_")) / "whisper-small"
        self.body = {name: f"{name} bytes".encode() for name in model_fetch.FILES}
        self.files = {name: hashlib.sha256(data).hexdigest() for name, data in self.body.items()}
        self.urls = []

    def _open(self, url, **_kw):
        self.urls.append(url)
        return _Response(self.body[url.rsplit("/", 1)[1]])

    def _fetch(self, **kw):
        with mock.patch.object(model_fetch, "FILES", self.files):
            model_fetch.fetch(self.dest, urlopen=self._open, **kw)

    # ===== Acceptance criteria =====
    def test_it_downloads_each_file_at_the_pinned_revision(self):
        self._fetch()
        for name, data in self.body.items():
            with self.subTest(name=name):
                self.assertEqual((self.dest / name).read_bytes(), data)
        self.assertTrue(all(f"/resolve/{model_fetch.REVISION}/" in u for u in self.urls))

    def test_a_cancelled_download_leaves_no_file(self):
        with self.assertRaises(model_fetch.FetchError):
            self._fetch(cancelled=lambda: True)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_a_wrong_hash_fails_and_leaves_no_file(self):
        self.files[MODEL_FILE] = "0" * 64
        with self.assertRaises(model_fetch.FetchError):
            self._fetch()
        self.assertFalse((self.dest / MODEL_FILE).exists())
        self.assertFalse((self.dest / f"{MODEL_FILE}.part").exists())

    # ===== Core behavior =====
    def test_progress_counts_the_bytes(self):
        seen = []
        self._fetch(progress=seen.append)
        self.assertEqual(seen[-1], sum(len(b) for b in self.body.values()))

    def test_a_folder_already_there_is_not_fetched_again(self):
        self._fetch()
        self.urls.clear()
        self._fetch()
        self.assertEqual(self.urls, [])

    def test_a_network_error_is_a_fetch_error(self):
        def broken(url, **_kw):
            raise OSError("no route")
        with mock.patch.object(model_fetch, "FILES", self.files), \
                self.assertRaises(model_fetch.FetchError):
            model_fetch.fetch(self.dest, urlopen=broken)

    def test_a_dropped_connection_says_so_and_leaves_no_file(self):
        """A server that sends fewer bytes than it announced: the error names
        the cut-off, not a hash mismatch the operator cannot read."""
        def short(url, **_kw):
            body = self.body[url.rsplit("/", 1)[1]]
            return _Response(body, {"Content-Length": str(len(body) + 100)})
        with mock.patch.object(model_fetch, "FILES", self.files),                 self.assertRaisesRegex(model_fetch.FetchError, "connection dropped"):
            model_fetch.fetch(self.dest, urlopen=short)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_an_incomplete_read_is_a_fetch_error(self):
        class Cut(_Response):
            def read(self, *_a):
                raise http.client.IncompleteRead(b"part")
        with mock.patch.object(model_fetch, "FILES", self.files),                 self.assertRaises(model_fetch.FetchError):
            model_fetch.fetch(self.dest, urlopen=lambda url, **_kw: Cut())
        self.assertEqual(list(self.dest.iterdir()), [])

    # ===== Coverage and null checks =====
    def test_every_engine_pins_its_revision_and_files(self):
        files = {transcriber.FASTER_WHISPER.tag:
                 {"config.json", "model.bin", "tokenizer.json", "vocabulary.txt"},
                 transcriber.WHISPER_CPP.tag: {"ggml-small.bin"}}
        self.assertEqual({tag: set(pin[2]) for tag, pin in model_fetch.PINS.items()}, files)
        for tag, pin in model_fetch.PINS.items():
            with self.subTest(engine=tag):
                self.assertRegex(pin[1], r"^[0-9a-f]{40}$")


class ModelDirTest(unittest.TestCase):

    def setUp(self):
        self.data = Path(tempfile.mkdtemp(prefix="dp_whisper_data_"))
        empty = Path(tempfile.mkdtemp(prefix="dp_whisper_install_"))
        patches = (mock.patch.object(transcriber, "APP_DIR", self.data),
                   mock.patch.object(transcriber, "INSTALL_DIR", empty))
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    # ===== Acceptance criteria =====
    def test_a_downloaded_model_is_found_in_the_data_folder(self):
        folder = transcriber.download_dir()
        folder.mkdir(parents=True)
        (folder / MODEL_FILE).write_bytes(b"x")
        self.assertEqual(transcriber.model_dir(), folder)

    def test_the_download_goes_into_the_data_folder(self):
        self.assertEqual(transcriber.download_dir(),
                         self.data / "models" / transcriber.MODEL_DIR_NAME)

    # ===== Core behavior =====
    def test_without_a_model_there_is_none(self):
        self.assertIsNone(transcriber.model_dir())

    def test_installed_does_not_ask_for_the_model(self):
        with mock.patch.object(transcriber.importlib.util, "find_spec", return_value=object()):
            self.assertTrue(transcriber.installed())
            self.assertFalse(transcriber.available())


class CpuThreadsTest(unittest.TestCase):
    """Marcel: "use 8 threads (capped at max threads from cpu, at least 1
    should be free)"."""

    # ===== Acceptance criteria =====
    def test_a_big_cpu_gets_eight(self):
        self.assertEqual(transcriber.cpu_threads(16), 8)

    def test_one_core_is_always_left_free(self):
        self.assertEqual(transcriber.cpu_threads(8), 7)
        self.assertEqual(transcriber.cpu_threads(4), 3)

    # ===== Coverage and null checks =====
    def test_a_single_core_still_gets_one(self):
        self.assertEqual(transcriber.cpu_threads(1), 1)

    def test_an_unknown_core_count_gets_one(self):
        self.assertEqual(transcriber.cpu_threads(None), 1)


if __name__ == "__main__":
    unittest.main()
