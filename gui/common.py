"""Shared GUI primitives of the Dancesport Playlist Planner.

Leaf module (imports nothing GUI-side), extracted 1:1 from gui/dialogs/__init__.py in
the big-module split: palette constants, small label/busy/loading
widgets, tooltips and the open-in-player/folder helpers. The drag-enabled
result table and the drop-zone widget family live in gui.drop_widgets. What
the evening uses too (columns, toast, icon, flow layout, audio extensions,
browse folder, playback maths) lives in shared/."""
import html
import logging
import os
import re
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import (
    QEvent,
    QObject,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
)
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from planner import i18n
from planner.generate.scoring import PROVEN_MIN_POP
from planner.generate.warmup import warmup_code
from planner.music.parsing import bpm_source
from planner.music.paths import is_foreign_network
from planner.music.vocals import entry_is_instrumental
from planner.terms import DANCE_SHORT, dance_name  # noqa: F401 (DANCE_SHORT: re-exported)
from shared import ask
from shared.appearance.icons import INK, icon
from shared.audio.audio_files import AUDIO_EXTS
from shared.columns import (
    COL_ALBUM,
    COL_COMMENT,
    COL_CUSTOM,
    COL_FILE,
    COL_HEAT,
    COL_KIDS,
    COL_PLAYS,
    COL_RATING,
)
from shared.widgets import ICON_ICO, app_icon

log = logging.getLogger("dancesport.gui")

# ── Shared GUI-side constants & helpers ───────────────────────────────────────
# Used across the MainWindow concern mixins; kept in this shared leaf module so
# the controller modules never have to import the dancesport_gui facade.

# How many old playlists a title has to appear in before it counts as PROVEN
# rather than rarely played (the ★ pick in 📚 the library and in the
# Similar-Tracks window). The generator's line: one number for both.
PROVEN_MIN_PLAYS = PROVEN_MIN_POP


def sanitize_filename(name: str) -> str:
    """Turn a competition label like 'SEN I LAT' into a safe M3U basename."""
    safe = re.sub(r"[^\w]+", "_", name).strip("_")
    return safe or "Competition"


def apply_taskbar_icon(window) -> None:
    """Force the Windows taskbar button of `window` to use the app icon.

    Qt's setWindowIcon() set in __init__ doesn't always reach the taskbar
    button, because the native window handle (HWND) isn't realised until the
    window is shown — so the main window falls back to the generic Python
    icon even though the startup splash showed ours. Pushing the icon straight
    to the HWND via WM_SETICON (after show()) fixes it reliably. No-op off
    Windows / when the .ico is missing."""
    if sys.platform != "win32" or not ICON_ICO.exists():
        return
    try:
        import ctypes
        # Before winId(): without a window of its own yet, that one would give
        # every part of the parent window a native window too.
        window.create()
        hwnd = int(window.winId())
        user32 = ctypes.windll.user32
        ico = str(ICON_ICO)
        IMAGE_ICON, LR_LOADFROMFILE = 1, 0x00000010
        WM_SETICON, ICON_SMALL, ICON_BIG = 0x0080, 0, 1
        # Load the frame Windows wants for each slot directly from the .ico.
        h_small = user32.LoadImageW(None, ico, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
        h_big = user32.LoadImageW(None, ico, IMAGE_ICON, 32, 32, LR_LOADFROMFILE)
        if h_small:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, h_small)
        if h_big:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, h_big)
    except Exception as ex:
        log.warning("🖼️ Could not push native taskbar icon: %s", ex)


# Windows groups taskbar buttons by this ID. installer/dancesport.iss gives
# its shortcuts the same one (AppUserModelID) — change both together. Bump the
# suffix to bust Windows' per-ID taskbar icon cache when the icon changes.
APP_USER_MODEL_ID = "danceplaylist.ai.planner.v3"


