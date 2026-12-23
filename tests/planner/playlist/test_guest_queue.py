"""📨 Guest wishes on the party list: which planned title each one replaces.

Run:  py -m pytest tests/planner/playlist/test_guest_queue.py -q

planner/playlist/guest_queue.py places library titles that guests asked for
into the party list the desk plays: a wish takes the place of a planned title
of its own dance in the next round that has one, one wish per round, guests
in turn. These tests build the list from plain stand-ins; the desk side (Qt,
undo, the rows) is tested in tests/player/window/test_guest_auto_queue.py.
"""
import random
from itertools import count
from types import SimpleNamespace

import pytest

from planner.playlist.guest_queue import GuestQueue, Wish, place_wishes

SEQ = count()


def song(dance: str, name: str = "") -> SimpleNamespace:
    n = next(SEQ)
    return SimpleNamespace(dance=dance, other_genre=None,
                           path=f"C:/music/{dance}/{name or n}.mp3", title=name or str(n))


def party(*rounds: str) -> list:
    """A party list from its rounds, e.g. party("LW TG QS", "SA CC JI", "SALSA")."""
    return [song(code) for spec in rounds for code in spec.split()]


def wish(entry, guest: str = "a", nth: int = 1, seq: int | None = None) -> Wish:
    return Wish(entry=entry, guest=guest, nth=nth, seq=next(SEQ) if seq is None else seq)


def by_title(placements) -> dict:
    return {p.wish.entry.title: p for p in placements}


def apply(entries: list, new) -> list:
    """The list after the desk took the queue's new list (None: unchanged)."""
    return list(entries) if new is None else list(new)


def changed(entries: list, new) -> list[int]:
    """The rows of `entries` that hold another title in `new`."""
    return [i for i, e in enumerate(entries) if new is not None and new[i] is not e]


# ===== Acceptance criteria =====

def test_a_wish_replaces_its_dance_in_the_next_round_that_has_it():
    entries = party("LW TG QS", "SA CC JI", "LW SF QS", "SA RB JI")
    want = song("SF", "wanted foxtrot")
    [p] = place_wishes(entries, [wish(want)], start=0)
    assert p.state == "queued"
    assert p.slot == 7 and entries[p.slot].dance == "SF"
    assert p.round_name == "Standardrunde 2"


def test_a_loaded_list_s_own_rounds_take_a_wish_of_any_dance_they_hold():
    """Owner's report, 2026-12-20: a party list loaded as a running order has
    its own rounds ('Vorrunde', '1. Zwischenrunde'), each mixing Standard,
    Latin and Discofox. A wish takes its dance in the next of those rounds
    that has it."""
    entries = party("LW TG QS CC RB JI DISCOFOX", "LW TG QS CC RB JI DISCOFOX")
    sections = ["Vorrunde"] * 7 + ["1. Zwischenrunde"] * 7
    jive, fox = song("JI", "wanted jive"), song("DISCOFOX", "wanted discofox")
    got = by_title(place_wishes(entries, [wish(jive, "a"), wish(fox, "b")],
                                start=4, sections=sections))
    assert (got["wanted jive"].state, got["wanted jive"].slot) == ("queued", 5)
    assert got["wanted jive"].round_name == "Vorrunde"
    assert (got["wanted discofox"].state, got["wanted discofox"].slot) == ("queued", 13)


def test_in_a_loaded_list_a_dance_no_round_ahead_has_stays_in_the_inbox():
    entries = party("LW TG QS", "CC RB JI")
    sections = ["Vorrunde"] * 3 + ["Finale"] * 3
    [p] = place_wishes(entries, [wish(song("SALSA"))], start=0, sections=sections)
    assert p.state == "inbox"


def test_a_wish_waits_for_a_later_round_when_the_current_one_lacks_its_dance():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS", "SA RB JI")
    want = song("RB", "rumba")
    [p] = place_wishes(entries, [wish(want)], start=1)
    assert (p.state, p.slot, p.round_name) == ("queued", 10, "Lateinrunde 2")


