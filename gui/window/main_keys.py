"""The window's keys: its shortcuts and the app-wide event filter (Ctrl+X / Ctrl+W, Space, drag over a deck tab).

Extracted from dancesport_gui.py as a MainWindow mixin."""

import time
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QAbstractSpinBox, QApplication, QKeySequenceEdit, QLineEdit, QPlainTextEdit

from gui.notepad import NotepadEdit
from gui.table.playlist_table import PlaylistTable

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object


# Fields a key is typed into: Space and Ctrl+X there are the field's own (a
# space, the cut), not the desk's play toggle and dialog close. Every spin box
# counts, the time and double ones too, a 🎛 key-learn field takes any key, and
# so does the 📝 notepad (not every QTextEdit: a read-only one takes no space).
TYPED_INTO = (QLineEdit, QPlainTextEdit, QAbstractSpinBox, QKeySequenceEdit, NotepadEdit)


class KeysMixin(MainWindowHost):
    """The window's keys: its shortcuts and the app-wide event filter (Ctrl+X / Ctrl+W, Space, drag over a deck tab)."""

    def _setup_shortcuts(self):
        """⌨ The window's keyboard shortcuts."""
        # Ctrl+S (STRG+S) — save the currently focused playlist/wishlist as M3U.
        self.save_sc = QShortcut(QKeySequence.StandardKey.Save, self)
        self.save_sc.activated.connect(self._save_focused)
        # Ctrl+Shift+S — 📌 save the whole working session (decks, wishlists, layout).
        self.save_state_sc = QShortcut(QKeySequence("Ctrl+Shift+S"), self)
        self.save_state_sc.activated.connect(self._save_state_now)
        # Ctrl+Shift+Del — empty the focused playlist / wishlist (confirmed),
        # from anywhere in the window; Del does it only with nothing selected.
        # A Mac has only the key above Return.
        self.clear_sc = QShortcut(QKeySequence("Ctrl+Shift+Del"), self)
        self.clear_sc.setKeys([QKeySequence("Ctrl+Shift+Del"),
                                QKeySequence("Ctrl+Shift+Backspace")])
        self.clear_sc.activated.connect(self._clear_focused)
        # Ctrl+Shift+E — ↔ the focused wishlist gets the area, or all come back.
        QShortcut(QKeySequence("Ctrl+Shift+E"), self).activated.connect(
            self._expand_focused_wishlist)
        self._update_wish_counts()   # seed the badges before the first edit

        # Ctrl+Z / Ctrl+Y (+ Ctrl+Shift+Z) — undo/redo editing steps.
        self.undo_sc = QShortcut(QKeySequence.StandardKey.Undo, self)
        self.undo_sc.activated.connect(self._undo)
        self.redo_sc = QShortcut(QKeySequence.StandardKey.Redo, self)
        self.redo_sc.activated.connect(self._redo)
        self.redo_sc2 = QShortcut(QKeySequence("Ctrl+Shift+Z"), self)
        self.redo_sc2.activated.connect(self._redo)

        # ⌨ Desk keys — every Playing-side action on a key of its own
        # (player.window.main_controller). Ctrl+Shift+→ / ← are ⏭ / ⏮ by default:
        # the operator's hands are on the deck, not on the card, and during a
        # pause the next title is the only thing worth reaching for. One
        # modifier above the deck's Ctrl+←/→, which seeks INSIDE the song.
        self._init_desk_keys()

        # F1 — shortcut cheat sheet (also via the ❔ toolbar button).
        self.help_sc = QShortcut(QKeySequence("F1"), self)
        self.help_sc.activated.connect(self._show_shortcuts)
        # F12 — ⚙ Settings, to hit without looking; Ctrl+Alt+S as in the
        # JetBrains IDEs.
        for key in ("F12", "Ctrl+Alt+S"):
            QShortcut(QKeySequence(key), self).activated.connect(
                lambda: self._open_settings())
        # F11 — ⛶ fullscreen, with the clock in the status bar.
        self._setup_fullscreen()

        # Ctrl+X (and Ctrl+W, which is what every other window on the desk
        # answers to) closes the active dialog — or, on the main window, the
        # preview mini player (never the app itself). An app-wide event filter
        # handles it so every dialog is covered without wiring each one; text
        # inputs keep Ctrl+X for "cut" (they're skipped in eventFilter).
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

    def _closeMiniPlayer(self):
        """Close the visible mini player and stop it; False if none is showing."""
        desk = self._acting_desk()
        cue = self._cue_player()
        if cue is not None and cue.view.isVisible():
            cue.stop()                # 🎧 the pre-listen's mini player
            return True
        if self.preview and self.preview.isVisible():
            desk._on_stop_btn()       # close mini player + stop playback
            return True
        return False

    def eventFilter(self, obj, event):
        """App-wide Ctrl+X / Ctrl+W → close the active dialog; on the main window it only
        dismisses the preview mini player (stop + hide) and NEVER quits the app.
        Skips text-editing widgets so Ctrl+X still cuts text there (line edits,
        the search box, spin boxes…)."""
        # Drag-hover over a deck tab → flip the 8-deck view to that group so the
        # track can be dropped onto one of its 4 decks. The tab bar accepts the
        # drag only to keep the hover events flowing; it never takes the drop.
        if event.type() in (QEvent.Type.DragEnter, QEvent.Type.DragMove):
            for tabs in (self.grid.deck_tabs, self.grid.day_tabs):
                tb = tabs.tabBar()
                if obj is tb:
                    idx = tb.tabAt(event.position().toPoint())
                    if idx >= 0 and idx != tabs.currentIndex():
                        tabs.setCurrentIndex(idx)
                    event.acceptProposedAction()
                    return True
        # Double-click on the 📅 tab → rename it to the competition name; on a
        # Group A–D / E–H tab → give it a name of its own.
        if event.type() == QEvent.Type.MouseButtonDblClick:
            tb = self.grid.deck_tabs.tabBar()
            if obj is tb:
                idx = tb.tabAt(event.position().toPoint())
                if idx == self.grid.day_page():
                    self._rename_day_tab()
                    return True
                if idx in (self.grid.group_page(), self.grid.group_page(True)):
                    self._rename_group_tab(idx)
                    return True
        # Right-click on a deck tab → 📅: save-competitions / clear / rename /
        # close menu; Group A–D / E–H: clear-that-page menu. Beside the tabs
        # (the bar spans the whole width) → open a 📅 tab.
        if event.type() == QEvent.Type.ContextMenu:
            tb = self.grid.deck_tabs.tabBar()
            if obj is tb:
                idx = tb.tabAt(event.pos())
                if idx == self.grid.day_page():
                    self._day_tab_menu(event.globalPos())
                    return True
                if idx in (self.grid.group_page(), self.grid.group_page(True)):
                    self._group_tab_menu(idx, event.globalPos())
                    return True
                self._tab_strip_menu(event.globalPos())
                return True
        if event.type() == QEvent.Type.KeyPress:
            desk = self._acting_desk()
            # Space (Playing mode): global play/pause of the big player, whatever has
            # focus — so it works without first selecting the playing row. Skips text
            # fields (and the search box) so typing a space still works there, and a
            # list other than the one playing with a title selected: a 🎯 focus key
            # went there to start that title, and its own Space does.
            if (event.key() == Qt.Key.Key_Space
                    and event.modifiers() == Qt.KeyboardModifier.NoModifier
                    and not event.isAutoRepeat()
                    and self._is_playing_mode() and desk._big_player
                    and QApplication.activeWindow() is self):
                fw = QApplication.focusWidget()
                lib_table = self.lib_browser.table
                if fw is lib_table:
                    picked = lib_table.currentRow() >= 0
                else:
                    picked = (isinstance(fw, PlaylistTable)
                              and fw in self._deckset.all_tables
                              and fw.selected_song_row()[0] >= 0)
                if (not isinstance(fw, TYPED_INTO)
                        and not (picked and fw is not self._engine_list())):
                    # A double tap is one press, not play-then-pause; the
                    # swallowed tap still must not reach the focused widget.
                    now = time.monotonic()
                    if now - self.space_at >= QApplication.doubleClickInterval() / 1000:
                        self.space_at = now
                        desk._big_player.toggle_play()
                    return True
            # Esc closes a visible mini player too (and only then, so it keeps its
            # other jobs). Never while typing: Esc there belongs to the field.
            if (event.key() == Qt.Key.Key_Escape
                    and event.modifiers() == Qt.KeyboardModifier.NoModifier
                    and QApplication.activeWindow() is self
                    and not isinstance(QApplication.focusWidget(), TYPED_INTO)
                    and self._closeMiniPlayer()):
                return True
            if (event.key() in (Qt.Key.Key_X, Qt.Key.Key_W)
                    and (event.modifiers() & Qt.KeyboardModifier.ControlModifier)
                    and not (event.modifiers() & (Qt.KeyboardModifier.ShiftModifier
                                                  | Qt.KeyboardModifier.AltModifier))):
                fw = QApplication.focusWidget()
                # Only Ctrl+X means anything in a text field (cut) — Ctrl+W
                # closes the dialog from wherever the cursor happens to be,
                # except a 🎛 key-learn field, which learns any key at all.
                if (not isinstance(fw, QKeySequenceEdit)
                        and (event.key() == Qt.Key.Key_W
                             or not isinstance(fw, TYPED_INTO))):
                    win = QApplication.activeWindow()
                    if win is self:
                        self._closeMiniPlayer()
                        return True               # swallow — never close the app
                    if win is not None:
                        win.close()
                        return True
        # Not super(): QObject.eventFilter only returns False, but it type-checks
        # `obj` — and an app-wide filter can be handed a stale non-QObject wrapper
        # (a QWidgetItem), whose TypeError then poisons every filter after it.
        return False