def relaunch_properties(name: str) -> dict[str, str]:
    """What a taskbar pin starts and shows: a build its own exe and the icon
    inside it, a source run this script under the Python that runs it."""
    if getattr(sys, "frozen", False):
        return {"command": f'"{sys.executable}"', "icon": f"{sys.executable},0",
                "name": name}
    python = Path(sys.executable)
    pythonw = python.with_name("pythonw.exe")   # no console window behind it
    if pythonw.exists():
        python = pythonw
    script = Path(sys.argv[0]).resolve()
    return {"command": f'"{python}" "{script}"', "icon": f"{ICON_ICO},0",
            "name": name}


def apply_relaunch_identity(window) -> None:
    """📌 Let a taskbar pin of the main `window` start the app and wear its icon.

    Without this a pin of the running app came out as a white box: under the
    explicit AppUserModelID the shell pins only what a shortcut or the window
    tells it to. No-op off Windows, and off the native platform plugin: an
    offscreen winId is no HWND, and the shell would tag whatever window
    happens to own that number."""
    if sys.platform != "win32" or QGuiApplication.platformName() != "windows":
        return
    try:
        from gui.dialogs import app_mode_of, app_title  # gui.dialogs imports this module
        from shared import taskbar_win32
        name = app_title(app_mode_of(window._settings))
        if not taskbar_win32.set_relaunch_properties(
                int(window.winId()), APP_USER_MODEL_ID, **relaunch_properties(name)):
            log.warning("📌 The shell took no relaunch properties for the taskbar pin")
    except Exception as ex:
        log.warning("📌 Could not set the taskbar pin's relaunch properties: %s", ex)


# Emoji and what rides on them: symbols, variation selectors, joiners.
TITLE_EMOJI_CATEGORIES = {"So", "Sk", "Mn", "Cf", "Cs"}


def plain_title(text: str) -> str:
    """`text` without a leading emoji. The title bar already shows the app
    icon, so "⚙  Settings" there read as two pictures side by side."""
    import unicodedata
    i = 0
    while i < len(text) and unicodedata.category(text[i]) in TITLE_EMOJI_CATEGORIES:
        i += 1
    rest = text[i:].lstrip()
    return rest if i and rest else text


def install_plain_title_hook():
    """Strip the leading emoji from every window title, current and future.

    An event filter on the application rather than 18 edited literals: the
    same strings label the buttons that open those windows and key the German
    catalog, and a title set later (the message boxes, similar_dialog's
    history) is caught too. Returns the filter."""
    from PySide6.QtCore import QEvent, QObject

    class _TitleWatcher(QObject):
        def eventFilter(self, obj, event):
            if (event.type() == QEvent.Type.WindowTitleChange
                    and isinstance(obj, QWidget) and obj.isWindow()):
                title = obj.windowTitle()
                plain = plain_title(title)
                if plain != title:
                    obj.setWindowTitle(plain)
            return False

    app = QApplication.instance()
    watcher = _TitleWatcher(app)
    if app is not None:
        app.installEventFilter(watcher)
    return watcher


def lbl(text: str) -> QLabel:
    return QLabel(text)


# ─────────────────────────────────────────────────────────────────────────────
# Loading Dialog (shown while LibraryLoader runs)
# ─────────────────────────────────────────────────────────────────────────────
class LoadingDialog(QDialog):
    """Modal splash-style dialog shown while the music library is being scanned."""

    def __init__(self, title: str = "DanceSport Planner & Player",
                 version: str = ""):
        # The name depends on the app mode (gui.dialogs.app_title) — passed in
        # rather than imported, since gui.common must never import gui.dialogs.
        # The version (planner.version) sits under it, so the release is on
        # screen from the first second.
        super().__init__(None)
        self.setWindowTitle(title)
        self.setFixedSize(420, 165 if version else 145)
        # Title bar only – no close / min / max buttons
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.CustomizeWindowHint
            | Qt.WindowType.WindowTitleHint
        )

        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(36, 24, 36, 28)
        lyt.setSpacing(12)

        title_lbl = QLabel(title)
        f = title_lbl.font()
        f.setPointSize(13)
        f.setBold(True)
        title_lbl.setFont(f)
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lyt.addWidget(title_lbl)
        if version:
            ver_lbl = QLabel(version)
            ver_lbl.setObjectName("splashVersion")
            ver_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ver_lbl.setStyleSheet("color: #888; font-size: 10px;")
            lyt.addWidget(ver_lbl)

        self.msg = QLabel("Loading music library…")
        # The scan reports "n / total" plus the current file on a second line.
        self.msg.setWordWrap(True)
        self.msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.msg.setStyleSheet("color: #555; font-size: 11px;")
        lyt.addWidget(self.msg)

        bar = QProgressBar()
        bar.setRange(0, 0)      # indeterminate / pulsing animation
        bar.setFixedHeight(7)
        bar.setTextVisible(False)
        lyt.addWidget(bar)
        self.setWindowIcon(app_icon())

    def set_status(self, msg: str):
        self.msg.setText(msg)

    def closeEvent(self, event):
        event.ignore()          # user cannot close it manually


