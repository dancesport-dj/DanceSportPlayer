"""♊ Which file of a title to keep — the choice behind "Remove duplicate titles".

A copy of the very same bytes can simply go: it doesn't matter which of two
identical files stays. That is the default, and Keep all keeps them too: a
list may hold a title twice on purpose. Another file of the same title — a tournament '_cut', a
re-encode, a second release — is a different recording, so for each such title
the user picks the one to keep, or keeps them all.
"""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from gui.common import fmt_track_secs
from gui.dialogs.preview import PREVIEW_NEWS, preview_over, release_decks, stop_own_preview
from planner import i18n
from shared.plain_text import plain_label, plain_tip
from shared.widgets import name_by_tip


def _describe(entry) -> str:
    """The file name and length, its folder on a second line."""
    p = Path(str(entry.path))
    secs = int(getattr(entry, "duration", 0) or 0)
    length = f"   {fmt_track_secs(secs)}" if secs else ""
    return f"{p.name}{length}\n{p.parent}"


class DuplicateTitlesDialog(QDialog):
    """`identical`: (removed entry, kept entry) pairs, shown for information only.
    `groups`: per title, the (row, entry) of every file holding it, in list order.
    After exec, `removed_rows()` gives the group rows the user chose away and
    `keeps_identical()` whether the identical copies stay as well.
    `play_cb(path | None)` plays / stops a file: each file gets a ▶ to hear it."""

    def __init__(self, parent, identical, groups, play_cb=None):
        super().__init__(parent)
        self.setWindowTitle("Duplicate titles")
        self.resize(820, 520)
        self.groups = [list(g) for g in groups]
        self.radios: list[list[QRadioButton]] = []   # per group: one per file, then "Keep all"
        self.play_buttons: list[QPushButton] = []
        self.button_groups = []
        self.play_cb = play_cb
        self.identical_keep: QRadioButton | None = None
        self.playing = None                         # the ▶ button now showing ■
        self.started: Path | None = None            # the file it put on the player
        PREVIEW_NEWS.stopped.connect(self._on_preview_news)
        self.finished.connect(lambda _=0: self._stop_preview())

        root = QVBoxLayout(self)
        head = QLabel(
            "This list holds some titles more than once.<br>"
            "<span style='color:#666'>For each title, pick the file to keep — the "
            "others are removed. <b>Keep all</b> leaves that title alone.</span>")
        head.setWordWrap(True)
        root.addWidget(head)

        body = QWidget()
        lyt = QVBoxLayout(body)
        if identical:
            box = QGroupBox(i18n.t("🟰  Identical files (%d)") % len(identical))
            b = QVBoxLayout(box)
            for gone, _kept in identical[:8]:
                b.addWidget(plain_label(_describe(gone)))
            if len(identical) > 8:
                b.addWidget(QLabel(i18n.t("… and %d more") % (len(identical) - 8)))
            bg = QButtonGroup(box)
            drop = QRadioButton(i18n.t("🧹  Remove the earlier copies, the last stays"))
            drop.setChecked(True)
            self.identical_keep = QRadioButton("Keep all")
            for rb in (drop, self.identical_keep):
                bg.addButton(rb)
                b.addWidget(rb)
            self.button_groups.append(bg)
            lyt.addWidget(box)
        for group in self.groups:
            first = group[0][1]
            title = f"≈  {first.title}" + (f"   ({first.dance})" if first.dance else "")
            box = QGroupBox(title.replace("&", "&&"))   # not a mnemonic
            b = QVBoxLayout(box)
            bg = QButtonGroup(box)
            row_radios = []
            for _row, entry in group:
                rb = QRadioButton(_describe(entry).replace("&", "&&"))   # not a mnemonic
                rb.setToolTip(plain_tip(entry.path))
                bg.addButton(rb)
                row_radios.append(rb)
                if play_cb is None:
                    b.addWidget(rb)
                    continue
                line = QHBoxLayout()
                play = QPushButton("▶")
                play.setFixedSize(26, 20)
                play.setStyleSheet("padding:0;")
                play.setToolTip("Play / stop this file")
                name_by_tip(play)
                play.clicked.connect(
                    lambda _=False, p=entry.path, btn=play: self._toggle_play(p, btn))
                self.play_buttons.append(play)
                line.addWidget(play, 0, Qt.AlignmentFlag.AlignVCenter)
                line.addWidget(rb, 1)
                b.addLayout(line)
            keep_all = QRadioButton("Keep all")
            keep_all.setChecked(True)
            bg.addButton(keep_all)
            b.addWidget(keep_all)
            row_radios.append(keep_all)
            self.radios.append(row_radios)
            self.button_groups.append(bg)
            lyt.addWidget(box)
        lyt.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        root.addWidget(scroll, stretch=1)

        btns = QHBoxLayout()
        btns.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        self.apply_btn = QPushButton("🧹  Remove")
        self.apply_btn.clicked.connect(self.accept)
        btns.addWidget(cancel)
        btns.addWidget(self.apply_btn)
        root.addLayout(btns)
        # Enter applies: the choice is made in the radios above, and Apply is
        # the answer almost every time the dialog comes up.
        self.apply_btn.setDefault(True)
        self.apply_btn.setFocus()
        for bg in self.button_groups:
            bg.buttonToggled.connect(lambda *_: self._refresh_apply())
        self._refresh_apply()

    def _refresh_apply(self):
        """The button says Remove only while something would be removed; with
        Keep all everywhere it just closes the dialog and says Apply."""
        removes = bool(self.removed_rows()) or (
            self.identical_keep is not None and not self.keeps_identical())
        self.apply_btn.setText("🧹  Remove" if removes else "Apply")

    def _toggle_play(self, path, btn: QPushButton):
        """Play one file, or stop it when it is the one already playing."""
        if self.play_cb is None:
            return      # no ▶ buttons are built without one
        if self.playing is btn:
            self._stop_preview()
            return
        if self.playing is not None:
            self.playing.setText("▶")
        release_decks(self)    # first: it reports the title before as over
        self.playing = btn
        self.started = Path(str(path))
        btn.setText("■")
        self.play_cb(self.started)

    def _on_preview_news(self):
        """▶ back on the file that ran to its end."""
        if self.playing is not None and preview_over(self, self.started):
            self.playing.setText("▶")
            self.playing = None

    def _stop_preview(self):
        """Stop the file still playing — also when the dialog closes."""
        if self.playing is not None:
            stop_own_preview(self, self.started, self.play_cb)
            self.playing.setText("▶")
            self.playing = None

    def keeps_identical(self) -> bool:
        """Keep all picked for the identical copies."""
        return self.identical_keep is not None and self.identical_keep.isChecked()

    def removed_rows(self) -> set[int]:
        """The rows of every file not picked in a group that has a pick."""
        out: set[int] = set()
        for group, radios in zip(self.groups, self.radios, strict=True):
            # `radios` ends in the extra "Keep all" button, which has no file.
            kept = next((row for (row, _e), rb in zip(group, radios, strict=False) if rb.isChecked()), None)
            if kept is not None:
                out |= {row for row, _e in group if row != kept}
        return out
