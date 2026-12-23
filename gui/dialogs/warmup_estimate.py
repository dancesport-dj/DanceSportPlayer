"""⏱ How many songs per dance a party list of N hours needs — the Eintanzen dialog's
estimate box.

The count runs the real ETDS builder many times (`estimate_warmup_counts`), which
takes up to a few seconds for a long party, so it runs on its own thread and
starts over whenever the hours or the dialog's options change.
"""
import logging

from PySide6.QtCore import QThread, QTimer, Signal
from PySide6.QtWidgets import QDoubleSpinBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from planner.generate.warmup import (
    WARMUP_BALLROOM,
    WARMUP_LATIN,
    WARMUP_MODE,
    estimate_warmup_counts,
)
from planner.terms import dance_name

log = logging.getLogger("dancesport.gui")

SECTIONS = (("Standard", WARMUP_BALLROOM), ("Latin", WARMUP_LATIN),
             ("Social", WARMUP_MODE))


def estimate_text(counts, total, hours) -> str:
    """One line for the whole list, then per section each dance with the number
    of songs to have ready (the stock, enough for 9 of 10 lists)."""
    lines = [f"⏱ {hours:g} h: about {round(total[0])} songs "
             f"(have {total[1]} ready)"]
    for name, codes in SECTIONS:
        cells = [f"{dance_name(c, c) if c in WARMUP_MODE else c} {counts[c][1]}"
                 for c in codes if c in counts]
        if cells:
            lines.append(f"{name}: " + " · ".join(cells))
    return "\n".join(lines)


class WarmupEstimator(QThread):
    """Runs one `estimate_warmup_counts` off the UI thread."""
    done = Signal(object, object)      # (counts, total)
    failed = Signal()

    def __init__(self, lengths, hours, options, parent=None):
        super().__init__(parent)
        self.lengths = lengths
        self.hours = hours
        self.options = options
        self.cancelled = False

    def cancel(self):
        self.cancelled = True

    def run(self):
        try:
            res = estimate_warmup_counts(self.lengths, self.hours,
                                         should_stop=lambda: self.cancelled,
                                         **self.options)
        except Exception:
            # The box shows "calculating…" until a signal comes.
            log.exception("⏱ Warm-up estimate failed\nhours: %s", self.hours)
            self.failed.emit()
            return
        if res is not None:
            self.done.emit(*res)


class WarmupEstimateBox(QWidget):
    """Hours spin box plus the estimate. `lengths`: known track lengths per dance
    (`warmup_lengths`); `options_cb()`: the dialog's current builder options.
    Call `refresh()` when an option changes, `stop()` before the dialog goes.

    `songsNeeded(n)` hands the list length on to the dialog's Max tracks — only
    once the hours were changed, never for the default nobody picked, and no
    longer once `length_typed()` said the operator put in one of their own."""
    songsNeeded = Signal(int)

    def __init__(self, lengths, options_cb, parent=None):
        super().__init__(parent)
        self.lengths = lengths
        self.options_cb = options_cb
        self.worker = None
        self.stale = False
        self.hours_picked = False

        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        row.addWidget(QLabel("Songs needed for:"))
        self.hours_spin = QDoubleSpinBox()
        self.hours_spin.setRange(0.5, 24)
        self.hours_spin.setSingleStep(0.5)
        self.hours_spin.setDecimals(1)
        self.hours_spin.setSuffix(" h")
        self.hours_spin.setValue(6)
        self.hours_spin.setToolTip(
            "Party play time, songs at full length with no pause.\n"
            "The count simulates the party generator with your library's\n"
            "track lengths per dance (3.5 min where none are known).")
        row.addWidget(self.hours_spin)
        row.addStretch(1)
        lyt.addLayout(row)
        self.label = QLabel("⏱ calculating…")
        self.label.setWordWrap(True)
        # The dialog's page sizes itself before the first result is in: keep room
        # for the total, three sections and a wrapped social line.
        self.label.setMinimumHeight(self.label.fontMetrics().lineSpacing() * 5 + 4)
        self.label.setToolTip(
            "Per dance: songs to have ready — enough for 9 of 10 generated lists.")
        lyt.addWidget(self.label)

        # Spinning through the hours shouldn't start a run per step.
        self.debounce = QTimer(self)
        self.debounce.setSingleShot(True)
        self.debounce.setInterval(250)
        self.debounce.timeout.connect(self._start)
        self.hours_spin.valueChanged.connect(lambda *_: self._on_hours())
        self.refresh()

    def _on_hours(self):
        self.hours_picked = True
        self.refresh()

    def length_typed(self):
        """Max tracks was changed: it stays, until the hours change again."""
        self.hours_picked = False

    def refresh(self):
        self.debounce.start()

    def _start(self):
        if self.worker is not None and self.worker.isRunning():
            # One run at a time: stop it and start over once it has let go.
            self.stale = True
            self.worker.cancel()
            return
        self.stale = False
        self.label.setText("⏱ calculating…")
        self.worker = WarmupEstimator(self.lengths, self.hours_spin.value(),
                                       self.options_cb(), self)
        self.worker.done.connect(self._show)
        self.worker.failed.connect(self._on_failed)
        self.worker.finished.connect(self._on_finished)
        self.worker.start()

    def _show(self, counts, total):
        if not self.stale:
            self.label.setText(estimate_text(counts, total, self.hours_spin.value()))
            if self.hours_picked:
                self.songsNeeded.emit(round(total[0]))
                # Setting Max tracks came back as length_typed; that was us.
                self.hours_picked = True

    def _on_failed(self):
        # The error is in the log; "calculating…" would wait forever.
        if not self.stale:
            self.label.setText("")

    def _on_finished(self):
        if self.stale:
            self._start()

    def stop(self):
        self.debounce.stop()
        self.stale = False
        if self.worker is not None and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait()