def test_several_wishes_spread_one_per_round():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS", "SA CC JI", "LW TG QS")
    first, second = song("TG", "tango one"), song("QS", "quick two")
    placed = by_title(place_wishes(entries, [wish(first, "a"), wish(second, "b")], start=0))
    assert placed["tango one"].round_name == "Standardrunde 1"
    assert placed["quick two"].round_name == "Standardrunde 2"


def test_guests_take_turns_before_anyone_gets_a_second_round():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS", "SA CC JI", "LW TG QS")
    a1, a2, b1 = song("LW", "a one"), song("LW", "a two"), song("LW", "b one")
    wishes = [wish(a1, "a", 1, seq=1), wish(a2, "a", 2, seq=2), wish(b1, "b", 1, seq=3)]
    placed = by_title(place_wishes(entries, wishes, start=0))
    assert placed["a one"].round_name == "Standardrunde 1"
    assert placed["b one"].round_name == "Standardrunde 2"
    assert placed["a two"].round_name == "Standardrunde 3"


def test_a_social_wish_goes_to_the_next_social_round():
    entries = party("LW TG QS", "SALSA", "SA CC JI", "DISCOFOX", "LW TG QS", "BACHATA")
    want = song("SALSA", "salsa")
    [p] = place_wishes(entries, [wish(want)], start=4)
    assert (p.state, p.round_name, p.slot) == ("queued", "Socialrunde 2", 7)


def test_a_social_wish_takes_a_title_of_its_own_dance_when_the_round_has_one():
    entries = party("LW TG QS", "DISCOFOX SALSA")
    want = song("SALSA", "salsa")
    [p] = place_wishes(entries, [wish(want)], start=0)
    assert p.slot == 4


def test_a_wish_without_a_round_for_its_section_stays_in_the_inbox():
    entries = party("LW TG QS", "LW SF QS")
    [p] = place_wishes(entries, [wish(song("SALSA", "salsa"))], start=0)
    assert (p.state, p.slot) == ("inbox", None)


def test_a_planned_title_far_ahead_swaps_with_its_dance_in_the_next_round():
    """Owner's request, 2026-12-20: a jive planned in round 10 with round 5
    on air comes within the next three rounds; it swaps places with the
    jive of the next round that has one."""
    entries = party(*["LW TG QS", "SA CC JI"] * 5)       # 10 rounds of 3
    far = entries[29]                                     # the jive of round 10
    [p] = place_wishes(entries, [wish(far)], start=14)    # round 5 (12-14) on air
    assert (p.state, p.slot, p.swap) == ("queued", 17, 29)
    assert p.round_name == "Lateinrunde 3"


def test_a_planned_title_three_rounds_ahead_stays_where_it_is():
    entries = party(*["LW TG QS", "SA CC JI"] * 5)
    [p] = place_wishes(entries, [wish(entries[23])], start=14)   # round 8
    assert (p.state, p.slot, p.swap) == ("planned", 23, None)


# ===== Core behavior =====

def test_rows_before_start_are_never_replaced():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    [p] = place_wishes(entries, [wish(song("LW", "waltz"))], start=1)
    assert p.slot == 6


def test_the_rest_of_the_current_round_can_take_a_wish():
    entries = party("LW TG QS", "SA CC JI")
    [p] = place_wishes(entries, [wish(song("QS", "quick"))], start=1)
    assert (p.slot, p.round_name) == (2, "Standardrunde 1")


def test_a_title_already_planned_ahead_gets_no_second_place():
    entries = party("LW TG QS", "SA CC JI")
    [p] = place_wishes(entries, [wish(entries[4])], start=0)
    assert (p.state, p.slot) == ("planned", 4)


def test_a_title_played_tonight_stays_in_the_inbox():
    want = song("TG", "played")
    [p] = place_wishes(party("LW TG QS"), [wish(want)], start=0, played={want.path})
    assert (p.state, p.slot) == ("inbox", None)


def test_a_wish_waits_while_every_round_with_its_dance_holds_another_one():
    entries = party("LW TG QS", "SA CC JI")
    first, second = song("LW", "first"), song("TG", "second")
    placed = by_title(place_wishes(entries, [wish(first, "a"), wish(second, "b")], start=0))
    assert placed["first"].state == "queued"
    assert (placed["second"].state, placed["second"].slot) == ("waiting", None)


