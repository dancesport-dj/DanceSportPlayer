"""📨 The guest requests' window: open or closed, how guests get in, what they
asked for, and what has reached the server so far.

The QR code holds the page's address with the event code after a "#" (see
shared/remote/guest_page.py): scanned, the guest is in. "New code" turns every
older link and photo of the code away. The inbox holds what guests asked for
until the DJ puts a title on the ⭐ wishlist or dismisses it — nothing a guest
sends is played on its own, unless the DJ switches on auto mode: then a
requested title goes into the party list by itself (player/window/main_guest.py).
"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from planner import i18n
from player.dialogs.remote_dialog import add_reach_row, ask_cloudflared, qr_pixmap, server_program
from player.window.main_guest import TITLES_PER_GUEST, guest_qr_url, song_label
from shared.remote import guest_server as gs
from shared.remote import tunnel as tn
from shared.remote.guest_page import DEFAULT_LABELS, DROP_REASONS

QR_SIZE = 220
LOG_BLOCKS = 500


def hint_text(mode: str) -> str:
    """The grey line under the code: who can reach the page, and the firewall."""
    firewall = i18n.t("Nothing turns up in the log when a phone on the Wi-Fi tries? Then "
                      "a firewall on this PC drops it: allow the program below for "
                      "private networks.%s") % ("\n" + server_program())  # a path wraps badly
    if mode == "tunnel":
        reach = i18n.t("The https address works on mobile data too, and on any Wi-Fi. "
                       "It is new on every start — show the fresh QR code.")
    else:
        reach = i18n.t("Guests must be on the same Wi-Fi as this PC — or on its hotspot.")
    return f"{reach} {firewall}"


def inbox_row(item: dict) -> str:
    """One inbox row: when, then the title (and how often asked) or the
    words, then the names the guests gave."""
    count = f"  ×{item['count']}" if item["count"] > 1 else ""
    if item.get("names"):
        count += "  👤 " + ", ".join(item["names"])
    entry = item.get("entry")
    if entry is not None:
        return f"{item['at']}  {song_label(entry)}{count}"
    return f"{item['at']}  💬 {item['text']}{count}"


class GuestDialog(QDialog):
    """Non-modal; the main window keeps one and shows it again."""

    def __init__(self, desk, parent=None):
        super().__init__(parent)
        self.desk = desk
        self.public_seen = ""
        self.setWindowTitle("📨  Guest requests")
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
        scan = QLabel("Guests scan the code with their phone's camera — it opens "
                      "the request page. Or show them the address:")
        scan.setWordWrap(True)
        side.addWidget(scan)
        self.addr = QComboBox()
        self.addr.setToolTip(
            "This PC is on more than one network. The first one is the way to\n"
            "the internet, usually the Wi-Fi the guests are on as well.")
        self.addr.currentIndexChanged.connect(lambda _i: self._show_code())
        side.addWidget(self.addr)
        self.link = QLabel()
        self.link.setOpenExternalLinks(True)
        self.link.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.link.setToolTip("Opens the request page in this PC's browser — a quick "
                              "test that the server answers.")
        side.addWidget(self.link)
        code_row = QHBoxLayout()
        self.code = QLabel()
        self.code.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.code.setStyleSheet("font-size:14px;")
        # Room for the widest code from the start: opened closed, the window is
        # sized for "—", and a code arriving later would be cut by the buttons.
        self.code.ensurePolished()
        widest = i18n.t("Event code: %s") % ("W" * gs.CODE_LENGTH)
        self.code.setMinimumWidth(self.code.fontMetrics().horizontalAdvance(widest))
        code_row.addWidget(self.code, stretch=1)
        self.new_code_btn = QPushButton("New code")
        self.new_code_btn.setToolTip(
            "Make up a new event code — older links and photos of the QR code stop working.")
        self.new_code_btn.clicked.connect(self.desk.new_code)
        code_row.addWidget(self.new_code_btn)
        self.reset_btn = QPushButton("↺  Reset counts")
        self.reset_btn.setToolTip(
            "Every guest may ask for titles again — the code stays, so the QR code\n"
            "and its photos keep working.")
        self.reset_btn.clicked.connect(self.desk.reset_counts)
        code_row.addWidget(self.reset_btn)
        side.addLayout(code_row)
        self.on_presenter = QCheckBox("🖥  Show the QR code on the presenter screen")
        self.on_presenter.setToolTip(
            "While guest requests are open, the presenter screen shows the code in\n"
            "its corner — guests scan it from the floor.")
        self.on_presenter.setChecked(self.desk.presenter_qr_on())
        self.on_presenter.toggled.connect(self.desk.set_presenter_qr)
        side.addWidget(self.on_presenter)
        side.addStretch(1)
        mid.addLayout(side, stretch=1)
        lyt.addLayout(mid)

        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.hint.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.hint.setStyleSheet("color:#666; font-size:11px;")
        lyt.addWidget(self.hint)

        self._add_inbox(lyt)

        lyt.addWidget(QLabel("Log"))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(LOG_BLOCKS)
        self.log.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.log.setMinimumHeight(100)
        lyt.addWidget(self.log)

        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        box.rejected.connect(self.close)
        lyt.addWidget(box)

        for line in desk.log:
            self.log.appendPlainText(line)
        desk.line.connect(self.log.appendPlainText)
        desk.changed.connect(self.refresh)
        self.refresh()

    def _add_mode_row(self, lyt):
        """How guests reach the page: this PC's Wi-Fi, or from anywhere."""
        self.mode = add_reach_row(
            lyt, "Guests reach the page:",
            "Wi-Fi only: guests must be on the same Wi-Fi as this PC, or on its hotspot.\n"
            "Cloudflare tunnel: a public https address leads to this PC as well —\n"
            "no account and no router setup; it changes with every start.\n"
            "Needs the free cloudflared program (asked for on the first start).",
            self.desk.mode(), self.desk.set_mode)

    def _add_inbox(self, lyt):
        """The requests waiting, and the two things the DJ can do with one."""
        self.auto = QCheckBox("🎉  Put requested titles into the party list by themselves")
        self.auto.setToolTip(i18n.t(
            "A requested title takes the place of a planned title of its dance in the\n"
            "next round that has one (a social dance: the next social round), one\n"
            "request per round, guests in turn. ↶ Undo takes it back.\n"
            "Each guest's phone can ask for %d titles; New code or ↺ Reset counts\n"
            "starts again. One network address gets three phones' worth at most,\n"
            "with the tunnel thirty.\n"
            "Wishes in words, and titles the list has no place for, stay in the inbox.")
            % TITLES_PER_GUEST)
        self.auto.setChecked(self.desk.auto_on())
        self.auto.toggled.connect(self.desk.set_auto)
        lyt.addWidget(self.auto)
        lyt.addWidget(QLabel("Inbox"))
        self.shown: list[dict] = []     # the requests in the rows, as last drawn
        self.inbox = QListWidget()
        self.inbox.setMinimumHeight(140)
        self.inbox.currentRowChanged.connect(lambda _r: self._sync_buttons())
        self.inbox.itemDoubleClicked.connect(lambda _i: self._on_take())
        lyt.addWidget(self.inbox, stretch=1)
        btns = QHBoxLayout()
        self.take_btn = QPushButton("⭐  To wishlist")
        self.take_btn.setToolTip("Put the requested title on the first ⭐ wishlist.")
        self.take_btn.clicked.connect(self._on_take)
        btns.addWidget(self.take_btn)
        self.drop_btn = QPushButton("✕  Dismiss")
        self.drop_btn.setToolTip(
            "Take the request out of the inbox. The guest who asked reads the\n"
            "reason picked under \"Your requests\".")
        menu = QMenu(self.drop_btn)
        for code in DROP_REASONS:
            menu.addAction(i18n.t(DEFAULT_LABELS["reason_" + code]),
                           lambda code=code: self._on_drop(code))
        menu.addAction("Other…", self._on_drop_other)
        menu.addSeparator()
        menu.addAction("No reason", lambda: self._on_drop(""))
        # The request the menu was opened on: its guest may take it back while
        # the menu is open, and the selection then moves to another one.
        self._asked: dict | None = None
        menu.aboutToShow.connect(self._remember_asked)
        self.drop_btn.setMenu(menu)
        btns.addWidget(self.drop_btn)
        btns.addStretch(1)
        lyt.addLayout(btns)

    def _on_toggle(self):
        running = self.desk.status()["running"]
        if (not running and self.desk.mode() == "tunnel"
                and tn.find_cloudflared() is None):
            ask_cloudflared(self, self.desk, lambda: self.desk.set_running(True))
            return
        self.desk.set_running(not running)

    def _selected(self) -> dict | None:
        row = self.inbox.currentRow()
        items = self.desk.inbox
        return items[row] if 0 <= row < len(items) else None

    def _on_take(self):
        item = self._selected()
        if item is not None and item.get("entry") is not None:
            self.desk.take(item)

    def _remember_asked(self):
        self._asked = self._selected()

    def _on_drop(self, reason: str, note: str = ""):
        item = self._asked
        if item is not None and any(i is item for i in self.desk.inbox):
            self.desk.drop(item, reason, note)

    def _on_drop_other(self):
        """✕ with the DJ's own words for the guest; Cancel keeps the request."""
        note, ok = QInputDialog.getText(self, "Dismiss", "What the guest reads:")
        if ok:
            self._on_drop("other", note)

    def _sync_buttons(self):
        item = self._selected()
        self.take_btn.setEnabled(item is not None and item.get("entry") is not None)
        self.drop_btn.setEnabled(item is not None)

    def refresh(self):
        """Open or closed, the addresses, the code and the inbox — afresh."""
        st = self.desk.status()
        running = st["running"]
        if running:
            self.status.setText(
                (i18n.t("● Open — port %d, waiting for Cloudflare…") if st["waiting"]
                 else i18n.t("● Open — port %d")) % st["port"])
            self.status.setStyleSheet("font-weight:bold; font-size:14px; color:#1565c0;")
            self.toggle_btn.setText("■  Stop")
        else:
            self.status.setText("○ Closed")
            self.status.setStyleSheet("font-weight:bold; font-size:14px; color:#666;")
            self.toggle_btn.setText("▶  Start")
        self.hint.setText(hint_text(st["mode"]))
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
        self.code.setText(i18n.t("Event code: %s") % (st["code"] or "—"))
        self.new_code_btn.setEnabled(running)
        self.reset_btn.setEnabled(running)
        row = self.inbox.currentRow()
        # A guest taking a request back moves the rows below it up: the
        # selection stays with its request, or its place once that is gone.
        picked = self.shown[row] if 0 <= row < len(self.shown) else None
        self.shown = list(self.desk.inbox)
        row = next((n for n, item in enumerate(self.shown) if item is picked), row)
        self.inbox.clear()
        for item in self.desk.inbox:
            self.inbox.addItem(QListWidgetItem(inbox_row(item)))  # i18n: data — a request
        self.inbox.setCurrentRow(min(row, self.inbox.count() - 1))
        self._sync_buttons()
        self._show_code()

    def _show_code(self):
        st = self.desk.status()
        url = self.addr.currentText()
        if not url:
            self.link.setText("No network found — is this PC on the Wi-Fi?")
            self.qr.setPixmap(QPixmap())
            self.qr.setText("")
            return
        if not st["running"]:
            self.link.setText(f'<a href="{url}">{url}</a>')  # i18n: data — a link
            self.qr.setPixmap(QPixmap())
            self.qr.setText("Press Start — the code to scan shows up here.")
            return
        if st["waiting"]:   # a new way is connecting: no old code to copy meanwhile
            self.link.setText("")
            self.qr.setPixmap(QPixmap())
            self.qr.setText("Connecting… the code to scan shows up as soon as "
                             "guests can reach the page.")
            return
        self.desk.pick_address(url)
        full = guest_qr_url(url, st["code"])
        self.link.setText(f'<a href="{full}">{url}</a>')  # i18n: data — a link
        pix = qr_pixmap(full)
        if pix is None:
            self.qr.setPixmap(QPixmap())
            self.qr.setText("No QR code: the segno package is missing. "
                             "Type the address instead.")
            return
        self.qr.setText("")
        self.qr.setPixmap(pix)
