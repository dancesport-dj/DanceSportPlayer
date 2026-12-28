#!/usr/bin/env python3
"""The rows a playlist list holds, in the order they are played.

Every list on the desk — a rounds/heats deck, a theme list, the Eintanzen
panel, a wishlist, a player-only running order — renders as a table of rows, of
which only some are songs. Round and dance headers, spacers and unfilled grid
slots sit between them, so "the songs, in order" and "the row this song is on"
are two different lists that have to be kept in step.

That correspondence was a bare `list[dict | None]` on the table widget, read
directly by eighteen modules. Every one of them had to know the conventions:
None is a header row, a dict with `entry: None` is an empty grid slot, a dict
with `backup: True` is a stacked final-round spare that must not be counted as
a heat. So "the songs of this list" was written out at a dozen call sites and
"the rows holding a song" at eight more — and they had already drifted, one
asking `entry is not None` where its neighbour asked for truthiness.

Row says what one row is; RunningOrder answers the questions asked of the
whole. Both are plain data — no Qt, no table widget — so the ordering rules
can be tested without building a window.
"""
from dataclasses import dataclass, field, replace
from itertools import count
from typing import TYPE_CHECKING

from planner.models import RoundTier, Strategy

if TYPE_CHECKING:
    from planner.models import MusicEntry

# Row ids, never handed out twice in a run.
uids = count(1)


@dataclass
class Row:
    """One song row: the track on it and where it sits.

    A row that is NOT a song — a round header, a dance header, a spacer — is
    not a Row at all but a None in the order, because those rows carry nothing
    of their own. An unfilled slot of a rounds/heats grid IS a Row: it has a
    dance, a heat and a place in the draw, it just has no track in it yet.
    """
    entry: MusicEntry | None = None  # None for an unfilled slot
    dance: str = ""                 # dance code (LW, CC, …) of the slot
    round_name: str = ""            # the round this row belongs to
    h_idx: int = 0                  # heat index within the round
    d_idx: int = 0                  # dance index (the grid column)
    tier: RoundTier = RoundTier.EARLY   # how the round picks
    prefer_fresh: bool = False      # round wants unplayed tracks
    strategy: Strategy = Strategy.DEFAULT   # per-round pick strategy
    multi: bool = False             # round dances more than one dance
    backup: bool = False            # a stacked final-round spare, not a heat
    backup_n: int = 0               # 1, 2, … which spare under the slot
    theme: bool = False             # a theme-list / wishlist row
    warmup: bool = False            # an Eintanzen row
    # Which placement of a track this is — minted with the row, carried along
    # when its track moves, handed back after a re-render (RunningOrder.adopt).
    # The play cursor is this id, so the ■ marker follows the track, not a row
    # number. Not part of what a row says: two rows compare by their data.
    uid: int = field(default_factory=lambda: next(uids), init=False,
                     compare=False, repr=False)
    # The track and the look (RowFillMixin.row_look) the table last drew this row
    # with: an edit in place keeps a row that would come out the same.
    drawn: tuple | None = field(default=None, init=False, compare=False, repr=False)

    @property
    def filled(self) -> bool:
        """Is there a track on this row? An empty grid slot is a row without."""
        return self.entry is not None

    @property
    def path_str(self) -> str:
        """The track's path as a string, or "" on an empty slot — the form the
        played / marked / issue sets are keyed by."""
        p = getattr(self.entry, "path", None)
        return str(p) if p else ""

    def slot(self) -> tuple:
        """Where in the draw this row sits: (round, heat, dance column). What
        the stacked backups are stored under, and what an undo compares."""
        return (self.round_name, self.h_idx, self.d_idx)

    def issue_key(self) -> tuple:
        """What a live Check-Music mark is stored under: the title in its slot,
        since one title planned in two rounds can break a rule in one only."""
        return (self.path_str, self.slot())

    def spare(self, entry, n: int) -> Row:
        """A stacked final-round backup under this slot: same place in the
        draw, a different track, and not counted as a heat."""
        return replace(self, entry=entry, backup=True, backup_n=n)