def fmt_duration(seconds: float) -> str:
    """Human-readable duration, e.g. 8m 20s / 1h 03m / 45s."""
    s = int(max(0, seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h:
        return f"{h}h {m:02d}m"
    if m:
        return f"{m}m {sec:02d}s"
    return f"{sec}s"


# ─────────────────────────────────────────────────────────────────────────────
# Busy Dialog (deferred — only appears if an operation runs longer than a delay)
# ─────────────────────────────────────────────────────────────────────────────
class BusyDialog(QDialog):
    """Small centered modal 'please wait' dialog with an indeterminate bar.

    Use `show_after(ms)` to display it only if the work hasn't finished within
    `ms`, and `finish()` when the work completes (cancels the pending show or
    closes the dialog if already visible). Pass `cancelable=True` for a Cancel
    button that emits `cancel_requested`.
    """

    cancel_requested = Signal()

    def __init__(self, parent=None, message="Analyzing…", cancelable=False):
        super().__init__(parent)
        self.setWindowTitle("Please wait")
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        # The layout (SetMinimumSize) drives the height so the multi-line message +
        # detail + cancel button are never clipped, regardless of font/DPI. To also pin
        # the WIDTH (which SetMinimumSize would otherwise shrink to content), we cap the
        # max width and give the bar a min-width strut so the layout minimum == target.
        _WIDTH = 560
        self.setMaximumWidth(_WIDTH)
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.CustomizeWindowHint
            | Qt.WindowType.WindowTitleHint
        )
        self.cancelled = False
        self.shown = False
        self.base_msg = message

        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(24, 20, 24, 20)
        lyt.setSpacing(12)
        lyt.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)
        # Main message: explicit \n line breaks (no word-wrap → correct multi-line sizeHint).
        self.lbl = QLabel(message)
        self.lbl.setTextFormat(Qt.TextFormat.PlainText)   # file/tag text: never rich
        self.lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        lyt.addWidget(self.lbl)
        self.bar = QProgressBar()
        self.bar.setRange(0, 0)            # indeterminate / pulsing (until set_progress)
        self.bar.setTextVisible(False)
        self.bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.bar.setFixedHeight(22)             # tall enough to show the % text
        self.bar.setMinimumWidth(_WIDTH - 48)   # strut: forces dialog to the full width
        lyt.addWidget(self.bar)
        # Secondary line: current file being read (elided to one line if very long)
        self.detail = QLabel("")
        self.detail.setTextFormat(Qt.TextFormat.PlainText)
        self.detail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.detail.setStyleSheet("color: #777; font-size: 10px;")
        self.detail.setMinimumHeight(16)
        lyt.addWidget(self.detail)

        self.cancel_btn: QPushButton | None = None
        if cancelable:
            btn_row = QHBoxLayout()
            btn_row.addStretch()
            self.cancel_btn = QPushButton("Cancel")
            self.cancel_btn.setFixedWidth(110)
            self.cancel_btn.clicked.connect(self.on_cancel)
            btn_row.addWidget(self.cancel_btn)
            btn_row.addStretch()
            lyt.addLayout(btn_row)

    def on_cancel(self):
        if self.cancel_btn:
            self.cancel_btn.setEnabled(False)
            self.cancel_btn.setText("Cancelling…")
        self.cancel_requested.emit()

    def reject(self):
        """ESC: on a cancelable dialog this is a REAL abort request (same as the
        Cancel button) instead of just hiding the window while the work keeps
        running; non-cancelable dialogs keep Qt's hide behavior."""
        if self.cancel_btn is not None:
            self.on_cancel()
            return
        super().reject()

    def set_message(self, msg: str):
        self.base_msg = msg
        self.lbl.setText(msg)
        self._fit_now()

    def _fit_now(self):
        """A line more in the message: grow now, not when the layout's posted
        resize comes round. A quick worker's result can be queued ahead of
        it and keep the GUI thread busy, the second line cut off meanwhile."""
        layout = self.layout()
        if layout is not None:
            layout.activate()

    def set_progress(self, done: int, total: int, detail: str = "", eta_seconds: float = -1.0):
        """Switch the bar to determinate and show 'done/total', a live ETA + current file."""
        if total > 0:
            if self.bar.maximum() != total:
                self.bar.setRange(0, total)
            self.bar.setValue(done)
            self.bar.setTextVisible(True)
            remaining = total - done
            line = i18n.t("%s / %s  (%s left)") % (f"{done:,}", f"{total:,}", f"{remaining:,}")
            if eta_seconds is not None and eta_seconds >= 0:
                line += "\n" + i18n.t("~%s remaining") % fmt_duration(eta_seconds)
            self.lbl.setText(f"{i18n.t(self.base_msg)}\n{line}")
        else:
            # total unknown yet (listing phase) → keep pulsing
            self.bar.setRange(0, 0)
            self.lbl.setText(f"{i18n.t(self.base_msg)}\n" + i18n.t("Listing files…"))
        self._fit_now()
        # Elide a long file name to a single line so the dialog height stays stable.
        avail = max(60, self.detail.width() or (self.width() - 48))
        fm = self.detail.fontMetrics()
        self.detail.setText(fm.elidedText(detail, Qt.TextElideMode.ElideMiddle, avail))

    def show_after(self, ms: int = 500):
        QTimer.singleShot(ms, self._maybe_show)

    def _maybe_show(self):
        if self.cancelled:
            return
        self.adjustSize()   # never shown yet = Qt's default size, not the layout's
        self._center()
        self.show()
        self.shown = True

    def _center(self):
        par = self.parent()
        if isinstance(par, QWidget) and par.isVisible():
            geo = par.window().geometry()
        else:
            geo = QApplication.primaryScreen().availableGeometry()
        self.move(geo.center().x() - self.width() // 2,
                  geo.center().y() - self.height() // 2)

    def finish(self):
        self.cancelled = True
        if self.shown:
            self.accept()
            self.shown = False

    def is_finished(self) -> bool:
        return self.cancelled

    def closeEvent(self, event):
        event.ignore()           # not manually closable; closed via finish()


def busy_slot_taken(win) -> bool:
    """True, with a word in the status bar, while the window's one shared busy
    dialog (`win._busy`) still belongs to a job that is running.

    Every job that parks its dialog there finishes "the" busy dialog when it
    ends. The dialog only blocks the window once it shows, a few hundred ms in,
    so a second job started in that gap would take the slot: the first job's
    end then closed the second one's dialog, and its own, never finished,
    showed up later as a modal box nothing closes. So a job waits its turn."""
    dlg = getattr(win, "_busy", None)
    if isinstance(dlg, BusyDialog) and not dlg.is_finished():
        win.statusBar().showMessage(
            i18n.t("⏳ Still busy with the last job — try again when it is done."))
        return True
    return False


# ─────────────────────────────────────────────────────────────────────────────
# Palette colours (referenced throughout)
# ─────────────────────────────────────────────────────────────────────────────
C_ROUND_BG = QColor(200, 210, 240)   # soft blue-gray header
C_ROUND_FG = QColor(30,  50, 120)   # dark navy text
C_DANCE_BG = QColor(210, 235, 210)  # soft green header
C_DANCE_FG = QColor(30,  90,  30)   # dark green text
C_ROW_EVEN = QColor(255, 255, 255)  # white
C_ROW_ODD = QColor(245, 247, 252)  # very light blue-gray
C_POP_FG = QColor(180, 110,   0)  # dark amber (visible on white)
C_NEW_FG = QColor( 30, 110, 200)  # medium blue
C_SIM_FG = QColor( 20, 130,  50)  # dark green
C_WARN_FG = QColor(200,  30,  30)  # red
C_LEN_WARN_FG = QColor(215, 120,   0)  # orange — ⏱ length needs a second look
C_DEFAULT = QColor( 30,  30,  30)  # near-black


def row_stripe(parity: int) -> QColor:
    """A song row's background: white and light blue-grey by turns."""
    return C_ROW_EVEN if parity % 2 == 0 else C_ROW_ODD


# Columns a KIND of list starts without (header right-click ticks them back on,
# and that choice is then saved). Heat only ever reads "Heat 2" on a deck whose
# dance runs several heats; everywhere else it is 56 px of blank, so it starts
# put away in every kind, decks included. ★ Rating, Custom, File name, Album
# and Comment too: Marcel asked for them hidden until wanted.
DEFAULT_HIDDEN_COLUMNS = {
    "playlist": [COL_HEAT, COL_RATING, COL_CUSTOM, COL_FILE, COL_ALBUM, COL_COMMENT,
                COL_PLAYS, COL_KIDS],
    "wishlist": [COL_HEAT, COL_RATING, COL_CUSTOM, COL_FILE, COL_ALBUM, COL_COMMENT,
                COL_PLAYS, COL_KIDS],
    "party": [COL_HEAT, COL_RATING, COL_CUSTOM, COL_FILE, COL_ALBUM, COL_COMMENT,
             COL_PLAYS, COL_KIDS],
}

# The Custom column's header, in the decks and the library alike.
CUSTOM_HEADER_TIP = ("Custom — a free field per track, typed in the 🏷 editor.\n"
                     "Right-click the header to fill it from an MP3 tag.")


# The 🧒 Kids column's header, in the decks and the library alike.
KIDS_HEADER_TIP = ("Kids — 🚫 not for kids, ✅ fine, ✋ set by hand (right-click a\n"
                   "title → 📝 Show lyrics). Empty: nobody has analysed the lyrics.")


def add_custom_mapping_action(menu, widget) -> None:
    """The header menu's "Map Custom to an MP3 tag…"; the window owns the
    mapping (MusicCheckMixin.map_custom_field)."""
    win = widget.window()
    if not hasattr(win, "map_custom_field"):
        return
    menu.addSeparator()
    menu.addAction("Map Custom to an MP3 tag…").triggered.connect(
        lambda: win.map_custom_field())

def fmt_track_secs(secs: int) -> str:
    """Track/total length as m:ss (or h:mm:ss for round totals over an hour)."""
    secs = int(secs)
    if secs >= 3600:
        return f"{secs // 3600}:{secs % 3600 // 60:02d}:{secs % 60:02d}"
    return f"{secs // 60}:{secs % 60:02d}"


def display_title(e) -> str:
    """What the Title column shows: the ID3 title tag, or the cleaned-up file
    name (`e.title`) when the tag is empty. Display only — `e.title` stays
    what matching and the duplicate keys work on."""
    return (getattr(e, "tag_title", None) or "").strip() or e.title or ""


def bpm_tooltip(e) -> str:
    """The BPM cell's hover text: where the takt came from ('' = unknown)."""
    src = bpm_source(e)
    if src == "name":
        return i18n.t("Tempo from the file name")
    if src == "tag":
        return i18n.t("Tempo from the BPM tag (%s bpm)") % f"{e.tag_bpm:g}"
    if src == "title":
        return i18n.t("Tempo from the title tag")
    return ""


def entry_tooltip(e, sim=None, sim_label: str = "Match", tags=None) -> str:
    """Rich hover description of a track (metadata + where it's used).

    Shared by the Similar-Tracks window. `tags` (sound tags) are
    optional — the similar window passes None.
    """
    esc = lambda s: html.escape(str(s))
    rows = [f"<b>{esc(e.title)}</b>"]
    if getattr(e, "tag_artist", None):
        rows.append(f"<i>{esc(e.tag_artist)}</i>")
    if getattr(e, "tag_album", None):
        rows.append(f"<span style='color:#aaa'>💿 {esc(e.tag_album)}</span>")
    meta = []
    dance = dance_name(warmup_code(e), e.dance or getattr(e, "other_genre", None)
                       or getattr(e, "tag_genre", None) or "")
    if dance:
        meta.append(esc(dance))
    if e.bpm is not None:
        meta.append(f"T{e.bpm}")
    if getattr(e, "year", None):
        meta.append(str(e.year))
    if getattr(e, "is_instrumental", False):
        meta.append(i18n.t("instrumental"))
    elif entry_is_instrumental(e):
        meta.append(i18n.t("instrumental (🎙️ Demucs-measured)")
                    if getattr(e, "vocal_share", None) is not None
                    else i18n.t("instrumental (🎙️ audio-detected)"))
    if getattr(e, "is_xmas", False):
        meta.append(i18n.t("🎄 Christmas"))
    if meta:
        rows.append(" · ".join(meta))
    if tags:
        rows.append("🎧 <b>" + esc(" · ".join(tags)) + "</b>")
    if sim is not None:
        rows.append(f"{esc(i18n.t(sim_label))}: <b>{sim * 100:.1f}%</b>")
    if getattr(e, "classes_ok", None):
        rows.append(i18n.t("Classes: %s") % esc(", ".join(e.classes_ok)))
    if getattr(e, "comment_tags", None):
        rows.append("🏷️ " + esc(", ".join(e.comment_tags)))
    replay_sources = getattr(e, "replay_sources", None)
    if replay_sources:
        rows.append(i18n.t("In these matching past lists:"))
        rows.extend(f"<span style='color:#9c9'>• {esc(src)}</span>"
                    for src in replay_sources[:8])
        if len(replay_sources) > 8:
            rows.append("<span style='color:#888'>%s</span>"
                        % (i18n.t("… +%d more") % (len(replay_sources) - 8)))
    elif getattr(e, "popularity", 0):
        rows.append(i18n.t("In %d of your playlists") % e.popularity)
        class_plays = getattr(e, "class_plays", None)
        if class_plays:
            by_cls = " · ".join(f"{c}×{n}" for c, n in
                                sorted(class_plays.items(), key=lambda kv: -kv[1]))
            rows.append("<span style='color:#888'>%s</span>"
                        % (i18n.t("Played in: %s") % esc(by_cls)))
        if getattr(e, "source_info", ""):
            rows.append(f"<span style='color:#888'>{esc(e.source_info)}</span>")
    rows.append(f"<span style='color:#888; font-size:10px'>{esc(e.path)}</span>")
    return "<div>" + "<br>".join(rows) + "</div>"


# 📂 What a DOUBLE-click on a title does while planning (⚙ Settings → 🔊 Sound,
# 'dblclick_action'): nothing, hand the file to the OS player, or open the 🏷
# Tags editor. Nothing by default: on a Mac the OS player is Apple's Music app,
# which nobody asked for. The editor only opens from 📚 the library and the 🏆
# tree; a deck plays the title in the mini player then, the Similar dialog
# leaves it alone. The right-click entries are not affected.
DBLCLICK_ACTIONS = ("nothing", "external", "tags")
_dblclick_action = "nothing"


def set_dblclick_action(action) -> None:
    global _dblclick_action
    _dblclick_action = action if action in DBLCLICK_ACTIONS else "nothing"


def dblclick_action() -> str:
    return _dblclick_action


def dblclick_opens_external() -> bool:
    return _dblclick_action == "external"


def open_in_default_player(path: Path, parent: QWidget | None = None) -> None:
    """Open a file in the OS default application (music player on Windows)."""
    if path.suffix.lower() not in AUDIO_EXTS:
        log.warning("🚫 Refused to open a non-audio file\n"
                    "path: %s\n"
                    "suffix: %s", path, path.suffix)
        ask.warn(parent, "Open file",
                 i18n.t("This is not an audio file, so it won't be opened:\n%s") % path)
        return
    if is_foreign_network(path):       # counts as missing, its host is not asked
        ask.warn(parent, "Open file", i18n.t("File not found:\n%s") % path)
        return
    open_with_default_app(path, parent)


def open_with_default_app(path: Path, parent: QWidget | None = None) -> None:
    """Open a file the app wrote itself (e.g. the printed PDF) in its OS
    default application. No audio gate: never hand it a path from a playlist."""
    if not path.exists():
        ask.warn(parent, "Open file",
                 i18n.t("File not found:\n%s") % path)
        return
    try:
        if sys.platform == "win32":
            os.startfile(str(path))                      # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception as ex:
        ask.warn(parent, "Open file",
                 i18n.t("Couldn't open the file:\n%s") % ex)


def open_folder(path, parent: QWidget | None = None) -> None:
    """Open a directory in the OS file manager (Explorer / Finder / xdg)."""
    path = Path(path)
    if not path.exists():
        ask.warn(parent, "Open folder", i18n.t("Folder not found:\n%s") % path)
        return
    try:
        if sys.platform == "win32":
            os.startfile(str(path))                      # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception as ex:
        ask.warn(parent, "Open folder",
                 i18n.t("Couldn't open the folder:\n%s") % ex)


def _select_in_explorer_shell(path: Path) -> bool:
    """Windows: highlight `path` in Explorer through the shell's own API.

    Worth the ctypes because `explorer.exe /select` is only a REQUEST to the
    shell, and the shell drops it whenever a window for that folder is already
    open: it raises that window and leaves the selection where it was. So every
    reveal after the first one lands on the folder with nothing picked out —
    which in a folder of a few hundred tracks is no help at all.
    SHOpenFolderAndSelectItems does the selecting itself, open window or not.

    Returns False if the call didn't go through, so the caller can fall back."""
    import ctypes
    from ctypes import wintypes
    try:
        shell32 = ctypes.windll.shell32
        ole32 = ctypes.windll.ole32
        # The default restype is int, which on 64-bit truncates the returned
        # ID-list POINTER into an invalid one — hence the explicit signatures.
        shell32.ILCreateFromPathW.argtypes = [wintypes.LPCWSTR]
        shell32.ILCreateFromPathW.restype = ctypes.c_void_p
        shell32.ILFree.argtypes = [ctypes.c_void_p]
        shell32.ILFree.restype = None
        shell32.SHOpenFolderAndSelectItems.argtypes = [
            ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p, wintypes.DWORD]
        shell32.SHOpenFolderAndSelectItems.restype = ctypes.HRESULT
        # Qt has already put this thread into an apartment, so CoInitialize
        # answers S_FALSE (fine — we hold a reference) or, if Qt chose the other
        # threading model, RPC_E_CHANGED_MODE: negative, and NO reference taken,
        # so uninitialising on the way out would decrement somebody else's.
        hr = ole32.CoInitialize(None)
        try:
            pidl = shell32.ILCreateFromPathW(str(path))
            if not pidl:
                return False
            try:
                shell32.SHOpenFolderAndSelectItems(pidl, 0, None, 0)
            finally:
                shell32.ILFree(pidl)
            return True
        finally:
            if hr >= 0:
                ole32.CoUninitialize()
    except Exception as ex:
        log.debug("📂 Shell reveal unavailable — falling back to explorer.exe\n"
                  "path: %s\n"
                  "error: %s", path, ex)
        return False


def platform_keys(text: str) -> str:
    """A shown shortcut, named as this keyboard names it: Qt's Control is the
    ⌘ key on a Mac, and its delete key is the ⌫ above Return. Takes translated
    text, so the German Strg and Entf go too."""
    if sys.platform != "darwin":
        return text
    text = text.replace("Ctrl", "Cmd").replace("Strg", "Cmd")
    return re.sub(r"\b(?:Del|Entf|Supr)\b", "⌫", text)


def reveal_in_explorer(path, parent: QWidget | None = None) -> None:
    """📂 for a title: like `reveal_own_file`, but one on a foreign share
    counts as missing and its host is not asked."""
    if is_foreign_network(path):
        ask.warn(parent, "Show in Explorer", i18n.t("File not found:\n%s") % path)
        return
    reveal_own_file(path, parent)


def reveal_own_file(path, parent: QWidget | None = None) -> None:
    """Open the OS file manager with the file selected/highlighted (focused).
    Windows: the shell API, falling back to explorer /select; macOS: open -R;
    Linux: open the parent dir. For a file the user picked or saved, on any
    share: never hand it a path from a playlist."""
    path = Path(path)
    if not path.exists():
        ask.warn(parent, "Show in Explorer",
                 i18n.t("File not found:\n%s") % path)
        return
    try:
        if sys.platform == "win32":
            if _select_in_explorer_shell(path):
                return
            # /select needs a single, comma-separated, backslash native path —
            # and explorer.exe parses its own command line, so the quotes have
            # to sit around the PATH alone. Handing Popen a list quotes the
            # whole argument ("/select,F:\my music\…") as soon as the path
            # holds a space, which explorer reads as one folder name, fails to
            # find, and answers by opening Documents. Hence the raw string.
            subprocess.Popen(f'explorer /select,"{os.path.normpath(str(path))}"')
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path.parent)])
    except Exception as ex:
        ask.warn(parent, "Show in Explorer",
                 i18n.t("Couldn't reveal the file:\n%s") % ex)


