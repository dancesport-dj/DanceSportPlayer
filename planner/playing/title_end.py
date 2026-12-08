"""Where the title on air ends: one rule for every place that shows or acts on it.

The order is the floor's. A 🥇 final's title playing on past its cut runs to
the file's end. A 🐂 Paso Doble on its highlight stop ends at that stop, or at
the file's end where no highlight was found. Otherwise the ⏳ play length cuts
it, unless the 🔇 dead air behind its last note comes first; with neither, the
file's own end ends it.

The play length is wall-clock music, so in file time it stretches with the
tempo rate, sits after whatever silence the stillness skip jumped, and keeps
the floor time already danced at an earlier tempo.
"""
from dataclasses import dataclass
from typing import Literal

EndReason = Literal["trophy", "highlight", "cut", "mute", "file"]


@dataclass(frozen=True)
class TitleClock:
    """How file time maps to floor time for the title on air."""
    rate: float = 1.0
    offset_ms: int = 0
    tempo_shift_secs: float = 0.0

    def file_ms(self, floor_secs: float) -> float:
        """The file position at which `floor_secs` of music have been heard:
        `audible_played_secs` inverted."""
        return ((floor_secs - self.tempo_shift_secs) * max(0.01, self.rate) * 1000
                + self.offset_ms)


@dataclass(frozen=True)
class EndRules:
    """What can end the title, as the window knows it now. `play_end_secs`
    is the play length plus a fade set to come after it, 0 = no timed cut."""
    celebrating: bool = False
    pd_runs_to_highlight: bool = False
    pd_stop_at: float | None = None
    play_end_secs: float = 0.0
    silence_stop_ms: int | None = None
    celebration_due: bool = False


@dataclass(frozen=True)
class TitleEnd:
    """`end_ms` is the file time the title ends at, None = the file's own end.
    `cut_ms` is where the timed cut sits even where dead air comes first, so
    its fade can still be drawn; `then_trophy` says the title comes back up
    after that cut."""
    reason: EndReason
    end_ms: float | None = None
    cut_ms: float | None = None
    then_trophy: bool = False


def title_end(rules: EndRules, clock: TitleClock) -> TitleEnd:
    """Where and why the title on air ends."""
    if rules.celebrating:
        return TitleEnd("trophy")
    if rules.pd_runs_to_highlight:
        stop = rules.pd_stop_at
        return TitleEnd("highlight", None if stop is None else stop * 1000)
    silence = rules.silence_stop_ms
    if rules.play_end_secs > 0:
        cut = clock.file_ms(rules.play_end_secs)
        if silence is not None and silence < cut:
            return TitleEnd("mute", silence, cut_ms=cut)
        return TitleEnd("cut", cut, cut_ms=cut, then_trophy=rules.celebration_due)
    if silence is not None:
        return TitleEnd("mute", silence)
    return TitleEnd("file")
