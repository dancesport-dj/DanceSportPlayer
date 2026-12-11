"""🔈 A title about to start with the music turned almost down.

Marcel: "Warn in a Dialog if we want to play a title from playlist an volume
is below 25%. Ask if intended and give option to set volume to 50 75 100".
A fader left low after a quiet request or a test is easy to miss until the
hall hears nothing. This module only decides, Qt-free; the question itself is
player.window.main_quiet_volume.

Marcel 2026-12-11: "if a user choose keep we dont warn him again unless he
sets volume to 100% and after that lower". Keep silences the question; the
fader at 100 % arms it again.
"""
QUIET = 0.25   # the app's music fader below this is asked about
LOUDER = (0.5, 0.75, 1.0)   # what the operator can raise it to


class QuietGuard:
    """Whether the operator chose Keep since the fader was last at 100 %."""

    def __init__(self) -> None:
        self.kept = False

    def asks(self, volume: float) -> bool:
        """Whether a start at this fader level is worth the question."""
        return volume < QUIET and not self.kept

    def remember(self, volume: float) -> None:
        """The operator kept a low level: no more questions for now."""
        self.kept = True

    def moved(self, volume: float) -> None:
        """The fader moved: at 100 % a low level is asked about again."""
        if volume >= 1.0:
            self.kept = False
