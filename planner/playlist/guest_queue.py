"""📨 Guest wishes on the party list: which planned title each one replaces.

With the 📨 window's auto mode on, a library title a guest asks for goes into
the party list by itself (Marcel, 2026-12-17). The rules, all his:

- A wish takes the place of a planned, unplayed title, which moves to the
  end of the list (Marcel, 2026-12-20: "i want it to move at end of list").
- A Standard or Latin title replaces its own dance in the next round of its
  section that has that dance. A round without it is skipped: "if current
  round has none but next than wait till then".
- A social title (Salsa, Discofox, …) goes to the next social round, onto a
  title of its own dance when that round has one.
- One wish per round, so several wishes spread over the evening.
- Guests take turns: every guest's first wish before anyone's second.
- A party list loaded as a running order brings its own rounds ('Vorrunde',
  '1. Zwischenrunde', each mixing sections): there a wish takes its own dance
  in the next of those rounds that has it (Marcel, 2026-12-20).
- A title the list holds already but more than FAR_ROUNDS rounds ahead
  swaps places with the title its wish would replace: "the jv comes in latin
  round 10 and we are at round 5, it should come in the next 3" (Marcel,
  2026-12-20). The swapped title takes its old place, not the list's end.

Nothing here knows Qt or the table. The desk hands in the list as planned
(every wish still pending already taken back out) and gets back where each
wish goes; it runs this again on every new wish, so a later guest's first
wish can move an earlier guest's second one a round further. The titles a
wish put aside are the queue's own tail of the list: every replan takes them
off, plans the rest, and appends the ones put aside now, so a title never
stands twice and a wish never lands on one that was moved away.
"""
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from typing import Any

from planner.generate.warmup import warmup_code, warmup_rounds, warmup_section

SOCIAL = "Socialrunde"
# Rounds after the one on air that a title already planned may come in.
FAR_ROUNDS = 3


@dataclass(frozen=True, eq=False)
class Wish:
    """A library title a guest asked for. `nth`: the how-manyth title of this
    guest tonight; `seq`: when it came, across all guests."""
    entry: Any   # a MusicEntry
    guest: str
    nth: int
    seq: int


@dataclass(frozen=True)
class Placement:
    """Where a wish goes. `state`:

    - "queued": it replaces the title at `slot`, in round `round_name`; with
      `swap`, it stands at `swap` already and the two titles change places;
    - "planned": the list holds it already, at `slot`;
    - "waiting": every round ahead that could take it holds another wish, or
      its only title of that dance is one asked for, or swapped with such a one;
    - "inbox": the list has no place for it (played tonight, no round of
      its section ahead, a dance no party round has)."""
    wish: Wish
    state: str
    slot: int | None = None
    round_name: str = ""
    swap: int | None = None


def place_wishes(entries, wishes, start: int, *, played: AbstractSet = frozenset(),
                 held: AbstractSet = frozenset(), sections=None) -> list[Placement]:
    """Where each of `wishes` goes in `entries`, in the order they came.

    `start`: the first index that may change (the title playing and the one
    loaded next come before it). `played`: paths heard tonight. `held`:
    indices holding a wish that can no longer move; their rounds take no other.
    `sections`: each entry's round in a list that names its own (a loaded
    running order); None cuts the rounds from the dances, by section.
    """
    rounds = _round_spans(entries) if sections is None else _named_spans(sections)
    used = {name for name, span in rounds if held & set(span)}
    # The title on air sits two before `start` (the next one is loaded).
    first = max(start - 2, 0)
    on_air = _round_index(rounds, first)
    path_at = {str(e.path): i for i, e in enumerate(entries) if i >= first}
    # The places of titles somebody asked for: no other wish replaces those,
    # nor the title that takes such a place in a swap.
    asked = {str(w.entry.path) for w in wishes} - played
    taken = {i for path, i in path_at.items() if path in asked}
    # A title that stays where it is planned has its round before anyone new.
    used |= {_round_of(rounds, i) for i in taken
             if _round_index(rounds, i) - on_air <= FAR_ROUNDS}
    out: dict[int, Placement] = {}
    for w in sorted(wishes, key=lambda w: (w.nth, w.seq)):
        path = str(w.entry.path)
        if path in played:
            out[id(w)] = Placement(w, "inbox")
        elif path in path_at:
            slot = path_at[path]
            out[id(w)] = Placement(w, "planned", slot, _round_of(rounds, slot))
            if _round_index(rounds, slot) - on_air > FAR_ROUNDS:
                near = _place_one(w, entries, rounds, start, used, taken,
                                  by_section=sections is None)
                if near.state == "queued" and near.slot is not None and near.slot < slot:
                    out[id(w)] = Placement(w, "queued", near.slot, near.round_name, swap=slot)
                    path_at[path] = near.slot
                used.add(out[id(w)].round_name)
        else:
            p = out[id(w)] = _place_one(w, entries, rounds, start, used, taken,
                                        by_section=sections is None)
            if p.state == "queued" and p.slot is not None:
                used.add(p.round_name)
                path_at[path] = p.slot
    return [out[id(w)] for w in wishes]