def test_a_round_holding_a_wish_already_on_its_way_takes_no_other():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    [p] = place_wishes(entries, [wish(song("QS", "quick"))], start=2, held={1})
    assert p.round_name == "Standardrunde 2"


def test_the_same_title_asked_twice_gets_one_place():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    want = song("TG", "tango")
    placed = place_wishes(entries, [wish(want, "a"), wish(want, "b")], start=0)
    assert [p.state for p in placed] == ["queued", "planned"]
    assert placed[0].slot == placed[1].slot


def test_the_result_keeps_the_order_the_wishes_came_in():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    late, early = song("LW", "late"), song("LW", "early")
    placed = place_wishes(entries, [wish(late, "a", 2, seq=5), wish(early, "b", 1, seq=9)], start=0)
    assert [p.wish.entry.title for p in placed] == ["late", "early"]
    assert by_title(placed)["early"].round_name == "Standardrunde 1"


# ----- GuestQueue: what the desk keeps between wishes -----

def test_the_queue_puts_a_wish_into_the_list():
    entries = party("LW TG QS", "SA CC JI")
    q = GuestQueue()
    want = song("TG", "tango")
    q.add(want, "a")
    after = apply(entries, q.replan(entries, playing=-1))
    assert after[1] is want
    assert after[-1] is entries[1]          # the planned tango moves to the end
    assert after[:1] + after[2:-1] == entries[:1] + entries[2:]


def test_a_later_guests_first_wish_moves_an_earlier_second_one_and_its_title_comes_back():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    q = GuestQueue()
    a1, a2, b1 = song("TG", "a one"), song("QS", "a two"), song("TG", "b one")
    q.add(a1, "a")
    entries = apply(entries, q.replan(entries, playing=-1))
    q.add(a2, "a")
    planned_quick = entries[8]
    entries = apply(entries, q.replan(entries, playing=-1))
    assert entries[8] is a2                    # a's second: Standardrunde 2
    q.add(b1, "b")
    entries = apply(entries, q.replan(entries, playing=-1))
    assert entries[7] is b1                    # b's first takes Standardrunde 2…
    assert entries[8] is planned_quick         # …a's second gives its place back
    assert a2 not in entries
    assert sum(e is planned_quick for e in entries) == 1   # not at the end too
    assert len(entries) == 9 + 2               # only a1's and b1's tangos moved
    assert q.feedback(entries, playing=-1)["a"][1]["state"] == "waiting"


def test_the_title_playing_and_the_next_one_are_never_changed():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    q = GuestQueue()
    q.add(song("TG", "tango"), "a")
    assert changed(entries, q.replan(entries, playing=0)) == [7]   # row 1 is loaded next


def test_with_nothing_on_air_the_first_title_stays_for_play():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    q = GuestQueue()
    q.add(song("LW", "waltz"), "a")
    assert changed(entries, q.replan(entries, playing=-1)) == [6]


def test_a_wish_on_its_way_keeps_its_place_and_its_round():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    q = GuestQueue()
    first = song("TG", "first")
    q.add(first, "a")
    entries = apply(entries, q.replan(entries, playing=-1))
    assert entries[1] is first
    q.add(song("QS", "second"), "b")
    entries = apply(entries, q.replan(entries, playing=0))   # first is next now
    assert entries[1] is first
    assert entries[8].title == "second"


def test_each_guest_hears_where_their_titles_are():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    q = GuestQueue()
    tango, salsa = song("TG", "tango"), song("SALSA", "salsa")
    q.add(tango, "a")
    q.add(salsa, "b")
    entries = apply(entries, q.replan(entries, playing=0))
    told = q.feedback(entries, playing=0)
    assert told["a"] == [{"title": "tango", "state": "queued", "in": 7}]
    assert told["b"] == [{"title": "salsa", "state": "inbox"}]


def test_a_planned_title_loaded_as_its_own_copy_says_how_soon():
    """Owner's report, 2026-12-21: "Already planned — in about songs", no
    count. A list loaded from a file holds its own copy of the library title."""
    entries = party("LW TG QS", "SA CC JI")
    asked = SimpleNamespace(**vars(entries[4]))       # the library's copy
    q = GuestQueue()
    q.add(asked, "a")
    assert q.replan(entries, playing=0) is None
    assert q.feedback(entries, playing=0)["a"] == [
        {"title": asked.title, "state": "planned", "in": 4}]


