"""What the ▶ Player tab does at the end of a list: 🔁 start it again,
or 🗑 empty it as it plays.

Split off gui.dialogs.settings_sound as a mixin of SoundTabMixin.
"""
from PySide6.QtWidgets import QCheckBox

from gui.dialogs.settings_look import DialogHost
from planner.settings_defaults import setting


class ListEndRowsMixin(DialogHost):
    """🔁 Start again at the end and 🗑 Remove played titles."""

    def _add_list_end_rows(self, settings, plyt):
        """The two rows; 🗑 on turns 🔁 off, an emptied list has
        nothing to start again with."""
        # On the ▶ Playing panel until 2026-12-17; set once, so it lives here.
        self.repeat_chk = QCheckBox("🔁  Start again at the end")
        self.repeat_chk.setToolTip(
            "When the LAST title of the list has finished, carry on with its\n"
            "first one instead of stopping — so a party keeps its music going\n"
            "without anybody at the desk.\n\n"
            "The 🏁 end of a round is untouched: that one happens between\n"
            "rounds, and still waits for the operator.\n\n"
            "Needs ⏭ auto-advance.")
        self.repeat_chk.setChecked(bool(setting(settings, "repeat_list")))
        plyt.addWidget(self.repeat_chk)
        self.remove_played_chk = QCheckBox("🗑  Remove played titles from the list")
        self.remove_played_chk.setToolTip(
            "A title that ran to its end leaves its list, so the list only\n"
            "holds what is still to come. ⏭ or starting another title does\n"
            "not count as played. ↶ Undo brings a title back.\n\n"
            "While it is on, 🔁 Start again at the end is off: an emptied\n"
            "list has nothing to start again with.")
        self.remove_played_chk.setChecked(bool(setting(settings, "remove_played")))
        self.remove_played_chk.toggled.connect(
            lambda on: self.repeat_chk.setEnabled(not on))
        self.repeat_chk.setEnabled(not self.remove_played_chk.isChecked())
        plyt.addWidget(self.remove_played_chk)
