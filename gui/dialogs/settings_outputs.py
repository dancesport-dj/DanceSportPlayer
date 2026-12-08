"""The output rows of the Sound & player tab: the sound card and output pair
each player plays on, and the saved output profiles that switch them
together.

Split off gui.dialogs.settings_sound as a mixin of SoundTabMixin.
"""
import copy
import sys
from collections.abc import Callable

from PySide6.QtMultimedia import QMediaDevices
from PySide6.QtWidgets import QComboBox, QGridLayout, QHBoxLayout, QInputDialog, QLabel, QPushButton

from gui.dialogs import audio_output_choices, audio_output_pairs
from gui.dialogs.settings_look import DialogHost
from planner import i18n
from shared import ask
from shared.audio import profiles
from shared.audio.playback import SYSTEM_DEFAULT, choice_pair, match_output, output_key, pair_label, split_output_key


def _pair_text(name, pair):
    """🔀 "<card> — Out 3/4": on Windows with "· WASAPI", the way it is played
    — routed past Qt's own output, straight to the card."""
    text = "%s — %s" % (name, pair_label(pair))
    return text + " · WASAPI" if sys.platform == "win32" else text


class OutputRowsMixin(DialogHost):
    """🔀 Outputs and output profiles on the 🔊 Sound & player tab."""

    profiles_cb: Callable[[dict], None] | None

    def _add_output_rows(self, settings, plyt):
        """🔈 One output per source — see shared.audio.playback.OUTPUT_SOURCES."""
        plyt.addWidget(QLabel(
            "<b>🔈 Outputs</b> — where each part of the evening is heard:"))
        self._add_profile_rows(settings, plyt)
        # The outputs of the profile shown: a vanished one fell back to Main's.
        saved = self.profile_work.get(profiles.OUTPUTS_KEY) or {}
        # Names to save with a choice: what the OS calls it, or what it was
        # called when it was chosen, for a card that is not plugged in now.
        self.output_names = {i: c.get("name") for c in saved.values()
                              if isinstance(c, dict) and (i := c.get("id"))}
        captions = {"music": "🎵  Music:",
                    "cartwall": "🎛  Cartwall:", "announcer": "🔈  Announcements:",
                    "cue": "🎧  Pre-listen:"}
        tip = (
            "Every output the operating system lists can be chosen. On a sound card\n"
            "with several outputs, each pair that shows up as a device of its own\n"
            "(\"Out 3/4\" next to \"Out 1/2\") can take a source of its own. A card\n"
            "listed as ONE multichannel device offers its further pairs as\n"
            "\"— Out 3/4\" entries. There the app makes the music's tempo\n"
            "itself (⏩ Tempo): the pitch stays.\n"
            "\n"
            "A card that is not plugged in plays on the system default until it is back.")
        cue_tip = (
            "▶ in the library pane, the 🏆 pane, the Similar window and the\n"
            "event plan plays here, with a mini player of its own, and the\n"
            "music keeps running. Refused while it is the output the music\n"
            "plays on, unless it is the only output. \"Same as the music\": they\n"
            "play on the music's player.")
        grid = QGridLayout()
        self.output_combos = {}
        # 🎧 Pre-listen right below the music: the two the desk is set up by.
        # Announcements rarely need an output of their own — they come last.
        order = ("music", "cue", "cartwall", "announcer")
        for row, source in enumerate(order):
            combo = QComboBox()
            combo.setToolTip(cue_tip if source == "cue" else tip)
            grid.addWidget(QLabel(captions[source]), row, 0)
            grid.addWidget(combo, row, 1)
            self.output_combos[source] = combo
        grid.setColumnStretch(1, 1)
        plyt.addLayout(grid)
        # Shown while such a card is plugged in.
        self.pair_note = QLabel(i18n.t(
            "🔀 A card listed as one multichannel device offers its further "
            "outputs (\"— Out 3/4\") to every source. There the app makes the "
            "music's tempo itself, with the stretch chosen under ⏩ Tempo: the "
            "pitch stays, at a little more CPU than on a whole output."))
        self.pair_note.setWordWrap(True)
        plyt.addWidget(self.pair_note)
        self._fill_outputs(saved)
        self._watch_music_pair(self.output_combos["music"])
        for combo in self.output_combos.values():
            combo.activated.connect(self._profile_edited)   # after the pair prompt's veto
        # 🔌 A card plugged in or pulled out while the dialog is open.
        self.sound_devices = QMediaDevices(self)
        self.sound_devices.audioOutputsChanged.connect(self._fill_outputs)

    def _add_profile_rows(self, settings, plyt):
        """🎧 Named sets of the pickers below — see shared.audio.profiles. The
        dialog works on its own copy; an edit, a save and a delete go to the
        window at once (`_profile_kept`), picking another profile and every
        other setting wait for OK. Main and
        Rehearsal are always in it (a settings file from before them gets both)."""
        self.profile_work = {
            key: copy.deepcopy(settings[key])
            for key in (profiles.OUTPUTS_KEY, profiles.PROFILES_KEY, profiles.ACTIVE_KEY)
            if key in settings}
        # Main is the default: a file with no (or a vanished) active profile opens
        # on it, with Main's outputs in the pickers (ensure_builtin).
        profiles.ensure_builtin(self.profile_work)
        # The profile the window runs: only "Save as…" and a delete of it
        # move it before OK, a mere pick does not.
        self.profile_live = profiles.active_profile(self.profile_work)
        row = QHBoxLayout()
        row.addWidget(QLabel(i18n.t("🎧  Profile:")))
        self.profile_combo = QComboBox()
        self.profile_combo.setToolTip(i18n.t(
            "A profile is a saved set of the outputs below. Main is the hall\n"
            "(music on the PA); Rehearsal is everything on the headphones and\n"
            "the hall hears nothing of it. Both always exist; you can add more\n"
            "of your own. Switch here, or from the status bar at the bottom\n"
            "while the app runs."))
        self.profile_combo.activated.connect(self._profile_picked)
        row.addWidget(self.profile_combo, 1)
        self.profile_save_btn = QPushButton(i18n.t("💾 Save as…"))
        self.profile_save_btn.clicked.connect(self._profile_save)
        row.addWidget(self.profile_save_btn)
        self.profile_delete_btn = QPushButton(i18n.t("🗑 Delete"))
        self.profile_delete_btn.clicked.connect(self._profile_delete)
        # Main and Rehearsal cannot go: the button stays, plainly greyed.
        self.profile_delete_btn.setStyleSheet(
            "QPushButton:disabled { background: palette(midlight);"
            " color: palette(mid); border-color: palette(midlight); }")
        row.addWidget(self.profile_delete_btn)
        plyt.addLayout(row)
        self._fill_profiles()

    def _fill_profiles(self):
        """The profile picker from the dialog's working copy, on the active one."""
        work = self.profile_work
        active = profiles.active_profile(work)
        combo = self.profile_combo
        combo.clear()
        for name in profiles.profile_names(work):
            combo.addItem(name, name)
        combo.setCurrentIndex(max(0, combo.findData(active)))
        # Main and Rehearsal are always there; only your own go.
        self.profile_delete_btn.setEnabled(not profiles.is_builtin(active))
        if profiles.is_builtin(active):
            self.profile_delete_btn.setToolTip(i18n.t(
                "Main and Rehearsal cannot be deleted."))
        else:
            self.profile_delete_btn.setToolTip("")

    def _profile_picked(self, index):
        """A profile picked: its outputs fill the pickers (kept on OK)."""
        name = self.profile_combo.itemData(index)
        work = self.profile_work
        if profiles.switch_profile(work, name):
            self._fill_outputs(work[profiles.OUTPUTS_KEY])
        self._fill_profiles()

    def _profile_edited(self, _index=None):
        """A picker changed by hand: with a profile chosen that is an edit of
        it, so leaving for another profile and back keeps it. "Save as…" is
        only for a new name."""
        work = self.profile_work
        active = profiles.active_profile(work)
        if active:
            profiles.save_profile(work, active, self._output_values(),
                                  profiles.is_private(work, active))
            self._profile_kept()

    def _profile_kept(self, live: str | None = None):
        """💾 The profiles go to the window now, not on OK: a device defined
        for a profile must not be lost to a Cancel, a crash or a Settings left
        open (Marcel). The window stores and applies them.

        `live` is the profile the window runs afterwards: by default the one it
        runs now (Main when that is gone), whatever the dialog shows. A profile
        only picked here is an edit of that profile, not a switch of the hall:
        that waits for OK."""
        if self.profiles_cb is None:
            return
        stored = self._profile_values()[profiles.PROFILES_KEY]
        live = live or self.profile_live
        if live is None or live not in stored:
            live = profiles.MAIN
        running = {profiles.PROFILES_KEY: stored}
        profiles.switch_profile(running, live)
        self.profile_live = live
        self.profiles_cb({profiles.PROFILES_KEY: stored,
                           profiles.ACTIVE_KEY: live,
                           profiles.OUTPUTS_KEY: running[profiles.OUTPUTS_KEY]})

    def _profile_save(self):
        """💾 The pickers stored under a name, which becomes the active profile."""
        name, ok = QInputDialog.getText(
            self, i18n.t("🎧 Save audio profile"), i18n.t("Profile name:"),
            text=self.profile_combo.currentData() or "")
        name = name.strip()
        if not ok or not name:
            return
        work = self.profile_work
        if (name in profiles.profile_names(work) and name != profiles.active_profile(work)
                and not ask.confirm(self, i18n.t("🎧 Save audio profile"),
                    i18n.t("A profile called %s exists. Replace it?") % name)):
            return
        profiles.save_profile(work, name, self._output_values(),
                              profiles.is_private(work, name))
        self._fill_profiles()
        self._profile_kept(live=name)

    def _profile_delete(self):
        name = self.profile_combo.currentData()
        if profiles.is_builtin(name) or not ask.confirm(self, i18n.t("🎧 Delete audio profile"),
                i18n.t("Delete the profile %s? Main takes over.") % name):
            return
        work = self.profile_work
        profiles.delete_profile(work, name)
        # Main's outputs show now, or the next edit would rewrite Main with the
        # deleted profile's.
        profiles.switch_profile(work, profiles.MAIN)
        self._fill_outputs(work[profiles.OUTPUTS_KEY])
        self._fill_profiles()
        self._profile_kept()

    def _profile_values(self) -> dict:
        """The profile settings for values(): the working copy, with the
        pickers written into the active profile — they mirror it, so an edit
        that was not saved under a new name is an edit of that profile. Always
        both keys: Main and Rehearsal exist from the first start."""
        work = dict(self.profile_work)
        active = profiles.active_profile(work)
        if active:
            profiles.save_profile(work, active, self._output_values(),
                                  profiles.is_private(work, active))
        return {profiles.PROFILES_KEY: work.get(profiles.PROFILES_KEY, {}),
                profiles.ACTIVE_KEY: profiles.active_profile(work)}

    def _fill_outputs(self, saved=None):
        """🔌 The pickers' entries from what the OS lists now. On opening each
        picker is put on its `saved` choice; on every later fill — a card
        plugged in or pulled out — it stays on what it is on."""
        outputs = audio_output_choices()
        pairs = audio_output_pairs()
        self.output_names.update(outputs)
        for source, combo in self.output_combos.items():
            if saved is None:
                key = combo.currentData()
                want, pair = split_output_key(key) if key else (None, 0)
                name = self.output_names.get(want) if want else None
            else:
                choice = saved.get(source)
                want = choice.get("id") if isinstance(choice, dict) else None
                pair = choice_pair(choice) if want else 0
                name = choice.get("name") if isinstance(choice, dict) else None
            if want:
                # A card Windows numbered anew is that card, under its new id.
                want = match_output(outputs, want, name) or want
            key = output_key(want, pair) if want else want
            combo.blockSignals(True)
            combo.clear()
            if source == "music":
                combo.addItem("System default (follows the OS)", None)
            else:
                combo.addItem("Same as the music", None)
                combo.addItem("System default (follows the OS)", SYSTEM_DEFAULT)
            for dev_id, dev_name in outputs:
                combo.addItem(dev_name, dev_id)
                # 🔀 Out 3/4… of ONE multichannel device.
                for out in range(1, pairs.get(dev_id, 1)):
                    combo.addItem(_pair_text(dev_name, out), output_key(dev_id, out))
            if key and combo.findData(key) < 0:
                name = self.output_names.get(want) or want
                if pair:
                    name = _pair_text(name, pair)
                combo.addItem(i18n.t("⚠  %s (not connected)") % name, key)
            combo.setCurrentIndex(max(0, combo.findData(key)) if key else 0)
            combo.blockSignals(False)
        # What a declined channel pair goes back to: what this fill put there.
        self.music_kept = self.output_combos["music"].currentData()
        self.pair_note.setVisible(any(n > 1 for n in pairs.values()))

    def _watch_music_pair(self, combo):
        """🔀 Picking a channel pair for the music asks first: there the tempo
        is the app's own (stretch_engines), a little more CPU. What it keeps is the
        entry's key, not its row: a card plugged in moves the rows."""
        def picked(index):
            key = combo.itemData(index)
            _dev_id, pair = split_output_key(key or "")
            if pair and key != self.music_kept and not ask.confirm(self, i18n.t("Music on a channel pair"),
                    i18n.t("On %s the app makes the tempo itself, with the stretch "
                           "chosen under ⏩ Tempo: the pitch stays, "
                           "at a little more CPU than on a whole output.\n\nPlay the "
                           "music on this pair anyway?") % combo.itemText(index)):
                combo.setCurrentIndex(max(0, combo.findData(self.music_kept)))
                return
            self.music_kept = key
        combo.activated.connect(picked)

    def _output_values(self) -> dict:
        """The pickers as the "audio_outputs" setting: a source left on
        follow is left out."""
        chosen = {}
        for source, combo in self.output_combos.items():
            key = combo.currentData()
            if not key:
                continue
            dev_id, pair = split_output_key(key)
            chosen[source] = ({"id": dev_id} if dev_id == SYSTEM_DEFAULT
                              else {"id": dev_id, "name": self.output_names.get(dev_id)})
            if pair:
                chosen[source]["pair"] = pair
        return chosen