def test_a_planned_title_the_dj_deleted_is_not_put_back():
    """Followup F36: asked for while it was planned, then deleted by the DJ,
    it came back into the list with the next wish."""
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    asked = entries[7]
    q = GuestQueue()
    q.add(asked, "a")
    assert q.replan(entries, playing=-1) is None
    del entries[7]
    assert q.replan(entries, playing=-1) is None
    assert q.feedback(entries, playing=-1)["a"][0]["state"] == "inbox"


def test_a_title_two_guests_ask_for_is_one_wish_told_to_both():
    entries = party("LW TG QS", "SA CC JI")
    q = GuestQueue()
    tango = song("TG", "tango")
    q.add(tango, "a")
    q.add(tango, "b")
    entries = apply(entries, q.replan(entries, playing=-1))
    assert entries.count(tango) == 1
    told = q.feedback(entries, playing=-1)
    assert told["a"] == told["b"] == [{"title": "tango", "state": "queued", "in": 1}]


def test_with_nothing_on_air_in_counts_the_titles_before_it():
    """As the DJ's own playlist counts (GuestDesk._scheduled): the title on
    air counts while there is one; without one, only the titles before it."""
    entries = party("LW TG QS")
    q = GuestQueue()
    q.add(entries[2], "b")
    q.replan(entries, playing=-1)
    assert q.feedback(entries, playing=-1)["b"][0]["in"] == 2    # LW, TG
    assert q.feedback(entries, playing=0)["b"][0]["in"] == 2     # LW on air, TG


def test_a_wish_playing_and_played_say_so():
    entries = party("LW TG QS", "SA CC JI")
    q = GuestQueue()
    tango = song("TG", "tango")
    q.add(tango, "a")
    entries = apply(entries, q.replan(entries, playing=-1))
    assert q.feedback(entries, playing=1)["a"][0]["state"] == "playing"
    assert q.feedback(entries, playing=2, played={tango.path})["a"][0]["state"] == "played"


def test_a_title_the_dj_took_out_is_not_put_back():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    q = GuestQueue()
    tango = song("TG", "tango")
    q.add(tango, "a")
    entries = apply(entries, q.replan(entries, playing=-1))
    put_aside = entries[-1]
    entries[1] = song("TG", "dj's own")
    assert q.replan(entries, playing=-1) is None
    assert entries[-1] is put_aside          # the title it moved to the end stays
    assert q.feedback(entries, playing=-1)["a"][0]["state"] == "inbox"
    q.add(song("TG", "next"), "b")             # …and now counts as the list's own
    entries = apply(entries, q.replan(entries, playing=-1))
    assert entries[9] is put_aside


def test_the_replaced_title_moves_to_the_end_of_the_list():
    """Owner's request, 2026-12-20: the title a wish takes the place of is
    not dropped, it moves to the end of the list."""
    entries = party("LW TG QS", "SA CC JI")
    q = GuestQueue()
    planned = entries[4]
    q.add(song("CC", "wish"), "a")
    after = apply(entries, q.replan(entries, playing=-1))
    assert len(after) == len(entries) + 1
    assert after[4].title == "wish" and after[-1] is planned


def test_the_queue_swaps_a_far_title_without_moving_anything_to_the_end():
    entries = party(*["LW TG QS", "SA CC JI"] * 5)
    far, near = entries[29], entries[17]
    q = GuestQueue()
    q.add(far, "a")
    after = apply(entries, q.replan(entries, playing=12))
    assert (after[17], after[29]) == (far, near)
    assert len(after) == len(entries) and q.aside == []
    assert q.replan(after, playing=12) is None
    assert q.replan(after, playing=13) is None
    assert q.swaps == [(far, near)]
    assert q.feedback(after, playing=12)["a"][0]["state"] == "queued"


