"""🏷 Tags: the tag editor, laid out like Mp3tag — the MP3's own fields, the app's.

Opened from a row's context menu or a double-click (⚙ Settings → Edit tags),
for one track or every selected one. The dialog only says what each track
should become; the window writes and stores.

"In the MP3 file" is Mp3tag's form — title, artist, album, year, …, the cover
— for every selected MP3 on disk, written into the files themselves
(planner.music.id3_frames). "In the app" holds stars, classes, instrumental,
markers and the free Custom field, stored as an in-app tag edit
(planner.music.tag_edits — the DB) and, with "Also write these into the MP3
file" ticked, written into the MP3 too — Custom only while it is mapped to a
frame (planner.music.custom_field). That tick is where the user chooses what
Save overwrites; it was once a question after Save, and a second, database-only
editor for title, artist … which Marcel had merged into this one.

A selection with no MP3 on disk — a FLAC, an M4A … — has no form to write
into: "In the app's database" stands in its place, the app's own title,
artist, album, year, genre and comment, kept in the DB like the stars
(planner.music.tag_edits.DB_FIELDS) and laid over what the file says.

With several tracks, a field they disagree on starts as "keep": a form field
on "< keep >", a class box half-ticked, the stars on "keep", the marker line
empty. Only what is actually changed reaches the tracks — ticking B on three
tracks with different class tags adds B to each and leaves their other
classes alone; a typed album goes into all of them.

The second tab, "Extended tags", lists every ID3 frame of the selected MP3s —
UltraMixer's TXXX frames, MediaMonkey's comments, WMP's rating — a value they
differ in as "< keep >", like the form. The frames the form shows, and the one
Custom is mapped to, are read-only there; the rest is edited there and written
along, into each file on its own terms.
"""
import logging
import re
from dataclasses import replace
from pathlib import Path

from mutagen import MutagenError
from PySide6.QtCore import QRegularExpression, Qt
from PySide6.QtGui import QGuiApplication, QPixmap, QRegularExpressionValidator
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from gui.dialogs.custom_source_dialog import frame_label
from planner import i18n
from planner.models import GENRE_TO_DANCE, OTHER_GENRE_LABELS
from planner.music import id3_frames
from planner.music.custom_field import V1
from planner.music.paths import is_probeable
from planner.music.tag_edits import genre_label
from shared.plain_text import plain_label, plain_tip

log = logging.getLogger("dancesport.gui.tag_edit")

CLASSES = ("D", "C", "B", "A", "S")
KEEP = -1          # the stars combo's "keep each track's own"
# The title arrow's "< filename >" in form_changes: each track's own file name,
# put in per file by with_filename_title.
FILENAME_TITLE = "\0filename"
MAX_SUGGESTIONS = 12
CHIP_COLUMNS = 4
RAW_FRAME, RAW_DESC, RAW_VALUE = range(3)
KEY_ROLE = Qt.ItemDataRole.UserRole
FIXED_ROLE = Qt.ItemDataRole.UserRole + 1   # shown as text to copy, not changed
FRAME_ROLE = Qt.ItemDataRole.UserRole + 2   # the frame id of a row
EDITABLE_ROLE = Qt.ItemDataRole.UserRole + 3   # a text the frame can hold
WITH_DESC = ("TXXX", "COMM")    # added frames told apart by a description
# The MP3 form's rows as Mp3tag lays them out; several fields share a row.
FORM_ROWS = (
    (("title", "Title:"),),
    (("artist", "Artist:"),),
    (("album", "Album:"),),
    (("year", "Year:"), ("track", "Track:"), ("genre", "Genre:")),
    (("comment", "Comment:"),),
    (("albumartist", "Album artist:"),),
    (("composer", "Composer:"),),
    (("disc", "Disc number:"), ("replaygain", "Replay Gain:")),
)
# The database box's rows, laid out like the form: (tag_edits field, label).
DB_ROWS = (
    (("title", "Title:"),),
    (("tag_artist", "Artist:"),),
    (("tag_album", "Album:"),),
    (("year", "Year:"), ("genre", "Genre:")),
    (("tag_comment", "Comment:"),),
)
# A double-clicked column's form field → the database box's field.
DB_FIELD_OF = {"artist": "tag_artist", "album": "tag_album", "comment": "tag_comment"}
FORM_COLUMNS = 6           # label + field, three times
MAX_FORM_VALUES = 25       # a differing field's dropdown offers this many
COVER = 150


def parse_markers(text: str) -> list[str]:
    """'Classic, vocal_f;  remix' → ['classic', 'vocal_f', 'remix']: lower-case
    like the file's markers are read, in typed order, each once."""
    out: list[str] = []
    for part in re.split(r"[,;]", text):
        m = part.strip().lower()
        if m and m not in out:
            out.append(m)
    return out


