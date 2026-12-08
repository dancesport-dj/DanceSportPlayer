"""♻️ The one-time import of the old JSON audio cache survives a damaged entry.

Run:  py -m unittest tests.planner.music.test_legacy_json_migration -v

Every vector was read with d['bpm'] and friends, so one entry missing a
field raised KeyError and the whole import stopped. The JSON file is only
renamed after a finished import, so the next start met the same entry again.
A damaged entry is now left out and the rest goes in.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from planner.music import audio_cache, db
from planner.music.audio_cache import AudioCache
from tests.db_support import use_scratch_db

GOOD = {"bpm": 120.0, "centroid": 1500.0, "rms": 0.1, "mfcc": [0.5] * 13}


class LegacyMigrationTest(unittest.TestCase):

    def migrate(self, entries):
        legacy = Path(tempfile.mkdtemp(prefix="dp_legacy_")) / "audio_cache.json"
        legacy.write_text(json.dumps({"version": 6, "entries": entries}),
                          encoding="utf-8")
        cache = AudioCache()
        with mock.patch.object(audio_cache, "CACHE_FILE", legacy):
            cache._migrate_json()
        return cache, legacy

    def test_a_damaged_entry_is_left_out_and_the_rest_imported(self):
        cache, legacy = self.migrate({
            "fp_good": GOOD,
            "fp_no_bpm": {"centroid": 1.0, "rms": 0.1, "mfcc": [0.5] * 13},
            "fp_not_a_dict": "oops",
        })
        self.assertIn("fp_good", cache.data)
        self.assertNotIn("fp_no_bpm", cache.data)
        self.assertNotIn("fp_not_a_dict", cache.data)
        row = db.db().execute(
            "SELECT bpm FROM features WHERE fp = ?", ("fp_good",)).fetchone()
        self.assertEqual(row, (120.0,))
        # Done, so it is not imported again on the next start.
        self.assertFalse(legacy.exists())
        self.assertTrue(legacy.with_suffix(".json.bak").exists())

    def migrate_payload(self, payload):
        legacy = Path(tempfile.mkdtemp(prefix="dp_legacy_")) / "audio_cache.json"
        legacy.write_text(json.dumps(payload), encoding="utf-8")
        cache = AudioCache()
        with mock.patch.object(audio_cache, "CACHE_FILE", legacy):
            cache._migrate_json()
        return cache, legacy

    def test_a_damaged_fingerprint_table_is_left_out_and_the_rest_imported(self):
        """A fingerprint that is no string failed the SQLite insert, the import
        rolled back, and every start met the same file again."""
        with self.assertLogs("dancesport", "WARNING"):
            cache, legacy = self.migrate_payload({
                "version": 6, "entries": {"fp_good": GOOD},
                "fingerprints": {"a.mp3::1": "fp_good", "b.mp3::2": ["bad"],
                                 "c.mp3::3": None}})
        self.assertEqual(cache.fp, {"a.mp3::1": "fp_good"})
        self.assertFalse(legacy.exists())

    def test_sections_of_the_wrong_type_are_skipped_not_fatal(self):
        for payload in ({"version": 6, "entries": ["fp_good"], "fingerprints": []},
                        {"version": 6, "entries": {"fp_good": GOOD}, "fingerprints": "x"},
                        {"version": 5, "entries": [["a.mp3::1", GOOD]]}):
            with self.subTest(payload=payload):
                with self.assertLogs("dancesport", "WARNING"):
                    _cache, legacy = self.migrate_payload(payload)
                self.assertFalse(legacy.exists())

    def test_the_fingerprint_rows_go_in_as_one_transaction(self):
        """#20.6: the connection autocommits, so every row was its own commit
        (and its own disk sync) - up to 50k of them on a big library."""
        legacy = Path(tempfile.mkdtemp(prefix="dp_legacy_")) / "audio_cache.json"
        legacy.write_text(json.dumps({
            "version": 6, "entries": {"fp_good": GOOD},
            "fingerprints": {"a.mp3::1": "fp_good", "b.mp3::2": "fp_good"}}),
            encoding="utf-8")
        seen = []
        real = audio_cache.file_id

        def spy(path, create=True):
            seen.append(db.db().in_transaction)
            return real(path, create)

        with mock.patch.object(audio_cache, "CACHE_FILE", legacy),                 mock.patch.object(audio_cache, "file_id", spy):
            AudioCache()._migrate_json()
        self.assertEqual(seen, [True, True])
        self.assertFalse(db.db().in_transaction)


class LegacyMigrationShapesTest(unittest.TestCase):
    """The v5 (path::mtime) re-key and the files the import gives up on."""

    def setUp(self):
        # Its own database: AudioCache() loads every fingerprint already stored.
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_legacy_db_")) / "scratch.db")

    def migrate_payload(self, payload, raw: str | None = None):
        legacy = Path(tempfile.mkdtemp(prefix="dp_legacy_")) / "audio_cache.json"
        legacy.write_text(raw if raw is not None else json.dumps(payload),
                          encoding="utf-8")
        cache = AudioCache()
        with mock.patch.object(audio_cache, "CACHE_FILE", legacy):
            cache._migrate_json()
        return cache, legacy

    # ===== Core behavior =====

    def test_a_v5_cache_is_rekeyed_by_content_and_copies_fold_into_one(self):
        def fingerprints(path):
            if path.name == "unreadable.mp3":
                raise OSError("gone")
            return ("fp_same" if path.name.startswith("copy") else f"fp_{path.stem}", "")

        other = {**GOOD, "bpm": 90.0}
        with mock.patch.object(audio_cache, "fingerprints", fingerprints):
            cache, legacy = self.migrate_payload({"version": 5, "entries": {
                "D:/music/copy1.mp3::1700000000": GOOD,
                "D:/music/copy2.mp3::1700000001": other,
                "D:/music/solo.mp3::1700000002": GOOD,
                "D:/music/unreadable.mp3::1700000003": GOOD}})

        self.assertEqual(set(cache.data), {"fp_same", "fp_solo"})
        self.assertEqual(cache.data["fp_same"]["bpm"], 120.0, "the first copy wins")
        self.assertEqual(sorted(cache.fp.values()), ["fp_same", "fp_same", "fp_solo"])
        rows = db.db().execute(
            "SELECT fp FROM features WHERE fp IN ('fp_same', 'fp_solo') ORDER BY fp"
        ).fetchall()
        self.assertEqual(rows, [("fp_same",), ("fp_solo",)])
        self.assertFalse(legacy.exists())

    @unittest.skipUnless(os.name == "nt", "case-insensitive paths are a Windows matter")
    def test_the_files_table_keeps_the_real_path_and_lookups_ignore_case(self):
        """Review R4: the import wrote the case-folded key into files.path,
        a second row beside the one the scan registers under the real name."""
        with mock.patch.object(audio_cache, "fingerprints", return_value=("fp_solo", "")):
            self.migrate_payload({"version": 5, "entries": {
                "D:/Music/Solo.mp3::1700000002": GOOD}})
        cache, _legacy = self.migrate_payload({
            "version": 6, "entries": {"fp_good": GOOD},
            "fingerprints": {"D:/Music/A.mp3::1": "fp_good"}})
        paths = sorted(p for (p,) in db.db().execute("SELECT path FROM files"))
        self.assertEqual(paths, ["D:/Music/A.mp3", str(Path("D:/Music/Solo.mp3"))])
        self.assertEqual(cache.fp.get(cache._key(Path("d:/MUSIC/a.MP3"), 1)), "fp_good")

    def test_an_unreadable_file_is_left_for_the_next_start(self):
        with self.assertLogs("dancesport", "WARNING"):
            cache, legacy = self.migrate_payload(None, raw="{ not json")
        self.assertEqual(cache.data, {})
        self.assertTrue(legacy.exists())

    # ===== Coverage and null checks =====

    def test_a_payload_that_is_no_table_or_of_an_unknown_version_imports_nothing(self):
        for payload in (["fp_good"], {"version": 4, "entries": {"fp_good": GOOD}}):
            with self.subTest(payload=payload):
                cache, legacy = self.migrate_payload(payload)
                self.assertEqual(cache.data, {})
                self.assertTrue(legacy.exists())


if __name__ == "__main__":
    unittest.main()
