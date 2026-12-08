"""📱 The phone remote's window: is the server up, how the phone gets in, and
what has reached it so far.

Start / Stop holds for this run of the app only: closing the app stops the
server, and the next launch starts without one. The QR code holds the address with the PIN after a
"#" (see shared/remote/remote_page.py): scanned, the phone is in without typing.
The log shows every page opened, login, wrong PIN and command — so when the
phone shows nothing and the log stays empty too, the request never got here,
and the firewall hint below says where to look. Away from the Wi-Fi, a
Cloudflare tunnel gives the remote a public address (player/window/main_remote.py).
"""
import html
import sys
from pathlib import Path

import shiboken6
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFontDatabase, QImage, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QProgressDialog,
    QPushButton,
    QVBoxLayout,
)

from planner import config, i18n
from player.window.main_remote import qr_url
from shared import ask
from shared.remote import tunnel as tn

CLOUDFLARED_PAGE = "https://github.com/cloudflare/cloudflared/releases"
QR_SIZE = 220
QR_BORDER = 4          # the quiet zone a scanner needs, in modules
LOG_BLOCKS = 500


def qr_pixmap(text: str, size: int = QR_SIZE) -> QPixmap | None:
    """`text` as a QR code, black on white, about `size` pixels square.
    None without segno — the window then shows the address only."""
    try:
        import segno
    except ImportError:
        return None
    matrix = segno.make(text, error="m").matrix
    cells = len(matrix) + 2 * QR_BORDER
    img = QImage(cells, cells, QImage.Format.Format_RGB32)
    img.fill(QColor("white"))
    black = QColor("black").rgb()
    for y, row in enumerate(matrix):
        for x, dark in enumerate(row):
            if dark:
                img.setPixel(x + QR_BORDER, y + QR_BORDER, black)
    # Whole pixels per module, or the scaled code blurs at its edges.
    side = cells * max(1, size // cells)
    return QPixmap.fromImage(img.scaled(side, side, Qt.AspectRatioMode.IgnoreAspectRatio,
                                        Qt.TransformationMode.FastTransformation))


def server_program() -> str:
    """The program a firewall has to let in: the one that listens."""
    if getattr(sys, "frozen", False):
        return sys.executable
    # A venv's python.exe only starts the real one, which then listens.
    return getattr(sys, "_base_executable", sys.executable)


def add_reach_row(lyt, label: str, tooltip: str, current: str, on_change) -> QComboBox:
    """The "reach it by" row of the 📱 remote and the 📨 guest window: Wi-Fi
    only, or the Cloudflare tunnel too. Starts on `current` ("wifi" /
    "tunnel") and hands every pick to `on_change`."""
    row = QHBoxLayout()
    row.addWidget(QLabel(label))
    mode = QComboBox()
    mode.addItem("Wi-Fi only", "wifi")
    mode.addItem("Wi-Fi and mobile data (Cloudflare tunnel)", "tunnel")
    mode.setToolTip(tooltip)
    mode.setCurrentIndex(max(0, mode.findData(current)))
    mode.currentIndexChanged.connect(lambda _i: on_change(mode.currentData()))
    row.addWidget(mode, stretch=1)
    lyt.addLayout(row)
    return mode


def ask_cloudflared(parent, fetcher, then):
    """No cloudflared yet: fetch it now, or say where to put it. `fetcher`
    downloads it (the 📨 guest desk: fetch_cloudflared, fetch_progress,
    fetch_done); `then()` runs once it is there."""
    answer = ask.confirm(parent, "cloudflared",
        i18n.t("The tunnel needs Cloudflare's free cloudflared program (about "
               "55 MB). Download it now from Cloudflare's releases on GitHub?\n\n"
               "It goes to: %s") % config.APP_DIR)
    if answer:
        _fetch_cloudflared(parent, fetcher, then)
        return
    ask.inform(
        parent, "cloudflared",
        i18n.t("Then download cloudflared yourself from\n%s\nand put it next to "
               "the program, as %s in:\n%s\n\nUntil then choose Wi-Fi only.")
        % (CLOUDFLARED_PAGE, tn.binary_name(), config.INSTALL_DIR))


def _install_by_hand(error: str) -> str:
    """Rich text after a failed download: where to get cloudflared, which
    file to take, and where to put it so find_cloudflared sees it."""
    asset = tn.asset_name() or tn.binary_name()
    lines = [html.escape(i18n.t("The download failed: %s") % error), "",
             i18n.t("Download it yourself instead from "
                    "<a href=\"%s\">Cloudflare's releases on GitHub</a>:") % CLOUDFLARED_PAGE]
    if sys.platform == "darwin":
        lines.append(i18n.t("Take <b>%s</b>, double-click it to unpack it, and put "
                            "the <b>cloudflared</b> inside into:") % asset)
    else:
        lines.append(i18n.t("Take <b>%s</b> and save it as <b>%s</b> in:")
                     % (asset, tn.binary_name()))
    folder = Path(config.APP_DIR)
    lines.append(html.escape(str(folder)))
    if sys.platform.startswith("linux"):
        lines.append(i18n.t("Then make it runnable: <code>chmod +x %s</code>")
                     % html.escape(str(folder / tn.binary_name())))
    if sys.platform == "darwin":
        lines += ["", i18n.t("Or, with Homebrew: <code>brew install cloudflared</code>")]
    lines += ["", i18n.t("Then start again. Until then choose Wi-Fi only.")]
    return "<br>".join(lines)


def _fetch_cloudflared(parent, fetcher, then):
    busy = QProgressDialog(i18n.t("Downloading cloudflared…"), "", 0, 0, parent)
    busy.setCancelButton(None)        # a download cannot be called back halfway
    busy.setWindowTitle("cloudflared")
    busy.setMinimumDuration(0)

    def alive() -> bool:
        """The window the fetch was started from, and its progress dialog with
        it — both gone when it was closed while the bytes still came in (the
        📱 window hangs off ⚙ Settings and goes when that does)."""
        return shiboken6.isValid(parent) and shiboken6.isValid(busy)

    def progress(done, total):
        if total and alive():
            busy.setMaximum(total)
            busy.setValue(done)

    def finished(path, error):
        fetcher.fetch_progress.disconnect(progress)
        fetcher.fetch_done.disconnect(finished)
        if not alive():
            # Nothing left to show the download on, but it still has to take
            # effect: Start was pressed, and this is the only word of it.
            if path:
                then()
            return
        busy.close()
        if path:
            then()
        else:
            box = QMessageBox(QMessageBox.Icon.Warning, "cloudflared",
                              _install_by_hand(error), parent=parent)
            box.setTextFormat(Qt.TextFormat.RichText)
            box.exec()
    fetcher.fetch_progress.connect(progress)
    fetcher.fetch_done.connect(finished)
    busy.show()
    fetcher.fetch_cloudflared()


class RemoteDialog(QDialog):
    """Non-modal; the main window keeps one and shows it again."""

    def __init__(self, host, parent=None):
        super().__init__(parent)
        self.host = host
        self.public_seen = ""
        self.setWindowTitle("📱  Phone remote")
        self.setMinimumWidth(560)
        lyt = QVBoxLayout(self)

        top = QHBoxLayout()
        self.status = QLabel()
        self.status.setStyleSheet("font-weight:bold; font-size:14px;")
        top.addWidget(self.status, stretch=1)
        self.toggle_btn = QPushButton()
        self.toggle_btn.setMinimumWidth(110)
        self.toggle_btn.clicked.connect(self._on_toggle)
        top.addWidget(self.toggle_btn)
        lyt.addLayout(top)
        self._add_mode_row(lyt)

        mid = QHBoxLayout()
        self.qr = QLabel()
        self.qr.setFixedSize(QR_SIZE + 12, QR_SIZE + 12)
        self.qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr.setWordWrap(True)
        self.qr.setStyleSheet("background:white; color:#666; border:1px solid #ccc;")
        mid.addWidget(self.qr)
        side = QVBoxLayout()
        scan = QLabel("Scan the code with the phone's camera — it opens "
                      "the remote, logged in. Or type the address:")
        scan.setWordWrap(True)
        side.addWidget(scan)
        self.addr = QComboBox()
        self.addr.setToolTip(
            "This PC is on more than one network. The first one is the way to\n"
            "the internet, usually the Wi-Fi the phone is on as well.")
        self.addr.currentIndexChanged.connect(lambda _i: self._show_code())
        side.addWidget(self.addr)
        self.link = QLabel()
        self.link.setOpenExternalLinks(True)
        self.link.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.link.setToolTip("Opens the remote in this PC's browser — a quick test "
                              "that the server answers.")
        side.addWidget(self.link)
        pin_row = QHBoxLayout()
        self.pin = QLabel()
        self.pin.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.pin.setStyleSheet("font-size:14px;")
        pin_row.addWidget(self.pin, stretch=1)
        self.new_pin_btn = QPushButton("New PIN")
        self.new_pin_btn.setToolTip(
            "Make up a new PIN — phones that know the old one have to enter it again.")
        self.new_pin_btn.clicked.connect(self.host.new_remote_pin)
        pin_row.addWidget(self.new_pin_btn)
        side.addLayout(pin_row)
        side.addStretch(1)
        mid.addLayout(side, stretch=1)
        lyt.addLayout(mid)

        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.hint.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.hint.setStyleSheet("color:#666; font-size:11px;")
        lyt.addWidget(self.hint)

        lyt.addWidget(QLabel("Log"))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(LOG_BLOCKS)
        self.log.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.log.setMinimumHeight(160)
        lyt.addWidget(self.log, stretch=1)

        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        box.rejected.connect(self.close)
        lyt.addWidget(box)

        for line in host.remote_log():
            self.log.appendPlainText(line)
        hub = host.remote_hub()
        hub.line.connect(self.log.appendPlainText)
        hub.changed.connect(self.refresh)
        self.refresh()

    def _add_mode_row(self, lyt):
        """How the phone reaches the desk: this PC's Wi-Fi, or from anywhere."""
        self.mode = add_reach_row(
            lyt, "The phone reaches the desk:",
            "Wi-Fi only: the phone must be on the same Wi-Fi as this PC, or on its hotspot.\n"
            "Cloudflare tunnel: a public https address leads to this PC as well —\n"
            "no account and no router setup; it changes with every start, and\n"
            "the PIN grows to 8 digits. Needs the free cloudflared program.",
            self.host.remote_mode(), self.host.set_remote_mode)

    def _on_toggle(self):
        running = self.host.remote_status()["running"]
        if (not running and self.host.remote_mode() == "tunnel"
                and tn.find_cloudflared() is None):
            ask_cloudflared(self, self.host.guest_desk(),
                            lambda: self.host.set_remote_running(True))
            return
        self.host.set_remote_running(not running)

    def _hint_text(self, mode: str) -> str:
        """The grey line under the code: who can reach the remote, and the firewall."""
        if mode == "tunnel":
            return i18n.t("The https address works on mobile data too, and on any "
                          "Wi-Fi. It is new on every start — scan the fresh QR code. "
                          "Whoever has the address still needs the PIN.")
        return (i18n.t("On Wi-Fi the PIN travels unencrypted: anyone on the same network "
                       "can read it. On a network you do not trust, use the Cloudflare "
                       "tunnel.") + "\n\n"
                + i18n.t("Nothing turns up in the log when the phone tries? Then a firewall "
                       "on this PC drops it: allow the program below for private networks "
                       "(Windows Defender Firewall, or your security suite's own, e.g. "
                       "Norton → Firewall → Program Control). The phone must be on the "
                       "same Wi-Fi.%s")
                % ("\n" + server_program()))   # its own line: a path wraps badly

    def refresh(self):
        """Running or not, the addresses and the PIN — from the host, afresh."""
        st = self.host.remote_status()
        running = st["running"]
        if running:
            self.status.setText(
                (i18n.t("● Running — port %d, waiting for Cloudflare…") if st["waiting"]
                 else i18n.t("● Running — port %d")) % st["port"])
            self.status.setStyleSheet("font-weight:bold; font-size:14px; color:#2e7d32;")
            self.toggle_btn.setText("■  Stop")
        else:
            self.status.setText("○ Stopped")
            self.status.setStyleSheet("font-weight:bold; font-size:14px; color:#666;")
            self.toggle_btn.setText("▶  Start")
        self.hint.setText(self._hint_text(st["mode"]))
        keep = self.addr.currentText()
        if st["public"] != self.public_seen:   # a new public address: show it first
            self.public_seen = st["public"]
            keep = st["public"] or keep
        self.addr.blockSignals(True)
        self.addr.clear()
        for url in st["urls"]:
            self.addr.addItem(url)  # i18n: data — an address
        self.addr.setCurrentIndex(max(0, self.addr.findText(keep)))
        self.addr.blockSignals(False)
        self.addr.setVisible(len(st["urls"]) > 1)
        # i18n: data — "PIN" reads the same in German
        self.pin.setText(f"PIN: {st['pin']}")
        self.new_pin_btn.setEnabled(running)
        self._show_code()

    def _show_code(self):
        st = self.host.remote_status()
        url = self.addr.currentText()
        if not url:
            self.link.setText("No network found — is this PC on the Wi-Fi?")
            self.qr.setPixmap(QPixmap())
            self.qr.setText("")
            return
        self.link.setText(f'<a href="{url}">{url}</a>')  # i18n: data — a link
        if not st["running"]:
            self.qr.setPixmap(QPixmap())
            self.qr.setText("Press Start — the code to scan shows up here.")
            return
        if st["waiting"]:   # the tunnel is connecting: no address to scan yet
            self.link.setText("")
            self.qr.setPixmap(QPixmap())
            self.qr.setText("Connecting… the code to scan shows up as soon as "
                             "the phone can reach the desk.")
            return
        pix = qr_pixmap(qr_url(url, st["pin"]))
        if pix is None:
            self.qr.setPixmap(QPixmap())
            self.qr.setText("No QR code: the segno package is missing. "
                             "Type the address instead.")
            return
        self.qr.setText("")
        self.qr.setPixmap(pix)
