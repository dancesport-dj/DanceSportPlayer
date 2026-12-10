"""The ranking behind the Similar-Tracks dialog: the method picked, the
sound-alike and embedding rankers with their index and rank workers, and
ranking a dropped file.

Split off gui.dialogs.similar_dialog as a mixin of SimilarTracksDialog.
"""
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

from PySide6.QtWidgets import QCheckBox, QComboBox, QLabel, QPushButton

from gui.analysis_workers import EmbeddingIndexWorker, EmbeddingRankWorker, SimilarFromFileWorker
from gui.common import BusyDialog
from planner import i18n
from planner.models import MusicEntry
from shared import ask

if TYPE_CHECKING:
    from PySide6.QtWidgets import QDialog as DialogHost
else:
    DialogHost = object

log = logging.getLogger("dancesport.gui")


class SimilarRankingMixin(DialogHost):
    """Ranks the library against the source song, by the method picked."""

    EMBED_METHODS: tuple[str, ...]
    COMBINED: tuple[str, ...]
    all_results: list
    behavior_chk: QCheckBox | None
    cache: Any
    lib: Any
    method_combo: QComboBox | None
    reindex_btn: QPushButton | None
    same_dance: bool
    sound: dict
    status: QLabel

    if TYPE_CHECKING:
        def _limits(self) -> tuple[int, float]: ...
        def _populate(self, source: MusicEntry | None, results) -> None: ...
        def _searches_all(self) -> bool: ...

    def _recompute(self):
        """Recompute and repopulate results for the current method + mode."""
        if self.rank_worker is not None:   # its answer is for the old settings
            self.rank_worker = None
            if self.emb_busy:
                self.emb_busy.finish(); self.emb_busy = None
        if self.lib is None:
            return
        behavior = self.behavior_chk is not None and self.behavior_chk.isChecked()
        # Playlist history wins over the audio method — it ignores timbre entirely.
        if not behavior and self.method in self.EMBED_METHODS:
            self._rank_embedding()
            return
        n, min_display = self._limits()
        if behavior:
            results = self.lib.similar_by_playlists(
                self._source, n=n, same_dance=self.same_dance)
            if not results:
                self.status.setText(
                    "This track isn't in any of your old playlists yet — "
                    "nothing to learn from. Switch the toggle off for sound-alike tracks.")
            else:
                self.status.setText(
                    i18n.t("📋 Learned from your playlists — %d often played together.") % len(results))
        elif self.method == "combined":
            results = self._sound_alike()(
                self._source, n=n, same_dance=self.same_dance, min_display=min_display)
            self.status.setText(i18n.t(
                "⚖️ Combined — the mean of where each title ranks by timbre, "
                "groove and melody."))
        elif self.method == "combined_mert":
            results = self._sound_alike()(
                self._source, n=n, same_dance=self.same_dance, min_display=min_display)
            self.status.setText(i18n.t(
                "⚖️ Combined + MERT — the mean of where each title ranks by timbre, "
                "groove, melody and MERT."))
        else:
            # librosa (cosine) or gaussian_kl (Mandel-Ellis) — both vector/Gaussian
            # methods served by similar_tracks; the embedding methods returned above.
            results = self.lib.similar_tracks(
                self._source, n=n, same_dance=self.same_dance,
                min_display=min_display, method=self.method)
            self.status.setText("")
        self._populate(self._source, results)

    def _populate_ranked(self, source: MusicEntry | None, results):
        """Show `source`'s matches by the current method. The callers and the
        drop worker rank by Gaussian/KL, so the combined methods rank anew — and keeps
        their list when no view can place the title (not analysed yet)."""
        if self.method not in self.COMBINED:
            self._populate(source, results)
            return
        self._source = source
        self._recompute()
        if not self.all_results and results:
            self._set_method("gaussian_kl")
            self.status.setText("")
            self._populate(source, results)

    def _sound_alike(self):
        """Timbre, groove and — where its index is built — the chroma melody;
        under "combined_mert" MERT too, where its index is built."""
        if self.method not in self.sound:
            from planner.music import embeddings as ae
            from planner.music.similarity import SoundAlike
            store = self._get_store()

            def vectors(model):
                if store is None:
                    return None
                recorded = store.recorded
                return lambda e: recorded(e.path, model)
            mert = vectors(ae.MODEL_MERT) if self.method == "combined_mert" else None
            self.sound[self.method] = SoundAlike(
                self.lib, chroma=vectors(ae.MODEL_CHROMA), mert=mert)
        return self.sound[self.method]

    # ── Deep-embedding ranking (MERT / Chroma) ───────────────────────────────────
    def _set_method(self, key: str):
        """Set the method combo without re-triggering the change handler."""
        self.method = key
        if self.method_combo is not None:
            idx = self.method_combo.findData(key)
            if idx >= 0 and idx != self.method_combo.currentIndex():
                self.method_combo.blockSignals(True)
                self.method_combo.setCurrentIndex(idx)
                self.method_combo.blockSignals(False)
        # Rebuild-index button only applies to the embedding methods (and only when
        # the audio method is actually in use, i.e. playlist-history mode is off).
        if self.reindex_btn is not None:
            behavior = self.behavior_chk is not None and self.behavior_chk.isChecked()
            is_emb = key in self.EMBED_METHODS
            self.reindex_btn.setEnabled(is_emb and not behavior)
            if is_emb:
                _, _, name = self._emb_info(key)
                self.reindex_btn.setText(i18n.t("🧠  Rebuild %s index…") % name)
            else:
                self.reindex_btn.setText("🧠  Rebuild index…")

    def _on_reindex_clicked(self):
        """Force a (re)build of the current embedding method's index over the pool."""
        if self.method not in self.EMBED_METHODS:
            return
        from planner.music import embeddings as ae
        model, available, name = self._emb_info(self.method)
        if not available:
            ask.inform(self, i18n.t("%s not installed") % name, ae.install_hint(model))
            return
        self._build_embedding(self._emb_pool())

    def _on_method_changed(self, _idx: int):
        key = self.method_combo.currentData() if self.method_combo else "librosa"
        if key == self.method:
            return
        self._set_method(key)
        self._recompute()

    def _get_store(self):
        if self.emb_store is None and self.cache is not None:
            from planner.music import embeddings as ae
            self.emb_store = ae.EmbeddingStore(self.cache)
        return self.emb_store

    def _emb_info(self, method: str):
        """(ae_model_id, available, pretty_name) for an embedding method key."""
        from planner.music import embeddings as ae
        if method == "chroma2dftm":
            return ae.MODEL_CHROMA, ae.chroma_available(), "Chroma cover-match"
        return ae.MODEL_MERT, ae.mert_available(), "MERT"

    def _emb_pool(self):
        """Candidate entries the embedding ranks over (same dance when filter on)."""
        if self.lib is None:
            return []
        if self.same_dance and self._source is not None and self._source.dance:
            return self.lib.by_dance(self._source.dance)
        return self.lib.entries

    def _rank_embedding(self):
        from planner.music import embeddings as ae
        model, available, name = self._emb_info(self.method)
        if not available:
            ask.inform(self, i18n.t("%s not installed") % name, ae.install_hint(model))
            self._set_method("librosa"); self._recompute(); return
        store = self._get_store()
        if self.cache is None or self.lib is None or store is None:
            ask.inform(self, name,
                       "Audio cache/library not available for this search.")
            self._set_method("librosa"); self._recompute(); return
        pool = self._emb_pool()
        # Count how many of the candidate pool already have this embedding. It
        # only decides whether to offer a build, so the fingerprint on record
        # will do — no stat, and no hashing of never-seen files on the GUI thread.
        # The key set, not get_by_fp: that unpacks every vector of the model.
        indexed = store.fps(model)
        have = sum(1 for e in pool
                   if self.cache.recorded_fingerprint(e.path) in indexed)
        if have < 2:
            ans = ask.confirm(self, i18n.t("Build %s index") % name,
                i18n.t("%s vectors for these %d tracks haven't been built yet.\n\n"
                       "Building analyses each track once (slow the first time, then cached).\n"
                       "Build now?") % (name, len(pool)))
            if not ans:
                self._set_method("librosa"); self._recompute(); return
            self._build_embedding(pool); return
        self._run_embedding_rank()

    def _build_embedding(self, pool):
        model, _, name = self._emb_info(self.method)
        self.status.setText(i18n.t("Building %s index…") % name)
        self.emb_busy = BusyDialog(self, i18n.t("Building %s embedding index…") % name, cancelable=True)
        self.idx_worker = EmbeddingIndexWorker(self._get_store(), model, pool, self)
        self.idx_worker.progress.connect(
            lambda d, t, n, eta: self.emb_busy and self.emb_busy.set_progress(d, t, "🧠 " + n, eta))
        self.idx_worker.done.connect(self._on_embedding_indexed)
        self.idx_worker.cancelled.connect(self._on_embedding_index_cancelled)
        self.idx_worker.error.connect(self._on_embed_error)
        self.emb_busy.cancel_requested.connect(self.idx_worker.cancel)
        self.idx_worker.start()
        self.emb_busy.show_after(300)

    def _on_embedding_indexed(self, computed: int, errors: int, first_error: str = ""):
        _, _, name = self._emb_info(self.method)
        if self.emb_busy:
            self.emb_busy.finish(); self.emb_busy = None
        if computed == 0 and errors > 0:
            ask.error(
                self, i18n.t("%s indexing failed") % name,
                i18n.t("All %d file(s) failed to embed.\n\nFirst error:\n%s\n\n"
                       "Common causes: the neural model couldn't load, or the deps "
                       "are mismatched. See the console log for the full traceback.")
                % (errors, first_error or i18n.t("unknown")))
            self._set_method("librosa"); self._recompute()
            return
        self.status.setText(
            i18n.t("🧠 %s index ready (%d embedded, %d failed).") % (name, computed, errors)
             if errors else i18n.t("🧠 %s index ready (%d embedded).") % (name, computed))
        self._run_embedding_rank()

    def _on_embedding_index_cancelled(self, computed: int):
        _, _, name = self._emb_info(self.method)
        if self.emb_busy:
            self.emb_busy.finish(); self.emb_busy = None
        self.status.setText(i18n.t("%s indexing cancelled — showing librosa results.") % name)
        self._set_method("librosa"); self._recompute()

    def _run_embedding_rank(self):
        from planner.music import embeddings as ae
        model, _, name = self._emb_info(self.method)
        source, store = self._source, self._get_store()
        if source is None or store is None:
            return
        pool = self._emb_pool()
        if self.emb_busy:      # a rank still running: its modal must not stay behind
            self.emb_busy.finish()
        self.emb_busy = BusyDialog(self, i18n.t("Ranking by %s embedding…") % name)
        # Read here, on the GUI thread: the job runs on the worker's, where the
        # 📜 round checkbox behind _limits() may already be deleted.
        n, same_dance = self._limits()[0], self.same_dance
        worker = EmbeddingRankWorker(
            lambda: (source,
                     ae.embedding_similar(source, pool, store, model,
                                          n=n, same_dance=same_dance)),
            self)
        self.rank_worker = worker
        # Only the latest run reports; an older one finishing late would fill the
        # table under the wrong method's name.
        worker.done.connect(lambda src, res, w=worker: w is self.rank_worker
                            and self._on_embedding_ranked(src, res))
        worker.error.connect(lambda msg, w=worker: w is self.rank_worker
                             and self._on_embed_error(msg))
        worker.start()
        self.emb_busy.show_after(300)

    def _on_embedding_ranked(self, source, results):
        self.rank_worker = None
        _, _, name = self._emb_info(self.method)
        if self.emb_busy:
            self.emb_busy.finish(); self.emb_busy = None
        if not results:
            self.status.setText(
                i18n.t("No %s matches yet — try building the index over more tracks.") % name)
        else:
            self.status.setText(i18n.t("🧠 %s — %d deep-embedding matches.") % (name, len(results)))
        self._populate(source, results)

    def _on_embed_error(self, msg: str):
        self.rank_worker = None
        if self.emb_busy:
            self.emb_busy.finish(); self.emb_busy = None
        self._set_method("librosa")
        ask.error(self, "Embedding error", msg)
        self._recompute()

    # ── Chained drop ────────────────────────────────────────────────────────────
    def _on_dropped(self, path: str):
        # _emb_busy is up while an embedding index build or rank runs: those end in
        # _populate too, so a second analysis now would race them for the table.
        if self.emb_busy or (self.worker and self.worker.isRunning()):
            return
        self.status.setText(i18n.t("Analyzing %s …") % Path(path).name)
        self._busy = BusyDialog(self, i18n.t("Analyzing %s …") % Path(path).name)
        self._busy.show_after(500)
        n, min_display = self._limits() if self._searches_all() else (50, 0.5)
        self.worker = SimilarFromFileWorker(
            self.lib, self.cache, path, n=n, min_display=min_display, parent=self)
        self.worker.done.connect(self._on_worker_done)
        self.worker.error.connect(self._on_worker_error)
        self.worker.start()

    def _on_worker_done(self, source, results):
        if self._busy:
            self._busy.finish()
        # A freshly dropped external file has no playlist history → force timbre mode.
        if self.behavior_chk is not None and self.behavior_chk.isChecked():
            self.behavior_chk.blockSignals(True)
            self.behavior_chk.setChecked(False)
            self.behavior_chk.blockSignals(False)
        if not results:
            self.status.setText("No similar tracks found for that file.")
            return
        self._populate_ranked(source, results)
        self.status.setText(i18n.t("Refreshed — %d similar to %s")
                             % (len(self.all_results), source.title[:40]))

    def _on_worker_error(self, msg: str):
        if self._busy:
            self._busy.finish()
        self.status.setText("Analysis failed.")
        ask.error(self, "Analysis Error", msg)
