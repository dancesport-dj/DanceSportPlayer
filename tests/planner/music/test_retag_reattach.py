#!/usr/bin/env python3
"""Editing tags must not throw the cached analysis away.

Run:  py -m unittest tests.planner.music.test_retag_reattach -v

Everything expensive in the DB is keyed by the content fingerprint, and mp3tag
rewrites the file — so an evening of tidying tags used to orphan the features,
loudness, silences and embeddings of every touched track. The audio fingerprint
beside it skips the tag blocks, so the old rows can be found and copied onto the
new key.
"""
import hashlib
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_retag_"))

from planner.lyrics import store as lyrics_store
from planner.music import db_upkeep, tag_edits
from planner.music.analysis import AUDIO_FEAT_DIM, AudioFeatures
from planner.music.audio_cache import AudioCache
from planner.music.db import FP_SAMPLE, db, fingerprints, tag_offsets
from planner.music.embeddings import EmbeddingStore
from tests.db_support import use_scratch_db

AUDIO = bytes(range(256)) * 2048          # 512 KB of "music", stable across runs


def _synchsafe_bytes(n: int) -> bytes:
    return bytes(((n >> 21) & 0x7f, (n >> 14) & 0x7f, (n >> 7) & 0x7f, n & 0x7f))


def _mp3(audio: bytes = AUDIO, front: int = 0, id3v1: bytes = b"") -> bytes:
    """A file shaped like an MP3: [ID3v2 tag] audio [ID3v1 block]."""
    head = b"ID3\x04\x00\x00" + _synchsafe_bytes(front) + b"T" * front if front else b""
    return head + audio + id3v1


def _v1(text: bytes) -> bytes:
    return b"TAG" + text.ljust(125, b"\x00")


class TagOffsetsTest(unittest.TestCase):
    """What counts as tag, from the two byte windows the fingerprint already reads."""

    def test_an_untagged_file_is_all_audio(self):
        self.assertEqual(tag_offsets(AUDIO[:64], AUDIO[-64:]), (0, 0))

    def test_the_id3v2_size_is_read_synchsafe(self):
        blob = _mp3(front=300)
        self.assertEqual(tag_offsets(blob[:512], blob[-512:])[0], 310)

    def test_a_trailing_id3v1_block_is_128_bytes(self):
        blob = _mp3(id3v1=_v1(b"Tusch"))
        self.assertEqual(tag_offsets(blob[:512], blob[-512:])[1], 128)

    def test_an_ape_tag_is_measured_from_its_footer(self):
        ape = (b"APETAGEX" + (2000).to_bytes(4, "little") + (64).to_bytes(4, "little")
               + (1).to_bytes(4, "little") + (0).to_bytes(4, "little") + b"\x00" * 8)
        self.assertEqual(tag_offsets(b"", b"x" * 100 + ape)[1], 64)


class AudioFingerprintTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_retag_f_"))

    def _write(self, name: str, blob: bytes) -> Path:
        p = self.dir / name
        p.write_bytes(blob)
        return p

    def test_the_content_fingerprint_is_the_one_the_database_already_holds(self):
        """Changing how it is computed would orphan every cached row at once."""
        blob = AUDIO * 3
        p = self._write("plain.mp3", blob)
        h = hashlib.sha1()
        h.update(str(len(blob)).encode())
        h.update(blob[:FP_SAMPLE])
        h.update(blob[-FP_SAMPLE:])
        self.assertEqual(fingerprints(p)[0],
                         f"{len(blob)}_{h.hexdigest()[:20]}")

    def test_a_retag_changes_the_content_key_but_not_the_audio_one(self):
        before = self._write("a.mp3", _mp3(front=120, id3v1=_v1(b"Old Title")))
        after = self._write("b.mp3", _mp3(front=4096, id3v1=_v1(b"New Title")))
        fp_before, afp_before = fingerprints(before)
        fp_after, afp_after = fingerprints(after)
        self.assertNotEqual(fp_before, fp_after)
        self.assertEqual(afp_before, afp_after)

    def test_a_cover_art_tag_larger_than_the_head_sample_still_matches(self):
        """The audio window then lies past the buffer — it gets re-read."""
        plain = self._write("plain2.mp3", _mp3())
        arty = self._write("arty.mp3", _mp3(front=FP_SAMPLE + 4096))
        self.assertEqual(fingerprints(plain)[1], fingerprints(arty)[1])

    def test_a_short_jingle_sees_its_trailing_tag_too(self):
        """Under 512 KB nothing is read from the end for the content hash."""
        audio = bytes(range(256)) * 40      # 10 KB, a cartwall Tusch
        bare = self._write("t1.mp3", _mp3(audio))
        tagged = self._write("t2.mp3", _mp3(audio, front=64, id3v1=_v1(b"Tusch")))
        self.assertEqual(fingerprints(bare)[1], fingerprints(tagged)[1])

    def test_a_short_file_s_tag_edit_in_place_changes_its_content_key(self):
        """Between 256 and 512 KB only the head was hashed: an ID3v1 edit that
        keeps the size kept the key, and the scan cache its stale tags
        (BUG_REVIEW B6.3)."""
        audio = AUDIO[:300 * 1024]
        old = self._write("j1.mp3", _mp3(audio, id3v1=_v1(b"Old comment")))
        new = self._write("j2.mp3", _mp3(audio, id3v1=_v1(b"New comment")))
        self.assertNotEqual(fingerprints(old)[0], fingerprints(new)[0])
        self.assertEqual(fingerprints(old)[1], fingerprints(new)[1])

    def test_a_file_within_the_head_sample_keeps_the_key_it_has(self):
        blob = AUDIO[:100 * 1024]
        p = self._write("small.mp3", blob)
        h = hashlib.sha1()
        h.update(str(len(blob)).encode())
        h.update(blob)
        self.assertEqual(fingerprints(p)[0], f"{len(blob)}_{h.hexdigest()[:20]}")

    def test_different_music_gets_a_different_audio_fingerprint(self):
        one = self._write("one.mp3", _mp3(AUDIO, front=64))
        two = self._write("two.mp3", _mp3(AUDIO[::-1], front=64))
        self.assertNotEqual(fingerprints(one)[1], fingerprints(two)[1])

    def test_a_tag_size_past_the_end_of_the_file_is_not_believed(self):
        """L1: a broken ID3 header claiming more bytes than the file has left
        zero audio, so every such file got the same fingerprint — and with it
        one another's features, loudness and tag edits."""
        broken = b"ID3\x04\x00\x00" + _synchsafe_bytes(50_000_000)
        one = self._write("one.mp3", broken + AUDIO)
        two = self._write("two.mp3", broken + AUDIO[::-1])
        self.assertNotEqual(fingerprints(one)[1], fingerprints(two)[1])


def _features(bpm: float) -> AudioFeatures:
    return AudioFeatures(bpm=bpm, mfcc=[0.5] * AUDIO_FEAT_DIM, centroid=1.0, rms=0.25,
                         mfcc_mean=[0.1] * 20, mfcc_cov=[0.2] * 400)


