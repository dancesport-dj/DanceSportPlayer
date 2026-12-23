"""🎵 What is on the deck right now — the facts every part of the evening reads.

Split off MainWindow, where these were four loose fields written by the player
and read by the loudness, pause, Paso Doble and analysis mixins alike. Holding
them in one object gives them one owner, and a part that is later cut out of
the window takes this one object instead of four window attributes.
"""
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class PlaybackState:
    """The title loaded on the deck and the generation of that load."""

    # The loaded file; None = nothing on the deck.
    path: Path | None = None
    # Its competition code ("LW", "PD", …, or a social dance's), "" if none.
    dance: str = ""
    # Bumped on EVERY play/stop, so a watchdog or late callback that carries
    # an older token silently no-ops once the operator has moved on.
    token: int = 0
    # It came out of a pause with seconds to it, so the pause named its dance.
    called_in_pause: bool = False
    # Its dance was called as it started, so a replay from the repaired copy
    # (`_on_repair_done`) does not name it again.
    called_at_start: bool = False
    # File time the 🔇 stillness skip jumped over on this title. It counts as
    # position but nobody danced to it, so the timed cut subtracts it again
    # (see audible_played_secs) — otherwise a silent intro shortens the round.
    offset_ms: int = 0
    # Floor seconds the tempo's history adds to the timed cut (see
    # tempo_shift_secs): music danced before a tempo change keeps the time
    # it took at its own tempo.
    tempo_shift_secs: float = 0.0
    # …and the changes that make it up, so a seek back can undo the ones
    # past where it lands (shared.audio.playback.rewind_tempo_history).
    tempo_marks: list = field(default_factory=list)
    # 🔁 Endless repeat at full length went off past where the play length's
    # fade begins: this title plays on to its own end and fades out there.
    runs_to_end: bool = False
    # 🌅 The music heard (seconds) at which this title's fade-in started;
    # None = no fade-in running.
    fade_in_from: float | None = None
    # 🌅 Seconds of music this title fades in over, 0 = it starts at full
    # level — kept for the waveform after the fade-in is through.
    fade_in_secs: float = 0.0
    # 🌅 The player position (ms) last read and the monotonic time it was
    # first seen, for carrying the heard time on between position updates.
    fade_in_seen: tuple[int, float] | None = None
    # 🐂 The playhead at the last Paso Doble tick: (path, seconds, monotonic
    # time), to tell a seek past the highlight stop from playing through it.
    pd_seen: tuple[str, float, float] | None = None
    # ✂️ What this session learned about how titles end, path → stops in full
    # sound. A title not in here gets asked when it is loaded; it reads False
    # while its probe runs and stays False when the probe gives no answer.
    hard_ends: dict[str, bool] = field(default_factory=dict)
    # 🔊 dB of this title's loudness cut that + at 100 % gave back; the next
    # title starts with its own cut again.
    cut_back_db: float = 0.0
    # ⏩ The pre-roll seek still owed once the media is open (ms); 0 = none.
    pre_roll_ms: int = 0
    # ⏯ Where the next load starts the title instead of its ↩ marker (ms):
    # the spot a hand put a cued title's playhead at; spent by that load.
    spot_ms: int | None = None
    # ↩ The file second this title was started from (its marker or that
    # spot), 0 = its top. The card's clock counts on from it; the ⏳ cut
    # does not (offset_ms books the skipped ground for that).
    start_ms: int = 0
    # Titles that would not play this session, path → the backend's reason.
    # Their rows stay red (a live Check-Music issue) until one plays again.
    failed: dict[str, str] = field(default_factory=dict)
    # Titles the backend ended at once and that were opened again from a
    # repaired copy (see mp3_repair), path → that copy.
    repaired: dict[str, Path] = field(default_factory=dict)
    # The load whose setSource errors queued before it may still arrive for:
    # they belong to the title it replaced. None once they are all seen.
    stale_error_token: int | None = None
    # The load a "measured tempo not trusted" toast was already shown for.
    doubt_token: int | None = None
    # 🧊 The stall watchdog: token, position and since-when it last saw the
    # title stand, and the token of the title it has already reloaded once.
    stall_seen: tuple = (None, 0, 0.0)
    # When it last looked at all: a long gap is the PC's sleep, not a stall.
    stall_looked: float = 0.0
    stall_reloaded: int | None = None
    # 🧊 Token and since-when the watchdog has seen this title still opening.
    loading_seen: tuple = (None, 0.0)
    # 🆘 The on-air note last written (deck index, row, path); None = there is
    # none on disk for this title.
    on_air: tuple | None = None
    # 🥇 (token, monotonic start) while a title of the final plays on after
    # its fade; a load or stop moves the token on, which ends it.
    celebrate: tuple | None = None
    # 🥇 Where in the file (ms) the fade reached its dip and it went to the
    # celebration: the green line on the waveform.
    celebrate_at_ms: int | None = None
    # 🌙 The closing song after a planned ⏹ stop while it is on the deck;
    # None once another title takes over.
    closing: Path | None = None
    # 🎶 The token of a title waiting for a background pad to fade out (see
    # _bed_first_ms); the wall counts that wait as music.
    bed_wait: int | None = None
    # ⏸ A list edit took the paused title off the deck (dragged to a
    # wishlist, removed): the pause goes on for the wall, so the 🎶 bed stays
    # down until ■ or the next title.
    paused_unload: bool = False
    # 🛑 The title is paused because the red button's fade held it: for the
    # wall that is a stop, so the 🎶 bed comes up (Marcel 2026-12-09). Ends
    # when the deck plays again.
    panic_held: bool = False
    # ⏱ Start-up latency of the running play request: when the ▶ was handled
    # and whether the "media ready" line has already been logged for it.
    play_t0: float | None = None
    ready_logged: bool = False