def marker_suggestions(entries, limit: int = MAX_SUGGESTIONS) -> list[str]:
    """The markers the library uses most, most-used first. One-off notes (a
    store's song id, a pasted album credit) are not offered."""
    counts: dict[str, int] = {}
    for e in entries:
        for m in getattr(e, "comment_tags", None) or ():
            counts[m] = counts.get(m, 0) + 1
    usable = [m for m, n in counts.items()
              if n >= 3 and len(m) <= 20 and "\n" not in m and "\r" not in m]
    return sorted(usable, key=lambda m: (-counts[m], m))[:limit]


def _mp3_on_disk(entry) -> bool:
    return Path(entry.path).suffix.lower() == ".mp3" and is_probeable(entry.path)


def read_mp3_tags(entries) -> tuple[dict[str, tuple], str | None]:
    """{path: id3_frames.read_all} of every MP3 on disk among `entries`, each
    file read once for the form and the "Extended tags" tab; and which
    files could not be read and why, or None. A file that can't be read
    is left out, the others stay editable (Marcel D2, 2026-12-03)."""
    read, failed = {}, []
    for e in entries:
        if not _mp3_on_disk(e):
            continue
        try:
            read[str(e.path)] = id3_frames.read_all(e.path)
        except (OSError, ValueError, MutagenError) as exc:
            log.warning("🏷 Couldn't read the tags, left out of the editor\n"
                        "file: %s\n"
                        "error: %s", e.path, exc)
            failed.append(f"{Path(e.path).name}: {exc}")
    if not failed:
        return read, None
    return read, i18n.t("Couldn't read the MP3 tags: %s") % "\n".join(failed)


def _tristate(values) -> Qt.CheckState:
    values = set(values)
    if values == {True}:
        return Qt.CheckState.Checked
    if values == {False}:
        return Qt.CheckState.Unchecked
    return Qt.CheckState.PartiallyChecked


def _source_label(source) -> str:
    """'Custom text (TXXX) "ultramixer_last_played"' — a mapping as the
    Extended tab shows the frame."""
    frame_id, desc = source
    return f'{frame_label(frame_id)} "{desc}"' if desc else frame_label(frame_id)


class _CopyOnlyDelegate(QStyledItemDelegate):
    """A frame's description is part of its identity, so it can't be changed
    here; a double-click still opens it as text to mark and copy."""

    def createEditor(self, parent, option, index):
        editor = super().createEditor(parent, option, index)
        if index.data(FIXED_ROLE) and isinstance(editor, QLineEdit):
            editor.setReadOnly(True)
        return editor

    def setModelData(self, editor, model, index):
        if not index.data(FIXED_ROLE):
            super().setModelData(editor, model, index)


