"""One track's tempo from three sources: the Music Speed dialog.

Split off gui.dialogs (the package's __init__).
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QGridLayout, QLabel, QVBoxLayout

from planner import i18n
from planner.terms import dance_name
from shared.plain_text import plain_label
from shared.widgets import app_icon, hsep


# ─────────────────────────────────────────────────────────────────────────────
# Music Speed Dialog (one track's tempo from three sources)
# ─────────────────────────────────────────────────────────────────────────────
class MusicSpeedDialog(QDialog):
    """Shows ONE track's tempo from three independent sources side by side:
    the file NAME (takt T##, bars/min), the MP3 BPM tag (ID3 TBPM, beats/min),
    and the tempo librosa MEASURED (beats/min) — so a mislabeled file stands out.
    All values are also converted to a comparable takt where the dance meter is known."""

    METERS = {3: "3/4", 2: "2/4", 4: "4/4"}

    def __init__(self, title, dance, bpb, file_takt, tag_bpm, measured,
                 tempo_ratios=(1.0,), parent=None):
        super().__init__(parent)
        self.setWindowTitle("🎵 Music speed")
        self.setWindowIcon(app_icon())
        self.setModal(True)
        lay = QVBoxLayout(self)

        head = plain_label(title or "—")
        head.setStyleSheet("font-weight:600; font-size:13px;")
        head.setWordWrap(True)
        lay.addWidget(head)

        dname = dance_name(dance, dance) if dance else "—"
        meter = self.METERS.get(bpb)
        lay.addWidget(QLabel(
            i18n.t("Dance: %s") % dname
            + ("  ·  " + i18n.t("%s (%d beats/bar)") % (meter, bpb) if bpb else "")))
        lay.addWidget(hsep())

        grid = QGridLayout()
        grid.setColumnStretch(1, 1)
        grid.addWidget(self._b("Source"), 0, 0)
        grid.addWidget(self._b("Speed"),  0, 1)
        grid.addWidget(self._b("≈ Takt"), 0, 2)

        def to_takt(beats):
            return f"T{beats / bpb:.0f}" if (bpb and beats) else "—"

        if file_takt:
            fval = (f"T{file_takt} = {file_takt} bars/min"
                    + (f" → {file_takt * bpb} beats/min" if bpb else ""))
        else:
            fval = "— (none in name)"
        self._row(grid, 1, "📄 File name", fval, f"T{file_takt}" if file_takt else "—")

        if tag_bpm:
            self._row(grid, 2, "🏷 MP3 tag", f"{tag_bpm:.0f} BPM", to_takt(tag_bpm))
        else:
            self._row(grid, 2, "🏷 MP3 tag", "— (no BPM tag)", "—")

        if measured > 0:
            self._row(grid, 3, "🔬 Measured", f"~{measured:.0f} beats/min", to_takt(measured))
        else:
            self._row(grid, 3, "🔬 Measured", "— (not measured)", "—")

        lay.addLayout(grid)
        lay.addWidget(hsep())

        v = QLabel(self._verdict(file_takt, bpb, measured, tempo_ratios))
        v.setWordWrap(True)
        v.setStyleSheet("font-weight:600;")
        lay.addWidget(v)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        bb.rejected.connect(self.reject)
        bb.accepted.connect(self.accept)
        lay.addWidget(bb)

    @staticmethod
    def _b(text):
        l = QLabel(text)
        l.setStyleSheet("font-weight:600;")
        return l

    @staticmethod
    def _row(grid, r, src, val, takt):
        grid.addWidget(QLabel(src), r, 0)
        grid.addWidget(QLabel(val), r, 1)
        t = QLabel(takt)
        t.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(t, r, 2)

    @staticmethod
    def _verdict(file_takt, bpb, measured, ratios) -> str:
        if not (file_takt and bpb and measured > 0):
            return ("ℹ️ Not enough to compare — need a filename takt, a known dance, "
                    "and a measurement.")
        expected = file_takt * bpb
        dev = min(abs(measured * r - expected) / expected for r in ratios)
        if dev <= 0.10:
            return f"✅ File name matches the measured tempo (off {dev * 100:.0f}%)."
        return f"⚠️ File name and measured tempo disagree — off {dev * 100:.0f}%."