class ReattachTest(unittest.TestCase):
    """The whole point: re-tag the file on disk, keep what was measured."""

    @classmethod
    def setUpClass(cls):
        cls.cache = AudioCache()

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_retag_c_"))
        # Own music per test: tracks that really share their audio share their
        # analysis, which is the whole feature — but it would leak between tests.
        self.audio = self.id().encode().ljust(64, b"-") + AUDIO
        self.track = self.dir / "song.mp3"
        self.track.write_bytes(_mp3(self.audio, front=120, id3v1=_v1(b"Old Title")))

    def _retag(self, path: Path, audio: bytes = None) -> None:
        """What mp3tag does: same music, a different tag block, new mtime."""
        path.write_bytes(_mp3(self.audio if audio is None else audio,
                              front=900, id3v1=_v1(b"New Title")))
        st = path.stat()
        os.utime(path, (st.st_atime, st.st_mtime + 60))

    def test_features_survive_a_tag_edit(self):
        self.cache.put(self.track, _features(120.0))
        self._retag(self.track)
        got = self.cache.get(self.track)
        self.assertIsNotNone(got)
        self.assertEqual(got.bpm, 120.0)

    def test_the_side_tables_come_along(self):
        self.cache.put(self.track, _features(96.0))
        self.cache.put_lufs(self.track, -14.5)
        self.cache.put_noise_floor(self.track, -61.0)
        self._retag(self.track)
        self.assertAlmostEqual(self.cache.get_lufs(self.track), -14.5)
        self.assertAlmostEqual(self.cache.get_noise_floor(self.track), -61.0)

    def test_an_open_embedding_store_sees_the_vector_under_the_new_key(self):
        """The rows were copied, but the store's in-memory mirror kept only the
        old key, so the track counted as not indexed and was embedded again."""
        store = EmbeddingStore(self.cache)
        old_fp = self.cache.fingerprint(self.track)
        store.put(old_fp, "chroma", [1.0, 2.0, 3.0])
        self.assertTrue(store.has(old_fp, "chroma"))     # the mirror is loaded
        self._retag(self.track)
        new_fp = self.cache.fingerprint(self.track)
        self.assertNotEqual(new_fp, old_fp)
        self.assertTrue(store.has(new_fp, "chroma"))
        self.assertEqual(list(store.get_by_fp(new_fp, "chroma")), [1.0, 2.0, 3.0])

    def test_an_open_store_s_key_set_sees_the_new_key_too(self):
        store = EmbeddingStore(self.cache)
        old_fp = self.cache.fingerprint(self.track)
        store.put(old_fp, "mert", [0.5])
        store.save()
        keys_only = EmbeddingStore(self.cache)
        self.assertIn(old_fp, keys_only.fps("mert"))     # keys read, no mirror
        self._retag(self.track)
        new_fp = self.cache.fingerprint(self.track)
        self.assertIn(new_fp, keys_only.fps("mert"))

    def test_a_replaced_file_does_not_inherit_the_old_analysis(self):
        """Different music at the same path — attaching would be a wrong BPM."""
        self.cache.put(self.track, _features(120.0))
        self._retag(self.track, audio=self.audio[::-1])
        self.assertIsNone(self.cache.get(self.track))

    def test_a_file_hashed_before_the_table_existed_can_still_be_protected(self):
        """`ensure_audio_fp` is the one pass an old library needs."""
        self.cache.put(self.track, _features(60.0))
        fp = self.cache.fingerprint(self.track)
        db().execute("DELETE FROM audio_fps WHERE fp = ?", (fp,))
        self.cache.afp.pop(fp, None)

        self.assertTrue(self.cache.ensure_audio_fp(self.track))
        self.assertFalse(self.cache.ensure_audio_fp(self.track))   # already on record
        self._retag(self.track)
        self.assertEqual(self.cache.get(self.track).bpm, 60.0)

    def test_what_is_already_on_record_can_be_asked_for_in_one_query(self):
        """So the backfill pass skips those files without reading them."""
        fp = self.cache.fingerprint(self.track)
        self.assertIn(fp, self.cache.audio_fp_keys())

    def test_a_fingerprint_taken_meanwhile_on_another_thread_breaks_nothing(self):
        """Playback hashes files on its own thread. Walking `afp` for every new
        file (O(n) each) raised "dictionary changed size during iteration"
        when that thread wrote to it, and only OSError was caught."""
        class Written(dict):
            def items(self):
                raise RuntimeError("dictionary changed size during iteration")
        cache = AudioCache()
        cache.afp = Written()
        cache.put(self.track, _features(90.0))
        self._retag(self.track)
        self.assertEqual(cache.get(self.track).bpm, 90.0)

    def test_nothing_to_re_attach_is_not_an_error(self):
        fresh = self.dir / "never-seen.mp3"
        fresh.write_bytes(_mp3(self.audio[100:], front=64))
        self.assertIsNone(self.cache.get(fresh))


