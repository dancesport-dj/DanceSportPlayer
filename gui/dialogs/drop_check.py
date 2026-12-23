#!/usr/bin/env python3
"""The drop-and-check panel: the second tab of the Check-music, Fix-paths and
Check-duplicates dialogs. Drop .m3u playlists or audio files in, curate the list, and see the
check's results below, with a progress bar and a Cancel for long passes."""

import logging
import time
from pathlib import Path

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from gui.drop_widgets import DroppedFilesList, MultiFileDropZone
from planner import i18n
from shared.plain_text import plain_label

log = logging.getLogger("dancesport.gui.drop_check")


class _DropCheckCancelled(Exception):
    """Raised from FileDropCheckPanel's progress tick when Cancel was pressed."""


class FileDropCheckPanel(QWidget):
    """Reusable 'drag .m3u playlists / audio files in and check them' panel: the drop
    zone, a curatable list of the files added so far (➕ add / ➖ remove / 🗑 clear),
    a progress bar and a results area. Used as the second tab of the Check-music,
    Fix-paths and Check-duplicates dialogs.

    `run_fn(paths, progress_cb)` renders the results for the current files; it returns
    either a `QWidget` or a `(QWidget, summary_dict)` tuple. `summary_dict` is re-emitted
    via `resultsReady` so a host dialog can drive its own bottom summary / action button.
    When `action_label`/`action_fn` are given, an in-panel action button runs
    `action_fn(paths)` and then re-runs the check so the results update.

    The check pumps events on every `progress_cb` tick, so a click can land mid-run:
    the action button is off until the pass ends, and `checkStarted` tells a host to
    do the same with an action button of its own (`resultsReady` follows). A pass
    with many tracks, or one running past 250 ms, shows a Cancel next to the bar;
    it stops the pass at the next tick."""
    resultsReady = Signal(dict)
    checkStarted = Signal()

    def __init__(self, info_html: str, run_fn, action_label: str = "",
                 action_fn=None, parent=None):
        super().__init__(parent)
        self.run_fn = run_fn
        self.action_fn = action_fn
        self._busy = False
        self.dirty = False
        self.cancelled = False
        self.started = 0.0

        lyt = QVBoxLayout(self)
        info = QLabel(info_html)
        info.setWordWrap(True)
        lyt.addWidget(info)

        self.zone = MultiFileDropZone()
        self.zone.filesDropped.connect(lambda ps: self.files.add_paths(ps))
        lyt.addWidget(self.zone)

        self.files = DroppedFilesList()
        self.files.changed.connect(self._refresh)
        lyt.addWidget(self.files)

        self.action_btn = None
        if action_label and action_fn is not None:
            bar = QHBoxLayout()
            bar.addStretch(1)
            self.action_btn = QPushButton(action_label)
            self.action_btn.setEnabled(False)
            self.action_btn.clicked.connect(self._on_action)
            bar.addWidget(self.action_btn)
            lyt.addLayout(bar)

        self.pbar = QProgressBar()
        self.pbar.setVisible(False)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self.on_cancel)
        pbar_row = QHBoxLayout()
        pbar_row.addWidget(self.pbar, stretch=1)
        pbar_row.addWidget(self.cancel_btn)
        lyt.addLayout(pbar_row)

        self.results = QScrollArea()
        self.results.setWidgetResizable(True)
        lyt.addWidget(self.results, stretch=1)
        self._refresh()

    def _on_action(self):
        if self.action_fn is not None:
            paths = self.paths()
            if paths:
                self.action_fn(paths)
                self._refresh()

    def on_cancel(self):
        self.cancelled = True

    def busy(self) -> bool:
        """Is a check running (pumping events from its progress ticks)?"""
        return self._busy

    def cancel(self):
        """Stop the running check at its next tick, as Cancel does."""
        self.on_cancel()

    def _progress(self, done: int, total: int):
        # A short load finishes instantly — no bar flicker — unless its tracks are
        # slow (🔇 noise probes take seconds each).
        if total > 12 or time.monotonic() - self.started >= 0.25:
            self.pbar.setVisible(True)
            self.cancel_btn.setVisible(True)
            self.pbar.setRange(0, total)
            self.pbar.setValue(done)
        QApplication.processEvents()
        if self.cancelled:
            raise _DropCheckCancelled()

    def paths(self) -> list[Path]:
        """The files currently dropped into the panel."""
        return [Path(p) for p in self.files.paths()]

    def refresh(self):
        """Re-run the check (e.g. after a host-driven action rewrote files)."""
        self._refresh()

    def _refresh(self):
        # processEvents() during the check can deliver another drop, re-entering here;
        # defer it so the running pass finishes first.
        if self._busy:
            self.dirty = True
            return
        self._busy = True
        self.cancelled = False
        self.started = time.monotonic()
        self.checkStarted.emit()
        summary: dict = {}
        n = 0
        if self.action_btn is not None:
            self.action_btn.setEnabled(False)
        try:
            paths = self.paths()
            n = len(paths)
            try:
                out = (self.run_fn(paths, self._progress)
                       if n else QLabel("Drop playlists above to check them."))
            except _DropCheckCancelled:
                self.dirty = False   # a file dropped meanwhile is cancelled with it
                out = QLabel("Check cancelled — drop or ➕ add files to run it again.")
            except Exception as exc:
                # Not left to the Qt slot: the results below would stay those of
                # the previous pass, and the host would never hear it ended.
                log.exception("🔎 The drop check failed\n"
                              "files: %s\n"
                              "error: %s", n, exc)
                out = plain_label(i18n.t("Check failed — %s") % exc)
                out.setWordWrap(True)
            widget, summary = out if isinstance(out, tuple) else (out, {})
            summary.setdefault("files", n)
            self.results.setWidget(widget)
        finally:
            self._busy = False
            self.pbar.setVisible(False)
            self.cancel_btn.setVisible(False)
            if self.action_btn is not None:
                self.action_btn.setEnabled(n > 0)
        self.resultsReady.emit(summary)
        if self.dirty:
            self.dirty = False
            QTimer.singleShot(0, self._refresh)
