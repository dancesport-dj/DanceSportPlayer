"""🎛 The Settings dialog's Play sets tab: the 🏆, 🎉 and 🏃 sets, and under
💃 Per dance every dance's own values: its length, its length per round, its
TSO pitch target and its relaxed top tempo.

Split off gui/dialogs/settings_dialog.py: building the tab, and reading
its settings back for SettingsDialog.values().
"""
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gui.dialogs.default_marks import ChangedMarks, Default, at_default, changed_signal
from gui.dialogs.settings_look import DialogHost, add_reset_footer
from gui.dialogs.settings_search import SettingsSearch
from planner import i18n
from planner.dances import TOURNAMENT_ORDER, Dance
from planner.models import TEMPO_RANGES, TsoBand
from planner.playing.celebration import celebrate_mode
from planner.playing.play_sets import (
    DANCE_SECS_KEY,
    GEMUETLICH_DANCES,
    LEN_MAX,
    LEN_STEP,
    PAUSE_MAX_SECS,
    ROUND_DANCE_SECS_KEY,
    ROUND_KINDS,
    ROUND_PD_KEY,
    XFADE_MAX_SECS,
    XFADE_MIN_SECS,
    dance_secs_of,
    dblclick_ask_of,
    gemuetlich_max_of,
    gemuetlich_of,
    parse_play_length,
    pd_of,
    play_set_of,
    round_dance_secs_of,
    round_pd_n_of,
    tso_of,
)
from planner.settings_defaults import setting
from planner.terms import dance_name, round_name, rules_name
from shared import ask
from shared.appearance import theme
from shared.widgets import guard_wheel, hsep
from shared.xfade_view import CrossfadeCurveButton, CrossfadeView

ROUND_HEADS: dict[str, str] = dict(zip(ROUND_KINDS, ("Vorrunde", "Zwischenrunde", "Semifinale",
                                     "Finale"), strict=True))
DANCE_LIST_WIDTH = 330   # a dance's name and what is set for it, unclipped
# The texts that stood above the grids: now the tooltips of their rows.
PER_DANCE_TIP = (
    "<b>⏱ Per dance</b> — a dance given a length of its own is cut "
    "there instead, as long as a list plays this set's length and is not "
    "on ⏭ Auto with no pause. The ▶ Playing panel names the dance under "
    "its length.")
PER_ROUND_TIP = (
    "<b>⏱ Per round</b> — the lengths of one kind of round, every "
    "heat of it alike, on top of the per-dance ones. Left on “— the "
    "dance's length”, a dance runs its per-dance length in that "
    "round. One setting covers every intermediate round.")
TSO_BAND_TIP = (
    "<b>🎚 TSO pitch target</b> — which takt the 🎚 button pitches a "
    "heat to. <i>Middle of the round</i> puts the round on one takt: "
    "the takt most of its titles are on where a step of one gets the "
    "rest there cheaply (T30+T31+T31 Cha-Chas → 31), the middle of "
    "its takte where it does not (T24+T25+T25 Rumbas → 24.5, "
    "T50+T52+T52 Quicksteps → 51). Nothing moves more than a takt. A fixed takt "
    "puts every title of that dance on the same tempo instead — worth "
    "setting on the slow dances, where one takt out of 24 is twice "
    "the pitch shift one takt out of 50 is.")
TOP_TEMPO_TIP = (
    "<b>🛋 Relaxed top tempo</b> — what the 🛋 button holds a dance "
    "to at a party: a title recorded faster is slowed down to it "
    "(Jive T41 instead of T43), a slower one is left alone. "
    "<i>No limit</i> leaves the dance as it was recorded.")


