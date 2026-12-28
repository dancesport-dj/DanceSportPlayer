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

    from gui.decks.running_order import RunningOrder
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


@dataclass(frozen=True)
class ListPlace:
    """Where the next title stood in its list, for when it is taken out."""

    uid: int   # the title's placement (Row.uid)
    round_name: str
    ids: tuple[int, ...]   # every title of the list, in playing order

    @classmethod
    def of(cls, order: RunningOrder, row: int) -> ListPlace:
        held = order[row]
        return cls(held.uid, held.round_name, tuple(order.song_ids()))

    def same_list(self, order: RunningOrder) -> bool:
        """Whether any title of the list then is still in it: an edited list,
        not another one."""
        return not set(self.ids).isdisjoint(order.song_ids())

    def only_lost_titles(self, order: RunningOrder) -> bool:
        """The same list with titles taken out, not another one."""
        return order.has_songs() and set(order.song_ids()) <= set(self.ids)

    def follower_row(self, order: RunningOrder, row: int) -> int:
        """The row that comes now that the title of `row` is gone: its slot
        when another title was put there, else the first one left of those
        that stood behind it. -1 when there is none."""
        there = order.at(row)
        if there is not None and there.filled and (
                there.uid == self.uid or there.uid not in self.ids):
            return row
        behind = self.ids[self.ids.index(self.uid) + 1:]
        return next((r for r in map(order.row_of, behind)
                     if order.entry_at(r) is not None), -1)


@dataclass(frozen=True)
class CardTitle:
    """A title that waits on the card for ⏯, or did."""

    nxt: tuple[PlaylistTable, int, Path]
    place: ListPlace

    @classmethod
    def of(cls, table: PlaylistTable, row: int) -> CardTitle:
        order = table.row_meta
        return cls((table, row, Path(order[row].path_str)), ListPlace.of(order, row))


# 💤 The desk is looked at five times a second. So long without a look means
# the PC slept: its clock went on, the evening did not.
ASLEEP_SECS = 10.0


@dataclass
class BetweenDances:
    """The running pause (if any) and the title it leads into."""

    # (table, row, path) of the NEXT song while a pause runs; None = no pause.
    # Cleared by any manual stop/play.
    pending: tuple[PlaylistTable, int, Path] | None = None
    # Where it stands in its list, noted while it is there (see keep).
    place: ListPlace | None = None
    # Monotonic time that next song starts.
    advance_at: float = 0.0
    # The seconds the pause had left when Planning was opened over it, which
    # holds it there (see _between_tick); None while it counts.
    held_left: float | None = None
    # Monotonic time the pause was last looked at (see wake).
    looked_at: float | None = None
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
    round_place: ListPlace | None = None   # where it stood in its list
    # ⏭ auto-advance off: the title put under the cursor when one ended, to
    # be cued once the end has cleared the player (see _cue_next_song).
    cue_next: tuple[PlaylistTable, int, Path] | None = None
    cue_place: ListPlace | None = None   # where it stood in its list
    # The title that waits on the card, noted before an undo or redo, and one
    # that went from the card with its place in the list, by a deletion or a
    # redo: the undo cues it again (see _card_follows_undo).
    on_card: CardTitle | None = None
    off_card: CardTitle | None = None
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
        self.place = None
        self.round_start = None
        self.announced = False   # one spoken cue per pause
        self.quiet_until = 0.0   # …and the quiet the hall gets after it
        self.announce_lead_memo = None
        self.advance_at = now + gap
        self.looked_at = now
        self.shown = gap > 0     # 🖥 worth showing

    def retarget(self, nxt: tuple[PlaylistTable, int, Path]) -> None:
        """The pause runs on into `nxt` instead: the title it named would not
        play, or was taken out of the list."""
        self.pending = nxt
        self.place = None
        self.announced = False   # the call names the title that comes

    def keep(self, nxt: tuple[PlaylistTable, int, Path]) -> None:
        """The title still comes; `nxt` names the row it is on by now."""
        self.pending = nxt
        self.place = ListPlace.of(nxt[0].row_meta, nxt[1])

    def follow_swap(self, a: PlaylistTable, b: PlaylistTable) -> None:
        """Two lists trade places: whatever waits, for the end of the pause or
        for ⏯, is in the other one now."""
        other = {id(a): b, id(b): a}

        def moved(nxt):
            return nxt and (other.get(id(nxt[0]), nxt[0]), nxt[1], nxt[2])

        self.pending = moved(self.pending)
        self.cue_next = moved(self.cue_next)
        self.round_start = moved(self.round_start)

    def extend(self, extra: float) -> None:
        """⏱➕ The pause lasts `extra` seconds longer, and the hall sees it."""
        self.advance_at += extra
        if self.held_left is not None:
            self.held_left += extra   # held by planning: the held seconds grow too
        self.shown = True

    def wake(self, now: float) -> None:
        """Every look at the pause. After a sleep of the PC it goes on with the
        seconds it had left, instead of starting a title on waking."""
        if self.looked_at is not None and now - self.looked_at > ASLEEP_SECS:
            self.advance_at += now - self.looked_at
        self.looked_at = now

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

    def lead_in_again(self, called: bool) -> None:
        """The same title starts once more: a call in its pause still counts."""
        self.leads_in = called

    def take_lead_in(self) -> bool:
        """For the title now adopted: was it led in by a pause? Asked once."""
        led, self.leads_in = self.leads_in, False
        return led

    def cancel(self) -> None:
        """A stop or a manual play: no pause runs and none is held."""
        self.pending = None
        self.held_left = None
