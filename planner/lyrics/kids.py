"""🧒 Titles not for kids, kept out of a list for children; 🧑 named, not
kept out, in a Jugend list.

The flag is the verdict of planner.lyrics.verdict: the operator's own flag
from the library's row menu wins both ways, else the word lists and the AI
check. A maybe (a mild word, or the two disagree) is left out like a no.
A title nobody analysed counts as fine:
no flag is no proof, but leaving every unanalysed title out would empty the
pool of a library the lyrics pass has not reached yet.
"""
from collections.abc import Callable, Sequence
from pathlib import Path

from planner.event.competition import comp_categories
from planner.lyrics import store, verdict
from planner.models import MusicEntry

# The age categories a list is for children in: Kinder and Junioren.
KID_CATEGORIES = frozenset({"KIN", "JUN"})

# The Kids column's mark per verdict.
VERDICT_MARKS = {verdict.UNSUITABLE: "🚫", verdict.MAYBE: "🟡", verdict.FINE: "✅"}


# Jugend (16-18) is checked too, under a label of its own and without leaving
# anything out: some titles flagged not for kids suit that age. Marcel: "for
# Jugend we could use it partly".
YOUTH_CATEGORIES = frozenset({"YOUTH"})


def for_kids(age: str | None) -> bool:
    """Whether a deck's age is a kids' class: the planning panel's "Kinder"
    or a past competition's label like "Jun I C STD"."""
    return bool(comp_categories(age or "") & KID_CATEGORIES)


def for_youth(age: str | None) -> bool:
    """Whether a deck's age is Jugend. A label that also names a kids' class
    takes the stricter kids' rule instead."""
    return bool(comp_categories(age or "") & YOUTH_CATEGORIES) and not for_kids(age)


def without_unsuitable(entries: Sequence[MusicEntry],
                       fingerprint: Callable[[Path], str | None]
                       ) -> tuple[list[MusicEntry], int]:
    """(the entries that may go into a kids' list, how many were left out).
    `fingerprint` answers from what is on record, without reading the file."""
    flagged = verdict.with_verdict(verdict.UNSUITABLE, verdict.MAYBE)
    if not flagged:
        return list(entries), 0
    kept = [e for e in entries if fingerprint(e.path) not in flagged]
    return kept, len(entries) - len(kept)


def kid_check(paths: Sequence[Path], fingerprint: Callable[[Path], str | None]
              ) -> tuple[list[Path], list[Path]]:
    """(the titles not for kids or maybe not, the titles nobody has checked)
    among `paths`. Checked means a transcript was made, or the operator gave
    their word."""
    flagged = verdict.with_verdict(verdict.UNSUITABLE, verdict.MAYBE)
    manual = store.kid_overrides()
    analysed = store.analysed()
    bad, unchecked = [], []
    for path in paths:
        fp = fingerprint(path)
        if fp in flagged:
            bad.append(path)
        elif fp is None or (fp not in manual and _not_transcribed(analysed.get(fp))):
            unchecked.append(path)
    return bad, unchecked


def kid_maybe(paths: Sequence[Path], fingerprint: Callable[[Path], str | None]
              ) -> list[Path]:
    """The titles among `paths` that are only maybe not for kids, for the
    ready check to name apart from the ones that are not."""
    maybe = verdict.with_verdict(verdict.MAYBE)
    return [path for path in paths if fingerprint(path) in maybe]


# What the 🚦 kids' table says of a title, worst first: the order its rows go in.
NOT_FOR_KIDS, MAYBE_NOT, NO_TRANSCRIPT, FINE = "no", "maybe", "unchecked", "fine"
KINDS = (NOT_FOR_KIDS, MAYBE_NOT, NO_TRANSCRIPT, FINE)


def kid_kinds(paths: Sequence[Path], fingerprint: Callable[[Path], str | None]
              ) -> dict[Path, str]:
    """Each of `paths` with what the ready check counts it as, one of KINDS:
    the same split as kid_check and kid_maybe, so the table and the line
    never disagree."""
    flagged, unchecked = kid_check(paths, fingerprint)
    maybe = set(kid_maybe(flagged, fingerprint))
    no, unknown = set(flagged), set(unchecked)
    return {path: (MAYBE_NOT if path in maybe else NOT_FOR_KIDS if path in no
                   else NO_TRANSCRIPT if path in unknown else FINE)
            for path in paths}


def kid_marks() -> dict[str, str]:
    """🧒 The Kids column's mark per fingerprint, one read for the whole
    library: 🚫 not for kids, 🟡 maybe, ✅ fine, with ✋ when the operator
    set it by hand. A title nobody checked, or only partly (a loop or a
    skipped transcript), has none: the generators let it in, but nobody has
    heard it all."""
    manual = store.kid_overrides()
    return {fp: VERDICT_MARKS[v] + (" ✋" if fp in manual else "")
            for fp, v in verdict.verdicts().items()}


class KidColumn:
    """🧒 What the Kids column of the library and of every deck shows: the
    marks read once, and again when a flag changed or a lyrics run ended.
    The window hands in how a path becomes its fingerprint."""

    def __init__(self):
        self.fp_of: Callable[[Path], str | None] | None = None
        self.marks: dict[str, str] = {}

    def install(self, fp_of: Callable[[Path], str | None]) -> None:
        self.fp_of = fp_of
        self.reload()

    def uninstall(self, fp_of: Callable[[Path], str | None]) -> None:
        """The window that installed `fp_of` is gone. Only its own lookup goes:
        a window built after it has installed its own by then."""
        if self.fp_of is fp_of:
            self.fp_of = None
            self.marks = {}

    def reload(self) -> set[str]:
        """Read the marks again; the fingerprints whose mark changed."""
        old, self.marks = self.marks, kid_marks() if self.fp_of else {}
        return {fp for fp in old.keys() | self.marks.keys()
                if old.get(fp) != self.marks.get(fp)}

    def mark(self, path: Path) -> str:
        fp = self.fp_of(path) if self.fp_of else None
        return self.marks.get(fp, "") if fp else ""


KID_COLUMN = KidColumn()


def _not_transcribed(state: tuple[str, str] | None) -> bool:
    return state is None or state[1] in (store.STATUS_FAILED, store.STATUS_EXCLUDED)
