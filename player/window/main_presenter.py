"""🖥 The presenter screen: opening it, what it shows of the running title and
the ones to come, its timetable, its theme and the monitor it stands on.

Extracted from player/window/main_player.py as a MainWindow mixin.
"""
import logging
import re
import time
from datetime import datetime
from typing import TYPE_CHECKING

from PySide6.QtWidgets import QDialog

from planner import i18n
from planner.settings_defaults import setting
from planner.terms import dance_name, hall_language
from player.audio.mix import desk_duck_pct
from player.presenter.presenter import PAUSE_TEXT, PresenterWindow
from player.presenter.timetable import has_saved_timetable, load_timetable, save_timetable
from player.window.main_pause import live_target
from shared.audio.playback import audible_played_secs
from shared.columns import COL_HEAT
from shared.stores import save_settings
from shared.widgets import show_toast

if TYPE_CHECKING:
    from pathlib import Path

    from gui.table.playlist_table import PlaylistTable
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.player")


# 🖥 From this many seconds left, the presenter screen blinks the remaining
# time red — long enough for the floor to finish the figure they are in.
ENDING_AT = 12.0


def _mmss(secs: float) -> str:
    """Seconds as 01:39 — zero-padded, so the clock doesn't jump in width."""
    s = max(0, int(secs))
    return f"{s // 60:02d}:{s % 60:02d}"


