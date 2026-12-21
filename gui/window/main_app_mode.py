"""The app mode (planner, player or both) applied to the window, and the player's first start.

Extracted from dancesport_gui.py as a MainWindow mixin."""

import logging
from typing import TYPE_CHECKING

from gui.dialogs import (  # auto-resolved
    app_mode_of,
    app_title,
    warmup_name,
)
from planner import i18n
from planner.version import app_version
from shared.stores import (
    save_settings,
)

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object


log = logging.getLogger("dancesport.gui")


class AppModeMixin(MainWindowHost):
    """The app mode (planner, player or both) applied to the window, and the player's first start."""

    def _apply_app_mode(self):
        """Show only the side of the app this install was set up for.

        Player-only strips the planning half: the 📝 Planning panel and every
        toolbar action that generates, curates or checks a playlist, so an
        operator who only runs the music at the venue never meets a generator.
        Planner-only drops the tournament floor's tools instead — the ▶ Playing
        panel and the 🎛 cartwall. 'Both' shows everything, and is what every
        settings file written before this option reads as.

        Nothing is disabled, only hidden: the decks, the player and the whole
        engine stay wired up, so switching the mode back in ⚙ Settings brings
        the other side straight back without a restart."""
        mode = app_mode_of(self._settings)
        planning = mode in ("planner", "both")
        playing = mode in ("player", "both")
        self.setWindowTitle(app_title(mode, app_version()))
        # The 📝 / ▶ switch only means something when both sides are there.
        # Remembered, because the switch travels: in the wide strip it is
        # re-docked (see _dock_mode_row) and must come back just as hidden.
        self.mode_switch_shown = mode == "both"
        self.mode_row_w.setVisible(self.mode_switch_shown)
        if mode != "both":
            self._set_play_mode(mode == "player")
        for b in self.planner_btns:
            b.setVisible(planning)
        for b in self.player_build_hidden:
            b.setVisible(False)
        self.cart_btn.setVisible(playing)
        if not playing:
            self.cart_btn.setChecked(False)   # also closes the dock
        # The ⚙ gear lives on the planning panel — with that panel gone the
        # playing panel grows its own, in the same corner.
        for desk in self.desks:
            desk.play_panel.set_settings_visible(not planning)
        # The decks' 🔒/🔓/✋ mode button is planning work too — it goes with the panel
        # (and comes back with it, without a restart).
        for d in list(self._deckset.deck_of.values()):
            if d.mode_btn is not None:
                self._refresh_mode_btn(d.table)
        self._apply_warmup_labels(mode)
        # A draw planned before the switch is still on screen, and in a grid a
        # title can only move into another slot of its own dance — re-render it
        # as the running order so every row can be dragged freely.
        if mode == "player":
            self._decks_to_player_lists()
        log.info("🎚️ App mode applied\n"
                 "mode: %s\n"
                 "planning side: %s\n"
                 "playing side: %s", mode, planning, playing)

    def _apply_warmup_labels(self, mode: str):
        """Name the two 🤸 buttons after what the panel is used for here: warming
        up AND running a party where the install plans tournaments, plainly the
        party where it only plays them."""
        name = warmup_name(mode)
        self._set_toolbar_btn_text(self.warmup_gen_btn, f"🤸  {name}")
        self._set_toolbar_btn_text(self.warmup_toggle_btn, f"🤸  {name} ▾")
        self.warmup_toggle_btn.setToolTip(
            i18n.t("Show / hide the %s panel.\n"
                   "Opens an empty panel — drop an existing .m3u onto it, "
                   "or build a fresh list with 🤸 %s.") % (name, name))

    def _apply_player_first_start(self):
        """The venue layout, put in place once when the first start picked
        player-only — never again, so from the second start on it is the user's.

        Someone who only plays does not open on an empty tournament grid: they
        open on a flat run of songs and their library. So no playlist decks, no
        wishlists, no round/dance grouping, the 🤸 party list armed for a
        dropped .m3u, 📚 the library open and the 🎛 cartwall away. The 🎉 party
        set goes with it — full length, auto-advance, no break, equalized
        volume — which is what such a list has to play with."""
        self._deckset.deck_count = 0
        self._apply_deck_view()
        self._set_wish_state(0)
        self._set_compact_state(2)
        self.warmup_toggle_btn.setChecked(True)   # arms an empty party list
        self.lib_btn.setChecked(True)
        self.cart_btn.setChecked(False)
        self._on_table_focused(self._deckset.warmup_table)   # the panel shows the party list
        self._acting_desk()._set_party_mode(True)
        save_settings(self._settings)   # the consumed flag must not come back
        log.info("🎚️ Player-only first start — venue layout applied\n"
                 "decks: none\n"
                 "wishlists: none\n"
                 "grouping: off\n"
                 "party list: armed\n"
                 "library: open\n"
                 "cartwall: hidden\n"
                 "party set: on")