class TagEditDialog(QDialog):
    """Edit the tags of `entries`; read the result with `changes_for(entry)`,
    `raw_edits()` for the MP3 itself, or `reset_requested` for "back to what
    the files say". `custom_source` is the (frame id, description) the Custom
    field is mapped to (planner.music.custom_field.source()), None for none.
    `map_custom(frame id, description)` maps it anew from a row of the
    Extended tab and says whether it took; without it that isn't offered.
    `write_app_to_mp3()` says whether the app's fields go into the MP3 too.
    `focus` names the field to open on (a form field, "stars", "classes",
    "markers" or "custom") — the column a double-click came from."""

    def __init__(self, entries, suggestions=(), parent=None, custom_source=None,
                 map_custom=None, focus=None, tags=None):
        """`tags`: what read_mp3_tags gave for `entries`; None reads them here."""
        super().__init__(parent)
        self.entries = list(entries)
        self.custom_source = custom_source
        self.map_custom = map_custom
        self.custom_mapped_to = None   # 🏷 Fill Custom's frame, mapped on Save
        self.reset_requested = False
        n = len(self.entries)
        self.setWindowTitle(i18n.t("🏷  Tags") if n == 1
                            else i18n.t("🏷  Tags of %d tracks") % n)
        outer = QVBoxLayout(self)
        self.tabs = QTabWidget()
        outer.addWidget(self.tabs)
        page = QWidget()
        lyt = QVBoxLayout(page)
        self.tabs.addTab(page, i18n.t("Tags"))

        head = plain_label(self.entries[0].title or "" if n == 1
                      else i18n.t("%d tracks — a field they differ in is kept "
                                  "per track until you change it.") % n)
        head.setWordWrap(True)
        lyt.addWidget(head)
        self.db: dict[str, QComboBox] = {}
        self.db_start: dict[str, str] = {}
        self.tags_read, self.tags_reason = tags or read_mp3_tags(self.entries)
        if any(_mp3_on_disk(e) for e in self.entries):
            self._build_file_box(lyt)
        else:
            self._build_db_box(lyt)

        self.app_box = QGroupBox(i18n.t("In the app"))
        lyt.addWidget(self.app_box)
        form = QFormLayout(self.app_box)

        # ★ Stars
        self.stars = QComboBox()
        ratings = {int(e.rating or 0) for e in self.entries}
        if len(ratings) > 1:
            self.stars.addItem(i18n.t("keep (differs per track)"), KEEP)
        self.stars.addItem(i18n.t("no stars"), 0)
        for s in range(1, 6):
            self.stars.addItem("★" * s, s)
        self.stars.setCurrentIndex(
            self.stars.findData(ratings.pop() if len(ratings) == 1 else KEEP))
        self.stars_start = self.stars.currentData()
        form.addRow(i18n.t("Stars:"), self.stars)

        # Classes
        cls_row = QWidget()
        cls_lyt = QHBoxLayout(cls_row)
        cls_lyt.setContentsMargins(0, 0, 0, 0)
        self._cls: dict[str, QCheckBox] = {}
        self.cls_start: dict[str, Qt.CheckState] = {}
        for c in CLASSES:
            box = QCheckBox(c)
            state = _tristate(c in (e.classes_ok or ()) for e in self.entries)
            box.setTristate(state == Qt.CheckState.PartiallyChecked)
            box.setCheckState(state)
            self._cls[c] = box
            self.cls_start[c] = state
            cls_lyt.addWidget(box)
        cls_lyt.addStretch(1)
        self.cls_row = cls_row
        form.addRow(i18n.t("Classes:"), cls_row)
        hint = QLabel(i18n.t("None ticked = suits every class."))
        hint.setStyleSheet("color: #777;")
        form.addRow("", hint)

        # Instrumental
        self.instr = QCheckBox(i18n.t("Instrumental (no vocals)"))
        state = _tristate(bool(e.is_instrumental) for e in self.entries)
        self.instr.setTristate(state == Qt.CheckState.PartiallyChecked)
        self.instr.setCheckState(state)
        self.instr_start = state
        form.addRow("", self.instr)

        self._add_marker_rows(form, suggestions, n)

        # Custom — free text, or what the mapped frame says
        values = {e.custom or "" for e in self.entries}
        self.custom_differs = len(values) > 1
        self.custom = QLineEdit(values.pop() if len(values) == 1 else "")
        if values:
            self.custom.setPlaceholderText(
                i18n.t("differs per track — typing here replaces them all"))
        self.custom_start = self.custom.text()
        self._custom_tip()
        form.addRow(i18n.t("Custom:"), self.custom)
        self._add_write_app_row(form)
        lyt.addStretch(1)
        self._build_raw_tab()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.reset_btn = buttons.addButton(
            i18n.t("↺  Back to the file's tags"), QDialogButtonBox.ButtonRole.ResetRole)
        self.reset_btn.setToolTip(i18n.t(
            "Forget every change made here in the app — stars, classes,\n"
            "instrumental, markers and Custom read from the MP3 again."))
        self.reset_btn.setEnabled(any(e.tag_edits for e in self.entries))
        self.reset_btn.clicked.connect(self._on_reset)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)
        self._focus_field(focus)

    def _focus_field(self, field):
        """The field of the column double-clicked in the list: framed in the
        highlight colour, so it is clear which one, and given the focus with
        its text selected — unless it is greyed out (no MP3 to write into)."""
        self.focused = self.form.get(field) or self.db.get(
            DB_FIELD_OF.get(field, field or "")) or {
            "stars": self.stars, "classes": self.cls_row,
            "markers": self.markers, "custom": self.custom}.get(field)
        w = self.focused
        if w is None:
            return
        w.setObjectName("tagFocus")
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        w.setStyleSheet("#tagFocus { border: 2px solid palette(highlight); border-radius: 3px; }")
        if w is self.cls_row:
            w = self._cls[CLASSES[0]]
        if not w.isEnabled():
            return
        w.setFocus()
        edit = w.lineEdit() if isinstance(w, QComboBox) else w
        if isinstance(edit, QLineEdit):
            edit.selectAll()

    def _add_write_app_row(self, form):
        """Whether Save also writes the box's fields into the MP3, or keeps
        them in the app — unticked each time, the way the old question
        defaulted to No. Only with an MP3 on disk to write into."""
        self.write_app = QCheckBox(i18n.t("Also write these into the MP3 file"))
        tip = i18n.t(
            "Stars go into the Windows rating; classes, instrumental and markers "
            "into the comment, where other programs see them too. Unticked, "
            "they stay in the app only.")
        src = self.custom_source
        if src is not None and src[0] != V1:
            tip += " " + i18n.t("Custom goes into the tag it is mapped to.")
        self.write_app.setToolTip(tip)
        self.write_app.setEnabled(bool(self.mp3s))
        form.addRow("", self.write_app)

    def write_app_to_mp3(self) -> bool:
        return self.write_app.isEnabled() and self.write_app.isChecked()

    def _add_marker_rows(self, form, suggestions, n):
        """The markers field and the library's most-used markers as chips."""
        # Markers
        marks = {tuple(e.comment_tags or ()) for e in self.entries}
        self.markers_differ = len(marks) > 1
        self.markers = QLineEdit(", ".join(marks.pop()) if len(marks) == 1 else "")
        if self.markers.text() == "" and n > 1 and any(e.comment_tags for e in self.entries):
            self.markers.setPlaceholderText(
                i18n.t("differs per track — typing here replaces them all"))
        else:
            self.markers.setPlaceholderText(i18n.t("e.g. classic, vocal_f"))
        self.markers_start = self.markers.text()
        form.addRow(i18n.t("Markers:"), self.markers)
        # The library's most-used markers as chips, lit while set. A fixed grid,
        # not a flow layout: a dialog sizes itself from its size hint and never
        # asks a wrapping row how tall it gets at the real width.
        self.chips: dict[str, QPushButton] = {}
        if suggestions:
            chips = QWidget()
            chips.setStyleSheet(
                "QPushButton { border: 1px solid palette(mid); border-radius: 9px;"
                " padding: 2px 10px; background: transparent; }"
                "QPushButton:checked { background: palette(highlight);"
                " color: palette(highlighted-text); border-color: palette(highlight); }")
            grid = QGridLayout(chips)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(4)
            for i, m in enumerate(suggestions):
                b = QPushButton(m)
                b.setCheckable(True)
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.setToolTip(i18n.t("Add this marker, or take it out again"))
                b.clicked.connect(lambda _=False, m=m: self._toggle_marker(m))
                grid.addWidget(b, i // CHIP_COLUMNS, i % CHIP_COLUMNS)
                self.chips[m] = b
            form.addRow("", chips)
            self.markers.textChanged.connect(self._sync_chips)
            self._sync_chips()

    # ── The MP3's own fields, like Mp3tag ───────────────────────────────────
    def _build_file_box(self, lyt):
        """Title, artist, … of every selected MP3 on disk: a value they share,
        or "< keep >" where they differ — written into the files on Save."""
        self.keep = i18n.t("< keep >")
        self.blank = i18n.t("< blank >")
        self.filename = i18n.t("< filename >")
        self.file_box = QGroupBox(i18n.t("In the MP3 file"))
        lyt.addWidget(self.file_box)
        row = QHBoxLayout(self.file_box)
        grid = QGridLayout()
        row.addLayout(grid, 1)
        self.cover = QLabel()
        self.cover.setFixedSize(COVER, COVER)
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover.setStyleSheet("border: 1px solid palette(mid); color: #777;")
        row.addWidget(self.cover, 0, Qt.AlignmentFlag.AlignTop)

        self.mp3s = [e for e in self.entries if str(e.path) in self.tags_read]
        self.form_read: list[dict] = [self.tags_read[str(e.path)][0] for e in self.mp3s]
        covers = [self.tags_read[str(e.path)][1] for e in self.mp3s]
        if self.tags_reason and not self.mp3s:
            self.file_box.setEnabled(False)
            self.file_box.setToolTip(plain_tip(self.tags_reason))
        elif self.tags_reason:   # named once, here: the others are edited
            skipped = plain_label(self.tags_reason)
            skipped.setWordWrap(True)
            lyt.addWidget(skipped)

        self.form: dict[str, QComboBox] = {}
        self.form_start: dict[str, str] = {}
        for r, fields in enumerate(FORM_ROWS):
            for i, (field, label) in enumerate(fields):
                combo = self._form_combo(
                    [f[field].value if f[field] else "" for f in self.form_read] or [""],
                    field == "title", self.mp3s)
                last = i == len(fields) - 1
                grid.addWidget(QLabel(i18n.t(label)), r, 2 * i)
                grid.addWidget(combo, r, 2 * i + 1, 1,
                               FORM_COLUMNS - 2 * i - 1 if last else 1)
                self.form[field] = combo
                self.form_start[field] = combo.currentText()
        for c in range(1, FORM_COLUMNS, 2):
            grid.setColumnStretch(c, 1)

        if len(set(covers)) > 1:
            self.cover.setText(i18n.t("Covers differ"))
        elif covers and covers[0] is not None:
            pm = QPixmap()
            if pm.loadFromData(covers[0]):
                self.cover.setPixmap(pm.scaled(
                    COVER - 2, COVER - 2, Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation))
            else:
                self.cover.setText(i18n.t("Cover can't be shown"))
        else:
            self.cover.setText(i18n.t("No cover"))

    # ── The app's own title, artist, … (no MP3 to write into) ───────────────
    def _build_db_box(self, lyt):
        """Title, artist, album, year, genre and comment as the app shows
        them, with "< keep >" where the tracks differ — stored in the DB on
        Save and laid over what the files say; no file is written."""
        self.keep = i18n.t("< keep >")
        self.blank = i18n.t("< blank >")
        self.filename = i18n.t("< filename >")
        self.mp3s, self.form_read, self.form, self.form_start = [], [], {}, {}
        self.db_box = QGroupBox(i18n.t("In the app's database"))
        self.db_box.setToolTip(i18n.t("Kept in the app only — the file itself is not changed."))
        lyt.addWidget(self.db_box)
        grid = QGridLayout(self.db_box)
        shown = {
            "title": lambda e: e.title or "",
            "tag_artist": lambda e: e.tag_artist or "",
            "tag_album": lambda e: e.tag_album or "",
            "year": lambda e: str(e.year) if e.year else "",
            "genre": lambda e: genre_label(e.dance, e.other_genre),
            "tag_comment": lambda e: e.tag_comment or "",
        }
        for r, fields in enumerate(DB_ROWS):
            for i, (field, label) in enumerate(fields):
                combo = self._form_combo([shown[field](e) for e in self.entries],
                                         field == "title", self.entries)
                last = i == len(fields) - 1
                grid.addWidget(QLabel(i18n.t(label)), r, 2 * i)
                grid.addWidget(combo, r, 2 * i + 1, 1,
                               FORM_COLUMNS - 2 * i - 1 if last else 1)
                self.db[field] = combo
                self.db_start[field] = combo.currentText()
        for c in range(1, FORM_COLUMNS, 2):
            grid.setColumnStretch(c, 1)
        year = self.db["year"].lineEdit()
        if year is not None:
            year.setValidator(QRegularExpressionValidator(QRegularExpression(r"\d{0,4}")))
        genre = self.db["genre"]
        for g in [*dict.fromkeys(GENRE_TO_DANCE.values()), *OTHER_GENRE_LABELS.values()]:
            if genre.findText(g) < 0:
                genre.addItem(g)

    def _db_changes(self, entry) -> dict:
        """{field: value} for every database field changed: "" (0 for the
        year) is an explicit blank, "< filename >" `entry`'s file name."""
        out = {}
        for field, combo in self.db.items():
            text = combo.currentText()
            if text in (self.keep, self.db_start[field]):
                continue
            value = ("" if text == self.blank
                     else Path(entry.path).stem if text == self.filename
                     else text.strip())
            if field == "year":
                if value and not value.isdecimal():   # isdigit() lets "²" through to int()
                    continue
                out[field] = int(value) if value else 0
            else:
                out[field] = value
        return out

    def _form_combo(self, values: list, title: bool = False,
                    entries=()) -> QComboBox:
        """An editable field: the shared value, or "< keep >" when the tracks
        differ, with "< blank >" — and for the title "< filename >" — and
        their values to pick from."""
        combo = QComboBox()
        combo.setEditable(True)
        combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(6)
        distinct = list(dict.fromkeys(values))
        combo.addItem(self.keep)
        combo.addItem(self.blank)
        if title:
            combo.addItem(self.filename)
            if len(entries) == 1:
                # One track: picking it shows the name it stands for. Across
                # a selection the placeholder stays, each track gets its own.
                stem = Path(entries[0].path).stem
                combo.currentIndexChanged.connect(
                    lambda i: combo.setEditText(stem)
                    if combo.itemText(i) == self.filename else None)
        for v in [v for v in distinct if v][:MAX_FORM_VALUES]:
            combo.addItem(v)
        combo.setEditText(distinct[0] if len(distinct) == 1 else self.keep)
        return combo

    def form_mp3s(self) -> list:
        """The entries the form is written into: the selection's MP3s on disk."""
        return list(self.mp3s)

    def form_changes(self) -> dict:
        """{form field: new value} for every field changed — '' removes it from
        the files, FILENAME_TITLE each file's own name; a field left on
        "< keep >" or as it was isn't there."""
        if not self.mp3s:
            return {}
        out = {}
        for field, combo in self.form.items():
            text = combo.currentText()
            if text not in (self.keep, self.form_start[field]):
                out[field] = ("" if text == self.blank
                              else FILENAME_TITLE if text == self.filename
                              else text)
        return out

    # ── "Extended tags" ─────────────────────────────────────────────────────
    def _build_raw_tab(self):
        page = QWidget()
        lyt = QVBoxLayout(page)
        idx = self.tabs.addTab(page, i18n.t("Extended tags"))
        hint = QLabel(i18n.t(
            "Every frame of the MP3, written straight into the file on Save. "
            "The fields of the form on the first tab are changed there."))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #777;")
        lyt.addWidget(hint)

        self.raw = QTableWidget(0, 3)
        self.raw.setHorizontalHeaderLabels(
            [i18n.t("Frame"), i18n.t("Description"), i18n.t("Value")])
        self.raw.verticalHeader().hide()
        self.raw.horizontalHeader().setStretchLastSection(True)
        self.raw.setColumnWidth(RAW_FRAME, 170)
        self.raw.setColumnWidth(RAW_DESC, 170)
        self.raw.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.raw.setMinimumSize(620, 280)
        self.raw.setItemDelegateForColumn(RAW_DESC, _CopyOnlyDelegate(self.raw))
        self.raw.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.raw.customContextMenuRequested.connect(self._raw_context_menu)
        lyt.addWidget(self.raw)

        row = QHBoxLayout()
        self.raw_add_btn = QPushButton(i18n.t("➕  Add field"))
        self.raw_add_btn.clicked.connect(self._raw_add)
        self.raw_remove_btn = QPushButton(i18n.t("➖  Remove selected"))
        self.raw_remove_btn.clicked.connect(self._raw_remove)
        row.addWidget(self.raw_add_btn)
        row.addWidget(self.raw_remove_btn)
        row.addStretch(1)
        lyt.addLayout(row)

        self.raw_start: dict[str, str] = {}
        self.raw_deleted: list[str] = []
        self.raw_version = 3
        self.raw_ok = False
        self.raw_form: dict[str, str] = {}
        self.raw_custom: str | None = None   # key of the frame Custom is mapped to
        # path → ({key: field}, tag version) of every selected MP3 on disk
        self.raw_files: dict[str, tuple[dict, int]] = {}
        reason = None
        if not any(_mp3_on_disk(e) for e in self.entries):
            reason = (i18n.t("Only for an MP3 file on disk") if len(self.entries) == 1
                      else i18n.t("Only for MP3 files on disk"))
        elif not self.tags_read:   # not one of them could be read
            reason = self.tags_reason
        else:
            self.raw_files = {path: ({f.key: f for f in fields}, version)
                              for path, (_form, _cover, fields, version)
                              in self.tags_read.items()}
        if reason:
            self.raw_files = {}
            self.tabs.setTabEnabled(idx, False)
            self.tabs.setTabToolTip(idx, reason)
            return
        self.raw_ok = True
        # A field ➕ adds has to suit every file's tag version.
        self.raw_version = min(v for _f, v in self.raw_files.values())
        fields = self._raw_merged()
        # The form's fields: shown here as the form has them, changed there.
        self.raw_form = {f.key: field for form in self.form_read
                          for field, f in form.items() if f}
        if self.custom_source:
            frame_id, desc = self.custom_source
            self.raw_custom = next(
                (f.key for f in fields if f.frame == frame_id
                 and (f.frame not in WITH_DESC or f.desc.lower() == desc.lower())), None)
        for f in fields:
            self._raw_fill(f)
        for key, field in self.raw_form.items():
            self.form[field].editTextChanged.connect(
                lambda text, key=key: self._raw_mirror(key, text))

    def _raw_merged(self) -> list:
        """One row per frame any of the files has, sorted by key: the value
        they share, or "< keep >" where they differ or some lack the frame."""
        files = [fields for fields, _v in self.raw_files.values()]
        out = []
        for key in sorted({k for fields in files for k in fields}):
            have = [fields[key] for fields in files if key in fields]
            shared = len(have) == len(files) and len({f.value for f in have}) == 1
            out.append(replace(have[0], value=have[0].value if shared else self.keep,
                               editable=all(f.editable for f in have)))
        return out

    def _raw_fill(self, f):
        r = self.raw.rowCount()
        self.raw.insertRow(r)
        fixed = ~Qt.ItemFlag.ItemIsEditable
        frame = QTableWidgetItem(frame_label(f.frame))
        frame.setData(KEY_ROLE, f.key)
        frame.setData(FRAME_ROLE, f.frame)
        frame.setFlags(frame.flags() & fixed)
        desc = QTableWidgetItem(f.desc)
        desc.setData(FIXED_ROLE, True)
        value = QTableWidgetItem(f.value)
        value.setData(EDITABLE_ROLE, f.editable)
        self._raw_lock(value, f.key)
        self.raw.setItem(r, RAW_FRAME, frame)
        self.raw.setItem(r, RAW_DESC, desc)
        self.raw.setItem(r, RAW_VALUE, value)
        self.raw_start[f.key] = f.value

    def _raw_lock(self, value: QTableWidgetItem, key: str):
        """A value is typed here unless the form or the Custom field owns its
        frame, or the frame holds no text."""
        locked = True
        if key in self.raw_form:
            tip = i18n.t("Changed in the form on the first tab")
        elif key == self.raw_custom:
            tip = i18n.t("Changed in the Custom field on the first tab")
        elif not value.data(EDITABLE_ROLE):
            value.setForeground(Qt.GlobalColor.gray)
            tip = i18n.t("Can only be removed, not edited here")
        else:
            locked, tip = False, value.text()
        editable = Qt.ItemFlag.ItemIsEditable
        value.setFlags(value.flags() & ~editable if locked else value.flags() | editable)
        value.setToolTip(plain_tip(tip))   # a raw ID3 value is no markup (7.C)

    def _raw_item(self, r: int, col: int) -> QTableWidgetItem:
        """A cell of the Extended tab: every row gets all three when it is added."""
        item = self.raw.item(r, col)
        if item is None:
            raise LookupError(f"Extended tags row {r} has no cell {col}")
        return item

    def _raw_mirror(self, key: str, text: str):
        if text == self.keep:
            text = self.raw_start[key]
        elif text == self.blank:
            text = ""
        for r in range(self.raw.rowCount()):
            if self._raw_item(r, RAW_FRAME).data(KEY_ROLE) == key:
                self._raw_item(r, RAW_VALUE).setText(text)

    def _raw_context_menu(self, pos):
        index = self.raw.indexAt(pos)
        if index.isValid():
            self._raw_menu(index.row(), index.column()).exec(
                self.raw.viewport().mapToGlobal(pos))

    def _raw_menu(self, r: int, c: int) -> QMenu:
        """The right-click menu of a cell on the Extended tab."""
        menu = QMenu(self.raw)
        item = self.raw.item(r, c)
        text = item.text() if item is not None else ""
        copy = menu.addAction("📋  Copy")
        copy.setEnabled(bool(text))
        copy.triggered.connect(lambda: QGuiApplication.clipboard().setText(text))
        if self.map_custom is not None:
            source = self._raw_source(r)
            fill = menu.addAction("🏷  Fill Custom from this tag")
            fill.setEnabled(source is not None
                            and self._raw_item(r, RAW_FRAME).data(KEY_ROLE)
                            != self.raw_custom)
            fill.triggered.connect(lambda: self._map_custom_to_row(r))
        return menu

    def _raw_source(self, r: int):
        """(frame id, description) a mapping of Custom to row `r` would be,
        or None when that frame can't fill it: one the form shows, one that
        holds no text, a new row, or a comment without a description — that
        is the plain one the classes go into."""
        frame = self._raw_item(r, RAW_FRAME)
        fid = frame.data(FRAME_ROLE)
        desc = self._raw_item(r, RAW_DESC).text()
        if (frame.data(KEY_ROLE) is None or fid not in id3_frames.custom_frames()
                or (fid in WITH_DESC and not desc.strip())):
            return None
        return fid, desc if fid in WITH_DESC else ""

    def _map_custom_to_row(self, r: int):
        """🏷 Fill Custom from this tag: the form shows Custom read from that
        frame. Like every other field it only takes effect on Save, when the
        window maps it (every track's Custom is read from that frame);
        Cancel forgets it."""
        source = self._raw_source(r)
        if source is None or self.map_custom is None:
            return
        old = self.raw_custom
        self.custom_mapped_to = source
        self.custom_source = source
        self.raw_custom = key = self._raw_item(r, RAW_FRAME).data(KEY_ROLE)
        # The frame's value is the Custom field's now; an edit made to it here
        # would be left out of the write.
        self._raw_item(r, RAW_VALUE).setText(self.raw_start[key])
        for row in range(self.raw.rowCount()):
            k = self._raw_item(row, RAW_FRAME).data(KEY_ROLE)
            if k in (old, key) and k is not None:
                self._raw_lock(self._raw_item(row, RAW_VALUE), k)
        # An untouched Custom field shows what the files say, unless a value
        # typed in the app before still wins, or the files differ.
        if (self.custom.text() == self.custom_start
                and self.raw_start[key] != self.keep
                and not any("custom" in (e.tag_edits or {}) for e in self.entries)):
            self.custom.setText(self.raw_start[key])
            self.custom_start = self.custom.text()
        self._custom_tip()

    def _custom_tip(self):
        self.custom.setToolTip(
            i18n.t("Filled from the MP3 tag %s. What is typed here wins over it.")
            % _source_label(self.custom_source) if self.custom_source
            else i18n.t("Kept in the app only. Right-click a column header to fill "
                        "it from an MP3 tag."))

    def _raw_keys(self) -> set:
        return {k for r in range(self.raw.rowCount())
                if (k := self._raw_item(r, RAW_FRAME).data(KEY_ROLE)) is not None}

    def _raw_add(self):
        """➕ A new row: the frame from a list, its description, its value."""
        combo = QComboBox()
        present = self._raw_keys() | id3_frames.form_frame_ids(self.raw_version)
        for fid in id3_frames.addable_frames(self.raw_version, present):
            combo.addItem(frame_label(fid), fid)
        r = self.raw.rowCount()
        self.raw.insertRow(r)
        frame = QTableWidgetItem()
        frame.setFlags(frame.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.raw.setItem(r, RAW_FRAME, frame)
        self.raw.setCellWidget(r, RAW_FRAME, combo)
        self.raw.setItem(r, RAW_DESC, QTableWidgetItem(""))
        self.raw.setItem(r, RAW_VALUE, QTableWidgetItem(""))
        combo.currentIndexChanged.connect(lambda _i, c=combo: self._raw_frame_chosen(c))
        self.raw.setCurrentCell(r, RAW_DESC)

    def _raw_frame_chosen(self, combo):
        """Only a custom text or comment has a description to type."""
        for r in range(self.raw.rowCount()):
            if self.raw.cellWidget(r, RAW_FRAME) is combo:
                desc = self._raw_item(r, RAW_DESC)
                if combo.currentData() in WITH_DESC:
                    desc.setFlags(desc.flags() | Qt.ItemFlag.ItemIsEditable)
                else:
                    desc.setText("")
                    desc.setFlags(desc.flags() & ~Qt.ItemFlag.ItemIsEditable)
                return

    def _raw_remove(self):
        rows = sorted({i.row() for i in self.raw.selectedIndexes()}, reverse=True)
        for r in rows:
            key = self._raw_item(r, RAW_FRAME).data(KEY_ROLE)
            if key in self.raw_form or (key is not None and key == self.raw_custom):
                continue
            if key is not None:
                self.raw_deleted.append(key)
            self.raw.removeRow(r)

    def raw_edits(self, entry=None) -> dict | None:
        """What the "Extended tags" tab writes into `entry`'s file (the one
        track by default) — {"sets": {key: value}, "deletes": [key], "adds":
        [(frame id, description, value)]} — or None when nothing changes
        there. A value typed for the selection is set where the file has the
        frame and added where it hasn't; a removed frame goes where it is,
        unless a new row brings it back. A new row without a value is left
        out: an empty frame is never written."""
        if not self.raw_ok:
            return None
        found = self.raw_files.get(str((entry or self.entries[0]).path))
        if found is None:
            return None
        fields, version = found
        sets, adds = {}, []
        back = set()   # removed with ➖, then added again with ➕
        for r in range(self.raw.rowCount()):
            key = self._raw_item(r, RAW_FRAME).data(KEY_ROLE)
            value = self._raw_item(r, RAW_VALUE).text()
            if key is None:
                combo = self.raw.cellWidget(r, RAW_FRAME)
                if not isinstance(combo, QComboBox):
                    continue
                fid = combo.currentData()
                desc = self._raw_item(r, RAW_DESC).text() if fid in WITH_DESC else ""
                if value:
                    added = id3_frames.added_key(fid, desc)
                    back.add(added)
                    self._raw_put(fields, version, added, (fid, desc, value), sets, adds)
            elif (key not in self.raw_form and key != self.raw_custom
                  and value != self.raw_start[key]):
                fid = self._raw_item(r, RAW_FRAME).data(FRAME_ROLE)
                desc = self._raw_item(r, RAW_DESC).text() if fid in WITH_DESC else ""
                self._raw_put(fields, version, key, (fid, desc, value), sets, adds)
        deletes = [k for k in self.raw_deleted if k in fields and k not in back]
        if not (sets or deletes or adds):
            return None
        return {"sets": sets, "deletes": deletes, "adds": adds}

    @staticmethod
    def _raw_put(fields: dict, version: int, key: str, add: tuple, sets: dict, adds: list):
        """One typed value into one file: set where it has the frame (unless it
        holds that already), added where it hasn't and the tag can take it."""
        fid, _desc, value = add
        have = fields.get(key)
        if have is not None:
            if have.editable and have.value != value:
                sets[key] = value
        elif fid in WITH_DESC or fid in id3_frames.addable_frames(version):
            adds.append(add)

    # ── what the tracks become ──────────────────────────────────────────────
    def _toggle_marker(self, marker: str):
        marks = parse_markers(self.markers.text())
        if marker in marks:
            marks.remove(marker)
        else:
            marks.append(marker)
        self.markers.setText(", ".join(marks))

    def _sync_chips(self):
        marks = set(parse_markers(self.markers.text()))
        for m, b in self.chips.items():
            b.setChecked(m in marks)

    def _on_reset(self):
        self.reset_requested = True
        self.accept()

    def accept(self):
        # "Back to the file's tags" drops every edit, a Custom mapping too.
        if (self.custom_mapped_to is not None and self.map_custom is not None
                and not self.reset_requested
                and not self.map_custom(*self.custom_mapped_to)):
            return   # refused, and the window said why: Save can be pressed again
        super().accept()

    def changes_for(self, entry) -> dict:
        """What `entry` should become: only the fields changed in the dialog,
        and for a half-ticked class the track's own say."""
        out = {}
        stars = self.stars.currentData()
        if stars != self.stars_start and stars != KEEP:
            out["rating"] = stars
        if any(self._cls[c].checkState() != self.cls_start[c] for c in CLASSES):
            own = set(entry.classes_ok or ())
            keep = []
            for c in CLASSES:
                state = self._cls[c].checkState()
                if (state == Qt.CheckState.Checked
                        or (state == Qt.CheckState.PartiallyChecked and c in own)):
                    keep.append(c)
            out["classes_ok"] = keep
        state = self.instr.checkState()
        if state != self.instr_start and state != Qt.CheckState.PartiallyChecked:
            out["is_instrumental"] = state == Qt.CheckState.Checked
        if changed_text(self.markers, self.markers_start, self.markers_differ):
            out["comment_tags"] = parse_markers(self.markers.text())
        if changed_text(self.custom, self.custom_start, self.custom_differs):
            out["custom"] = self.custom.text()
        out.update(self._db_changes(entry))
        return out


def changed_text(field: QLineEdit, start: str, differs: bool) -> bool:
    """A text field's value is a change: it reads other than it opened, or the
    tracks differed and it was edited back to empty, which blanks them all."""
    return field.text() != start or (differs and field.isModified())


def with_filename_title(changes: dict | None, path) -> dict | None:
    """`changes` from form_changes for the file at `path`: a title of
    "< filename >" becomes that file's name, without its extension."""
    if not changes or changes.get("title") != FILENAME_TITLE:
        return changes
    return {**changes, "title": Path(path).stem}