class RunningOrder:
    """The rows of one list, and the questions asked about them as a whole.

    Indexable and iterable like the list it replaces — a table widget works in
    row numbers and always will — but the walks that every caller used to write
    out are here, asked once and answered the same way everywhere.
    """

    def __init__(self, rows=None):
        self.rows = list(rows or [])

    # ── the sequence the table renders ───────────────────────────────────────
    def __len__(self) -> int:
        return len(self.rows)

    def __iter__(self):
        return iter(self.rows)

    def __getitem__(self, i):
        return self.rows[i]

    def __setitem__(self, i, value):
        self.rows[i] = value

    def __delitem__(self, i):
        del self.rows[i]

    def __bool__(self) -> bool:
        return bool(self.rows)

    def __eq__(self, other) -> bool:
        if isinstance(other, RunningOrder):
            return self.rows == other.rows
        return self.rows == other

    # Mutable and compared by its rows, so it can't be a dict key or set member.
    __hash__ = None  # pyright: ignore[reportAssignmentType]  # the documented way to unhash a class

    def append(self, row):
        self.rows.append(row)

    def insert(self, i, row):
        self.rows.insert(i, row)

    def clear(self):
        self.rows.clear()

    # ── what is on a given row ───────────────────────────────────────────────
    def at(self, row: int) -> Row | None:
        """The Row at a table row number, or None for a header / out of range.
        Bounds-safe: a row number can outlive the render that produced it."""
        if 0 <= row < len(self.rows):
            return self.rows[row]
        return None

    def entry_at(self, row: int):
        """The track on a table row, or None if that row holds none."""
        r = self.at(row)
        return r.entry if r is not None else None

    # ── the songs, and where they are ────────────────────────────────────────
    def songs(self) -> list:
        """Every row that holds a track, in playing order."""
        return [r for r in self.rows if r is not None and r.filled]

    def entries(self) -> list:
        """Every track this list holds, in playing order."""
        return [r.entry for r in self.songs()]

    def song_rows(self) -> list:
        """The table row numbers holding a track, in playing order. Index-wise
        parallel to entries() — the pairing the reorders rely on."""
        return [i for i, r in enumerate(self.rows) if r is not None and r.filled]

    def numbered(self) -> list:
        """(row number, Row) for every row holding a track."""
        return [(i, r) for i, r in enumerate(self.rows) if r is not None and r.filled]

    def has_songs(self) -> bool:
        return any(r is not None and r.filled for r in self.rows)

    def song_ids(self) -> list:
        """The id of every row holding a track, in playing order: parallel to
        entries(), for an edit that hands them on to `adopt`."""
        return [r.uid for r in self.songs()]

    def song_count(self) -> int:
        return len(self.songs())

    def paths(self) -> set:
        """Every track path in the list, as strings — for the "already in this
        list" checks that keep a drop from adding a second copy."""
        return {r.path_str for r in self.rows
                if r is not None and r.filled and r.path_str}

    def heat_entries(self) -> list:
        """The tracks that are actually danced: the stacked final-round spares
        are in the list but are not heats of it."""
        return [r.entry for r in self.rows
                if r is not None and r.filled and not r.backup]

    def heat_rows(self) -> set:
        """The table row numbers of the danced slots — what a drag may pick up
        and drop into. A theme / wishlist row is not one, and a stacked spare
        sits under a slot rather than being one."""
        return {i for i, r in enumerate(self.rows)
                if r is not None and r.filled and not r.backup and not r.theme}

    # ── rounds: where one ends ───────────────────────────────────────────────
    def ends_round(self, row: int, nxt: int) -> bool:
        """Whether walking on from `row` to `nxt` crosses into another round.
        Only a follower BELOW the title does: one above it is the list starting
        over (🔁), not the seam between two rounds. A row that holds no track
        tells nothing, so it ends nothing."""
        cur, follower = self.at(row), self.at(nxt)
        return (cur is not None and follower is not None and nxt > row
                and cur.round_name != follower.round_name)

    def same_round(self, row: int, other: int) -> bool:
        """Whether both rows hold a track of the same round — the stricter
        reading a failover hands over by: a row it can't read stops it."""
        a, b = self.at(row), self.at(other)
        return a is not None and b is not None and a.round_name == b.round_name

    # ── the placements, by id ────────────────────────────────────────────────
    def refind(self, row: int, path: str) -> int | None:
        """The row the track `path` is on now, `row` being where it was: that
        row while it still holds it, else the nearest copy (a re-render moved
        it, a list may hold it twice). None once it is gone."""
        r = self.at(row)
        if r is not None and r.path_str == path:
            return row
        rows = [i for i, s in self.numbered() if s.path_str == path]
        if not rows:
            return None
        return min(rows, key=lambda i: abs(i - row))

    def row_of(self, uid) -> int:
        """The table row the placement `uid` sits on, or -1 when it is gone."""
        if uid is not None:
            for i, r in enumerate(self.rows):
                if r is not None and r.uid == uid:
                    return i
        return -1

    def layout(self) -> list:
        """What stands on every row number. Equal before and after a question
        means the row numbers asked about still stand for the same titles. An
        empty slot goes by its place: a re-render gives it a new id."""
        return [r and (r.uid if r.filled else None, r.path_str, r.slot())
                for r in self.rows]

    def swap(self, a: int, b: int):
        """Swap the tracks on two rows. Each takes its id along, so a playing
        one's marker goes with it."""
        ra, rb = self.rows[a], self.rows[b]
        ra.entry, rb.entry = rb.entry, ra.entry
        ra.uid, rb.uid = rb.uid, ra.uid

    def placements(self) -> list:
        """(id, track, path, slot) of every row holding a track: what `adopt`
        hands the ids back from once the rows are rebuilt or reshuffled."""
        return [(r.uid, r.entry, r.path_str, r.slot()) for r in self.songs()]

    def adopt(self, placements, ids=None):
        """Give every track row the id its track had in `placements`.

        `ids`, from an edit that knows which row went where, names the id of
        each track row in order, None for a new one. Without it (a list built
        anew) the ids are matched:

        Matched from the surest to the loosest: the same track in the same
        slot, then the same track anywhere, then the same file in the same
        slot, then the same file (an undo or a restore builds the tracks anew
        from their paths). The slot is what tells two placements of one track
        apart — a Paso Doble danced in the Vorrunde and again in the Finale.
        A running order has no such slot: a title that stands twice in it needs
        `ids`. Each id goes to one row; every row left over is a new placement."""
        rows = self.songs()
        if ids is None or len(ids) != len(rows):
            ids = self._matched(placements, rows)
        handed = {id(r): uid for r, uid in zip(rows, ids, strict=True) if uid is not None}
        for r in self.rows:
            if r is not None:
                r.uid = handed[id(r)] if id(r) in handed else next(uids)

    @staticmethod
    def _matched(placements, rows) -> list:
        """The id in `placements` each of `rows` had, None for a new row."""
        keys = (lambda uid, e, p, s: (id(e), s),
                lambda uid, e, p, s: id(e),
                lambda uid, e, p, s: (p, s) if p else None,
                lambda uid, e, p, s: p or None)
        taken = set()
        got = {}
        for key in keys:
            free = {}
            for pl in placements:
                k = key(*pl)
                if pl[0] not in taken and k is not None:
                    free.setdefault(k, []).append(pl[0])
            for r in rows:
                if id(r) in got:
                    continue
                k = key(r.uid, r.entry, r.path_str, r.slot())
                ids = free.get(k)
                while ids and ids[0] in taken:
                    ids.pop(0)
                if ids:
                    uid = ids.pop(0)
                    taken.add(uid)
                    got[id(r)] = uid
        return [got.get(id(r)) for r in rows]
