"""The JSON files the desk and the evening both write: the settings and the
cartwall pads. Plus where the master player is docked, the one setting the
evening reads that needs interpreting.

Reading the settings with their per-machine defaults (gui.dialogs.load_settings)
stays with the desk, which owns the defaults; this module is only the file.
"""
import atexit
import copy
import os
import threading

from planner.store import JsonStore
from planner.system_info import lower_thread_priority

SETTINGS = JsonStore("gui_settings.json")

# 🎛 Cartwall pads. Its own file, not the autosave envelope: that one is rotated
# and snapshotted for undo, and a pad assignment must not be undone by Ctrl+Z on
# an unrelated deck edit. Pads are equipment, not playlist content.
CARTWALL = JsonStore("cartwall.json", note="starting with empty pads")

# 🆘 The title on air: deck, row and position, rewritten while it plays and
# removed by every stop and a clean quit. Found at a start, the last run
# crashed (player.window.main_load offers to pick up there).
ON_AIR = JsonStore("on_air.json", note="no crash resume offered")

# 📝 The operator's notepad sheet (gui.window.main_notepad). Its own file:
# notes are neither a setting nor playlist content, and Ctrl+Z on a deck must
# never take a typed line away.
NOTEPAD = JsonStore("notepad.json", note="starting with an empty sheet")


on_failure = None   # 💾 told when a settings save does not land


def report_settings_failures(callback) -> None:
    """Who hears of a settings save that did not land: the window installs
    gui.settings_save_report, which tells the user. None: nobody."""
    global on_failure
    on_failure = callback


class SettingsWriter:
    """💾 gui_settings.json's trip to disk, away from the GUI thread.

    JsonStore.write syncs the file and waits out a scanner's lock for up to
    ¾ s (planner.config._replace); some sixty callers save on the GUI thread,
    several while the music plays. Only the last waiting request counts: each
    one is the whole settings dict. `inline` writes on the caller's thread:
    the test suite sets DANCEPLAYLIST_SYNC_SETTINGS=1, since many tests read
    the file right after a click."""

    def __init__(self, store=SETTINGS, inline=None):
        self.store = store
        if inline is None:
            inline = os.environ.get("DANCEPLAYLIST_SYNC_SETTINGS") == "1"
        self.inline = inline
        self.cond = threading.Condition()
        self.writing = threading.Lock()   # one write on disk at a time
        self.op = None        # (doc, report) waiting
        self.busy = False     # one being carried out
        self.thread = None

    def post(self, s: dict, *, report: bool = True) -> None:
        # The copy is taken here: callers keep changing their dict.
        op = (copy.deepcopy(s), report)
        if self.inline:
            self._carry_out(op)
            return
        with self.cond:
            self.op = op
            if self.thread is None:
                self.thread = threading.Thread(target=self._run, name="settings writer",
                                               daemon=True)
                self.thread.start()
            self.cond.notify_all()

    def write_now(self, s: dict) -> bool:
        """Write on the caller's thread and answer whether it landed, for a
        caller that shows its own box. A request still waiting is older than
        this one and dropped; one being written lands first."""
        doc = copy.deepcopy(s)
        with self.cond:
            self.op = None
            # The thread may have taken its request and not yet the disk.
            self.cond.wait_for(lambda: not self.busy)
        with self.writing:
            return self.store.write(doc)

    def flush(self, timeout: float = 5.0) -> bool:
        """Wait until every request is on disk, for a clean quit. False if the
        disk took longer than `timeout`."""
        with self.cond:
            return self.cond.wait_for(lambda: self.op is None and not self.busy, timeout)

    def _carry_out(self, op) -> None:
        doc, report = op
        with self.writing:
            ok = self.store.write(doc)
        # From this thread is fine: gui.settings_save_report queues its signal.
        if not ok and report and on_failure is not None:
            on_failure()

    def _run(self):
        lower_thread_priority()
        while True:
            with self.cond:
                self.cond.wait_for(lambda: self.op is not None)
                op, self.op = self.op, None
                if op is None:      # wait_for saw one; for the type checker
                    continue
                self.busy = True
            try:
                self._carry_out(op)
            finally:
                with self.cond:
                    self.busy = False
                    self.cond.notify_all()


SETTINGS_WRITER = SettingsWriter()
atexit.register(SETTINGS_WRITER.flush)
NOTEPAD_WRITER = SettingsWriter(NOTEPAD)
atexit.register(NOTEPAD_WRITER.flush)


def save_settings(s: dict, *, report: bool = True) -> bool:
    """Hand the settings to the writer thread; True means queued, not landed.
    A write that does not land tells the hook above, unless the caller asked
    for no report: some fifty callers never look at the result. A caller that
    needs the result uses save_settings_now."""
    SETTINGS_WRITER.post(s, report=report)
    return True


def read_settings():
    """The parsed gui_settings.json, after any save still on its way has
    landed: a read right after a save (the venue pack, an export) must not
    see the file from before it."""
    SETTINGS_WRITER.flush()
    return SETTINGS.read()


def save_settings_now(s: dict, *, report: bool = True) -> bool:
    """False when the file did not land (see JsonStore.write), written on the
    caller's thread. The hook is told, unless the caller shows a box of its
    own (report=False)."""
    ok = SETTINGS_WRITER.write_now(s)
    if not ok and report and on_failure is not None:
        on_failure()
    return ok


PLAYER_LAYOUTS = ("panel", "wide")
DEFAULT_PLAYER_LAYOUT = "panel"


def player_layout_of(settings: dict) -> str:
    """Where the master player is docked, or the panel for anything
    unrecognised (a settings file written before the option existed)."""
    choice = str(settings.get("player_layout") or "").strip().lower()
    return choice if choice in PLAYER_LAYOUTS else DEFAULT_PLAYER_LAYOUT


def load_cartwall_file():
    """The parsed cartwall.json, or None when there is nothing readable there.
    Interpreting it — including refusing to overwrite a newer version — is
    planner.playing.cartwall.load_doc's job."""
    return CARTWALL.read()


def save_cartwall_file(doc: dict) -> None:
    CARTWALL.write(doc)