class UserRowsFollowTheFileTest(unittest.TestCase):
    """The user's own rows (tag edits, hand-set PD marks, kid flags) belong to
    the file: they come from the key it had just before, and from there only."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_retag_u_"))
        use_scratch_db(self, self.dir / "scratch.db")
        self.cache = AudioCache()
        self.track = self.dir / "song.mp3"
        self.stamp = 1_700_000_000
        self._tag(b"v1")

    def _tag(self, text: bytes, path: Path | None = None) -> str | None:
        """Write the file with these tags; its new content fingerprint."""
        path = path or self.track
        path.write_bytes(_mp3(front=100, id3v1=_v1(text)))
        self.stamp += 60
        os.utime(path, (self.stamp, self.stamp))
        return self.cache.fingerprint(path)

    def _set_all(self, fp, title="X", mark=10.0):
        tag_edits.save(fp, {"title": title})
        lyrics_store.set_kid_override(fp, True)
        self.cache.put_pd_highlights(self.track, [mark, None, None], manual=True)

    # ===== Acceptance criteria =====

    def test_what_the_user_removed_stays_removed_after_the_next_retag(self):
        """MA1: the row under the key before the last one was copied back."""
        self._set_all(self.cache.fingerprint(self.track))
        fp = self._tag(b"v2")
        self.assertEqual(tag_edits.load(fp), {"title": "X"})
        tag_edits.save(fp, {"title": None})
        lyrics_store.set_kid_override(fp, None)
        self.cache.clear_pd_highlights(self.track)

        fp = self._tag(b"v3")
        self.assertEqual(tag_edits.load(fp), {})
        self.assertIsNone(lyrics_store.kid_override(fp))
        self.assertIsNone(self.cache.get_pd_highlights(self.track))
        self.assertFalse(self.cache.is_pd_manual(self.track))

    def test_the_latest_value_is_the_one_that_follows(self):
        self._set_all(self.cache.fingerprint(self.track))
        self._set_all(self._tag(b"v2"), title="Y", mark=20.0)
        fp = self._tag(b"v3")
        self.assertEqual(tag_edits.load(fp), {"title": "Y"})
        self.assertEqual(self.cache.get_pd_highlights(self.track), [20.0, None, None])

    def test_tags_put_back_as_they_were_keep_the_latest_value(self):
        self._set_all(self.cache.fingerprint(self.track))
        self._set_all(self._tag(b"v2"), title="Y", mark=20.0)
        fp = self._tag(b"v1")
        self.assertEqual(tag_edits.load(fp), {"title": "Y"})
        self.assertEqual(self.cache.get_pd_highlights(self.track), [20.0, None, None])

    def test_they_follow_onto_a_key_that_is_analysed_already(self):
        """MA2: the analysis of the re-tagged file was merged from the other PC."""
        other = self.dir / "elsewhere.mp3"
        other.write_bytes(_mp3(front=100, id3v1=_v1(b"v2")))
        merged = fingerprints(other)[0]
        db().execute("INSERT INTO features (fp, bpm, centroid, rms, mfcc) VALUES (?,1,1,1,?)",
                     (merged, b"\x00" * 4))
        self.cache = AudioCache()
        self._set_all(self.cache.fingerprint(self.track))
        fp = self._tag(b"v2")
        self.assertEqual(fp, merged)
        self.assertEqual(tag_edits.load(fp), {"title": "X"})
        self.assertTrue(lyrics_store.kid_override(fp))
        self.assertTrue(self.cache.is_pd_manual(self.track))

    # ===== Core behavior =====

    def test_a_file_put_back_with_its_old_date_keeps_the_latest_value(self):
        """The old (path, date) is known from this session, so nothing was hashed."""
        before = self.stamp
        self._set_all(self.cache.fingerprint(self.track))
        self._set_all(self._tag(b"v2"), title="Y", mark=20.0)
        self.stamp = before - 60
        fp = self._tag(b"v1")
        self.assertEqual(tag_edits.load(fp), {"title": "Y"})

    def test_a_copy_still_tagged_the_old_way_keeps_its_own(self):
        copy = self.dir / "copy.mp3"
        old = self._tag(b"v1", copy)
        self._set_all(old)
        new = self._tag(b"v2")
        self.assertEqual(tag_edits.load(new), {"title": "X"})
        tag_edits.save(new, {"title": None})
        self.assertEqual(tag_edits.load(old), {"title": "X"})
        self.assertEqual(self.cache.get_pd_highlights(copy), [10.0, None, None])
        self.assertEqual(tag_edits.load(self._tag(b"v3")), {})

    def test_a_new_copy_with_other_tags_gets_them_too(self):
        self._set_all(self.cache.fingerprint(self.track))
        fp = self._tag(b"other", self.dir / "new copy.mp3")
        self.assertEqual(tag_edits.load(fp), {"title": "X"})
        self.assertEqual(tag_edits.load(self.cache.fingerprint(self.track)), {"title": "X"})

    def test_a_byte_identical_copy_changes_nothing_for_the_file_it_copies(self):
        self._set_all(self._tag(b"other", self.dir / "twin.mp3"))
        fp = self.cache.fingerprint(self.track)
        self._tag(b"v1", self.dir / "same bytes.mp3")
        self.assertEqual(tag_edits.load(fp), {})

    def test_a_new_date_alone_changes_nothing(self):
        self._set_all(self._tag(b"other", self.dir / "twin.mp3"))
        self.assertEqual(tag_edits.load(self._tag(b"v1")), {})

    def test_a_mark_set_by_hand_replaces_a_detected_one(self):
        old = self.cache.fingerprint(self.track)
        copy = self.dir / "copy.mp3"
        self._tag(b"v2", copy)
        self.cache.put_pd_highlights(copy, [1.0, 2.0, 3.0])
        self._set_all(old)
        self._tag(b"v2")
        self.assertEqual(self.cache.get_pd_highlights(self.track), [10.0, None, None])
        self.assertTrue(self.cache.is_pd_manual(self.track))

    def test_a_backup_brings_no_removed_value_back(self):
        self._set_all(self.cache.fingerprint(self.track))
        fp = self._tag(b"v2")
        tag_edits.save(fp, {"title": None})
        backup = db_upkeep.backup_user_data()
        db_upkeep.restore_user_data(backup)
        self.assertEqual(tag_edits.load(fp), {})


class AudioFingerprintLookupTest(unittest.TestCase):
    """`AudioCache.audio_fingerprint`: what a copy on another drive is matched by."""

    def setUp(self):
        import planner.music.audio_cache as cache_module
        self.cache_module = cache_module
        self.dir = Path(tempfile.mkdtemp(prefix="dp_afp_"))
        use_scratch_db(self, self.dir / "scratch.db")

    def _file(self, name: str, data: bytes) -> Path:
        p = self.dir / name
        p.write_bytes(data)
        return p

    def test_two_drives_one_retagged_share_the_audio_fingerprint(self):
        cache = AudioCache()
        c = self._file("c.mp3", _mp3(front=120, id3v1=_v1(b"Old")))
        f = self._file("f.mp3", _mp3(front=900, id3v1=_v1(b"New")))
        self.assertNotEqual(cache.fingerprint(c), cache.fingerprint(f))
        self.assertEqual(cache.audio_fingerprint(c), cache.audio_fingerprint(f))

    def test_different_music_does_not_share_it(self):
        cache = AudioCache()
        a = self._file("a.mp3", _mp3())
        b = self._file("b.mp3", _mp3(AUDIO[::-1]))
        self.assertNotEqual(cache.audio_fingerprint(a), cache.audio_fingerprint(b))

    def test_a_later_session_reads_it_off_the_database(self):
        c = self._file("c.mp3", _mp3(front=120))
        want = AudioCache().audio_fingerprint(c)
        real = self.cache_module.fingerprints

        def no_read(_path):
            raise AssertionError("the file was read again")
        self.cache_module.fingerprints = no_read
        self.addCleanup(setattr, self.cache_module, "fingerprints", real)
        self.assertEqual(AudioCache().audio_fingerprint(c), want)

    def test_a_file_hashed_before_the_table_existed_gets_one_now(self):
        cache = AudioCache()
        c = self._file("c.mp3", _mp3(front=120))
        fp = cache.fingerprint(c)
        want = cache.afp.pop(fp)
        db().execute("DELETE FROM audio_fps WHERE fp = ?", (fp,))
        self.assertEqual(cache.audio_fingerprint(c), want)

    def test_a_missing_file_has_none(self):
        self.assertIsNone(AudioCache().audio_fingerprint(self.dir / "gone.mp3"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
