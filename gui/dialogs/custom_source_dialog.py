"""🏷 Which MP3 frame fills the Custom field (header right-click "Map Custom
to an MP3 tag…"). Split from tag_edit_dialog, which shows the mapped frame
read-only on its Extended tab and labels frames the same way (frame_label).
"""
from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QVBoxLayout

from planner import i18n
from planner.music import id3_frames
from planner.music.custom_field import V1, WITH_DESC
from shared.plain_text import plain_label


def frame_label(frame_id: str) -> str:
    """'Custom text (TXXX)': a frame's name in the active language, and its id."""
    name = id3_frames.FRAME_NAMES.get(frame_id)
    return f"{i18n.t(name)} ({frame_id})" if name else frame_id


class CustomSourceDialog(QDialog):
    """Which MP3 frame fills the Custom field: a custom text or comment by
    its description, or a standard text frame the form doesn't show — or
    none, and the field is kept in the app only. `source()` is the answer,
    (frame id or None, description). `samples` is what a look into some MP3s
    of the archive found (id3_frames.sample_custom): their descriptions are
    offered, and what the chosen one holds is shown."""

    def __init__(self, current=None, parent=None, samples=(0, {})):
        super().__init__(parent)
        self.read, self.samples = samples
        self.setWindowTitle(i18n.t("🏷  Custom field"))
        lyt = QVBoxLayout(self)
        hint = QLabel(i18n.t(
            "The Custom column shows this tag of each MP3. A value typed in the "
            "🏷 editor wins over it, and on Save it can be written into it."))
        hint.setWordWrap(True)
        lyt.addWidget(hint)
        form = QFormLayout()
        lyt.addLayout(form)
        self.frame = QComboBox()
        self.frame.addItem(i18n.t("In the app only"), None)
        for fid in id3_frames.custom_frames():
            self.frame.addItem(frame_label(fid), fid)
        form.addRow(i18n.t("Frame:"), self.frame)
        self.desc = QComboBox()
        self.desc.setEditable(True)
        self.desc.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        line_edit = self.desc.lineEdit()
        if line_edit is not None:
            line_edit.setPlaceholderText(i18n.t("e.g. ultramixer_last_played"))
        form.addRow(i18n.t("Description:"), self.desc)
        self.seen = plain_label()
        self.seen.setWordWrap(True)
        self.seen.setStyleSheet("color: #777;")
        lyt.addWidget(self.seen)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.ok = buttons.button(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lyt.addWidget(buttons)
        if current:
            self.frame.setCurrentIndex(max(0, self.frame.findData(current[0])))
        self._offer_descs()
        if current:
            self.desc.setEditText(current[1])
        self.frame.currentIndexChanged.connect(self._offer_descs)
        self.frame.currentIndexChanged.connect(self._sync)
        self.desc.editTextChanged.connect(self._sync)
        self._sync()

    def _offer_descs(self):
        """The descriptions the sampled MP3s have for the chosen frame, the
        most common first; what is typed stays."""
        fid, typed = self.frame.currentData(), self.desc.currentText()
        found = sorted(((d, n) for (f, d), (n, _ex) in self.samples.items()
                        if f == fid and d), key=lambda dn: (-dn[1], dn[0].lower()))
        self.desc.blockSignals(True)
        self.desc.clear()
        for desc, _n in found:
            self.desc.addItem(desc)
        self.desc.setEditText(typed)
        self.desc.blockSignals(False)

    def _sync(self):
        """A custom text or comment is told apart only by its description —
        without one, a comment would be the plain one the classes go into."""
        with_desc = self.frame.currentData() in WITH_DESC
        self.desc.setEnabled(with_desc)
        self.ok.setEnabled(not with_desc or bool(self.desc.currentText().strip()))
        self._show_seen()

    def _show_seen(self):
        """How many of the sampled MP3s hold the chosen tag, and one value —
        and, for the old ID3v1 comment, that Save won't write into it."""
        fid, desc = self.source()
        lines = []
        if fid is not None and self.read and not (fid in WITH_DESC and not desc):
            hit = next(((n, ex) for (f, d), (n, ex) in self.samples.items()
                        if f == fid and d.lower() == desc.lower()), None)
            if hit is None:
                lines.append(i18n.t("In none of the %d sampled MP3s") % self.read)
            else:
                lines.append(i18n.t("In %d of %d sampled MP3s, e.g. “%s”")
                             % (hit[0], self.read, hit[1]))
        if fid == V1:
            lines.append(i18n.t("The old tag's comment is read only: a value typed "
                                "in the app stays in the app."))
        self.seen.setText("\n".join(lines))

    def source(self) -> tuple:
        fid = self.frame.currentData()
        return fid, self.desc.currentText().strip() if fid in WITH_DESC else ""
