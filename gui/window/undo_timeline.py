"""↶ The undo/redo timeline: which whole autosave environment is current.

Split off gui/window/main_undo.py as an object of its own rather than state spread over
MainWindow: it owns the two stacks and the current state and knows nothing of
widgets, so it is built and tested without a window. Applying a state, flashing
the rows it changed and tinting the ↶/↷ buttons stay with the window.
"""
import copy
from dataclasses import dataclass

# The play values (🔉 fade, ⏸ pause, …) ride along in every state but are never
# undone: they move with every nudge of the panel, and a step that differs only
# in them would be a Ctrl+Z that changes nothing.
NOT_UNDONE = ("list_play",)


def _same_desk(a: dict, b: dict) -> bool:
    """True when two states differ in nothing an undo brings back."""
    def desk(env):
        return {k: v for k, v in env.items() if k not in NOT_UNDONE}
    return desk(a) == desk(b)


@dataclass(eq=False)
class Step:
    """One state on the timeline."""

    env: dict
    # The rows of every list then (RunningOrder.placements, by list): not part
    # of `env`, which goes to the autosave file, where row ids mean nothing.
    rows: dict
    rerolled: bool = False   # a ↺ led to it


class UndoTimeline:
    """Past states, the current one, and the redo branch after an undo."""

    def __init__(self, limit: int = 50):
        self.limit = limit
        self._undo: list[Step] = []
        self._redo: list[Step] = []
        self._now: Step | None = None
        self._last_push_stepped = False
        self.over_reroll = False   # the last undo or redo went over a ↺

    @property
    def current(self) -> dict | None:
        return self._now.env if self._now else None

    @property
    def undo_count(self) -> int:
        return len(self._undo)

    @property
    def redo_count(self) -> int:
        return len(self._redo)

    def next_undo(self) -> dict | None:
        return self._undo[-1].env if self._undo else None

    def next_redo(self) -> dict | None:
        return self._redo[-1].env if self._redo else None

    def rows_of(self, env: dict | None) -> dict:
        """The rows the state `env` was taken from. Empty for one that is not
        the current state."""
        return self._now.rows if self._now and self._now.env is env else {}

    def push(self, env: dict, rows: dict | None = None) -> bool:
        """Record a fresh state, discarding any redo branch. False when it
        equals the current one — no real change, no step on the timeline.

        Stored as-is: _build_env() returns a freshly-built, never-mutated dict,
        so no deepcopy is needed (that copy was a measurable drop-lag cost)."""
        now = self._now
        self._last_push_stepped = now is None or not _same_desk(env, now.env)
        if now is not None and not self._last_push_stepped:
            now.env, now.rows = env, rows or {}
            return False
        if now is not None:
            self._undo.append(now)
            if len(self._undo) > self.limit:
                self._undo.pop(0)
        self._now = Step(env, rows or {})
        self._redo.clear()
        return True

    def mark_reroll(self):
        """The edit just pushed is a ↺. One that changed nothing, like the
        trade of two copies of one file, made no step to mark."""
        if self._now is not None and self._last_push_stepped:
            self._now.rerolled = True

    def seed(self, env: dict | None, rows: dict | None = None):
        """Start over at `env` — the session just restored — so the very first
        edit is undoable back to it. None keeps the current state."""
        if env is not None:
            self._now = Step(copy.deepcopy(env), rows or {})
        self._undo.clear()
        self._redo.clear()

    def undo(self) -> tuple[dict | None, dict] | None:
        """Step back: (the state left, the state now current), or None."""
        if not self._undo or self._now is None:
            return None
        before, self._now = self._now, self._undo.pop()
        self._redo.append(before)
        self.over_reroll = before.rerolled
        return before.env, self._now.env

    def redo(self) -> tuple[dict | None, dict] | None:
        """Step forward again: (the state left, the state now current), or None."""
        if not self._redo or self._now is None:
            return None
        before, self._now = self._now, self._redo.pop()
        self._undo.append(before)
        self.over_reroll = self._now.rerolled
        return before.env, self._now.env