def _place_one(w: Wish, entries, rounds, start: int, used: set, taken: set, *,
               by_section: bool = True) -> Placement:
    """The first free place for `w`: in no round of `used`, on no slot of `taken`."""
    section = warmup_section(w.entry)
    code = warmup_code(w.entry)
    if (section if by_section else code) is None:
        return Placement(w, "inbox")
    fits = False
    for name, span in rounds:
        if by_section and name.rsplit(" ", 1)[0] != section:
            continue
        ahead = [i for i in span if i >= start]
        same = [i for i in ahead if warmup_code(entries[i]) == code]
        slots = same or (ahead if by_section and section == SOCIAL else [])
        if not slots:
            continue
        fits = True
        free = [i for i in slots if i not in taken]
        if name not in used and free:
            return Placement(w, "queued", free[0], name)
    return Placement(w, "waiting" if fits else "inbox")


def _round_spans(entries) -> list[tuple[str, range]]:
    """Each round's name and the indices of its titles."""
    spans, pos = [], 0
    for name, songs in warmup_rounds(entries):
        spans.append((name, range(pos, pos + len(songs))))
        pos += len(songs)
    return spans


def _named_spans(sections) -> list[tuple[str, range]]:
    """Each run of one round name and its indices. A name met again later is
    a round of its own, told apart by its place."""
    spans: list[tuple[str, range]] = []
    pos = 0
    seen: set = set()
    while pos < len(sections):
        end = pos
        while end < len(sections) and sections[end] == sections[pos]:
            end += 1
        name = sections[pos]
        if name in seen:
            name = f"{name} ({pos + 1})"
        seen.add(name)
        spans.append((name, range(pos, end)))
        pos = end
    return spans


def _holds(titles, entry) -> bool:
    return any(t is entry for t in titles)


def _round_index(rounds, slot: int) -> int:
    return next((n for n, (_name, span) in enumerate(rounds) if slot in span), 0)


def _round_of(rounds, slot: int) -> str:
    return next((name for name, span in rounds if slot in span), "")


@dataclass(eq=False)
class QueuedWish:
    """A wish the auto mode holds: who asked, and the planned title it put
    aside (`original`, None while it holds no place of its own)."""
    wish: Wish
    guests: list[str]
    state: str = "waiting"
    original: Any = None   # a MusicEntry
    handed: bool = False      # gone to the DJ's inbox already
    swapped: bool = False     # `original` took the wish's planned place
    settled: bool = False     # the DJ moved or deleted `original`: the wish stays put