class PresenterMixin(MainWindowHost):
    """🖥 The presenter screen and what it shows."""

    def _toggle_presenter(self, on: bool):
        """🖥 Presenter: open (or close) the hall-sized second screen showing
        the running title, its dance and what comes next."""
        self.presenter_lost = None     # a hand on the toggle decides from here
        if not on:
            if self.presenter is not None:
                self.presenter.close()
            return
        if self.presenter is None:
            self.presenter = PresenterWindow(self.presenter_state, self)
            self.presenter.closed.connect(self._on_presenter_closed)
            # Owned by this window, yet not tied to it as a transient: a
            # window-modal ⚙ Settings then leaves the screen on the other
            # monitor usable, its ✕ and Esc included. create(), not winId():
            # that one gives every part of this window a native window too.
            self.presenter.create()
            self.presenter.windowHandle().setTransientParent(None)  # pyright: ignore[reportArgumentType]  # the stub wants a QWindow, PySide6 takes None
            # 🎛 The optional transport on the screen itself, for the desk that
            # drives the presenter machine — same actions as the player card.
            self.presenter.playing_cb = lambda: self._presenter_desk()._is_player_running()
            self.presenter.now_asked_cb = self._presenter_now_asked
            self.presenter.prevRequested.connect(
                lambda: self._presenter_desk()._preview_skip(-1))
            self.presenter.playPauseRequested.connect(self._presenter_play_pause)
            self.presenter.nextRequested.connect(
                lambda: self._presenter_desk()._on_player_next())
            self.presenter.breakRequested.connect(
                lambda: self._presenter_desk()._on_to_pause())
            self.presenter.duckPressed.connect(
                lambda: self._presenter_desk()._cycle_desk_duck())
            self.presenter.controlsToggled.connect(self._on_presenter_controls)
            self.presenter.lastToggled.connect(self._on_presenter_last)
            self.presenter.set_controls_shown(
                bool(setting(self._settings, "presenter_controls")))
            self.presenter.set_last_played_shown(
                bool(setting(self._settings, "presenter_last_played")))
            self.presenter.set_theme(setting(self._settings, "presenter_theme"),
                                     setting(self._settings, "presenter_picture"),
                                     setting(self._settings, "presenter_picture_style"))
            self.presenter.timetableRequested.connect(self._edit_timetable)
            self.presenter.set_timetable(load_timetable())
            self.presenter.set_now_offset(self.now_offset)
            self.presenter.set_ducked(self._mix.desk != 1.0, self._mix.desk_muted)
            self.presenter.set_duck_level(desk_duck_pct(self._settings))
            guests = getattr(self, "guests", None)
            if guests is not None:   # 📨 open guest requests show their code
                guests.sync_presenter()
        self.presenter.show_on_screen(self._presenter_desk().play_panel.presenter_screen())
        self._refresh_wake_lock()

    def _presenter_play_pause(self):
        desk = self._presenter_desk()
        if desk._big_player:
            desk._big_player.toggle_play()

    def _on_presenter_last(self, on: bool):
        """🕘 The last-played line was switched on the screen itself — remember
        it, the way the transport is remembered."""
        self._settings["presenter_last_played"] = bool(on)
        save_settings(self._settings)

    def _on_presenter_controls(self, on: bool):
        self._settings["presenter_controls"] = bool(on)
        save_settings(self._settings)

    def _on_presenter_closed(self):
        """The window can also go away via Esc or its ✕ — un-press the button.
        A child of this window, a closed one would only hide: it is let go,
        or every reopen would leave one more behind."""
        desk = self._presenter_desk()
        if self.presenter is not None:
            self.presenter.deleteLater()
        self.presenter = None
        desk.play_panel.set_presenter_on(False)
        self._refresh_wake_lock()

    def _edit_timetable(self):
        """🕒 Type the evening's running order. Saved to its own JSON file and
        pushed straight onto an open presenter screen — on the night there is
        no time to close and reopen it."""
        from player.presenter.timetable_dialog import TimetableDialog
        dlg = TimetableDialog(load_timetable() if has_saved_timetable() else None, self,
                              now_offset=self.now_offset)
        dlg.changed.connect(lambda: self._preview_timetable(dlg))
        if dlg.exec() != QDialog.DialogCode.Accepted:
            # Everything typed went onto the screen as it was typed, so a
            # cancelled draft has to be taken off it again.
            self._preview_timetable(None)
            return
        table = dlg.timetable()
        save_timetable(table)
        # The clock the page runs on is not part of the programme and is not
        # saved with it — it belongs to this one evening.
        self.now_offset = dlg.now_offset()
        if self.presenter is not None:
            self.presenter.set_timetable(table)
            self.presenter.set_now_offset(self.now_offset)
        shifted = ""
        if self.now_offset is not None:
            at = datetime.now() + self.now_offset
            shifted = i18n.t(", running at %s") % at.strftime("%H:%M")
        show_toast(self, i18n.t("🕒  Timetable saved — %d entries") % len(table.entries)
                    + (i18n.t(", fading every %ss") % table.rotate_secs
                       if table.rotate else "") + shifted)

    def _preview_timetable(self, dlg):
        """Put a half-typed programme on the presenter screen while the dialog
        is still open — the hall is the only place it can really be judged, and
        walking back to the desk to save between every line is not a thing
        anybody does on the night. `dlg` None puts the saved one back."""
        if self.presenter is None:
            return
        if dlg is None:
            self.presenter.set_timetable(load_timetable())
            self.presenter.set_now_offset(self.now_offset)
        else:
            self.presenter.set_timetable(dlg.timetable())
            self.presenter.set_now_offset(dlg.now_offset())

    def _theme_presenter(self, key: str, picture: str = "", style: dict | None = None):
        """Another palette or picture picked in ⚙ Settings → 🎨 Look: repaint
        an open presenter screen in it. The settings dialog has saved it already."""
        if self.presenter is not None:
            self.presenter.set_theme(key, picture, style)

    @staticmethod
    def _presenter_preview(key: str, picture: str, style: dict, size):
        """🖥 The presenter screen in a look, drawn small for ⚙ Settings."""
        from player.presenter.preview import presenter_preview
        return presenter_preview(key, picture, style, size)

    def _move_presenter(self, index: int):
        """Another monitor picked: move an open presenter screen over, and
        remember the choice for the next time it's opened."""
        desk = self._presenter_desk()
        if self.presenter is not None:
            self.presenter.show_on_screen(index)
        desk._save_play_settings()

    def _on_screen_removed(self, screen):
        """A monitor went away. A presenter standing on it is closed rather
        than left to Windows, which drops a full-screen window onto the desk's
        own screen — over the controls, mid-heat. It comes back with that
        monitor (`_on_screen_added`): a knocked cable is not a decision."""
        desk = self._presenter_desk()
        if self.presenter is None:
            return
        on = self.presenter.screen()
        # The screen itself, not its name: on macOS the name is the model, so
        # two identical monitors share it.
        if on is None or on is not screen:
            return
        desk.play_panel.set_presenter_on(False)   # → _toggle_presenter closes it
        self.presenter_lost = screen.name()
        log.warning("🖥 The presenter's screen was disconnected\n"
                    "screen: %s", screen.name())
        self.statusBar().showMessage(
            "🖥 The presenter's screen was disconnected — it opens again when "
            "the screen is back.", 8000)

    def _on_screen_added(self, screen):
        """The monitor a presenter was closed for is back: put it up again."""
        desk = self._presenter_desk()
        if not self.presenter_lost or screen.name() != self.presenter_lost:
            return
        self.presenter_lost = None
        if self.presenter is not None:
            return      # opened again by hand in the meantime
        desk.play_panel.fill_screens()   # the panel's own refill may come later
        desk.play_panel.set_presenter_on(True)

    @staticmethod
    def _row_dance_name(table: PlaylistTable, row: int) -> str:
        """Spelled-out dance of a grid row ('LW' → 'Langsamer Walzer')."""
        meta = table.row_meta.at(row)
        code = meta.dance if meta is not None else ""
        return dance_name(code, code)

    def _pause_on_screen(self) -> bool:
        """Whether the running auto-advance pause is one the hall should see.

        With the ⏸ switch off the "pause" is zero seconds long — the presenter
        would flash its ⏸ mark for one refresh between two titles, which reads
        as a fault rather than as a break. Extending it by hand (⏱➕) makes it
        a real one, so `_between.shown` is what the desk decided, not the clock."""
        desk = self._presenter_desk()
        return desk._between.pending is not None and desk._between.shown

    def presenter_upcoming(self, count: int) -> list[tuple]:
        """(dance, title) of the next `count` songs after the running one,
        (dance, title, True) for one a 📨 guest asked for: the screen says so."""
        guests = getattr(self, "guests", None)
        asked = guests.asked_paths() if guests is not None else set()
        return [(dance, title, True) if str(path) in asked else (dance, title)
                for dance, title, path in self.upcoming_songs(count)]

    def _presenter_now_asked(self) -> bool:
        """Whether a 📨 guest asked for the title on air (or the one a pause
        without time is about to start): it keeps its letter icon once it
        plays (owner's request, 2026-12-20). Not during a pause the hall sees."""
        guests = getattr(self, "guests", None)
        if guests is None or self._pause_on_screen():
            return False
        desk = self._presenter_desk()
        target = live_target(desk._between.pending)
        path = target[2] if target is not None else desk._playback.path
        return path is not None and str(path) in guests.asked_paths()

    def upcoming_songs(self, count: int) -> list[tuple[str, str, Path]]:
        """(dance, title, file) of the next `count` songs after the running one."""
        return [(self._row_dance_name(table, row), path.stem, path)
                for table, row, path in self._upcoming_rows(count)]

    def _upcoming_rows(self, count: int) -> list:
        """(table, row, path) of the next `count` songs after the running one.
        During the auto-advance pause nothing is playing, so no table can
        resolve a follower — the armed advance is then the first entry."""
        desk = self._presenter_desk()
        out: list = []
        table = None
        for t in self._deckset.all_tables:
            if t.current_play_row >= 0:
                table, row = t, t.current_play_row
                break
        if table is None:
            nxt = live_target(desk._between.pending)
            if nxt is None:
                return out
            table, row, path = nxt
            if self._pause_on_screen():
                out.append((table, row, path))
            # …and without a visible pause the hero line already shows it, so
            # the queue starts behind it instead of naming it twice.
        while len(out) < count:
            row, path = table.next_song_row(row, +1)
            if row < 0 or path is None:
                break
            out.append((table, row, path))
        return out

    def _presenter_last(self) -> tuple[str, str]:
        """(dance, title) of what was played before what the hero line shows.

        While a title runs that is the one remembered from the handover. When
        nothing is sounding — a break, or the moment between two songs where
        the hero already names the one about to start — the title that just
        ended is the last played, and that one is still the loaded one.

        The first title of a list has none. With lists side by side the one
        before may sit next door, but the party list and a list alone start
        with their own first title."""
        desk = self._presenter_desk()
        if ((self._pause_on_screen() or desk._between.pending is not None)
                and desk._playback.path is not None):
            return (dance_name(desk._playback.dance, desk._playback.dance),
                    desk._playback.path.stem)
        table, row = self._playing_row()
        if (table is not None and table.next_song_row(row, -1)[0] < 0
                and (self._deckset.deck_count <= 1 or table.warmup)):
            return "", ""
        return desk.last_played or ("", "")

    def _presenter_times(self) -> tuple[str, str, bool, float]:
        """(played, left, ending, fraction) of the running title — '▶ 01:39' /
        '− 00:38', the flag that makes the presenter blink the last seconds red,
        and how far the progress bar has run. 'left' counts down to whatever
        ends the title: the play length, a 🐂 highlight stop, or the track's own
        end."""
        desk = self._presenter_desk()
        if desk._between.pending is not None:
            if not desk._between.shown:
                # A zero-length pause: the next title is already loading, and
                # the old one's position would be all the player could report.
                return "", "", False, 0.0
            left = max(0.0, desk._between.advance_at - time.monotonic())
            return "", f"−  {_mmss(left)}", False, 0.0
        span = self._presenter_span()
        if span is None:
            return "", "", False, 0.0
        _rate, played, left = span
        total = played + left
        return (f"▶  {_mmss(played)}", f"−  {_mmss(left)}", left <= ENDING_AT,
                played / total if total > 0 else 0.0)

    def _presenter_secs_left(self) -> float | None:
        """Seconds until the title on air ends, or until a timed pause starts
        the next one: the 📨 guest page reads again just after. None while
        nothing runs towards a change."""
        desk = self._presenter_desk()
        if desk._between.pending is not None:
            if not desk._between.shown:
                return None
            return max(0.0, desk._between.advance_at - time.monotonic())
        span = self._presenter_span()
        if span is None or not desk._is_player_running():
            return None
        return max(0.0, span[2])

    def _presenter_span(self) -> tuple[float, float, float] | None:
        """(rate, played, left) in floor seconds of the title the presenter's
        bar runs against, or None when no title is up."""
        desk = self._presenter_desk()
        if desk.player is None or desk._playback.path is None:
            return None
        rate = max(0.01, desk.player.playbackRate())
        pos = desk.player.position() / 1000.0
        played = audible_played_secs(desk.player.position(),
                                     desk._playback.offset_ms, rate,
                                     desk._playback.tempo_shift_secs)
        # Where the big player's countdown ends, read the same way.
        end_ms = desk._title_end().end_ms
        if end_ms is not None:
            left = (end_ms / 1000.0 - pos) / rate
        else:
            dur = desk.player.duration() / 1000.0
            left = (dur - pos) / rate if dur > 0 else 0.0
        return rate, played, max(0.0, left)

    def _seek_fraction(self, fraction: float):
        """📱 Seek to a point on the presenter's bar: 0 is where the music
        started (after a 🔇 skipped intro), 1 is where the title ends — the
        play length, a 🐂 highlight stop, or the file's own end."""
        desk = self._presenter_desk()
        if desk._between.pending is not None:
            return
        span = self._presenter_span()
        if span is None or desk.player is None:
            return
        rate, played, left = span
        heard = max(0.0, min(1.0, fraction)) * (played + left)
        desk.player.setPosition(int(round(
            desk._playback.offset_ms + (heard - desk._playback.tempo_shift_secs) * rate * 1000)))

    def _presenter_heat_suffix(self) -> str:
        """' · Heat 2' for the running title when its row names a heat (the
        Heat column of a competition list), '' otherwise — a dance played once
        in its round, a party list, a backup row. Added to the dance line, so
        the hall and the phone both read it."""
        table, row = self._playing_row()
        if table is None:
            return ""
        item = table.item(row, COL_HEAT)
        text = item.text().strip() if item is not None else ""
        # A backup row writes "↳ backup 1" into that cell: not a heat.
        if not text or text.startswith("↳"):
            return ""
        # The hall's words, like the dance beside it: "Gruppe 2" where the
        # German names are kept, whatever language the table is in.
        number = re.search(r"\d+$", text)
        if number:
            text = i18n.translate("Heat %d", hall_language()) % int(number.group())
        return f" · {text}"

    def presenter_state(self) -> tuple[str, str, tuple[str, str, bool, float],
                                        list[tuple[str, str]], tuple[str, str]]:
        """What the presenter screen shows: (dance, title, times, next songs,
        last played)."""
        desk = self._presenter_desk()
        if self._pause_on_screen():
            now = (PAUSE_TEXT, "")
        elif (target := live_target(desk._between.pending)) is not None:
            # No pause configured — show what is about to start instead of the
            # break mark: the advance fires within a refresh or two, and a ⏸
            # blinking on and off between every two titles reads as a fault.
            table, row, path = target
            now = (self._row_dance_name(table, row), path.stem)
        elif desk._playback.path is not None:
            now = (dance_name(desk._playback.dance, desk._playback.dance)
                   + self._presenter_heat_suffix(), desk._playback.path.stem)
        else:
            now = ("", "")
        return (now[0], now[1], self._presenter_times(),
                self.presenter_upcoming(3), self._presenter_last())
