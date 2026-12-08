"""🎙 How the between-dances calls are made, as one record.

The desk's ⚙ Settings, the evening's play panel and the 🔈 Test button all
pass the same five announcement settings around; this keeps them together.
"""
from dataclasses import dataclass

from planner.settings_defaults import setting


@dataclass(frozen=True)
class AnnounceStyle:
    """The voice ('female', 'male' or 'random'), the heat number, the call
    before the music (`wait`), 📣 "Nächster Tanz" (`lead`) and 🔢 only the
    heat."""
    voice: str = "random"
    heat: bool = False
    wait: bool = False
    lead: bool = False
    heat_only: bool = False

    @classmethod
    def from_settings(cls, settings: dict) -> AnnounceStyle:
        """The style as ⚙ Settings saved it."""
        return cls(str(setting(settings, "announce_voice")),
                   bool(setting(settings, "announce_heat")),
                   bool(setting(settings, "announce_wait")),
                   bool(setting(settings, "announce_lead")),
                   bool(setting(settings, "announce_heat_only")))
