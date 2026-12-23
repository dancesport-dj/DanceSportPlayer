"""🎛 Cartwall wiring: the dock, the toolbar toggle and cartwall.json.

Only wiring lives here. Every Qt event handler belongs to the widgets in
player.widgets.cartwall and cart_pad — QMainWindow comes first in MainWindow's bases, so anything Qt
delivers by virtual dispatch would never reach a mixin method.
"""
import logging
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDockWidget

from planner import i18n
from planner.dances import Dance
from planner.music.paths import resolve_file
from planner.playing import cartwall as pc
from planner.playing import play_log
from planner.settings_defaults import setting
from player.audio.cart_voices import CartVoices
from player.audio.mix import cart_duck_level, cart_pad_duck_level
from player.audio.play_log_writer import Play, post_play
from player.widgets.cartwall import CartwallWidget
from player.window.main_audio import pendingWork
from player.window.main_pause import live_target
from shared.audio.audio_probes import (
    LoudnessWorker,
    SilenceWorker,
    detect_edge_silence,
    find_ffmpeg,
)
from shared.stores import CARTWALL, load_cartwall_file, save_cartwall_file, save_settings

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object
if TYPE_CHECKING:
    from PySide6.QtMultimedia import QMediaPlayer
    HAS_MULTIMEDIA = True
else:
    try:
        from PySide6.QtMultimedia import QMediaPlayer
        HAS_MULTIMEDIA = True
    except ImportError:
        QMediaPlayer = None
        HAS_MULTIMEDIA = False

log = logging.getLogger("dancesport.gui.cartwall")

CART_DOCK = "cartwall_dock"     # objectName — QMainWindow.restoreState needs one


def paso_comes_next(between) -> bool:
    """The armed auto-advance (`between.pending`) starts a Paso Doble."""
    nxt = live_target(between.pending) if between is not None else None
    if nxt is None:
        return False
    meta = nxt[0].row_meta.at(nxt[1])
    return meta is not None and meta.dance == Dance.PD


def title_follows_at_once(between) -> bool:
    """The armed auto-advance has no pause: the next title is on its way,
    even while it still waits a second for its loudness to be measured."""
    return between is not None and between.pending is not None and not between.shown


