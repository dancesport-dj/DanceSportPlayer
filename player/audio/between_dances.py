"""⏸ The pause between two dances — what comes next and when it starts.

Split off MainWindow, where these were loose fields written by the player when
a title ends and read by the pause/announcement mixin while the pause runs.
Holding them in one object gives them one owner and one set of defaults (the
⏯-hold and fade fields used to exist only after the first pause had started).

A 🔀 crossfade is the other way one title hands over to the next — no pause,
the two overlap — so its state is held here too (Crossfade).
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PySide6.QtCore import QTimer
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

    from gui.table.playlist_table import PlaylistTable


@dataclass
class Crossfade:
    """The crossfade in flight (if any): the second player, and where the two
    ramps stand. Wired by player/window/main_xfade.py."""

    # The player that is not the deck right now, its output and the ramp's
    # timer, built on first use — most evenings never fade. While a crossfade
    # runs it is the tail that carries the old title out.
    player: QMediaPlayer | None = None
    out: QAudioOutput | None = None
    timer: QTimer | None = None
    # While the two titles overlap.
    fading: bool = False
    t0: float = 0.0  # when the ramps started
    length: float = 0.0  # how long they run, seconds
    curve: str = "equal"  # their shape (shared.audio.playback.crossfade_levels)
    incoming: Path | None = None  # the incoming title's path
    # ((path, its repaired copy or None), url) the preload window resolved,
    # so its ticks do not stat the file again; None outside the window.
    preloaded: tuple | None = None
    paused_at: float | None = None  # when ⏯ held both titles, or None
    # Until when the picture's marker walks on past a crossfade that ran its
    # course, to the box's right edge; None when it does not.
    after_until: float | None = None
    # Where the picture's marker stands (shared.xfade_view.CrossfadeView
    # .set_progress), None while it shows none.
    mark: float | None = None


@dataclass
class BetweenDances:
    """The running pause (if any) and the title it leads into."""

    # (table, row, path) of the NEXT song while a pause runs; None = no pause.
    # Cleared by any manual stop/play.
    pending: tuple[PlaylistTable, int, Path] | None = None
    # Monotonic time that next song starts.
    advance_at: float = 0.0
    # The seconds the pause had left when Planning was opened over it, which
    # holds it there (see _between_tick); None while it counts.
    held_left: float | None = None
    # Whether that pause is long enough to be worth showing the hall
    # (see _pause_on_screen): with the ⏸ switch off it lasts one refresh.
    shown: bool = False
    # The spoken "next dance" cue: already given for this pause, and the
    # monotonic time the music is held back until after it (_ANNOUNCE_TAIL).
    announced: bool = False
    quiet_until: float = 0.0
    # (what it was timed for, lead) of the pause's spoken cue, so the pause
    # tick does not walk the clips 5× a second; each pause times anew.
    announce_lead_memo: tuple | None = None
    # The pause just ended and its title is on the way; `_adopt_track` hands
    # this to the title, which may still be waiting for its loudness.
    leads_in: bool = False
    # After a 🏁 round-end stop: the next round's first song, started by
    # tapping the big player's ⏯ (see _start_next_round).
    round_start: tuple[PlaylistTable, int, Path] | None = None
    # ⏭ auto-advance off: the title put under the cursor when one ended, to
    # be cued once the end has cleared the player (see _cue_next_song).
    cue_next: tuple[PlaylistTable, int, Path] | None = None
    # 🌙 The closing song after a planned ⏹ stop, waiting for the end to
    # release the last title (see _cue_next_song).
    closing: Path | None = None
    # ⏹ Stopped as planned: the note the ▶ panel keeps while the next title
    # waits for ⏯, so a tick clearing the countdown does not wipe it.
    stop_note: str = ""
    # 🔇 Titles the audio engine misread this round and the next one took
    # over from; named together when the round ends (_report_unreadable).
    unreadable: list[str] = field(default_factory=list)
    # 🔀 The crossfade, where the list walks on with no pause.
    xfade: Crossfade = field(default_factory=Crossfade)

    # The pause's lifecycle. pending, advance_at, held_left, shown and leads_in
    # change only here (tests/app/test_between_dances_owner.py); announced and
    # quiet_until are the announcer's own marks, which arm and retarget reset.

    def arm(self, nxt: tuple[PlaylistTable, int, Path], gap: float, now: float) -> None:
        """A title ended and `nxt` follows after `gap` seconds (0: at once)."""
        self.pending = nxt
        self.round_start = None
        self.announced = False   # one spoken cue per pause
        self.quiet_until = 0.0   # …and the quiet the hall gets after it
        self.announce_lead_memo = None
        self.advance_at = now + gap
        self.shown = gap > 0     # 🖥 worth showing

    def retarget(self, nxt: tuple[PlaylistTable, int, Path]) -> None:
        """The pause runs on into `nxt` instead: the title it named would not play."""
        self.pending = nxt
        self.announced = False   # the call names the title that comes

    def extend(self, extra: float) -> None:
        """⏱➕ The pause lasts `extra` seconds longer, and the hall sees it."""
        self.advance_at += extra
        if self.held_left is not None:
            self.held_left += extra   # held by planning: the held seconds grow too
        self.shown = True

    def hold(self, now: float) -> None:
        """Planning is open over the pause: it stands at the seconds it had left."""
        if self.held_left is None:
            self.held_left = max(0.0, self.advance_at - now)
        self.advance_at = now + self.held_left

    def count_on(self) -> None:
        """Back in Playing: the pause counts down again from where it stood."""
        self.held_left = None

    def release(self) -> tuple[PlaylistTable, int, Path] | None:
        """The pause is over: the title it led into, which is no longer pending."""
        nxt, self.pending = self.pending, None
        return nxt

    def lead_in(self) -> None:
        """The released title starts: it was called in the pause if the hall saw one."""
        self.leads_in = self.shown

    def take_lead_in(self) -> bool:
        """For the title now adopted: was it led in by a pause? Asked once."""
        led, self.leads_in = self.leads_in, False
        return led

    def cancel(self) -> None:
        """A stop or a manual play: no pause runs and none is held."""
        self.pending = None
        self.held_left = None