class CenteredIconHeader(QHeaderView):
    """Header view that centres a section's ICON, not just its text.

    Qt hands the style `iconAlignment = AlignVCenter`, i.e. no horizontal flag,
    so a header item's icon is always drawn hard against the left edge — off to
    one side of the centred values beneath it.
    """

    def initStyleOptionForIndex(self, option, logical_index):
        super().initStyleOptionForIndex(option, logical_index)
        option.iconAlignment = (Qt.AlignmentFlag.AlignCenter
                                if not option.text else Qt.AlignmentFlag.AlignVCenter)


def stopwatch_header(table, col: int, px: int = 6):
    """Swap a result table's ⏱ column caption for the painted stopwatch.

    Every table in the app has the same play-length column, so they all go
    through here and end up with the same glyph, centred over the times below.
    Drawn small: the stopwatch's crown and stem make it read much taller than a
    letter at the same size.
    """
    hh = CenteredIconHeader(Qt.Orientation.Horizontal, table)
    # A hand-built QHeaderView starts with clicking and section highlighting
    # off — QTableWidget's own header turns them on, so restore both.
    hh.setSectionsClickable(True)
    hh.setHighlightSections(True)
    table.setHorizontalHeader(hh)
    item = table.horizontalHeaderItem(col)
    if item is not None:
        item.setText("")
        item.setIcon(icon("stopwatch", px, INK))
    return hh


def set_header_tip(table: QTableWidget, col: int, tip: str) -> None:
    """Tooltip on the header item of `col`, once setHorizontalHeaderLabels made it."""
    item = table.horizontalHeaderItem(col)
    if item is not None:
        item.setToolTip(tip)


class _PlainTip(QObject):
    """Shows the tooltip of the widget it watches on that widget's parent."""

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.ToolTip and obj.toolTip():
            QToolTip.showText(event.globalPos(), obj.toolTip(),
                              obj.parentWidget(), obj.geometry())
            return True
        return super().eventFilter(obj, event)


def plain_tooltip(widget: QWidget) -> None:
    """Draw `widget`'s tooltip like any other tooltip.

    Qt styles a tooltip with the sheet of the widget it belongs to, so a
    selector-less sheet (a bold, padded header strip, a coloured badge) makes
    its tip bold, padded and coloured too. Shown on the parent instead —
    limited to the widget's own rectangle — the tip gets the app's style.
    """
    widget.installEventFilter(_PlainTip(widget))


# ─────────────────────────────────────────────────────────────────────────────
# Drop zone + background workers for "similar from file" and AI suggestions
# ─────────────────────────────────────────────────────────────────────────────