def test_a_swapped_title_gives_its_place_to_a_later_guests_first_wish():
    entries = party(*["LW TG QS", "SA CC JI"] * 5)
    far, near = entries[29], entries[17]
    q = GuestQueue()
    q.add(song("CC", "a's first"), "a")
    entries = apply(entries, q.replan(entries, playing=12))
    q.add(far, "a")                       # a's second: Lateinrunde 4 (JI 23)
    entries = apply(entries, q.replan(entries, playing=12))
    assert entries[23] is far and entries[29].title != far.title
    q.add(song("JI", "b's first"), "b")   # b's first takes Lateinrunde 4…
    entries = apply(entries, q.replan(entries, playing=12))
    assert entries[23].title == "b's first"
    assert entries[29] is far             # …a's jive is back where it was planned
    assert entries[17] is near and sum(e is near for e in entries) == 1


def test_a_swapped_out_title_is_not_replaced_by_the_next_wish_of_its_dance():
    """Review 2026-12-22 PG1: with a Paso Doble in rounds 2 and 8 only, the
    second Paso wish overwrote the title the first one had swapped away."""
    entries = party("LW TG QS", "SA CC PD", *["LW TG QS", "SA CC JI"] * 2,
                    "LW TG QS", "SA CC PD")
    near, far = entries[5], entries[23]
    q = GuestQueue()
    q.add(far, "a")
    entries = apply(entries, q.replan(entries, playing=0))
    assert (entries[5], entries[23]) == (far, near)
    q.add(song("PD", "b's paso"), "b")
    entries = apply(entries, q.replan(entries, playing=0))
    assert (entries[5], entries[23]) == (far, near) and len(entries) == 24
    assert q.feedback(entries, playing=0)["b"][0]["state"] == "waiting"


def test_the_round_a_title_was_swapped_out_to_still_takes_another_dance():
    entries = party("LW TG QS", "SA CC PD", *["LW TG QS", "SA CC JI"] * 2,
                    "LW TG QS", "SA RB PD")
    q = GuestQueue()
    q.add(entries[23], "a")
    rumba = song("RB", "b's rumba")
    q.add(rumba, "b")
    entries = apply(entries, q.replan(entries, playing=0))
    assert entries[22] is rumba


def with_a_wish_placed() -> tuple[GuestQueue, list, SimpleNamespace]:
    """A queue that put a wished tango on row 1 and the planned one at the end."""
    entries = party("LW TG QS", "SA CC JI", "LW TG QS", "SA CC JI", "LW TG QS")
    q, planned = GuestQueue(), entries[1]
    q.add(song("TG", "wished"), "a")
    return q, apply(entries, q.replan(entries, playing=-1)), planned


def test_a_title_put_aside_that_the_dj_moves_forward_stands_once():
    """Review 2026-12-22 PG2: the next replan appended it at the end again."""
    q, entries, planned = with_a_wish_placed()
    entries.insert(4, entries.pop())              # dragged from the end to row 4
    q.add(song("QS", "next"), "b")
    after = apply(entries, q.replan(entries, playing=-1))
    assert after[4] is planned and after.count(planned) == 1
    assert after[1].title == "wished"
    assert q.replan(after, playing=-1) is None


def test_a_title_the_dj_adds_at_the_end_does_not_double_the_one_put_aside():
    q, entries, planned = with_a_wish_placed()
    entries.append(song("LW", "last waltz"))
    q.add(song("QS", "next"), "b")
    after = apply(entries, q.replan(entries, playing=-1))
    assert after.count(planned) == 1
    assert [e.title for e in after].count("last waltz") == 1


def test_a_title_put_aside_that_the_dj_deletes_stays_away():
    q, entries, planned = with_a_wish_placed()
    entries.pop()
    q.add(song("QS", "next"), "b")
    after = apply(entries, q.replan(entries, playing=-1))
    assert planned not in after and after[1].title == "wished"


def test_a_wish_whose_put_aside_title_is_the_djs_again_is_not_put_back_either():
    q, entries, planned = with_a_wish_placed()
    entries.insert(4, entries.pop())
    q.replan(entries, playing=-1)
    del entries[1]                                # now the wish itself goes
    assert q.replan(entries, playing=-1) is None
    assert q.feedback(entries, playing=-1)["a"][0]["state"] == "inbox"


