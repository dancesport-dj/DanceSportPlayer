"""🔈 A title about to start with the music turned almost down.

Marcel: "Warn in a Dialog if we want to play a title from playlist an volume
is below 25%. Ask if intended and give option to set volume to 50 75 100".
A fader left low after a quiet request or a test is easy to miss until the
hall hears nothing. This module only decides, Qt-free; the question itself is
player.window.main_quiet_volume.

Kept on purpose, a level is not asked about again in this run of the app;
only a quieter one is.
"""
QUIET = 0.25   # the app's music fader below this is asked about
LOUDER = (0.5, 0.75, 1.0)   # what the operator can raise it to


class QuietGuard:
    """What the operator kept: asked once per level, as the headset guard."""

    def __init__(self) -> None:
        self.kept: float | None = None

    def asks(self, volume: float) -> bool:
        """Whether a start at this fader level is worth the question."""
        if volume >= QUIET:
            return False
        return self.kept is None or volume < self.kept

    def remember(self, volume: float) -> None:
        """The operator kept this level: only a quieter one asks again."""
        self.kept = volume
