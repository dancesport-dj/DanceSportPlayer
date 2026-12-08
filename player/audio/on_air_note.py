"""🆘 The crash note's trip to disk, away from the music.

A JsonStore write syncs the file to disk and waits out a virus scanner's lock
on it for up to ¾ s (planner.config._replace). On the GUI thread that would
hold up the tick and the fade ramps right as a title starts, so the note goes
through a thread of its own at the lowest priority — lowest, not idle: the
thread takes the Python lock for a moment too (see lower_thread_priority).
"""
import threading

from planner.system_info import lower_thread_priority
from shared.stores import ON_AIR


class OnAirNote:
    """Writes and removes the crash note in the background. Only the last
    request counts: one still waiting is replaced by the next write or a
    remove, since only what is on disk at a crash matters."""

    def __init__(self, store=ON_AIR):
        self.store = store
        self.cond = threading.Condition()
        self.op = None        # ("write", note) | ("remove", None) waiting
        self._busy = False     # one being carried out
        self._thread = None

    def write(self, note: dict):
        self._post(("write", note))

    def remove(self):
        self._post(("remove", None))

    def flush(self, timeout: float = 2.0) -> bool:
        """Wait until every request is on disk — for a clean quit. False if
        the disk took longer than `timeout`."""
        with self.cond:
            return self.cond.wait_for(lambda: self.op is None and not self._busy,
                                       timeout)

    def _post(self, op):
        with self.cond:
            self.op = op
            if self._thread is None:
                self._thread = threading.Thread(target=self._run, name="on-air note",
                                                daemon=True)
                self._thread.start()
            self.cond.notify_all()

    def _carry_out(self, op):
        """One request onto disk, on the calling thread. The window tests put
        it in place of the thread: under a loaded test machine the
        lowest-priority thread can miss any flush timeout."""
        kind, note = op
        if kind == "write":
            self.store.write(note)
        else:
            self.store.remove()

    def _run(self):
        lower_thread_priority()
        while True:
            with self.cond:
                self.cond.wait_for(lambda: self.op is not None)
                op, self.op = self.op, None
                if op is None:      # wait_for saw one; for the type checker
                    continue
                self._busy = True
            self._carry_out(op)
            with self.cond:
                self._busy = False
                self.cond.notify_all()


NOTE = OnAirNote()