def test_a_wish_never_replaces_a_title_another_guest_asked_for():
    """Review 2026-12-22 PG3: a tango planned in the next round and asked for
    went to the list's end when a second guest asked for another tango."""
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    planned, other = entries[1], song("TG", "b's tango")
    q = GuestQueue()
    q.add(planned, "a")
    entries = apply(entries, q.replan(entries, playing=-1))
    q.add(other, "b")
    entries = apply(entries, q.replan(entries, playing=-1))
    assert entries[1] is planned and entries[7] is other
    assert entries.count(planned) == 1


def test_a_replaced_title_a_guest_asks_for_gets_its_place_back():
    """The other order: the wish that took its place goes a round further."""
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    planned, other = entries[1], song("TG", "b's tango")
    q = GuestQueue()
    q.add(other, "b")
    entries = apply(entries, q.replan(entries, playing=-1))
    q.add(planned, "a")
    entries = apply(entries, q.replan(entries, playing=-1))
    assert entries[1] is planned and entries[7] is other
    assert entries.count(planned) == 1


def test_a_replaced_title_asked_for_too_late_to_get_its_place_back_stands_once():
    """The wish that took its place is on air already: it comes in the next
    round with its dance, not there and at the list's end."""
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    planned = entries[1]
    q = GuestQueue()
    q.add(song("TG", "b's tango"), "b")
    entries = apply(entries, q.replan(entries, playing=-1))
    asked = SimpleNamespace(**vars(planned))      # the library's own copy
    q.add(asked, "a")
    entries = apply(entries, q.replan(entries, playing=1))
    assert entries[7] is asked
    assert [e.path for e in entries].count(planned.path) == 1


def test_a_title_asked_for_that_is_loaded_next_gets_no_second_place():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    q = GuestQueue()
    q.add(entries[1], "a")
    assert q.replan(entries, playing=0) is None
    assert q.feedback(entries, playing=0)["a"][0]["state"] == "planned"


def test_a_planned_title_keeps_its_place_once_it_is_on_air():
    entries = party("LW TG QS", "SA CC JI", "LW TG QS")
    q = GuestQueue()
    q.add(entries[2], "a")
    assert q.replan(entries, playing=0) is None
    for playing in (1, 2, 3):             # loaded next, on air, skipped past
        assert q.replan(entries, playing=playing) is None


def evening(seed: int):
    """One evening by chance: guests ask, titles play, the DJ moves, deletes
    and adds rows. Yields each list the queue made and the DJ's own titles."""
    rng = random.Random(seed)
    entries = party(*["LW TG QS", rng.choice(["SA CC JI", "SA RB PD", "SALSA"])] * 5)
    q, own, playing, played = GuestQueue(), list(entries), -1, set()
    for _ in range(25):
        step = rng.choice(["ask new", "ask new", "ask planned", "play", "move", "delete", "add"])
        ahead = range(playing + 2, len(entries))
        if step == "ask new":
            q.add(song(rng.choice(["LW", "TG", "QS", "SA", "CC", "RB", "PD", "JI", "SALSA"])), rng.choice("abc"))
        elif step == "ask planned":
            q.add(rng.choice(entries), rng.choice("abc"))
        elif step == "play" and playing + 1 < len(entries):
            playing += 1
            played.add(entries[playing].path)
        elif step == "move" and len(ahead) > 1:
            entries.insert(rng.choice(ahead), entries.pop(rng.choice(ahead)))
        elif step == "delete" and ahead:
            gone = entries.pop(rng.choice(ahead))
            own = [e for e in own if e is not gone]
        elif step == "add":
            entries.append(song(rng.choice(["LW", "JI"])))
            own.append(entries[-1])
        on_air = entries[max(playing, 0):playing + 2]
        entries = apply(entries, q.replan(entries, playing, played))
        assert entries[max(playing, 0):playing + 2] == on_air
        yield entries, own


@pytest.mark.parametrize("seed", range(60))
def test_no_title_is_lost_or_stands_twice_whatever_the_evening_brings(seed):
    for entries, own in evening(seed):
        assert len({id(e) for e in entries}) == len(entries), "a title stands twice"
        assert all(any(e is o for e in entries) for o in own), "a title is lost"


def test_a_replan_without_a_new_wish_changes_nothing():
    entries = party("LW TG QS", "SA CC JI")
    q = GuestQueue()
    q.add(song("CC", "wish"), "a")
    entries = apply(entries, q.replan(entries, playing=-1))
    assert q.replan(entries, playing=-1) is None
    assert q.replan(entries, playing=0) is None