class GuestQueue:
    """The wishes the 📨 auto mode handles tonight, and what it did with them.

    The desk adds each library title a guest asks for, then lets `replan`
    say which rows to change. Every replan takes the wishes still ahead back
    out (their planned titles return) and places them all again, guests in
    turn, so a newcomer's first wish can push an earlier guest's second one a
    round on. A wish in the title playing or the one loaded next stays."""

    def __init__(self):
        self.wishes: list[QueuedWish] = []
        self.nth: dict[str, int] = {}
        self.seq = 0
        self.aside: list = []     # the titles wishes put aside, at the list's end

    def add(self, entry, guest: str) -> QueuedWish:
        """A guest asks for `entry`; asked before, it is the same wish."""
        same = next((q for q in self.wishes if q.wish.entry is entry), None)
        if same is not None:
            if guest not in same.guests:
                same.guests.append(guest)
            return same
        self.nth[guest] = self.nth.get(guest, 0) + 1
        self.seq += 1
        queued = QueuedWish(Wish(entry, guest, self.nth[guest], self.seq), [guest])
        self.wishes.append(queued)
        return queued

    def new_evening(self) -> None:
        """A new event code: every guest's wishes count from one again."""
        self.nth = {}

    def replan(self, entries, playing: int, played: AbstractSet = frozenset(),
               sections=None) -> list | None:
        """The list with every wish where it belongs now, or None when
        nothing changes. `playing`: the index of the title on air, -1 for
        none; the title after it is loaded already (with none on air: the
        first, which ▶ plays). `sections`: each row's round in a list that
        names its own. A title a wish replaces goes to the end of the list."""
        cut = self._tail_start(entries)
        if cut < len(entries) and playing + 1 >= cut:
            return None          # the end titles are on air: nothing ahead to plan
        self._hand_over_moved(entries[cut:])
        planned = list(entries[:cut])
        start = playing + 2
        index = {id(e): i for i, e in enumerate(planned)}
        by_path = {str(e.path): i for i, e in enumerate(planned)}
        listed = {str(e.path) for e in entries}
        base, held, pending = list(planned), set(), []
        for q in self.wishes:
            if q.state in ("inbox", "gone"):
                continue
            if q.original is not None or q.settled:
                i = index.get(id(q.wish.entry))
                if i is None:          # the DJ took it out: theirs to decide
                    q.state, q.original = "gone", None
                    q.swapped = q.settled = False
                    continue
                if i < start or q.settled:
                    held.add(i)
                    continue
                if q.swapped:          # both back where they were planned
                    k = index.get(id(q.original))
                    if k is not None:
                        base[i], base[k] = q.original, q.wish.entry
                else:
                    base[i] = q.original
            elif q.state == "planned" and str(q.wish.entry.path) not in listed:
                q.state = "gone"       # the same for one planned all along
                continue
            elif q.state == "planned" and by_path.get(str(q.wish.entry.path), start) < start:
                held.add(by_path[str(q.wish.entry.path)])    # its turn has come, or gone
                continue
            pending.append(q)
        desired = list(base)
        placements = place_wishes(base, [q.wish for q in pending], start,
                                  played=played, held=held,
                                  sections=None if sections is None else sections[:cut])
        for q, p in zip(pending, placements, strict=True):
            q.state, q.original, q.swapped = p.state, None, p.swap is not None
            if p.state == "queued" and p.slot is not None:
                desired[p.slot] = q.wish.entry
                q.original = base[p.slot]
                if p.swap is not None:
                    desired[p.swap] = q.original
        # A title put aside that a wish of its own brought back into the plan
        # leaves the end; the wish that replaced it before keeps its place.
        back = {str(q.wish.entry.path) for q in pending if q.state == "queued" and not q.swapped}
        for q in self.wishes:
            if q.original is not None and not q.swapped and str(q.original.path) in back:
                q.original, q.settled = None, True
        aside = [q.original for q in sorted(self.wishes, key=lambda q: q.wish.seq)
                 if q.original is not None and not q.swapped]
        # An end title no wish holds any more and no slot took back (the DJ
        # took its wish out) stays, as a title of the list's own.
        kept = [e for e in entries[cut:]
                if not _holds(aside, e) and not _holds(desired, e) and str(e.path) not in back]
        self.aside = aside
        out = desired + kept + aside
        if len(out) == len(entries) and all(a is b for a, b in zip(out, entries, strict=True)):
            return None
        return out

    @property
    def swaps(self) -> list[tuple]:
        """Each title brought nearer and the one that took its place."""
        return [(q.wish.entry, q.original) for q in self.wishes
                if q.swapped and q.original is not None]

    def _hand_over_moved(self, tail) -> None:
        """A title put aside that the DJ moved out of `tail` or deleted is
        theirs again, and the wish that took its place keeps that place."""
        for q in self.wishes:
            if (q.original is not None and not q.swapped
                    and _holds(self.aside, q.original) and not _holds(tail, q.original)):
                q.original, q.settled = None, True

    def _tail_start(self, entries) -> int:
        """Where the titles put aside begin: the run at the end of `entries`
        that the queue appended."""
        cut = len(entries)
        while cut > 0 and _holds(self.aside, entries[cut - 1]):
            cut -= 1
        return cut

    def withdraw(self, entry, guest: str) -> QueuedWish | None:
        """`guest` takes back their wish for `entry` while it waits or sits in
        the inbox ("gone" shows as inbox): they no longer count for it, and with no guest left the
        wish is gone. Returns the wish, or None when it is not theirs or not
        that far back (placed or planned stays: the list changed already)."""
        q = next((q for q in self.wishes if q.wish.entry is entry), None)
        if q is None or guest not in q.guests or q.state not in ("waiting", "inbox", "gone"):
            return None
        q.guests.remove(guest)
        if not q.guests:
            self.wishes.remove(q)
        return q

    def give_up_waiting(self) -> None:
        """The auto mode is off: the wishes still waiting go to the DJ."""
        for q in self.wishes:
            if q.state == "waiting":
                q.state = "inbox"

    def take_inbox(self) -> list:
        """The titles that found no place since last asked: for the DJ's inbox."""
        out = [q for q in self.wishes if q.state == "inbox" and not q.handed]
        for q in out:
            q.handed = True
        return [q.wish.entry for q in out]

    def feedback(self, entries, playing: int, played: AbstractSet = frozenset(),
                 ident=None) -> dict[str, list[dict]]:
        """What each guest is told about their titles, by guest. `ident(entry)`,
        when given, is the title's id on the page (as "song")."""
        index = {id(e): i for i, e in enumerate(entries)}
        # A list loaded from a file holds its own copy of a library title:
        # found by its path then, the place still ahead first.
        by_path: dict[str, int] = {}
        for i, e in sorted(enumerate(entries), key=lambda ie: ie[0] <= playing):
            by_path.setdefault(str(e.path), i)
        told: dict[str, list[dict]] = {}
        for q in self.wishes:
            i = index.get(id(q.wish.entry), by_path.get(str(q.wish.entry.path)))
            item = {"title": q.wish.entry.title, "state": "inbox" if q.state == "gone" else q.state}
            if ident is not None:
                item["song"] = ident(q.wish.entry)
            if i is not None and i == playing:
                item["state"] = "playing"
            elif (i is not None and i < playing
                  or i is None and str(q.wish.entry.path) in played):
                item["state"] = "played"       # skipped past counts too
            elif i is not None and q.state in ("queued", "planned"):
                # The titles before it: the one on air counts, and with
                # none on air (-1) only those ahead of it in the list.
                item["in"] = i - max(playing, 0)
            for guest in q.guests:
                told.setdefault(guest, []).append(item)
        return told