class CartwallMixin(MainWindowHost):
    """The 🎛 sample-pad wall: pads that fire over the running deck music."""

    def _build_cartwall(self):
        """Create the wall, its dock and its audio pool, and load the saved wall."""
        self.cartwall = CartwallWidget()
        self.cartwall.keysRequested.connect(
            lambda: self.open_desk_keys_window(over=self.cartwall, tab=1))
        self.cartwall.settingsRequested.connect(
            lambda: self._open_settings(open_tab="cartwall"))
        self.cartwall.padClicked.connect(self._on_pad_clicked)
        self.cartwall.changed.connect(self._save_cartwall)
        self.cartwall.stopAll.connect(self._on_cart_stop_all)
        self.cartwall.padRefreshed.connect(self._on_cart_pad_refreshed)
        self.cartwall.previewVolume.connect(self._on_cart_preview_volume)
        self.cartwall.previewFire.connect(self._on_cart_preview_fire)
        self.cartwall.fadeChanged.connect(self._on_cart_wall_fade)
        self.cartwall.set_level(self._mix.cart)
        self.cartwall.levelChanged.connect(self._set_cart_volume)
        self.cartwall.muteChanged.connect(self._set_cart_muted)
        self.cartwall.set_vol_buttons_shown(
            setting(self._settings, "vol_buttons") is not False)

        # A dock rather than a tab: the wall has to sit BESIDE the playlists —
        # you fire a Tusch while looking at the running heat, not instead of it.
        # Dockable to any edge, floatable onto a second screen, and the splitter
        # between it and the decks resizes it.
        self.cart_dock = QDockWidget("🎛  Cartwall", self)
        self.cart_dock.setObjectName(CART_DOCK)
        self.cart_dock.setWidget(self.cartwall)
        self.cart_dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.cart_dock)
        self._wire_cart_dock()
        self.cart_dock.setVisible(self.cartwall_shown)

        if any(desk.player is not None for desk in self.desks):
            self.cart_voices = CartVoices(self)
            self.cart_voices.padStopped.connect(self._on_cart_pad_stopped)
            self.cart_voices.padEnded.connect(self._on_cart_pad_ended)
            self.cart_voices.padFailed.connect(self._on_cart_pad_failed)
            self.cart_voices.padPlayed.connect(self._on_cart_pad_played)
            self.cart_voices.padFading.connect(self.cartwall.set_fading)
            self.cart_voices.padHeld.connect(self.cartwall.set_held)
            self.cart_voices.bedsBack.connect(self._on_beds_back)
            self.cart_voices.padTick.connect(self._on_cart_tick)
            self.cart_voices.activeChanged.connect(self._on_cart_active)
            self.cart_voices.activeChanged.connect(self.audio_device.on_activity)
            self.cart_voices.duckChanged.connect(self._on_cart_duck_changed)
            self.cart_voices.wantsDevice.connect(self.audio_device.ensure)
            self.cart_voices.wantsSilences.connect(
                lambda path: self._arm_pad_silences(Path(path)))
            self.cart_voices.wantsEdges.connect(
                lambda path: self._arm_pad_edges(Path(path)))
            self.cart_voices.wantsLoudness.connect(self._arm_pad_loudness)
            self.audio_device.sync()   # 🔊 the wall's own output, if one is chosen
            self.cartwall.padsMoved.connect(self.cart_voices.rekey)
            self.cartwall.padCleared.connect(self.cart_voices.stop)
            self.cartwall.padSeekRequested.connect(self.cart_voices.seek)
            self.cartwall.louderAtTop.connect(self.cart_voices.take_back_cut)
            self._apply_every_volume()   # push the desk level into the fresh pool
            self.apply_cart_settings()
        self._load_cartwall()

    # ── the dock and the toolbar toggle ──────────────────────────────────────
    def _wire_cart_dock(self):
        """Everything the dock and the wall have to tell each other."""
        self.cart_dock.visibilityChanged.connect(self._on_cart_dock_visibility)
        self.cart_dock.dockLocationChanged.connect(self._on_cart_dock_moved)
        # Dragged out or put back — by the title bar or by 📌, both arrive here,
        # so the button is never left standing on a wall that is already docked.
        self.cart_dock.topLevelChanged.connect(self.cartwall.set_floating)
        self.cartwall.dockRequested.connect(self._on_cart_dock_back)
        self.cartwall.set_floating(self.cart_dock.isFloating())

    def _on_cart_dock_back(self):
        """📌 on the wall: snap the floating wall back into the main window.

        Qt puts it back at the edge it last sat at. The window is raised with
        it — the wall may have been floating on a second screen, and the main
        window behind everything else there."""
        if not self.cart_dock.isFloating():
            return
        self.cart_dock.setFloating(False)
        self.raise_()
        self.statusBar().showMessage("📌 Cartwall docked")
        log.info("📌 Cartwall snapped back\n"
                 "area: %s", self.dockWidgetArea(self.cart_dock).name)

    def _on_cartwall_toggled(self, on: bool):
        self.cartwall_shown = bool(on)
        self._settings["cartwall_pane"] = self.cartwall_shown
        save_settings(self._settings)
        self.cart_dock.setVisible(self.cartwall_shown)
        if on:
            self.cartwall.refresh_missing()
        self.statusBar().showMessage(
            "🎛 Cartwall shown" if on else "🎛 Cartwall hidden")

    def _on_cart_dock_visibility(self, visible: bool):
        """Closing the dock with its own ✕ has to leave the toolbar toggle telling
        the truth. Ignored while the window is not up yet or is minimised — Qt
        calls every dock invisible then, and neither is the user closing one."""
        if (not self.isVisible() or self.isMinimized()
                or visible == self.cart_btn.isChecked()):
            return
        self.cart_btn.setChecked(visible)      # runs _on_cartwall_toggled

    def _on_cart_dock_moved(self, area):
        """A side edge gives the wall height and no width, a top or bottom edge
        the other way round — so the wall turns to match. pc.transpose carries
        the pads along, so dragging it back restores the wall exactly."""
        side = area in (Qt.DockWidgetArea.LeftDockWidgetArea,
                        Qt.DockWidgetArea.RightDockWidgetArea)
        # Not an edit: the startup dock restore lands here too, and a file this
        # build could not read must survive it.
        self.cart_turning = True
        try:
            self.cartwall.set_portrait(side)
        finally:
            self.cart_turning = False
        log.info("🎛 Cartwall re-docked\n"
                 "area: %s\n"
                 "grid: %d × %d", area.name, *self.cartwall.grid())

    # ── firing ───────────────────────────────────────────────────────────────
    def _on_pad_clicked(self, key):
        """Tap = fire, tap the same pad again = fade it out."""
        pad = self.cartwall.pad_at(key)
        if pad is None:
            return
        if self.cart_voices is None:
            self.statusBar().showMessage(
                "🔇 No audio backend — the cartwall cannot play here.")
            return
        run = self.cartwall.queue_run()
        self.cart_voices.hushed -= {key}   # tapped: from here on it is on its own again
        if self.cart_voices.is_playing(key):
            if run is not None and run[0] == key:
                self.cartwall.end_queue_run()   # stopping the run's pad stops the run
            self.cart_voices.stop(key)
            return
        if pad.queue:
            # ▶ A queued pad starts the queue from itself; a run already going
            # is replaced, and its pad fades out: a queue plays one at a time.
            self._fade_queued_pads_but(key)
            self._cart_run_from(key, pad)
            return
        if pad.stops_others:
            self.cartwall.end_queue_run()       # it takes the floor from the run too
        # Checked on the tap, not on a timer: a stick that came up as a different
        # drive letter must say so instead of firing silence.
        found = resolve_file(pad.path, self._settings)
        if found is None:
            self.cartwall.refresh_missing()
            self.statusBar().showMessage(i18n.t("⚠️ Sample not found: %s") % pad.path)
            log.warning("🎛 Pad file is gone\n"
                        "path: %s", pad.path)
            return
        if pad.stops_others:
            self._hush_pads(but=key)
        # The copy found fires; the pad keeps its own path for when the stick
        # comes back under its old letter.
        fired = self.cart_voices.fire(key, replace(pad, path=str(found)))
        if fired:
            self.cartwall.set_playing(key, True)
        elif fired is False:   # None: a double-click's second half
            self.statusBar().showMessage(
                "🎛 No free pad voice — every voice holds a looping pad.")

    def _fade_queued_pads_but(self, key):
        """Every other ▶ queued pad still sounding fades out. Marcel: "Since it
        is a queue it should only play one. So the other must fade out"."""
        voices = self.cart_voices
        if voices is None:
            return
        for other in voices.playing_keys():
            pad = self.cartwall.pad_at(other)
            if other != key and pad is not None and pad.queue and voices.is_playing(other):
                voices.stop(other)

    def _cart_run_from(self, key, pad, *, tapped=True):
        """▶ Play the queue on from this pad: the first one, counting from it,
        whose file is there. Its own 🔁 is not heard — a looping pad would
        hold the queue up for good — and every other flag is."""
        voices = self.cart_voices
        if voices is None:
            return
        for _ in range(len(pc.queued(self.cartwall.pages()))):
            found = resolve_file(pad.path, self._settings)
            if found is not None:
                if pad.stops_others:
                    self._hush_pads(but=key)
                fired = voices.fire(
                    key, replace(pad, path=str(found), loop=False), tapped=tapped)
                if fired:
                    self.cartwall.set_playing(key, True)
                    self.cartwall.set_queue_run(key, pad.queue)
                    if not tapped and pad.background:
                        self.cartwall.reveal(key)   # 🎶 started by itself: show where
                elif fired is False:
                    self.cartwall.end_queue_run()
                    self.statusBar().showMessage(
                        "🎛 No free pad voice — every voice holds a looping pad.")
                return
            self.statusBar().showMessage(
                i18n.t("⚠️ Sample not found, skipped: %s") % pad.path)
            log.warning("🎛 Queued pad file is gone\n"
                        "path: %s", pad.path)
            hit = pc.queue_next(self.cartwall.pages(), pad.queue)
            if hit is None:
                break
            page, (row, col), pad = hit
            key = (page, row, col)
        self.cartwall.end_queue_run()
        self.cartwall.refresh_missing()
        self.statusBar().showMessage(
            i18n.t("⚠️ Queue stopped: none of its samples were found"))

    def _start_pause_pads(self):
        """⏸ A pause between two titles: the ▶ queue plays from its first 🎶
        background pad, unless a run is going already. Only a background pad
        steps back by itself when the next title starts."""
        if self.cart_voices is None or self.cartwall.queue_run() is not None:
            return
        if self._wishlist_on_air():
            return   # ⭐ requests are songs on their own, not a heat with pauses
        if self._endless_pad_playing():
            return   # 🔁 an endless pad started by hand is the pause music
        if self._background_pad_playing():
            return   # 🎶 a bed outside the queue is the pause music: the queue waits
        for page, (row, col), pad in pc.queued(self.cartwall.pages()):
            if pad.background:
                self._cart_run_from((page, row, col), pad, tapped=False)
                return
        self._start_pause_pad()

    def _wishlist_on_air(self) -> bool:
        """⭐ Whether the evening runs on a wishlist. Marcel: the 🎶 pause music
        belongs to the playlists and the 🎉 party list, never to a wishlist."""
        deckset = getattr(self, "_deckset", None)   # a bare wall has no decks
        if deckset is None:
            return False
        deck = self._engine_list()
        return any(deck is wish for wish in deckset.wishlists)

    def _endless_pad_playing(self):
        """🔁 Whether a pad outside the ▶ queue that repeats forever is sounding:
        started by hand, it runs until it is stopped, and neither the queue nor
        a 🎶 pad takes its place."""
        wall = self.cartwall
        voices = self.cart_voices
        return voices is not None and any(
            (pad := wall.pad_at(key)) is not None
            and pad.loop and not pad.queue and not pad.background
            for key in voices.playing_keys())

    def _background_pad_playing(self):
        """🎶 Whether a background pad is sounding, held under the last title or
        not: it is the pause music already."""
        wall = self.cartwall
        voices = self.cart_voices
        return voices is not None and any(
            (pad := wall.pad_at(key)) is not None and pad.background
            for key in voices.playing_keys())

    def _start_pause_pad(self):
        """No 🎶 pad in the ▶ queue: the selected 🎶 pad fills the pause on its own.
        With none selected nothing plays: the first pad on the wall is not a
        choice. A bed that is going, or held under the last title and about to
        carry on, is the pause music already."""
        wall = self.cartwall
        voices = self.cart_voices
        if voices is None:
            return
        if self._background_pad_playing():
            return
        selected = wall.selection()
        pads = [hit for hit in pc.background_pads(wall.pages())
                if (hit[0], *hit[1]) in selected]
        for page, cell, pad in pads:
            found = resolve_file(pad.path, self._settings)
            if found is None:
                continue
            key = (page, *cell)
            if voices.fire(key, replace(pad, path=str(found)), tapped=False):
                wall.set_playing(key, True)
                wall.reveal(key)   # 🎶 started by itself: show where
            else:
                self.statusBar().showMessage(
                    "🎛 No free pad voice — every voice holds a looping pad.")
            return

    def _on_beds_back(self, keys):
        """🎶 Beds come back by themselves after a title: turn to where they
        play. With one on the page shown, it stays. No blink, unlike a bed that
        starts by itself: Marcel, the blink "can be misintepreted as fading in
        or out … we dont need it there"."""
        if not any(key[0] == self.cartwall.current_page() for key in keys):
            self.cartwall.show_page(keys[0][0])

    def _on_cart_pad_ended(self, key):
        """A pad ran out on its own. If it was the run's, the next one plays."""
        run = self.cartwall.queue_run()
        if run is None or run[0] != key:
            return
        hit = pc.queue_next(self.cartwall.pages(), run[1])
        if hit is None:
            self.cartwall.end_queue_run()
            return
        page, (row, col), pad = hit
        self._cart_run_from((page, row, col), pad, tapped=False)

    def _on_cart_pad_failed(self, key):
        """The run's pad will not play: the run is over, not stuck on it, or
        no later pause would start its music. Handing on could go round in
        circles when no file of the queue plays."""
        run = self.cartwall.queue_run()
        if run is not None and run[0] == key:
            self.cartwall.end_queue_run()

    def _on_cart_pad_played(self, pad, heard: float):
        """📜 A pad that was heard for as long as a song must be goes into the
        play log under "Cartwall", like a title — a Tusch stays out, a birthday
        track goes in. Pre-listening in planning mode is not a play. It goes
        through the desks' writer: the composer read and the INSERT stay off
        the GUI thread, and the Plays columns count it at once."""
        if (self.library.cache is None or not self._is_playing_mode()
                or heard * 1000 < self.PLAYED_AFTER_MS):
            return
        post_play(self, Play(
            datetime.now() - timedelta(seconds=heard), Path(pad.path), "",
            pad.label or Path(pad.path).stem, "", play_log.CARTWALL_LIST, heard, ""))

    def _on_cart_pad_stopped(self, key):
        self.cartwall.set_playing(key, False)
        # 🔁 The endless pad that held the pause is down: the queue is next, if
        # the pause is still running.
        # Not when it went down with the others: silence was asked for, or the
        # floor for one pad.
        if self.cart_voices is not None and key in self.cart_voices.hushed:
            self.cart_voices.hushed -= {key}
            return
        pad = self.cartwall.pad_at(key)
        pausing = any(getattr(desk, "_between", None) is not None
                      and desk._between.pending is not None for desk in self.desks)
        if (pad is not None and pad.loop and not pad.queue and not pad.background
                and pausing):
            self._start_pause_pads()

    def _arm_pad_silences(self, path: Path) -> None:
        """🔇 A looping pad's crossover wants the dead air at the edges of its
        file, from the main player's probe: the library cache has it, or an
        ffmpeg pass in the background does (the pad plays meanwhile). A pad
        asks once per file; a failed probe leaves it without."""
        voices = self.cart_voices
        if voices is None:
            return
        cache = self.library.cache
        stored = cache.get_silences(path) if cache else None
        if stored is not None:
            voices.set_silences(path, stored)
            return
        ffmpeg = find_ffmpeg()
        if not ffmpeg:
            return
        log.info("🔇 Silence probe started (background)\n"
                 "file: %s", path.name)
        w = SilenceWorker(path, ffmpeg, key=str(path), parent=self)
        w.done.connect(lambda key, spans: voices.set_silences(key, spans))
        probes = pendingWork(self).pad_probes
        w.finished.connect(lambda key=str(path): probes.pop(key, None))
        probes[str(path)] = w
        w.start()

    def _ask_pad_edges(self, pads) -> None:
        """🔇 Probe the lead-in and the tail of every pad that skips them,
        under the path it would fire from: at the wall's load and a pad's
        save, so the evening's first tap already starts at the music."""
        voices = self.cart_voices
        if voices is None:
            return
        for pad in pads:
            if not pad.skip_silence:
                continue
            found = resolve_file(pad.path, self._settings)
            if found is not None:
                voices.ask_edges(str(found))

    def _ask_pad_loudness(self, pads) -> None:
        """📊 The equalizing gain of every 🎶 pad, asked at the wall's load
        and a pad's save, so the first break already hears the bed levelled."""
        if self.cart_voices is None:
            return
        for pad in pads:
            if pad.background:
                self.cart_voices.ask_loudness(str(pad.path))

    def _arm_pad_edges(self, path: Path) -> None:
        """The short probes of a pad's first and last seconds, in the
        background. Not the library cache: that holds the title probe's long
        stretches only. A failed probe leaves the pad playing its whole file."""
        voices = self.cart_voices
        ffmpeg = find_ffmpeg()
        if voices is None or not ffmpeg:
            return
        log.info("🔇 Pad edge probe started (background)\n"
                 "file: %s", path.name)
        w = SilenceWorker(path, ffmpeg, key=str(path), parent=self,
                          probe=detect_edge_silence)
        w.done.connect(lambda key, spans: voices.set_edges(key, spans))
        slot = "edges:" + str(path)   # beside the loop probes, never in their way
        probes = pendingWork(self).pad_probes
        w.finished.connect(lambda slot=slot: probes.pop(slot, None))
        probes[slot] = w
        w.start()

    def _arm_pad_loudness(self, key: str) -> None:
        """📊 A 🎶 pad's equalizing gain, the deck's own (_loudness_gain):
        from the library cache, or from a measurement in the background that
        is stored there and applied when it lands (the bed plays at its file
        level meanwhile). With 📊 Equalize volume off the bed keeps its level.
        Asked at every bed's fire, so 📊 and its target are read as they are
        now; a file is measured once at a time, and never again after ffmpeg
        failed on it."""
        voices = self.cart_voices
        if voices is None:
            return
        path = Path(key)
        if not self._loudness_eq():
            voices.set_gain(key, 1.0)
            return
        cache = self.library.cache
        if cache is not None and cache.get_lufs(path) is not None:
            voices.set_gain(key, self._acting_desk()._loudness_gain(path))
            return
        ffmpeg = find_ffmpeg()
        slot = "lufs:" + key
        probes = pendingWork(self).pad_probes
        if (not ffmpeg or cache is None or slot in probes
                or key in self.lufs_failed):
            return
        log.info("📊 Pad loudness measurement started (background)\n"
                 "file: %s", path.name)
        w = LoudnessWorker(resolve_file(path, self._settings) or path, ffmpeg,
                           key=key, parent=self)
        w.done.connect(self._on_pad_lufs)
        w.error.connect(lambda failed, _msg: self.lufs_failed.add(failed))
        w.finished.connect(lambda slot=slot: probes.pop(slot, None))
        probes[slot] = w
        w.start()

    def _on_pad_lufs(self, key: str, lufs: float, tp: float | None) -> None:
        path = Path(key)
        cache = self.library.cache
        if cache is not None:
            cache.put_lufs(path, lufs, tp)
            cache.save()
        log.info("📊 Pad loudness measured\n"
                 "file: %s\n"
                 "lufs: %.1f", path.name, lufs)
        if self.cart_voices is not None:
            self.cart_voices.set_gain(key, self._acting_desk()._loudness_gain(path))

    def _on_cart_stop_all(self):
        self.cartwall.end_queue_run()
        if self.cart_voices is not None:
            self._hush_pads()
            self.cart_voices.stop_all()

    def _hush_pads(self, but=None):
        """Every pad sounding now, except `but`, is about to be taken down:
        the pause music does not start in the place of an endless one."""
        if self.cart_voices is not None:
            self.cart_voices.hushed = frozenset(self.cart_voices.playing_keys()) - {but}

    def _on_cart_pad_refreshed(self, key, pad):
        """Volume / loop changed in the pad dialog — apply it to a live voice at
        once, so dragging the slider on a running bed is audible. The pad the
        ▶ queue plays keeps its 🔁 off, as `_cart_run_from` fired it."""
        if self.cart_voices is not None:
            run = self.cartwall.queue_run()
            live = replace(pad, loop=False) if run and run[0] == key else pad
            self.cart_voices.refresh_pad(key, live)
        self._ask_pad_edges([pad])   # 🔇 just ticked: probed before its first tap
        self._ask_pad_loudness([pad])

    def _on_cart_preview_volume(self, key, level: float):
        """The pad dialog's volume slider, applied to the running voice as it
        moves — you cannot pick a level for a bed without hearing it under the
        music. Nothing is stored: Cancel leaves the pad's trim alone."""
        if self.cart_voices is not None:
            self.cart_voices.preview_volume(key, level)

    def _on_cart_preview_fire(self, key, on: bool):
        """▶ in the pad dialog. It goes through the normal fire path, so a pad
        that is already running is left alone, on closing the dialog too, and
        the duck behaves as usual."""
        if self.cart_voices is None:
            self.statusBar().showMessage(
                "🔇 No audio backend — the cartwall cannot play here.")
            return
        if on:
            if self.cart_voices.is_playing(key):
                return
            pad = self.cartwall.pad_at(key)
            found = resolve_file(pad.path, self._settings) if pad is not None else None
            if (pad is not None and found is not None
                    and self.cart_voices.fire(key, replace(pad, path=str(found)))):
                self.cartwall.set_playing(key, True)
                self.cart_voices.previewed = key
        elif self.cart_voices.previewed == key:
            self.cart_voices.previewed = None
            self.cart_voices.stop(key)

    def _on_cart_wall_fade(self, ms: int):
        if self.cart_voices is not None:
            self.cart_voices.set_wall_fade(ms)

    def apply_cart_settings(self):
        """⚙ Settings ▸ 🎛 Cartwall, as far as the wall's audio follows it:
        how far a pad ducks the music, whether a starting title pauses 🎶
        background pads or only mutes them, and how fast they dip and come back."""
        self._mix.set_cart_duck(cart_duck_level(self._settings))
        if "cartwall" in self._mix.duck_reasons:
            self._set_duck_reason("cartwall", True)   # a pad ducking now moves to it
        pauses = pc.background_pauses(self._settings)
        voices = getattr(self, "cart_voices", None)
        if voices is not None:
            voices.set_pad_duck_level(cart_pad_duck_level(self._settings))
            voices.set_loop_mode(pc.loop_mode(self._settings))
            voices.set_wall_cross(pc.cross_ms(self._settings))
            voices.set_background_pauses(pauses)
            voices.set_background_fade_in(pc.background_fade_in_ms(self._settings))
            voices.set_background_fade_out(pc.background_fade_out_ms(self._settings))
            voices.set_background_fire_fade(pc.background_fire_fade_ms(self._settings))
            voices.set_background_hold(pc.background_hold_ms(self._settings))
        wall = getattr(self, "cartwall", None)
        if wall is not None:
            wall.set_background_pauses(pauses)   # the pad dialog's 🎶 wording
            wall.set_background_volume(pc.background_volume(self._settings))
            wall.set_cross_ms(pc.cross_ms(self._settings))
            wall.refresh_missing(fresh=True)   # the search folders may have changed

    def _file_check_for_wall(self):
        """A pad is red only when 🧭's search finds its file nowhere either.
        The settings are read on every check, so a changed search folder
        counts from the next refresh on."""
        self.cartwall.set_file_check(
            lambda p: resolve_file(p, self._settings) is not None)

    def cart_wall_settings(self) -> dict:
        """The wall's fade-out and colour, for ⚙ Settings ▸ 🎛 Cartwall:
        they are kept in cartwall.json, not with the settings."""
        wall = getattr(self, "cartwall", None)
        if wall is None:
            return {}
        return {"cart_fade_ms": wall.fade_ms(),
                "cart_wall_colour": wall.default_colour()}

    def apply_cart_wall(self, vals: dict):
        """…and back onto the wall, which saves them in its file."""
        wall = getattr(self, "cartwall", None)
        if wall is None:
            return
        if "cart_fade_ms" in vals:
            wall.set_fade_ms(vals["cart_fade_ms"])
        if "cart_wall_colour" in vals:
            wall.set_default_colour(vals["cart_wall_colour"])

    def _on_cart_active(self, count: int):
        self.cartwall.set_active(count)
        self._sync_pause_music()
        self._refresh_wake_lock()

    def _sync_pause_music(self):
        """🎶 The big player's volume and tempo grey out while the pause
        music plays: a background or endless pad with the deck stopped. It
        follows neither (Mix.cartwall), so they would move nothing."""
        pads = None   # asked once, and only when a card needs it
        for desk in self.desks:
            card = getattr(desk, "_big_player", None)
            player = getattr(desk, "player", None)
            if card is None or player is None:
                continue
            if pads is None:
                pads = self._background_pad_playing() or self._endless_pad_playing()
            stopped = player.playbackState() == QMediaPlayer.PlaybackState.StoppedState
            card.set_pause_music(stopped and pads)

    def _on_cart_duck_changed(self, on: bool):
        self._set_duck_reason("cartwall", on)

    def _cart_follow_deck(self, state):
        """🎶 Hung on the deck's playbackStateChanged (see _deck_slots), so it
        moves to the other player when a crossfade swaps them — and on the
        pause music's: that is music too, and a background pad gives way to
        it the same way. Whichever of the two changed, both are asked.

        🐂 Also called when a Paso Doble's wait starts and ends: the deck is
        stopped through it, but the couples are walking on to the call, so
        the bed stays down unless ⚙ Settings ▸ 🎛 Cartwall lets it back.
        So does a title waiting for the bed to fade out (bed_wait): it is
        on its way down for that title."""
        voices = getattr(self, "cart_voices", None)
        if voices is None:
            return
        # 🐂 …and so is the auto-advance pause running into a Paso Doble with
        # no 'Start after': the bed rose in it and the PD started over it.
        # Likewise a Paso Doble cued for ⏯ with ⏭ Auto off. With a wait the
        # bed may come up in between — the wait dips it out again.
        # The acting desk's music decides; which desks a bed gives way to
        # when there are several is item 31's P2.
        desk = self._acting_desk()
        playback = getattr(desk, "_playback", None)
        settings = getattr(self, "_settings", {})
        before_pd = (paso_comes_next(getattr(desk, "_between", None))
                     or (getattr(desk, "cued", False) and playback is not None
                         and playback.dance == Dance.PD))
        in_pd_wait = (getattr(desk, "pd_hold", None) is not None
                      and pc.background_quiet_in_pd_wait(settings))
        quiet_before_pd = before_pd and pc.background_quiet_before_pd(settings)
        pd_wait = in_pd_wait or quiet_before_pd
        bed_wait = playback is not None and playback.bed_wait is not None
        # ⏭ No pause between the titles, no break for a bed: it came up in
        # the second a new title waits for its loudness (Marcel 2026-12-18).
        at_once = title_follows_at_once(getattr(desk, "_between", None))
        # ⏸ The paused title was taken out of its list: still the pause.
        paused_unload = playback is not None and playback.paused_unload
        playing = QMediaPlayer.PlaybackState.PlayingState
        paused = QMediaPlayer.PlaybackState.PausedState
        player = getattr(desk, "player", None)
        # ⏯ A pause is a full stop of all music: the bed stays down in it, as
        # it does under the title. (A stop or a fade-out into the pause is
        # the other thing: that one lets it up.)
        states = [state] + ([player.playbackState()] if player is not None else [])
        # 🛑 A title the red button held is stopped for the wall: the bed may
        # play under an announcement. Playing again ends the hold.
        if playback is not None and playback.panic_held:
            if playing in states:
                playback.panic_held = False
            else:
                states = [s for s in states if s != paused]
        # Only paused, nothing playing: a bed the operator taps still sounds.
        if paused_unload and playing not in states:
            states.append(paused)
        only_paused = (paused in states and playing not in states
                       and not (pd_wait or bed_wait or at_once))
        # 🪵 Which rule keeps the bed down, for the log (Marcel 2026-12-04:
        # it sometimes stays silent while its pad runs on).
        reasons = [why for why, on in (
            ("Paso Doble wait", in_pd_wait),
            ("Paso Doble next", quiet_before_pd),
            ("bed fading out for a title", bed_wait),
            ("next title without a pause", at_once),
            ("paused title taken out of its list", paused_unload),
            ("music playing", playing in states),
            ("music paused", paused in states and playing not in states)) if on]
        voices.set_music_playing(
            pd_wait or bed_wait or at_once or any(s in (playing, paused) for s in states),
            paused=only_paused, reason=", ".join(reasons) or "music stopped")
        self._sync_pause_music()

    def _on_cart_tick(self, rows):
        for key, ms_left, frac in rows:
            self.cartwall.set_remaining(key, ms_left, frac)

    def _cartwall_shutdown(self):
        """Release every sample file before the widgets go — a looping bed can
        hold a handle open for an hour, and WMF keeps it until told otherwise."""
        voices = getattr(self, "cart_voices", None)
        if voices is not None:
            voices.shutdown()

    # ── persistence ──────────────────────────────────────────────────────────
    def _load_cartwall(self):
        raw = load_cartwall_file()
        doc = pc.load_doc(raw)
        # None is both "no file yet" and "a file that could not be read" — only
        # the first is a clean slate.
        unreadable = raw is None and CARTWALL.exists()
        self.cart_file_foreign = not doc.ok or unreadable
        if self.cart_file_foreign:
            log.warning("🎛 cartwall.json is not a wall this build understands\n"
                        "action: starting empty, and NOT overwriting the file")
        self._file_check_for_wall()
        self.cartwall.set_wall(doc.grid, doc.pages, doc.page, doc.colour,
                                doc.fade_ms, doc.slot_keys)
        log.info("🎛 Cartwall loaded\n"
                 "grid: %d × %d\n"
                 "pages: %d\n"
                 "pads: %d", doc.grid[0], doc.grid[1], len(doc.pages),
                 pc.pad_count(doc.pages))
        pads = [pad for page in doc.pages for pad in page.pads.values()]
        self._ask_pad_edges(pads)
        self._ask_pad_loudness(pads)

    def _save_cartwall(self, *, edit: bool = True):
        """Write the wall — except over a file this build could not read, which
        stays untouched until the user chooses to start over by editing the
        wall. Neither 📌 (`edit=False`) nor the wall turning to fit its dock
        edge is that choice."""
        if getattr(self, "cart_file_foreign", False):
            if not edit or getattr(self, "cart_turning", False):
                return
            self.cart_file_foreign = False
        save_cartwall_file(pc.dump_doc(self.cartwall.grid(),
                                       self.cartwall.pages(),
                                       self.cartwall.current_page(),
                                       self.cartwall.default_colour(),
                                       self.cartwall.fade_ms(),
                                       self.cartwall.slot_keys()))