def test_a_title_moved_to_the_end_takes_no_wish():
    entries = party("LW TG QS", "SA CC JI")
    q = GuestQueue()
    q.add(song("CC", "first"), "a")
    entries = apply(entries, q.replan(entries, playing=-1))
    q.add(song("CC", "second"), "b")      # the only Cha-Cha round holds a wish
    entries = apply(entries, q.replan(entries, playing=-1))
    assert [e.title for e in entries].count("second") == 0
    assert q.feedback(entries, playing=-1)["b"][0]["state"] == "waiting"


def test_the_end_titles_on_air_are_left_alone():
    entries = party("LW TG QS")
    q = GuestQueue()
    q.add(song("QS", "wish"), "a")
    entries = apply(entries, q.replan(entries, playing=-1))
    q.add(song("TG", "late"), "b")
    assert q.replan(entries, playing=3) is None


def test_the_wishes_that_went_to_the_inbox_are_handed_back():
    entries = party("LW TG QS")
    q = GuestQueue()
    salsa = song("SALSA", "salsa")
    q.add(salsa, "a")
    q.replan(entries, playing=-1)
    assert q.take_inbox() == [salsa]
    assert q.take_inbox() == []


def test_waiting_wishes_can_be_given_up_to_the_inbox():
    entries = party("LW TG QS")
    q = GuestQueue()
    first, second = song("TG", "first"), song("QS", "second")
    q.add(first, "a")
    q.add(second, "b")
    q.replan(entries, playing=-1)
    q.give_up_waiting()
    assert q.take_inbox() == [second]


def test_a_guest_takes_back_a_waiting_wish():
    """Owner's request, 2026-12-19: a guest may take a wish back."""
    entries = party("LW TG QS")
    q = GuestQueue()
    first, second = song("TG", "first"), song("QS", "second")
    q.add(first, "a")
    q.add(second, "b")
    entries = apply(entries, q.replan(entries, playing=-1))
    assert [w.state for w in q.wishes] == ["queued", "waiting"]
    assert q.withdraw(second, "b").state == "waiting"
    assert q.wishes == [q.wishes[0]] and q.wishes[0].wish.entry is first


def test_a_wish_two_guests_share_stays_for_the_other():
    q = GuestQueue()
    salsa = song("SALSA", "salsa")
    q.add(salsa, "a")
    q.add(salsa, "b")
    q.replan(party("LW TG QS"), playing=-1)
    q.withdraw(salsa, "a")
    assert [w.guests for w in q.wishes] == [["b"]]


def test_a_placed_wish_or_another_guests_wish_is_not_taken_back():
    entries = party("LW TG QS", "SA CC JI")
    q = GuestQueue()
    tango = song("TG", "tango")
    q.add(tango, "a")
    q.replan(entries, playing=-1)
    assert q.withdraw(tango, "a") is None
    assert q.withdraw(tango, "b") is None
    assert q.withdraw(song("LW"), "a") is None
    assert len(q.wishes) == 1


def test_feedback_names_each_title_by_the_desks_id_when_asked():
    q = GuestQueue()
    salsa = song("SALSA", "salsa")
    q.add(salsa, "a")
    q.replan(party("LW TG QS"), playing=-1)
    told = q.feedback([], -1, ident=lambda e: "id-" + e.title)
    assert told["a"] == [{"title": "salsa", "state": "inbox", "song": "id-salsa"}]


def test_a_new_evening_counts_each_guests_wishes_from_one_again():
    q = GuestQueue()
    q.add(song("LW"), "a")
    q.new_evening()
    assert q.add(song("TG"), "a").wish.nth == 1


# ===== Coverage and null checks =====

def test_a_wish_whose_dance_is_no_party_dance_stays_in_the_inbox():
    odd = SimpleNamespace(dance=None, other_genre=None, path="C:/x.mp3", title="x")
    [p] = place_wishes(party("LW TG QS"), [wish(odd)], start=0)
    assert p.state == "inbox"


def test_no_wishes_place_nothing():
    assert place_wishes(party("LW TG QS"), [], start=0) == []