class PlaySetsTabMixin(DialogHost):
    """The 🎛 Playsets tab of SettingsDialog."""

    tabs: QTabWidget  # set by SettingsDialog, which builds the tab bar
    marks: ChangedMarks  # set by SettingsDialog once every tab is built
    search: SettingsSearch  # set by SettingsDialog

    if TYPE_CHECKING:
        def _marked_defaults(self) -> list[Default]: ...

    def _setup_play_sets_tab(self, settings, tabs):
        """🎛 Playsets: what the two buttons on the ▶ panel apply."""
        # ═══ Tab 4: Play sets — what the two buttons on the ▶ panel apply ═══
        sets_tab = QWidget()
        tlyt = QVBoxLayout(sets_tab)
        tlyt.setSpacing(8)
        tlyt.addWidget(QLabel(
            "<b>🎛 Playsets</b> — the set buttons on the ▶ Playing panel put "
            "the controls on these values in one press:"))

        self.single_set_chk = QCheckBox(
            "One button for all sets, named for the one that is on")
        self.single_set_chk.setChecked(setting(settings, "single_set_button") is not False)
        tlyt.addWidget(self.single_set_chk)

        self.set_widgets = {}
        # One place for the three sets, a tab each: three boxes repeated the
        # same rows (Marcel, 2026-12-12: mock P2). 🔎 opens the tab of a match.
        self.set_tabs = QTabWidget()
        for which, caption, blurb in (
                ("tournament", "🏆  Tournament set",
                 "The values a heat is run with — pressed to get back to them "
                 "after a party list has pulled the panel somewhere else."),
                ("party", "🎉  Party set",
                 "Applied by itself as soon as you play from the 🤸 Practice / "
                 "party list, and switched back when a tournament deck takes over."),
                ("training", "🏃  Training set",
                 "A party's way of playing with a pause between the titles to "
                 "talk and take position, and a short wait before a Paso Doble.")):
            self._add_play_set_box(self.set_tabs, settings, which, caption, blurb)
        tlyt.addWidget(self.set_tabs)
        self._tint_the_set_tabs()
        self._add_per_dance(tlyt, settings)

        pd_note = QLabel(
            "🐂 Each set carries its own Paso Doble values. Under 🏆 the "
            "highlight stop is <i>off</i> by default: the detection is not good "
            "enough yet to cut a competition Paso Doble on, and a heat stopped "
            "in the wrong bar is danced twice. Under 🎉 it stops after the 2nd "
            "highlight and waits 1 s, under 🏃 2 s, so the couples can take "
            "their position.")
        pd_note.setWordWrap(True)
        pd_note.setStyleSheet("color:#666; font-size:11px;")
        tlyt.addWidget(pd_note)

        self.play_sets_reset_btn = QPushButton("↺ Reset to defaults")
        self.play_sets_reset_btn.setToolTip(
            "Puts everything on this tab back on the values the program\n"
            "ships with. Nothing is saved until you press OK.")
        self.play_sets_reset_btn.clicked.connect(self._reset_play_sets)
        add_reset_footer(tlyt, self.play_sets_reset_btn)
        self.play_sets_page = sets_tab
        sets_idx = tabs.addTab(sets_tab, "🎛 Playsets")
        return sets_idx

    def _confirm_reset(self) -> bool:
        return ask.confirm(self, i18n.t("Reset to defaults"),
            i18n.t("Put every value on the 🎛 Playsets tab back on the "
                   "default? Nothing is saved until you press OK."))

    def _reset_play_sets(self) -> None:
        """↺ Build the tab again from no settings at all: every field falls
        back to the value the program ships with."""
        if not self._confirm_reset():
            return
        self._rebuild_play_sets()

    def _rebuild_play_sets(self) -> None:
        for i in range(self.tabs.count()):
            page = self.tabs.widget(i)
            if isinstance(page, QScrollArea) and page.widget() is self.play_sets_page:
                break
        else:
            return
        scratch = QTabWidget()
        self._setup_play_sets_tab({}, scratch)
        fresh = scratch.widget(0)
        scratch.removeTab(0)
        if fresh is None:
            return
        with self.search.tab_rebuilt():
            page.setWidget(fresh)
            guard_wheel(fresh)   # the dialog guarded only the widgets it opened with
            self.play_sets_page = fresh
            scratch.deleteLater()
            self.marks.watch(self._marked_defaults())

    def _play_set_defaults(self) -> list[Default]:
        """The sets' boxes and the per-dance inputs, each with the value the
        program ships. Left out: the 🔀 curve button, an icon with no text to
        colour, and the 🐂 per-dance pick, which mirrors the 🏆 set's stop."""
        marked = [d for which in self.set_widgets for d in self._set_defaults(which)]
        return marked + self._per_dance_defaults()

    def _set_defaults(self, which: str) -> list[Default]:
        """One set's boxes, each with the value the program ships."""
        w = self.set_widgets[which]
        shipped = self._shipped_set(which)
        marked = [Default(w["length"], shipped["secs"], read=lambda: self._play_set_secs(w))]
        marked += [Default(w[key], shipped[key]) for key in ("fade", "xfade", "xfade_on")]
        marked += [Default(box, shipped[key]) for key, box in w["boxes"].items()]
        if "pause" in w:
            marked.append(Default(w["pause"], shipped["pause_secs"]))
        marked += [Default(widget, shipped[key])
                   for widget, key in zip(w["pd"], ("pd_stop", "pd_n", "pd_delay"), strict=True)]
        return marked

    def _tint_the_set_tabs(self) -> None:
        """A set holding a value off its default shows its tab in the marks'
        blue: the other sets' values are out of sight."""
        for index, which in enumerate(self.set_widgets):
            defaults = self._set_defaults(which)

            def tint(*_, i=index, ds=defaults):
                self._tint_set_tab(i, ds)
            for default in defaults:
                changed_signal(default.widget).connect(tint)
                if isinstance(default.widget, QComboBox) and default.widget.isEditable():
                    default.widget.editTextChanged.connect(tint)
            tint()

    def _tint_set_tab(self, index: int, defaults: list[Default]) -> None:
        changed = not all(at_default(d) for d in defaults)
        ink = theme.qcolor(ChangedMarks.CHANGED_INK, "ink") if changed else QColor()
        self.set_tabs.tabBar().setTabTextColor(index, ink)

    @staticmethod
    def _shipped_set(which: str) -> dict:
        """Every value of one set as the program ships it, as the box reads them."""
        shipped = dict(play_set_of({}, which), tso=tso_of({}, which),
                       dblclick_ask=dblclick_ask_of({}, which), **pd_of({}, which))
        if which == "party":
            shipped["gemuetlich"] = gemuetlich_of({}, which)
        return shipped

    def _per_dance_defaults(self) -> list[Default]:
        def length(combo, opened, value):
            return Default(combo, value,
                           read=lambda: self._dance_len_secs(combo, opened))
        shipped_lens = dance_secs_of({})
        shipped_rounds = round_dance_secs_of({})
        marked = [length(combo, opened, shipped_lens.get(dance))
                  for dance, (combo, opened) in self.dance_len_combos.items()
                  if dance != Dance.PD]
        marked += [length(combo, opened, shipped_rounds.get(kind, {}).get(dance))
                   for (kind, dance), (combo, opened) in self.round_len_combos.items()]
        marked += [Default(combo, round_pd_n_of({}).get(kind))
                   for kind, combo in self.round_pd_combos.items()]
        marked += [Default(combo, TsoBand.of(None)) for combo in self.band_combos.values()]
        marked += [Default(spin, gemuetlich_max_of({}, dance) or 0.0)
                   for dance, spin in self.gem_spins.items()]
        return marked

    def _add_play_set_box(self, set_tabs, settings, which, caption, blurb):
        """🏆/🎉 One play set's tab: length, fades, crossfade and switches."""
        cur = dict(play_set_of(settings, which), tso=tso_of(settings, which),
                   dblclick_ask=dblclick_ask_of(settings, which))
        if which == "party":
            cur["gemuetlich"] = gemuetlich_of(settings, which)
        box = QWidget()
        blyt = QVBoxLayout(box)
        hint = QLabel(blurb)
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#777; font-size:11px;")
        blyt.addWidget(hint)

        row = QHBoxLayout()
        row.addWidget(QLabel("Play length:"))
        length = QComboBox()
        length.addItem("full — to each title's own end", 0)
        for s in range(LEN_STEP, LEN_MAX + 1, LEN_STEP):
            length.addItem(f"{s // 60}:{s % 60:02d}", s)
        # Typable as well as pickable — the rungs are 15 s apart and a heat
        # that wants 1:37 has to be able to say so here too, not only on the
        # panel. NoInsert: a typed length is read back from the text, it
        # must not grow the list.
        length.setEditable(True)
        length.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        length.setToolTip("Pick a length or type one: m:ss, seconds, "
                          "or 'full'")
        idx = length.findData(cur["secs"])
        if idx >= 0:
            length.setCurrentIndex(idx)
        else:
            # An off-ladder length typed in earlier: show it as it is, or
            # reopening the dialog would silently snap it to a rung.
            length.setEditText(
                f"{cur['secs'] // 60}:{cur['secs'] % 60:02d}")
        row.addWidget(length)
        row.addSpacing(12)
        row.addWidget(QLabel("Fade-out:"))
        fade = QDoubleSpinBox()
        fade.setRange(0, 10)
        fade.setDecimals(1)
        fade.setSingleStep(0.5)
        fade.setSuffix(" s")
        fade.setValue(float(cur["fade"]))
        fade.setToolTip("How long the volume takes to ramp down to 0 when\n"
                        "the play length cuts a title — half-second steps")
        row.addWidget(fade)
        fade_inside = QCheckBox("within the length")
        fade_inside.setChecked(bool(cur["fade_inside"]))
        fade_inside.setToolTip(
            "Ticked: the fade-out ends at the play length.\n"
            "Unticked: the title plays its full length, then fades out.")
        row.addWidget(fade_inside)
        row.addStretch(1)
        blyt.addLayout(row)
        # 🔀 A row of its own: beside the length and the fade the line
        # was 963 px wide in English, and the tab scrolled sideways.
        xrow = QHBoxLayout()
        xfade_on, xfade, curves = self._add_crossfade_controls(xrow, cur)
        xrow.addStretch(1)
        blyt.addLayout(xrow)

        boxes = self._add_play_set_checks(blyt, cur)
        boxes["fade_inside"] = fade_inside
        self.set_widgets[which] = {"length": length, "fade": fade,
                                    "xfade": xfade, "xfade_on": xfade_on,
                                    "xfade_curve": curves,
                                    "boxes": boxes, "secs": cur["secs"]}
        self.set_widgets[which]["pd"] = self._add_pd_row(blyt, settings, which)
        if "pause_secs" in cur:
            prow = QHBoxLayout()
            prow.addWidget(QLabel("Pause between songs:"))
            pause = QSpinBox()
            pause.setRange(0, PAUSE_MAX_SECS)
            pause.setSuffix(" s")
            pause.setValue(int(cur["pause_secs"]))
            prow.addWidget(pause)
            prow.addStretch(1)
            blyt.addLayout(prow)
            self.set_widgets[which]["pause"] = pause
            # ⏸ No pause ticked: its seconds change nothing, so they grey out
            # (the value stays, as on the panel).
            no_pause = boxes["pause_off"]
            no_pause.toggled.connect(lambda off, s=pause: s.setEnabled(not off))
            pause.setEnabled(not no_pause.isChecked())
        if which == "tournament":
            # 🥇 Only a competition has a final to play on after.
            self._add_celebrate_box(blyt, settings)
        blyt.addStretch(1)   # 🏆 with its 🥇 box sets the height; the others top-aligned
        set_tabs.addTab(box, caption)

    def _add_celebrate_box(self, set_lyt, settings):
        """🥇 The final plays on: which of its titles come back up after the
        play length faded them out, how loud, and over how long."""
        box = QGroupBox("🥇  Final: the music plays on")
        self.celebrate_box = box
        blyt = QVBoxLayout(box)
        hint = QLabel(
            "After the play length has faded a title of the final out, it "
            "comes back up as background while the couples celebrate — until "
            "🔉↓ fades it, the next title starts or the file ends. Only under "
            "✋ Manual: with ⏭ Auto the ⏸ pause and its music follow each "
            "title, and a title of the final ends as always.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#777; font-size:11px;")
        self.celebrate_hint = hint
        blyt.addWidget(hint)

        row = QHBoxLayout()
        mode = QComboBox()
        for caption, key in (("Off", "off"),
                             ("After the last dance of the final", "last"),
                             ("After every dance of the final", "all")):
            mode.addItem(caption, key)
        mode.setCurrentIndex(mode.findData(celebrate_mode(settings)))
        mode.setToolTip("Which titles of the final come back up after the play\n"
                        "length has faded them out. A round is the final when it\n"
                        "is named Finale, Final or Endrunde.")
        self.celebrate_mode = mode
        row.addWidget(mode)
        row.addStretch(1)
        blyt.addLayout(row)
        blyt.addWidget(QLabel(i18n.t(
            "Level, dip and times: ▶ Player → ▸ Advanced.")))
        set_lyt.addWidget(box)

    def _add_pd_row(self, blyt, settings, which):
        """🐂 One set's Paso Doble: the highlight stop, which highlight, and
        the wait after the call."""
        pd = pd_of(settings, which)
        row = QHBoxLayout()
        stop = QCheckBox("🐂  Paso Doble: stop after highlight")
        stop.setChecked(pd["pd_stop"])
        if which == "tournament":
            stop.setToolTip("Shut the music off at the chosen highlight instead of\n"
                            "the play length. Off by default: a highlight detected\n"
                            "in the wrong bar cuts the heat short.")
        else:
            stop.setToolTip("Shut the music off at the chosen highlight instead of\n"
                            "the play length. On by default: at a party the\n"
                            "Paso Doble ends on its 2nd highlight.")
        row.addWidget(stop)
        n = QSpinBox()
        n.setRange(1, 3)
        n.setValue(pd["pd_n"])
        n.setToolTip("Which highlight ends the Paso Doble — usually the 2nd,\n"
                     "in rare cases the 3rd.")
        row.addWidget(n)
        row.addSpacing(12)
        row.addWidget(QLabel("Start after:"))
        delay = QDoubleSpinBox()
        delay.setDecimals(1)
        delay.setSingleStep(0.5)
        delay.setRange(0, 60)
        delay.setSuffix(" s")
        delay.setValue(pd["pd_delay"])
        if which == "tournament":
            delay.setToolTip("Hold a Paso Doble back this long before the music\n"
                             "starts. 0 s = at once: at a competition the couples\n"
                             "stand before the music, the chairman's call is the wait.")
        else:
            delay.setToolTip("Hold a Paso Doble back this long before the music\n"
                             "starts, so the couples can take their position.")
        row.addWidget(delay)
        stop.toggled.connect(n.setEnabled)
        n.setEnabled(stop.isChecked())
        row.addStretch(1)
        blyt.addLayout(row)
        return stop, n, delay

    def _add_crossfade_controls(self, row, cur):
        """🔀 A play set's crossfade switch, seconds, curve and preview."""
        # 🔀 Its own switch, as on the panel: off keeps the seconds.
        xfade_on = QCheckBox("🔀  Crossfade:")
        xfade_on.setChecked(bool(cur["xfade_on"]))
        xfade_on.setToolTip("The next title comes in under the end of the\n"
                            "last one — only where the list walks on with\n"
                            "no pause. Off: one ends, the next starts.")
        row.addWidget(xfade_on)
        xfade = QDoubleSpinBox()
        xfade.setRange(XFADE_MIN_SECS, XFADE_MAX_SECS)
        xfade.setDecimals(1)
        xfade.setSingleStep(0.5)
        xfade.setSuffix(" s")
        xfade.setValue(float(cur["xfade"]))
        xfade.setToolTip(
            "How long the two titles play together — half-second steps")
        row.addWidget(xfade)
        curves = CrossfadeCurveButton()
        curves.setAccessibleName(i18n.t("Shape of the crossfade"))
        curves.set_curve(str(cur["xfade_curve"]))
        row.addWidget(curves)
        xfade_view = CrossfadeView()
        row.addWidget(xfade_view)

        def sync_xfade(*_, on=xfade_on, spin=xfade, curves=curves,
                       view=xfade_view):
            spin.setEnabled(on.isChecked())
            curves.setEnabled(on.isChecked())
            view.set_curve(curves.curve())
            view.set_secs(spin.value() if on.isChecked() else 0.0)
        xfade_on.toggled.connect(sync_xfade)
        xfade.valueChanged.connect(sync_xfade)
        curves.curveChanged.connect(sync_xfade)
        sync_xfade()
        return xfade_on, xfade, curves

    def _add_play_set_checks(self, blyt, cur):
        """A play set's switches (⏭ ⏸ 🔈 ❓ 🎚), keyed by setting."""
        boxes = {}
        for key, label, tip in (
                ("advance", "⏭  Auto-advance to next song", ""),
                ("pause_off", "⏸  No pause between songs", ""),
                ("announce", "🔈  Announce next dance", ""),
                ("dblclick_ask", "❓  Ask before a double-click stops the title",
                 "On: a double-click on another title while one is playing\n"
                 "asks first — No keeps the music on the floor.\n"
                 "Off: the new title takes over at once."),
                ("tso", "🎚  TSO pitch to the heat tempo",
                 "Pitch every title to the mean tempo of its dance in the\n"
                 "current round, kept inside the TSO range — what a heat is\n"
                 "danced to. Wrong for a party, where the next song is a\n"
                 "different dance at whatever tempo it was recorded at."),
                ("gemuetlich", "🛋  Relaxed: hold each dance to its top tempo",
                 "Takes the TSO button's place on the party list: a title\n"
                 "recorded faster than the top tempo set below for its\n"
                 "dance is slowed down to it. Slower titles are left alone.")):
            if key not in cur:   # 🛋 a party has it, a heat does not
                continue
            # 🎚 TSO, or the WDSF CR outside the German terms.
            chk = QCheckBox(rules_name(i18n.t(label)))
            chk.setChecked(bool(cur[key]))
            if tip:
                chk.setToolTip(rules_name(i18n.t(tip)))
            blyt.addWidget(chk)
            boxes[key] = chk
        return boxes

    def _add_per_dance(self, tlyt, settings):
        """💃 Every dance's own values in one place: the dances as a list,
        what differs from the default beside each, and the one picked with
        its 🏆 and 🎉 values to the right. A party dance has only 🎉."""
        tlyt.addWidget(hsep())
        head = QLabel(
            "<b>💃 Per dance</b> — pick a dance: its length, its rounds, its "
            "pitch target and its relaxed top tempo. The list names what "
            "differs from the default.")
        head.setWordWrap(True)
        tlyt.addWidget(head)
        self._add_dance_widgets(settings)
        self.dance_list = QTreeWidget()
        self.dance_list.setHeaderHidden(True)
        self.dance_list.setRootIsDecorated(False)
        self.dance_list.setColumnCount(2)
        self.dance_list.setFixedWidth(DANCE_LIST_WIDTH)
        self.dance_list.setStyleSheet("QTreeView::item { padding: 3px 0px; }")
        self.dance_pages = QStackedWidget()
        self.dance_items: dict[str, QTreeWidgetItem] = {}
        for dance in self._listed_dances():
            if dance not in self.dance_len_combos and dance == self._first_party_dance():
                self._add_party_heading()
            item = QTreeWidgetItem(self.dance_list, [dance_name(dance, dance), ""])
            item.setData(0, Qt.ItemDataRole.UserRole, self.dance_pages.count())
            self.dance_pages.addWidget(self._dance_page(dance))
            self.dance_items[dance] = item
            for widget in self._widgets_of(dance):
                changed_signal(widget).connect(lambda *_, d=dance: self._sum_up(d))
                if isinstance(widget, QComboBox) and widget.isEditable():
                    widget.editTextChanged.connect(lambda *_, d=dance: self._sum_up(d))
            self._sum_up(dance)
        self.dance_list.resizeColumnToContents(0)
        rows = self.dance_list.topLevelItemCount()
        self.dance_list.setMinimumHeight(self.dance_list.sizeHintForRow(0) * rows + 6)
        self.dance_list.currentItemChanged.connect(self._show_dance)
        if (first := self.dance_list.topLevelItem(0)) is not None:
            self.dance_list.setCurrentItem(first)
        row = QHBoxLayout()
        row.addWidget(self.dance_list, alignment=Qt.AlignmentFlag.AlignTop)
        row.addWidget(self.dance_pages, stretch=1, alignment=Qt.AlignmentFlag.AlignTop)
        tlyt.addLayout(row)

    def _listed_dances(self) -> list[str]:
        """The tournament dances in their order, then the party dances."""
        return list(self.dance_len_combos) + [
            d for d in GEMUETLICH_DANCES if d not in self.dance_len_combos]

    def _first_party_dance(self) -> str:
        return next(d for d in GEMUETLICH_DANCES if d not in self.dance_len_combos)

    def _add_party_heading(self) -> None:
        """A row that is no dance: it heads the dances only a party has."""
        heading = QTreeWidgetItem(self.dance_list, [i18n.t("🎉 Party dances"), ""])
        heading.setFlags(Qt.ItemFlag.NoItemFlags)
        font = heading.font(0)
        font.setItalic(True)
        heading.setFont(0, font)

    def _add_dance_widgets(self, settings) -> None:
        """Every dance's inputs, before any is laid out: its length, its
        length per kind of round, its pitch target and its top tempo."""
        dances = [d for d in TOURNAMENT_ORDER if d in TEMPO_RANGES]
        stored = dance_secs_of(settings)
        self.dance_len_combos: dict[str, tuple[QComboBox, int | None]] = {}
        for dance in dances:
            if dance == Dance.PD:
                # 🐂 Full or a highlight, never a time: tied to the 🏆 set's stop.
                combo = self._pd_len_combo(self.set_widgets["tournament"]["pd"])
                self.dance_len_combos[dance] = (combo, None)
            else:
                secs = stored.get(dance)
                self.dance_len_combos[dance] = (
                    self._len_combo("— the set's length", secs), secs)
        by_round = round_dance_secs_of(settings)
        stored_pd = round_pd_n_of(settings)
        self.round_len_combos: dict[tuple[str, str],
                                     tuple[QComboBox, int | None]] = {}
        self.round_pd_combos: dict[str, QComboBox] = {}
        for kind in ROUND_KINDS:
            self.round_pd_combos[kind] = self._pd_round_combo(
                "— the dance's length", stored_pd.get(kind))
            for dance in dances:
                if dance != Dance.PD:
                    secs = by_round.get(kind, {}).get(dance)
                    self.round_len_combos[(kind, dance)] = (
                        self._len_combo("— the dance's length", secs), secs)
        bands = settings.get("tso_band") or {}
        self.band_combos: dict[str, QComboBox] = {d: self._band_combo(d, bands.get(d)) for d in dances}
        self.gem_spins = {d: self._top_tempo_spin(settings, d) for d in GEMUETLICH_DANCES}

    def _widgets_of(self, dance: str) -> list[QWidget]:
        """The inputs of one dance, in the order its page shows them."""
        widgets: list[QWidget] = []
        if dance in self.dance_len_combos:
            widgets.append(self.dance_len_combos[dance][0])
            widgets.extend(self._round_combo(kind, dance) for kind in ROUND_KINDS)
            widgets.append(self.band_combos[dance])
        if dance in self.gem_spins:
            widgets.append(self.gem_spins[dance])
        return widgets

    def _round_combo(self, kind: str, dance: str) -> QComboBox:
        """🐂 The Paso Doble's pick in a round is a highlight, not a length."""
        if dance == Dance.PD:
            return self.round_pd_combos[kind]
        return self.round_len_combos[(kind, dance)][0]

    def _dance_page(self, dance: str) -> QWidget:
        """One dance's values: 🏆 its lengths and pitch target, 🎉 its top
        tempo. Each row's tooltip says what it does."""
        page = QWidget()
        lyt = QVBoxLayout(page)
        lyt.setContentsMargins(0, 0, 0, 0)
        lyt.addWidget(QLabel(f"<b>{dance_name(dance, dance)}</b>"))
        if dance in self.dance_len_combos:
            rows: list[tuple[str, QWidget, str]] = [
                ("⏱  Length:", self.dance_len_combos[dance][0], PER_DANCE_TIP)]
            rows += [(f"{round_name(ROUND_HEADS[kind])}:", self._round_combo(kind, dance),
                      PER_ROUND_TIP) for kind in ROUND_KINDS]
            rows.append(("🎚  Pitch to:", self.band_combos[dance], TSO_BAND_TIP))
            lyt.addWidget(self._dance_box("🏆  Tournament set", rows))
        if dance in self.gem_spins:
            lyt.addWidget(self._dance_box(
                "🎉  Party set", [("🛋  Top tempo:", self.gem_spins[dance], TOP_TEMPO_TIP)]))
        lyt.addStretch(1)
        return page

    @staticmethod
    def _dance_box(title: str, rows: list[tuple[str, QWidget, str]]) -> QGroupBox:
        box = QGroupBox(title)
        grid = QGridLayout(box)
        grid.setHorizontalSpacing(14)
        for n, (caption, widget, tip) in enumerate(rows):
            label = QLabel(caption)
            label.setToolTip(rules_name(i18n.t(tip)))
            grid.addWidget(label, n, 0)
            # Each as wide as its own value, not as the column's widest.
            grid.addWidget(widget, n, 1, alignment=Qt.AlignmentFlag.AlignLeft)
        # Spare width to an empty column: a stretched combo stood 400 px wide.
        grid.setColumnStretch(2, 1)
        return box

    def _show_dance(self, item: QTreeWidgetItem | None, _previous=None) -> None:
        if item is not None:
            self.dance_pages.setCurrentIndex(item.data(0, Qt.ItemDataRole.UserRole))

    def _sum_up(self, dance: str) -> None:
        """The dance's row names what differs from the default, in blue."""
        summary = self._summary_of(dance)
        item = self.dance_items[dance]
        item.setText(1, summary)
        ink = QBrush(theme.qcolor(ChangedMarks.CHANGED_INK, "ink")) if summary else QBrush()
        item.setForeground(0, ink)
        item.setForeground(1, ink)

    def _summary_of(self, dance: str) -> str:
        """E.g. "1:45 · Finale 2:00 · 🎚 T52 · 🛋 T46": the values off their
        default, short. Empty when the dance runs on the defaults."""
        parts = []
        if dance in self.dance_len_combos:
            combo, opened = self.dance_len_combos[dance]
            if dance == Dance.PD:
                pd = pd_of({}, "tournament")
                if combo.currentIndex() != (pd["pd_n"] if pd["pd_stop"] else 0):
                    parts.append(combo.currentText())
            elif (secs := self._dance_len_secs(combo, opened)) != dance_secs_of({}).get(dance):
                parts.append(combo.currentText() if secs is None else self._short_length(secs))
            rounds = ((kind, self._round_value(kind, dance)) for kind in ROUND_KINDS)
            parts.extend(f"{round_name(ROUND_HEADS[kind])} {value}"
                         for kind, value in rounds if value is not None)
            band = self.band_combos[dance]
            if band.currentData() != TsoBand.MEAN:
                parts.append("🎚 " + band.currentText().split("— ")[-1])
        if dance in self.gem_spins:
            spin = self.gem_spins[dance]
            if spin.value() != (gemuetlich_max_of({}, dance) or 0.0):
                parts.append("🛋 " + spin.text())
        return " · ".join(parts)

    def _round_value(self, kind: str, dance: str) -> str | None:
        """A round's own pick for the dance, as the summary shows it."""
        if dance == Dance.PD:
            combo = self.round_pd_combos[kind]
            return combo.currentText() if combo.currentData() is not None else None
        combo, opened = self.round_len_combos[(kind, dance)]
        secs = self._dance_len_secs(combo, opened)
        return None if secs is None else self._short_length(secs)

    @staticmethod
    def _short_length(secs: int) -> str:
        return i18n.t("full") if secs == 0 else f"{secs // 60}:{secs % 60:02d}"

    @staticmethod
    def _band_combo(dance: str, stored) -> QComboBox:
        """🎚 Which takt of its TSO band the dance is pitched to."""
        lo, hi = TEMPO_RANGES[dance]["S"]
        combo = QComboBox()
        combo.addItem("Middle of the round", TsoBand.MEAN)
        combo.addItem(i18n.t("Lower — T%s") % f"{lo:g}", TsoBand.LOWER)
        combo.addItem(i18n.t("Middle — T%s") % f"{(lo + hi) / 2:g}", TsoBand.MIDDLE)
        combo.addItem(i18n.t("Upper — T%s") % f"{hi:g}", TsoBand.UPPER)
        combo.setCurrentIndex(max(0, combo.findData(TsoBand.of(stored))))
        # A Mac draws the popup button's frame past its size hint: at
        # exactly the hint its right edge was cut off.
        combo.setMinimumWidth(combo.sizeHint().width() + 10)
        return combo

    @staticmethod
    def _top_tempo_spin(settings, dance: str) -> QDoubleSpinBox:
        """🛋 The top takt the dance is held to when relaxed is on."""
        spin = QDoubleSpinBox()
        spin.setDecimals(0)   # a takt is typed whole: T50, no comma
        spin.setSingleStep(1.0)
        spin.setRange(0.0, 80.0)
        spin.setSpecialValueText(i18n.t("No limit"))
        spin.setPrefix("T")
        spin.setValue(gemuetlich_max_of(settings, dance) or 0.0)
        return spin

    @staticmethod
    def _len_combo(unset: str, secs: int | None) -> QComboBox:
        """A length pick for the per-dance grids, opened on `secs`: `unset`
        (None) first, then full (0) and the 15 s rungs — typable, since
        1:37 is not a rung."""
        combo = QComboBox()
        combo.addItem(unset, None)
        combo.addItem("full", 0)
        for s in range(LEN_STEP, LEN_MAX + 1, LEN_STEP):
            combo.addItem(f"{s // 60}:{s % 60:02d}", s)
        # Typable like the set's own length: 1:37 is not a rung.
        combo.setEditable(True)
        combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        combo.setToolTip("Pick a length or type one: m:ss, seconds, "
                         "or 'full'")
        idx = combo.findData(secs) if secs is not None else 0
        if idx >= 0:
            combo.setCurrentIndex(idx)
        elif secs is not None:
            combo.setEditText(f"{secs // 60}:{secs % 60:02d}")
        return combo

    @staticmethod
    def _pd_combo() -> QComboBox:
        """🐂 A Paso Doble pick: full, or after its 1st or 2nd highlight — a
        timed cut would end it in the middle of a phrase, and the 3rd
        highlight is the music's end (Marcel: "3 = full")."""
        combo = QComboBox()
        # Its own width, as the other picks: narrower than theirs, the
        # grid's column would stretch it.
        combo.setSizePolicy(QSizePolicy.Policy.Fixed,
                            QSizePolicy.Policy.Fixed)
        return combo

    @classmethod
    def _pd_round_combo(cls, unset: str, n: int | None) -> QComboBox:
        """🐂 The Paso Doble in one kind of round, opened on `n`: `unset`
        (None, the 🏆 set's highlight stop), full (0) or a highlight."""
        combo = cls._pd_combo()
        combo.addItem(unset, None)
        combo.addItem("full", 0)
        for k in (1, 2):
            combo.addItem(i18n.t("after highlight %d") % k, k)
        combo.setToolTip("Full, or stop after a highlight in this kind of "
                         "round — a final in full, a Vorrunde after the 2nd.")
        combo.setCurrentIndex(max(0, combo.findData(n)) if n is not None else 0)
        return combo

    @classmethod
    def _pd_len_combo(cls, pd) -> QComboBox:
        """🐂 The Paso Doble's per-dance pick, tied to the 🏆 set's highlight
        stop `pd`: a highlight ticks it and picks which, full unticks it. A
        3rd highlight in the set reads as full. Every pick is a full length
        (0): the highlight stop ends it."""
        combo = cls._pd_combo()
        combo.addItem("full", 0)
        for k in (1, 2):
            combo.addItem(i18n.t("after highlight %d") % k, 0)
        combo.setToolTip("Full, or stop after a highlight — the same as "
                         "🐂 Paso Doble: stop after highlight above.")
        stop, n, _delay = pd

        def from_set(*_):
            with QSignalBlocker(combo):
                combo.setCurrentIndex(n.value() if stop.isChecked()
                                      and n.value() < combo.count() else 0)

        def to_set(idx):
            if idx > 0:
                n.setValue(idx)
            stop.setChecked(idx > 0)
        from_set()
        stop.toggled.connect(from_set)
        n.valueChanged.connect(from_set)
        combo.currentIndexChanged.connect(to_set)
        return combo

    @staticmethod
    def _dance_len_secs(combo: QComboBox, opened: int | None) -> int | None:
        """One dance's length in the grid: None = the set's, 0 = full. An item
        picked or its caption typed comes first — "— the set's length" is
        not something the parser takes — then a typed length; anything else
        keeps the value the dialog opened on."""
        idx = combo.findText(combo.currentText().strip())
        if idx >= 0:
            return combo.itemData(idx)
        secs = parse_play_length(combo.currentText())
        return secs if secs is not None else opened

    def _play_sets_values(self) -> dict:
        """The tab's settings, for values(): the pitch targets, the lengths
        per dance and per round, and the two sets."""
        vals: dict[str, Any] = {
            "single_set_button": self.single_set_chk.isChecked()}
        # Only the dances that are NOT on the heat mean: the default is what
        # the button does without the setting, and writing ten "mean" entries
        # would freeze today's default into the settings file.
        # Every dance, the 0 of "No limit" included: a missing dance would
        # fall back to the shipped Jive limit and could not be switched off.
        vals["gemuetlich_max"] = {d: s.value() for d, s in self.gem_spins.items()}
        vals["tso_band"] = {d: c.currentData()
                            for d, c in self.band_combos.items()
                            if c.currentData() != TsoBand.MEAN}
        # Only the dances given a length of their own: the rest run on the set's.
        lens = {d: self._dance_len_secs(c, opened)
                for d, (c, opened) in self.dance_len_combos.items()}
        vals[DANCE_SECS_KEY] = {d: s for d, s in lens.items() if s is not None}
        # …and only the rounds given one: the rest run on the dance's length.
        rounds: dict[str, dict[str, int]] = {}
        for (kind, d), (c, opened) in self.round_len_combos.items():
            secs = self._dance_len_secs(c, opened)
            if secs is not None:
                rounds.setdefault(kind, {})[d] = secs
        vals[ROUND_DANCE_SECS_KEY] = rounds
        vals[ROUND_PD_KEY] = {kind: c.currentData()
                              for kind, c in self.round_pd_combos.items()
                              if c.currentData() is not None}
        vals["celebrate_mode"] = self.celebrate_mode.currentData()
        for which, w in self.set_widgets.items():
            vals[f"{which}_set"] = dict(
                {k: chk.isChecked() for k, chk in w["boxes"].items()},
                secs=self._play_set_secs(w),
                fade=w["fade"].value(),
                xfade=w["xfade"].value(),
                xfade_on=w["xfade_on"].isChecked(),
                xfade_curve=w["xfade_curve"].curve())
            if "pause" in w:
                vals[f"{which}_set"]["pause_secs"] = w["pause"].value()
            if "pd" in w:
                stop, n, delay = w["pd"]
                vals[f"{which}_set"].update(pd_stop=stop.isChecked(),
                                            pd_n=n.value(), pd_delay=delay.value())
        return vals

    @staticmethod
    def _play_set_secs(w) -> int:
        """The play length of one set: a rung picked, or a length typed in.

        The text is asked first because a typed one leaves the combo on no
        index at all; the picked item's data covers "full", whose caption
        spells out more than the parser will take."""
        secs = parse_play_length(w["length"].currentText())
        if secs is not None:
            return secs
        # Only a rung whose caption is on show: an off-ladder opening value
        # leaves the combo on rung 0 ("full") under the typed text.
        combo = w["length"]
        rung = combo.findText(combo.currentText())
        data = combo.itemData(rung) if rung >= 0 else None
        # Neither parseable nor a rung: something was typed that is not a
        # length, and the value the dialog opened on stands.
        return int(data) if data is not None else int(w["secs"])
