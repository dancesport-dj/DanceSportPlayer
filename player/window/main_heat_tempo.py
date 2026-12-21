"""🎚 The title's tempo for the heat: TSO pitches it to its dance's average in
the round, 🛋 Gemütlich slows it to the dance's top tempo.

A desk mixin (item 31): player.window.desk.Desk inherits it. The status
bar, the decks and the settings it reads on the window, `self.win`.
"""
import logging
from typing import TYPE_CHECKING

from planner import i18n, terms
from planner.playing.play_sets import gemuetlich_max_of
from planner.terms import dance_name
from player.audio.tso import (
    doubtful_for_gemuetlich,
    doubtful_for_tso,
    gemuetlich_target,
    pitch_takt,
    round_strip,
    round_takte,
    tso_band_of,
    tso_range_of,
    tso_target,
)
from player.widgets.player_parts import (  # auto-resolved
    takt_text,
)
from shared.widgets import (
    WARN_TOAST_MS,
    show_toast,
)

if TYPE_CHECKING:
    from gui.window.hosts import DeskHost
else:
    DeskHost = object

log = logging.getLogger("dancesport.gui.player")


class HeatTempoMixin(DeskHost):
    """TSO and Gemütlich, the two tempo pitches of the ▶ player."""

    def _equalize_heat_tempo(self, auto: bool = False) -> bool:
        """TSO button on the player: pitch the playing title to the average
        tempo of its dance in the current round, clamped to the TSO range.
        auto=True (TSO toggle on / each new track) stays silent on the
        'nothing playing' cases so it doesn't nag between titles.

        Returns whether a tempo was actually set — `_load_track` pitches before
        it starts the music and needs to know whether to try again afterwards.
        """
        if not self._big_player or self._playback.path is None:
            if not auto:
                self.win.statusBar().showMessage(
                    terms.rules_name(i18n.t(
                        "Play a title first — then TSO sets its heat tempo."),
                        short=True), 4000)
            return False
        # The deck that is actually playing (the one with a marked ▶/■ row).
        deck = next((t for t in self.win._deckset.all_tables
                     if t.current_play_row >= 0), None)
        if deck is None or not (0 <= deck.current_play_row < len(deck.row_meta)):
            if not auto:
                self.win.statusBar().showMessage("No playing row found.", 4000)
            return False
        meta = deck.row_meta[deck.current_play_row]
        ent = meta.entry
        own = pitch_takt(ent) if ent is not None else 0
        if ent is None or not own:
            if not auto:
                self.win.statusBar().showMessage(
                    "This title has no detected tempo — can't equalize.", 5000)
            return False
        dance = ent.dance
        band = tso_range_of(dance)
        if not ent.bpm and band is not None and doubtful_for_tso(dance, own):
            lo, hi = band
            self._warn_doubtful_measure(
                ent, terms.rules_name(
                    i18n.t("⚠ %s measured at T%s, outside the TSO band "
                           "T%s–T%s: probably a wrong measure, not pitched"),
                    short=True) % (dance, own, takt_text(lo), takt_text(hi)))
            return False
        row = deck.current_play_row
        hdr = round_strip(deck, row)
        counts, danced_at, target = tso_target(
            round_takte(deck, row, dance), dance, own,
            tso_band_of(self.win._settings, dance), measured=not ent.bpm)
        played_at = self._big_player.set_tempo_to_target(target)
        if played_at is None:
            if not auto:
                self.win.statusBar().showMessage(
                    "The fader can't reach that tempo for this title.", 5000)
            return False
        takte = "+".join(f"T{b}×{n}" for b, n in sorted(counts.items()))
        # What the button read the round as. A target nobody expected is always
        # a disagreement about WHICH titles it counted — a takt that never made
        # it into a filename, a title the round header does not cover — and the
        # status line is gone in six seconds.
        # The strip heads a running order with the round it could work out —
        # the row itself has no name for it, and "round: —" was what gave the
        # whole-deck count away the first time.
        hdr_item = deck.item(hdr, 0) if hdr is not None and hdr >= 0 else None
        heading = (hdr_item.text().strip(" ─") if hdr_item else "")
        log.info("🎚 TSO pitched a title\n"
                 "dance: %s\n"
                 "round: %s\n"
                 "takte: %s\n"
                 "danced at: T%s\n"
                 "target: T%s\n"
                 "playing: T%s → T%s (%s)",
                 dance, meta.round_name or heading or "—", takte or "—",
                 takt_text(danced_at),
                 takt_text(target), own, takt_text(played_at),
                 ent.title or ent.path.name)
        src = (i18n.t("the %s %s of this round") % (takte, dance_name(dance, dance))
               if len(counts) > 1 else i18n.t("this %s") % dance_name(dance, dance))
        self.win.statusBar().showMessage(
            terms.rules_name(i18n.t("🎚 TSO tempo: %s %s → T%s (target T%s from %s)"),
                             short=True)
            % (dance, own, takt_text(played_at), takt_text(target), src), 6000)
        return True

    def _warn_doubtful_measure(self, ent, text: str) -> None:
        """Tell the user, once per load, that a "?" title's measured tempo was
        too far off to pitch from. The load tries to pitch twice when the
        first try set nothing, and would say it twice."""
        if self._playback.doubt_token == self._playback.token:
            return
        self._playback.doubt_token = self._playback.token
        log.info("⚠ Measured tempo not trusted, title left as it is\n"
                 "file: %s\n"
                 "measured: %s",
                 ent.title or ent.path.name, text)
        show_toast(self.win, text, WARN_TOAST_MS)

    def _hold_gemuetlich(self, auto: bool = False) -> bool:
        """🛋 Gemütlich: slow the playing title to the top tempo its dance has
        in ⚙ Settings → 🎛 Playsets when it was recorded faster. Never
        faster, and a title at or under the top is left as it is.

        Returns whether a tempo was set — `_pitch_before_play` needs to know
        whether to try again once the row is marked as playing."""
        if not self._big_player or self._playback.path is None:
            return False
        deck = next((t for t in self.win._deckset.all_tables
                     if t.current_play_row >= 0), None)
        if deck is None or not (0 <= deck.current_play_row < len(deck.row_meta)):
            return False
        meta = deck.row_meta[deck.current_play_row]
        ent = meta.entry
        if ent is None:
            return False
        # A social title known by its folder only has no .dance; the row it
        # plays in has, the same one it was announced as.
        dance = ent.dance or meta.dance
        top = gemuetlich_max_of(self.win._settings, dance)
        takt = pitch_takt(ent, dance)
        target = gemuetlich_target(takt, top)
        if target is None or top is None:
            return False
        if not ent.bpm and doubtful_for_gemuetlich(takt, top):
            self._warn_doubtful_measure(
                ent, i18n.t("⚠ %s measured at T%s, far over the T%s limit: "
                            "probably a wrong measure, not slowed")
                % (dance, takt, takt_text(top)))
            return False
        played_at = self._big_player.set_tempo_to_target(target)
        if played_at is None:
            return False
        log.info("🛋 Gemütlich slowed a title\n"
                 "dance: %s\n"
                 "playing: T%s → T%s (top T%s)\n"
                 "file: %s",
                 dance, takt, takt_text(played_at), takt_text(top),
                 ent.title or ent.path.name)
        self.win.statusBar().showMessage(
            i18n.t("🛋 Relaxed: %s T%s → T%s")
            % (dance, takt, takt_text(played_at)), 6000)
        return True
