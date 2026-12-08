#!/usr/bin/env python3
"""Picking the MERT / Chroma method counts the indexed pool without reading it.

Run:  py -m unittest tests.gui.test_embedding_pool_no_hash -v

Before ranking, the Similar-Tracks dialog counts how many pool tracks already
have an embedding, to decide whether to offer building the index. It resolved
each track through `fingerprint()` — a stat per track, and a full read and
hash of every track never fingerprinted, all on the GUI thread. The count only
gates a question; the fingerprint on record is enough.
"""

import unittest
from types import SimpleNamespace
from unittest import mock

from gui.dialogs.similar_dialog import SimilarTracksDialog
from planner.music import audio_cache
from planner.music import embeddings as ae
from tests.gui.window.test_edit_no_stat import _ScratchCache


class EmbeddingPoolCountTest(_ScratchCache):

    def test_the_indexed_count_reads_no_file(self):
        store = ae.EmbeddingStore(self.cache)
        for p in self.tracks:
            store.put(self.cache.fingerprint(p), ae.MODEL_MERT, [0.1, 0.2])
        fresh = self.dir / "fresh.mp3"
        fresh.write_bytes(b"never fingerprinted")
        pool = [SimpleNamespace(path=p) for p in (*self.tracks, fresh)]
        dlg = SimpleNamespace(
            method="mert", cache=self.cache, lib=object(),
            _emb_info=lambda m: (ae.MODEL_MERT, True, "MERT"),
            _get_store=lambda: store, _emb_pool=lambda: pool,
            _run_embedding_rank=mock.Mock())
        calls = self.stats()
        with mock.patch.object(audio_cache, "fingerprints", wraps=audio_cache.fingerprints) as hashing:
            SimilarTracksDialog._rank_embedding(dlg)
        dlg._run_embedding_rank.assert_called_once_with()
        hashing.assert_not_called()
        self.assertEqual(calls, [])

    def test_the_indexed_count_unpacks_no_vector(self):
        """P4: the count only decides whether to offer a build. Looking each
        track up by get_by_fp unpacked every blob of the model first (~5 s
        for 53k); the store's key set answers it."""
        store = ae.EmbeddingStore(self.cache)
        fps = {self.cache.fingerprint(p) for p in self.tracks}
        pool = [SimpleNamespace(path=p) for p in self.tracks]
        dlg = SimpleNamespace(
            method="mert", cache=self.cache, lib=object(),
            _emb_info=lambda m: (ae.MODEL_MERT, True, "MERT"),
            _get_store=lambda: store, _emb_pool=lambda: pool,
            _run_embedding_rank=mock.Mock())
        with (mock.patch.object(store, "fps", return_value=fps) as keys,
              mock.patch.object(store, "_load_model") as unpack):
            SimilarTracksDialog._rank_embedding(dlg)
        dlg._run_embedding_rank.assert_called_once_with()
        keys.assert_called_once_with(ae.MODEL_MERT)
        unpack.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
