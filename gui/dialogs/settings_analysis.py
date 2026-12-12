"""The 🔬 Analysis tab of SettingsDialog: the light and the heavy runs,
the ffmpeg-based rows, and what their buttons start; and the 🗄 Database tab:
the backup, the data between PCs and the upkeep.

Split off gui.dialogs.settings_dialog as a mixin of SettingsDialog.
"""
import html
from collections.abc import Callable
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

import planner.config
from gui.dialogs.settings_look import DialogHost
from gui.index_gaps import mark_index_gaps, paint_index_gaps
from planner import i18n
from planner.music.analysis import HAS_LIBROSA

if TYPE_CHECKING:
    from gui.dialogs.settings_dialog import SettingsCallbacks

# The indexes a player build can build, in the order its 🧱 runs them.
PLAYER_INDEXES = (("🔗 Fingerprints: %s", "audiofp"),
                  ("📊 Loudness: %s", "loudness"),
                  ("🔇 Silences: %s", "silences"),
                  ("🐂 PD highlights: %s", "pd"),
                  ("📝 Lyrics: %s", "lyrics"))


class AnalysisTabMixin(DialogHost):
    """The 🔬 Analysis tab of SettingsDialog."""

    settings_in: dict   # the stored settings, set by SettingsDialog
    build_cb: Callable | None
    embed_cb: Callable | None
    all_cb: Callable | None
    maintenance_cb: Callable | None
    reset_cb: Callable | None
    analyze_cb: Callable | None
    loudness_cb: Callable | None
    silence_cb: Callable | None
    pd_cb: Callable | None
    lyrics_cb: Callable | None
    vocals_cb: Callable | None

    if TYPE_CHECKING:
        def _path_row(self, edit: QLineEdit) -> QHBoxLayout: ...
        def _run_and_close(self, cb) -> None: ...
        def values(self) -> dict: ...

    def _setup_analysis_tab(self, cb: SettingsCallbacks, n_unanalyzed, summ, tabs):
        """⚗ Analysis: every analyze/index action, light vs heavy."""
        # ═══ Tab 3: Analysis — every analyze/index action, light vs heavy ═══
        ana_tab = QWidget()
        alyt = QVBoxLayout(ana_tab)
        alyt.setSpacing(8)

        self._add_light_box(alyt, summ, n_unanalyzed, cb)

        self._add_heavy_box(alyt, summ, cb)

        # ── One-click: build every cache on this tab ──
        self.all_btn = QPushButton("🧱  Build ALL caches…")
        self.all_btn.setToolTip(
            "Build everything on this tab in one go for a chosen library, in turn:\n"
            "🎚 librosa → 📊 loudness → 🔇 silences → 🐂 PD highlights → 🧠 MERT →\n"
            "🎼 Chroma. Reuses anything already cached and can be cancelled\n"
            "between/within steps. Read-only; your audio files are never modified.\n"
            "Skips models that aren't installed — and 🎙 Demucs vocals, which are far\n"
            "slower than the rest and stay a deliberate choice.")
        self.all_btn.clicked.connect(self._on_all_clicked)
        self.all_btn.setEnabled(cb.all_cb is not None)
        alyt.addWidget(self.all_btn)
        self.index_stats_lbl = self._player_index_stats(summ)
        alyt.addWidget(self.index_stats_lbl)

        alyt.addStretch()
        tabs.addTab(ana_tab, "⚗ Analysis")

    def _setup_database_tab(self, cb: SettingsCallbacks, tabs):
        """🗄 Database: the daily backup, the data between PCs and the
        upkeep. Rarely touched, so they left ⚗ Analysis, which runs often."""
        db_tab = QWidget()
        dlyt = QVBoxLayout(db_tab)
        dlyt.setSpacing(8)
        self._add_backup_box(dlyt, cb)
        self._add_between_pcs_box(dlyt, cb)
        self._add_upkeep_box(dlyt, cb)
        dlyt.addStretch()
        tabs.addTab(db_tab, "🗄 Database")

    def _add_backup_box(self, dlyt, cb: SettingsCallbacks):
        """💾 Where the daily backup goes, and the way back from it."""
        box = QGroupBox("💾 Daily backup")
        blyt = QVBoxLayout(box)
        # The 🎯 PD marks, the in-app tag edits and the play log go into a dated backup at
        # every first start of a day: backups/ next to the database, or the
        # folder set here (one subfolder per PC, so a shared Dropbox folder
        # keeps every PC's own).
        blyt.addWidget(QLabel(
            "<b>Backup folder</b> — where the daily backup of your own data goes"
            " (e.g. a Dropbox folder). Empty: next to the database."))
        self.backup_edit = QLineEdit(self.settings_in.get("backup_dir", ""))
        blyt.addLayout(self._path_row(self.backup_edit))
        rrow = QHBoxLayout()
        self.backup_restore_btn = QPushButton("♻  Restore user data backup…")
        self.backup_restore_btn.setToolTip(
            "Merge a daily backup of your tag edits, hand-set Paso Doble\n"
            "highlights and play log back in. The app keeps one per day for the last 7 days.\n"
            "Everything else in the database is left as it is.")
        self.backup_restore_btn.clicked.connect(lambda: self._run_and_close(cb.backup_restore_cb))
        self.backup_restore_btn.setEnabled(cb.backup_restore_cb is not None)
        rrow.addWidget(self.backup_restore_btn)
        rrow.addStretch(1)
        blyt.addLayout(rrow)
        dlyt.addWidget(box)

    def _add_between_pcs_box(self, dlyt, cb: SettingsCallbacks):
        """🔀 The whole database to and from another PC, and the 🎯 marks alone."""
        box = QGroupBox("🔀 Between PCs")
        plyt = QVBoxLayout(box)
        xrow = QHBoxLayout()
        self.merge_db_btn = QPushButton("🔀  Merge another database…")
        self.merge_db_btn.setToolTip(
            "Bring in what another PC has (e.g. a Mac): its analysis, PD marks and\n"
            "kid flags set by hand, tag edits and play log; you tick which. Tracks\n"
            "are matched by the music itself, not the path. What this PC measured\n"
            "is kept; where both hold a different value of your own, you are asked.")
        self.merge_db_btn.clicked.connect(lambda: self._run_and_close(cb.merge_db_cb))
        self.merge_db_btn.setEnabled(cb.merge_db_cb is not None)
        xrow.addWidget(self.merge_db_btn)
        self.export_db_btn = QPushButton("📤  Export database…")
        self.export_db_btn.setToolTip(
            "Write the whole database (analysis and your own data) to one file,\n"
            "e.g. into Dropbox. On another PC, 🔀 Merge another database brings it in.")
        self.export_db_btn.clicked.connect(lambda: self._run_and_close(cb.export_db_cb))
        self.export_db_btn.setEnabled(cb.export_db_cb is not None)
        xrow.addWidget(self.export_db_btn)
        xrow.addStretch(1)
        plyt.addLayout(xrow)
        # 🎯 hand-set highlights are the one thing here no detection gets back —
        # carried to another PC as a file.
        mrow = QHBoxLayout()
        self.pd_export_btn = QPushButton("📤  Export manual PD marks…")
        self.pd_export_btn.setToolTip(
            "Save the Paso Doble highlights you set by hand (🎯) to a file,\n"
            "to take them to another PC. Detected highlights are not included —\n"
            "🐂 finds those again by itself.")
        self.pd_export_btn.clicked.connect(lambda: self._run_and_close(cb.pd_export_cb))
        self.pd_export_btn.setEnabled(cb.pd_export_cb is not None)
        mrow.addWidget(self.pd_export_btn)
        self.pd_import_btn = QPushButton("📥  Import manual PD marks…")
        self.pd_import_btn.setToolTip(
            "Load hand-set Paso Doble highlights exported on another PC.\n"
            "They are matched by the music itself, not by the file path, and\n"
            "replace what this PC has for those tracks.")
        self.pd_import_btn.clicked.connect(lambda: self._run_and_close(cb.pd_import_cb))
        self.pd_import_btn.setEnabled(cb.pd_import_cb is not None)
        mrow.addWidget(self.pd_import_btn)
        mrow.addStretch(1)
        plyt.addLayout(mrow)
        dlyt.addWidget(box)

    def _add_upkeep_box(self, dlyt, cb: SettingsCallbacks):
        """🧹 Clean up and 🗑 reset: the database itself."""
        box = QGroupBox("🧹 Upkeep")
        urow = QHBoxLayout(box)
        self.maint_btn = QPushButton("🧹  Clean up database…")
        self.maint_btn.setToolTip(
            "Remove cached rows for music files that no longer exist (features,\n"
            "embeddings, loudness, …) and compact the database file (VACUUM).\n"
            "Slow on a big library; refuses to run when the music drive looks\n"
            "unmounted so cached analysis can't be wiped by accident.")
        self.maint_btn.clicked.connect(self._on_maintenance_clicked)
        self.maint_btn.setEnabled(cb.maintenance_cb is not None)
        urow.addWidget(self.maint_btn)

        self.reset_btn = QPushButton("🗑  Reset database…")
        self.reset_btn.setToolTip(
            "Empty chosen parts of the database: the tags read from the files,\n"
            "the audio analysis, your own data. A dialog asks which; your own\n"
            "data is backed up first, and the app restarts afterwards.")
        self.reset_btn.clicked.connect(self._on_reset_clicked)
        self.reset_btn.setEnabled(self.reset_cb is not None)
        urow.addWidget(self.reset_btn)

        urow.addStretch(1)
        dlyt.addWidget(box)

    def _add_light_box(self, alyt, summ, n_unanalyzed, cb: SettingsCallbacks):
        """⚡ The light analyses: librosa where the build has it, and ffmpeg."""
        from planner.music import embeddings as ae
        # ── Light: librosa/ffmpeg only, available in the LITE build/exe ──
        # A player build ships no librosa at all, so the three librosa entries
        # below are hidden rather than shown disabled — nothing in that .exe
        # can ever enable them. The ffmpeg trio (loudness / PD / silences) is
        # exactly what a venue prepares with and stays.
        no_librosa = planner.config.player_build()
        light_box = QGroupBox(
            "⚡ Light — ffmpeg, works in every install (player build)" if no_librosa
            else "⚡ Light — librosa/ffmpeg, works in every install (lite build)")
        llyt = QVBoxLayout(light_box)

        atxt = (i18n.t("🔬  Analyze audio (timbre) — %d files to do")
                % n_unanalyzed if n_unanalyzed
                else i18n.t("🔬  Re-analyze audio (timbre)  ✓ all cached"))
        self.analyze_btn = QPushButton(atxt)
        self.analyze_btn.setToolTip(
            "Run librosa on the favorites library's MP3 files not yet cached.\n"
            "Required for timbral similarity scoring; when everything is cached\n"
            "a click offers a full re-analysis (e.g. after a tempo-method change).")
        self.analyze_btn.clicked.connect(self._on_analyze_clicked)
        self.analyze_btn.setEnabled(cb.analyze_cb is not None and HAS_LIBROSA)
        llyt.addWidget(self.analyze_btn)
        self.analyze_btn.setVisible(not no_librosa)

        self.build_btn = QPushButton("🌐  Build / refresh librosa audio index (whole repo)…")
        self.build_btn.setToolTip(
            "Scan the whole repository and analyze any files not yet cached, using the\n"
            "fast librosa timbre+rhythm features (the default similarity method).\n"
            "Read-only; runs in the background and can be left to finish.")
        self.build_btn.clicked.connect(self._on_build_clicked)
        self.build_btn.setEnabled(cb.build_cb is not None and HAS_LIBROSA)
        if not HAS_LIBROSA:
            self.build_btn.setText("🌐  Build librosa index (needs librosa)")
        llyt.addWidget(self.build_btn)
        self.build_btn.setVisible(not no_librosa)
        lib_lbl = self._index_label("🎚️  librosa indexed", summ.get("librosa"))
        llyt.addWidget(lib_lbl)
        lib_lbl.setVisible(not no_librosa)

        self.chroma_btn = QPushButton("🎼  Build chroma cover / remix index…")
        self.chroma_btn.setToolTip(
            "Chroma vectors match melody/harmony instead of sound, so the\n"
            "Similar-Tracks window can find remixes & covers of the same tune.\n"
            "librosa-only; reuses anything already cached.")
        self.chroma_btn.clicked.connect(
            lambda: self._on_embed_model_clicked(ae.MODEL_CHROMA))
        self.chroma_btn.setEnabled(cb.embed_cb is not None and ae.chroma_available())
        llyt.addWidget(self.chroma_btn)
        self.chroma_btn.setVisible(not no_librosa)
        chroma_lbl = self._index_label("🎼  Chroma indexed", summ.get("chroma"))
        llyt.addWidget(chroma_lbl)
        chroma_lbl.setVisible(not no_librosa)

        self._add_ffmpeg_rows(llyt, summ, cb)
        alyt.addWidget(light_box)

    def _add_ffmpeg_rows(self, llyt, summ, cb: SettingsCallbacks):
        """📊 The ffmpeg trio and 📝 the lyrics, with their coverage."""
        lrow = QHBoxLayout()
        self.loudness_btn = QPushButton("📊  Analyze loudness (R128)…")
        self.loudness_btn.setToolTip(
            "Measure the EBU R128 loudness of every track of the music\n"
            "library (via ffmpeg; already-measured tracks are skipped,\n"
            "results are cached). Enables 🔊 Equalize volume in Playing mode.")
        self.loudness_btn.clicked.connect(self._on_loudness_clicked)
        self.loudness_btn.setEnabled(cb.loudness_cb is not None)
        lrow.addWidget(self.loudness_btn)
        self.pd_btn = QPushButton("🐂  Analyze PD highlights…")
        self.pd_btn.setToolTip(
            "Detect the highlights of every Paso Doble in the music library\n"
            "and store them in the local database, so the highlight stop is\n"
            "armed instantly on playback (already-analyzed tracks are skipped).")
        self.pd_btn.clicked.connect(self._on_pd_clicked)
        self.pd_btn.setEnabled(cb.pd_cb is not None)
        lrow.addWidget(self.pd_btn)
        self.silence_btn = QPushButton("🔇  Probe silences…")
        self.silence_btn.setToolTip(
            "Find the silent stretches of every track of the music library\n"
            "(via ffmpeg; already-probed tracks are skipped, results are\n"
            "cached). Playback probes each new title itself — doing it up\n"
            "front keeps that decode off the disk during a tournament.")
        self.silence_btn.clicked.connect(self._on_silence_clicked)
        self.silence_btn.setEnabled(cb.silence_cb is not None)
        lrow.addWidget(self.silence_btn)
        llyt.addLayout(lrow)
        yrow = QHBoxLayout()
        self.lyrics_btn = QPushButton("📝  Analyze lyrics…")
        self.lyrics_btn.setToolTip(
            "Transcribe the lyrics of every track of the music library on this\n"
            "computer (Whisper; already-transcribed tracks are skipped). Slow:\n"
            "about 40 s per track. Can be cancelled, results so far are kept.\n"
            "Feeds the lyrics search and the kid flag of 🤖 Ask AI.")
        self.lyrics_btn.clicked.connect(self._on_lyrics_clicked)
        self.lyrics_btn.setEnabled(cb.lyrics_cb is not None)
        yrow.addWidget(self.lyrics_btn)
        yrow.addStretch(1)
        llyt.addLayout(yrow)
        # …and what each of the three has actually done so far. Without these the
        # tab showed a coverage line for every librosa/AI index and none at all
        # for the ffmpeg ones, so "is my loudness done?" had no answer here.
        # The player build counts them in one table beside 🧱 instead.
        player = planner.config.player_build()
        for prefix, key in (("📊  Loudness measured", "loudness"),
                            ("🐂  PD highlights detected", "pd"),
                            ("🔇  Silences probed", "silences"),
                            ("📝  Lyrics transcribed", "lyrics")):
            lbl = self._index_label(prefix, summ.get(key))
            llyt.addWidget(lbl)
            lbl.setVisible(not player)

    def _add_heavy_box(self, alyt, summ, cb: SettingsCallbacks):
        """🐘 The AI analyses, where the build or a dev install has them."""
        from planner.music import embeddings as ae
        from planner.music.vocals import demucs_available
        # ── Heavy: torch AI stack, needs the FULL build / optional installs ──
        # In a frozen .exe (planner.build_flavor() != "dev") a missing backend
        # can't be pip-installed, so its controls are hidden entirely; a dev
        # install keeps them visible with the "– not installed" hint instead.
        dev = planner.config.build_flavor() == "dev"
        have_mert = ae.mert_available()
        have_demucs = demucs_available()
        self.embed_combo = None
        self.embed_btn = None
        self.vocals_btn = None
        if dev or have_mert or have_demucs:
            heavy_box = QGroupBox("🐘 Heavy — AI models, needs the FULL build (or the "
                                  "requirements-full.txt extras)")
            hlyt = QVBoxLayout(heavy_box)

            if dev or have_mert:
                erow = QHBoxLayout()
                self.embed_combo = QComboBox()
                if dev or have_mert:
                    mert = i18n.t("🧠  MERT 'sounds-alike' index")
                    if not have_mert:
                        mert += i18n.t("  – not installed")
                    self.embed_combo.addItem(mert, ae.MODEL_MERT)
                erow.addWidget(self.embed_combo, 1)
                self.embed_btn = QPushButton("Build / refresh…")
                self.embed_btn.setToolTip(
                    "Compute the selected similarity index over the library (global repo\n"
                    "when global search is on, else the favorites library). Reuses anything\n"
                    "already cached; only missing vectors are added.")
                self.embed_btn.clicked.connect(self._on_embed_clicked)
                self.embed_btn.setEnabled(cb.embed_cb is not None)
                erow.addWidget(self.embed_btn)
                hlyt.addLayout(erow)
                if dev or have_mert:
                    hlyt.addWidget(self._index_label("🧠  MERT indexed", summ.get("mert")))

            if dev or have_demucs:
                vtxt = i18n.t("🎙️  Analyze vocals (Demucs)…")
                if not have_demucs:
                    vtxt += i18n.t("  – not installed")
                self.vocals_btn = QPushButton(vtxt)
                self.vocals_btn.setToolTip(
                    "Measure each track's vocal share by actually separating the vocals\n"
                    "from the music (Demucs source separation) — far more reliable than\n"
                    "the tag/filename heuristics for the Vocal/Instrumental filter.\n"
                    "~7 s per track, cached; already-measured tracks are skipped.")
                self.vocals_btn.clicked.connect(self._on_vocals_clicked)
                self.vocals_btn.setEnabled(cb.vocals_cb is not None)
                hlyt.addWidget(self.vocals_btn)
            alyt.addWidget(heavy_box)

    @staticmethod
    def _player_index_stats(summ) -> QLabel:
        """📊 What a player build can build and how far it got, as a table.

        Only the player build shows it: it ships no librosa, MERT or Chroma,
        so its 🧱 builds the fingerprints and the ffmpeg caches, and the
        lyrics on request. Marcel, 2026-12-12: "a smaller statistic is enough".
        """
        lines = [i18n.t("— Indexes (analyzed / total) —")]
        lines += [i18n.t(caption) % (summ.get(key) or "—")
                  for caption, key in PLAYER_INDEXES]
        lbl = QLabel(mark_index_gaps("\n".join(lines)))
        lbl.setWordWrap(True)
        lbl.setStyleSheet("color:#777; font-size:11px; margin-left:2px;")
        lbl.setVisible(planner.config.player_build())
        return lbl

    @staticmethod
    def _index_label(prefix: str, coverage) -> QLabel:
        """Small grey caption stating which library is indexed for this model.

        A short count is amber, as in the planner panel's table (Marcel,
        2026-12-12: "in the full build i dont have the orange markins").
        """
        text = paint_index_gaps(coverage if coverage else "—")
        lbl = QLabel(f"{html.escape(i18n.t(prefix))}:  {text}")
        lbl.setTextFormat(Qt.TextFormat.RichText)
        lbl.setWordWrap(True)
        lbl.setStyleSheet("color:#777; font-size:11px; margin-left:2px;")
        return lbl

    def _on_build_clicked(self):
        if self.build_cb:
            # Close the (modal) dialog first so the build's progress prompts aren't
            # blocked, then kick off the background scan/analyze with current values.
            vals = self.values()
            self.accept()
            self.build_cb(vals)

    def _on_embed_clicked(self):
        if self.embed_cb and self.embed_combo is not None:
            vals = self.values()
            model = self.embed_combo.currentData()
            self.accept()
            self.embed_cb(vals, model)

    def _on_all_clicked(self):
        if self.all_cb:
            vals = self.values()
            self.accept()
            self.all_cb(vals)

    def _on_maintenance_clicked(self):
        # These ask again before they start: the dialog runs them while
        # it is open, and closes - keeping its edits - only once the job
        # runs. A "No" there leaves Settings open as it was.
        if self.maintenance_cb and self.maintenance_cb():
            self.accept()

    def _on_reset_clicked(self):
        if self.reset_cb and self.reset_cb():
            self.accept()

    def _on_embed_model_clicked(self, model: str):
        if self.embed_cb:
            vals = self.values()
            self.accept()
            self.embed_cb(vals, model)

    def _on_analyze_clicked(self):
        if self.analyze_cb and self.analyze_cb():
            self.accept()

    def _on_loudness_clicked(self):
        if self.loudness_cb and self.loudness_cb():
            self.accept()

    def _on_silence_clicked(self):
        if self.silence_cb and self.silence_cb():
            self.accept()

    def _on_pd_clicked(self):
        if self.pd_cb and self.pd_cb():
            self.accept()

    def _on_lyrics_clicked(self):
        if self.lyrics_cb and self.lyrics_cb():
            self.accept()

    def _on_vocals_clicked(self):
        if self.vocals_cb and self.vocals_cb():
            self.accept()
