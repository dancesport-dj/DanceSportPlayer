#!/usr/bin/env python3
"""Tests for planner.generate.warmup — the ETDS / 'Eintanzen' party-list builder.

Run:  py -m unittest tests.planner.generate.test_warmup -v

Entries are built by hand under standardcd/lateincd paths. The builder is
random, so the round-shape tests seed `random` and check the same invariant
across several seeds rather than pinning one exact list.
"""

import random
import unittest
from pathlib import Path, PurePosixPath

from planner.generate.round_pattern import (
    RoundBlock,
    RoundPatternError,
    parse_round_pattern,
    round_sizes,
)
from planner.generate.warmup import (
    WARMUP_BALLROOM,
    WARMUP_LATIN,
    WARMUP_MODE,
    WARMUP_ORDER,
    WarmupOptions,
    build_warmup_playlist,
    entry_in_style,
    reshuffle_warmup,
    warmup_code,
    warmup_section,
    warmup_section_round,
)
from planner.models import MusicEntry

# Always-on core dances: these must keep coming back regardless of the
# probability weights. WW and PD are deliberately NOT here — they stay
# probability-only until their warm-up gate (WW ≥ 12, PD ≥ 40 tracks).
CORE_STD = ["LW", "TG", "SF", "QS"]
CORE_LAT = ["SA", "CC", "RB", "JI"]

STYLE_DIR = {d: ("lateincd" if d in WARMUP_LATIN else "standardcd")
              for d in WARMUP_BALLROOM + WARMUP_LATIN}

SEEDS = range(12)


def _entry(dance: str, i: int) -> MusicEntry:
    return MusicEntry(
        path=Path(rf"C:\music\tanzcds\{STYLE_DIR.get(dance, 'others')}\{dance}\{dance}{i}.mp3"),
        title=f"{dance} {i}", dance=dance, duration=180)


def _social(code: str, i: int) -> MusicEntry:
    """A social track: no competition dance, genre label drives warmup_code."""
    label = {"DISCOFOX": "Discofox", "SALSA": "Salsa", "BACHATA": "Bachata",
             "WCS": "West Coast Swing", "KIZOMBA": "Kizomba", "FORRO": "Forró"}[code]
    return MusicEntry(
        path=Path(rf"C:\music\tanzcds\others\{code}\{code}{i}.mp3"),
        title=f"{label} {i}", dance=None, other_genre=label, duration=180)


def _pool(n=40, social=0) -> list:
    out = [_entry(d, i) for d in WARMUP_BALLROOM + WARMUP_LATIN
           for i in range(n)]
    out += [_social(c, i) for c in WARMUP_MODE for i in range(social)]
    return out


def _section_codes(result, section) -> list:
    """The result's own dance codes, keeping only this section's tracks."""
    return [c for c in (warmup_code(e) for e in result) if c in section]


def _last_round(result) -> list:
    """The trailing run of tracks sharing one section label — the round the
    list ends on, as `warmup_section` groups them."""
    label = warmup_section(result[-1])
    out = []
    for e in reversed(result):
        if warmup_section(e) != label:
            break
        out.append(warmup_code(e))
    return list(reversed(out))


def _max_return_gap(codes, dance):
    """Largest number of the section's tracks between two appearances of
    `dance` (None when it appears less than twice)."""
    idx = [i for i, c in enumerate(codes) if c == dance]
    if len(idx) < 2:
        return None
    return max(b - a for a, b in zip(idx, idx[1:], strict=False))


class WarmupCoverageTest(unittest.TestCase):
    """The coverage guarantee: a core dance that hasn't shown up in the last two
    rounds is pulled into the next one, so no core dance can be starved out by
    its ETDS probability weight."""

    def test_core_dance_never_disappears_for_long(self):
        # Rounds hold three dances, and the overdue check looks back two rounds,
        # so a core dance returns within ~3 rounds. Rounds can be short when a
        # pool thins, which stretches the worst observed gap to 11 of the
        # section's tracks — 12 is the non-flaky bound (measured over 300 seeds).
        for seed in SEEDS:
            with self.subTest(seed=seed):
                random.seed(seed)
                res = build_warmup_playlist(_pool())
                for section, core in ((WARMUP_BALLROOM, CORE_STD),
                                      (WARMUP_LATIN, CORE_LAT)):
                    codes = _section_codes(res, section)
                    for d in core:
                        gap = _max_return_gap(codes, d)
                        self.assertIsNotNone(gap, f"{d} appeared at most once")
                        self.assertLessEqual(
                            gap, 12,
                            f"{d} went missing for {gap} tracks of its section")

    def test_overdue_dance_is_pulled_into_the_next_round(self):
        """SF absent from the last two Standard rounds → next round must take it,
        whatever the weights say."""
        pools = {d: [_entry(d, i) for i in range(20)]
                 for d in WARMUP_BALLROOM}
        # Two rounds of LW/TG/QS: SF is the only core dance now overdue.
        result = [_entry(d, 90 + i)
                  for i in range(2) for d in ("LW", "TG", "QS")]
        history = [["LW", "TG", "QS"], ["LW", "TG", "QS"]]
        for seed in SEEDS:
            with self.subTest(seed=seed):
                random.seed(seed)
                res = list(result)
                took = warmup_section_round(res, {d: list(v) for d, v in pools.items()},
                                             WARMUP_BALLROOM,
                                             late_ww=True, late_pd=True,
                                             rounds=[list(r) for r in history],
                                             deferred=[])
                self.assertTrue(took)
                picked = [warmup_code(e) for e in res[len(result):]]
                self.assertIn("SF", picked)

    def test_first_round_opens_with_the_competition_order(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                random.seed(seed)
                res = build_warmup_playlist(_pool())
                std = _section_codes(res, WARMUP_BALLROOM)
                lat = _section_codes(res, WARMUP_LATIN)
                self.assertEqual(std[:3], ["LW", "TG", "QS"])
                self.assertEqual(lat[:3], ["CC", "RB", "JI"])

    def test_late_gates_hold_back_ww_and_pd(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                random.seed(seed)
                res = build_warmup_playlist(_pool(), WarmupOptions(late_ww=True, late_pd=True))
                codes = [warmup_code(e) for e in res]
                self.assertNotIn("WW", codes[:12])
                self.assertNotIn("PD", codes[:40])


class WarmupWienerWalzerTest(unittest.TestCase):
    """A Wiener Walzer must never be the title straight after a Langsamer
    Walzer inside a round: the floor goes from the slowest waltz to the fastest
    with nothing in between.

    The rule may only be honoured across the round boundary. Competition order
    inside a round is fixed — "i want the order to be fixed in copetition
    order. in this case where lw ww is shuffled put one of them into the next
    round" — so a round that draws both waltzes hands one of them on rather
    than rearranging itself around them.

    Read the rounds off the planner rather than off the finished list — the
    flat playlist has no round boundaries in it, and a LW ending one round
    ahead of a WW opening the next is a different (allowed) thing."""

    def _rounds(self, **kw):
        """Every Standard round the builder planned, in the order it plays."""
        import planner.generate.warmup as w
        seen = []
        real = w.warmup_section_round

        def spy(result, pools, section, **kwargs):
            took = real(result, pools, section, **kwargs)
            if took and section is WARMUP_BALLROOM:
                seen.append(list(kwargs["rounds"][-1]))
            return took

        w.warmup_section_round = spy
        try:
            build_warmup_playlist(_pool(), WarmupOptions(**kw))
        finally:
            w.warmup_section_round = real
        return seen

    def test_a_wiener_walzer_never_follows_a_langsamer_walzer_in_a_round(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                random.seed(seed)
                for rnd in self._rounds(late_ww=False):
                    for a, b in zip(rnd, rnd[1:], strict=False):
                        self.assertFalse(
                            a == "LW" and b == "WW",
                            f"round {rnd} plays WW straight after LW")

    def test_every_round_keeps_competition_order(self):
        """The rule above must not be bought with a reordered round: whatever
        a round holds, it plays in LW TG WW SF QS order."""
        for seed in SEEDS:
            with self.subTest(seed=seed):
                random.seed(seed)
                for rnd in self._rounds(late_ww=False):
                    self.assertEqual(
                        rnd, sorted(rnd, key=lambda d: WARMUP_ORDER.get(d, 99)),
                        f"round {rnd} is out of competition order")


class WarmupSectionOrderTest(unittest.TestCase):
    """The section cycle is fixed per pass (STD → LAT → STD → LAT …), not
    flipped every pass — flipping produced the wrong STD LAT | LAT STD run."""

    def test_sections_alternate_without_flipping(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                random.seed(seed)
                res = build_warmup_playlist(_pool())
                sections = [warmup_section(e) for e in res[:12]]
                self.assertEqual(sections, ["Standardrunde"] * 3
                                 + ["Lateinrunde"] * 3
                                 + ["Standardrunde"] * 3
                                 + ["Lateinrunde"] * 3)

    def test_start_with_latin_swaps_the_two_sections(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                random.seed(seed)
                res = build_warmup_playlist(_pool(), WarmupOptions(round_pattern="L3 S3 M1-2"))
                sections = [warmup_section(e) for e in res[:6]]
                self.assertEqual(sections, ["Lateinrunde"] * 3
                                 + ["Standardrunde"] * 3)

    def test_warmup_section_labels_every_warmup_dance(self):
        for d in WARMUP_BALLROOM:
            self.assertEqual(warmup_section(_entry(d, 0)), "Standardrunde")
        for d in WARMUP_LATIN:
            self.assertEqual(warmup_section(_entry(d, 0)), "Lateinrunde")
        for c in WARMUP_MODE:
            self.assertEqual(warmup_section(_social(c, 0)), "Socialrunde")
        self.assertIsNone(warmup_section(_entry("TANGOARG", 0)))

    def test_tango_argentino_by_its_genre_is_the_dance(self):
        """Labelled by its genre, as a social track is, it was no dance at
        all: a blank Dance cell, "other" in the Σ line, its German name on an
        English screen. It is a dance, yet still no warm-up section."""
        e = MusicEntry(path=Path(r"C:\music\others\ta.mp3"), title="Por una cabeza",
                       dance=None, other_genre="Tango Argentino", duration=180)
        self.assertEqual(warmup_code(e), "TANGOARG")
        self.assertIsNone(warmup_section(e))

    def test_boogie_woogie_and_line_dance_by_their_genre_are_dances(self):
        """The same route as Tango Argentino: the genre label is the dance.
        Neither is in the ETDS rotation, so neither is a warm-up section."""
        for label, code in (("Boogie Woogie", "BW"), ("Line Dance", "LD")):
            with self.subTest(label=label):
                e = MusicEntry(path=Path(rf"C:\music\others\{code}.mp3"),
                               title=label, dance=None, other_genre=label,
                               duration=180)
                self.assertEqual(warmup_code(e), code)
                self.assertIsNone(warmup_section(e))


class WarmupOptionsTest(unittest.TestCase):
    def test_max_tracks_caps_the_list(self):
        random.seed(0)
        res = build_warmup_playlist(_pool(), max_tracks=50)
        self.assertEqual(len(res), 51)          # the round it lands in is played out

    def test_max_tracks_never_cuts_a_round_in_half(self):
        """"Max tracks" is a length the operator asked for, not a place to cut.
        A round that has started is played out, so the list may run a title or
        two past the cap rather than end on half a round — "i dont want a round
        run short"."""
        for cap in (50, 80, 100, 110, 200):
            with self.subTest(cap=cap):
                random.seed(0)
                res = build_warmup_playlist(_pool(n=60), WarmupOptions(include_modetaenze=True),
                                            max_tracks=cap)
                self.assertGreaterEqual(len(res), cap)
                self.assertLess(len(res), cap + 3)
                last = _last_round(res)
                if warmup_section(res[-1]) != "Socialrunde":
                    self.assertEqual(len(last), 3,
                                     f"cap {cap} ended on {last}")

    def test_no_max_tracks_uses_every_eligible_track(self):
        random.seed(0)
        res = build_warmup_playlist(_pool(n=10))
        self.assertEqual(len(res), 100)         # 10 dances × 10 tracks
        self.assertEqual(len({id(e) for e in res}), 100)   # each used once

    def test_modetaenze_subset_restricts_the_social_dances(self):
        random.seed(0)
        res = build_warmup_playlist(_pool(social=5), WarmupOptions(include_modetaenze=True, modetaenze=["DISCOFOX", "SALSA"]))
        social = {c for c in (warmup_code(e) for e in res) if c in WARMUP_MODE}
        self.assertTrue(social)
        self.assertLessEqual(social, {"DISCOFOX", "SALSA"})

    def test_the_first_social_track_of_a_party_list_is_a_discofox(self):
        """Whatever else the evening draws, the floor is opened with Discofox."""
        for seed in SEEDS:
            random.seed(seed)
            res = build_warmup_playlist(_pool(social=5), WarmupOptions(include_modetaenze=True))
            social = [c for c in (warmup_code(e) for e in res)
                      if c in WARMUP_MODE]
            self.assertTrue(social, f"seed {seed}")
            self.assertEqual(social[0], "DISCOFOX", f"seed {seed}")

    def test_an_unticked_discofox_does_not_open_the_social_rounds(self):
        # Discofox opens the first social round — but only when it was picked.
        for seed in SEEDS:
            random.seed(seed)
            res = build_warmup_playlist(_pool(social=5), WarmupOptions(include_modetaenze=True, modetaenze=["SALSA", "BACHATA"]))
            codes = {warmup_code(e) for e in res}
            self.assertNotIn("DISCOFOX", codes, f"seed {seed}")
            self.assertTrue(codes & {"SALSA", "BACHATA"}, f"seed {seed}")

    def test_modetaenze_off_drops_every_social_track(self):
        random.seed(0)
        res = build_warmup_playlist(_pool(social=5), WarmupOptions(include_modetaenze=False))
        codes = {warmup_code(e) for e in res}
        self.assertFalse(codes & set(WARMUP_MODE))

    def test_no_paso_drops_paso_doble(self):
        random.seed(0)
        res = build_warmup_playlist(_pool(), WarmupOptions(no_paso=True))
        self.assertNotIn("PD", [warmup_code(e) for e in res])

    def test_single_section_only(self):
        random.seed(0)
        res = build_warmup_playlist(_pool(), WarmupOptions(include_latin=False))
        self.assertTrue(res)
        self.assertFalse({warmup_code(e) for e in res} & set(WARMUP_LATIN))


class WarmupPasoSocialTest(unittest.TestCase):
    """A Paso Doble that closes its Latin round is never followed by two social
    titles in a row — the interlude behind it holds a single one."""

    def _party(self, seed):
        """One party list as dance codes. The social pool is deliberately the
        small one: it has to run dry BEFORE the competition sections do, or the
        list ends on one long block of leftover social titles and every rule
        about what follows what reads that block instead of a round."""
        random.seed(seed)
        return [warmup_code(e) for e in build_warmup_playlist(
            _pool(social=10), WarmupOptions(include_modetaenze=True, late_pd=False))]

    def _doubles_behind(self, codes, dance):
        """How many `dance` titles are followed by two social ones."""
        return sum(1 for i, c in enumerate(codes[:-2])
                   if c == dance and codes[i + 1] in WARMUP_MODE
                   and codes[i + 2] in WARMUP_MODE)

    def test_a_paso_is_never_followed_by_two_social_titles(self):
        touching = 0        # Pasos that open onto a social round at all
        for seed in SEEDS:
            with self.subTest(seed=seed):
                codes = self._party(seed)
                for i, c in enumerate(codes[:-2]):
                    if c != "PD" or codes[i + 1] not in WARMUP_MODE:
                        continue
                    touching += 1
                    self.assertNotIn(
                        codes[i + 2], WARMUP_MODE,
                        f"seed {seed}: the Paso at {i} is followed by "
                        f"{codes[i + 1]} and {codes[i + 2]}")
        # Guard against a vacuous pass: the situation has to actually occur.
        self.assertGreaterEqual(touching, len(SEEDS),
                                "no Paso ended a Latin round in the whole run")

    def test_the_social_rounds_still_come_in_pairs_elsewhere(self):
        """The rule shortens the interlude behind a Paso, not every interlude —
        a double social round is what fills the floor."""
        doubles = sum(self._doubles_behind(self._party(seed), "JI")
                      for seed in SEEDS)
        self.assertTrue(doubles, "no double social round left anywhere")

    def test_a_jive_behind_the_paso_separates_it_from_the_socials(self):
        """A round is sorted SA CC RB PD JI, so a Paso drawn together with a
        Jive does not touch the interlude — and that one may still be a double.

        Scanned over more seeds than the invariant tests above: this one asks
        that a situation OCCURS, and it needs a Paso, a Jive and a doubled
        interlude to coincide. It comes out in roughly a third of seeds
        (measured: 72 of 200), so the usual twelve is a coin toss — the first
        twelve held an example until an unrelated change to the Standard
        section moved the draw."""
        seen = 0
        for seed in range(24):
            codes = self._party(seed)
            seen += sum(1 for i, c in enumerate(codes[:-3])
                        if c == "PD" and codes[i + 1] == "JI"
                        and codes[i + 2] in WARMUP_MODE
                        and codes[i + 3] in WARMUP_MODE)
        self.assertTrue(seen, "a Paso followed by a Jive never kept its double")


class WarmupSocialPlacementTest(unittest.TestCase):
    """Where the social rounds go and how long they are: after every Standard
    and Latin pair (the default), or also between the two, and with 1, 2 or
    1-2 titles each. Marcel 2026-11-30."""

    def _runs(self, seed, **options):
        """The party list as (section, length) runs. Capped well below what the
        pools hold, so no section runs dry and bends the round shape."""
        random.seed(seed)
        result = build_warmup_playlist(
            _pool(social=40),
            WarmupOptions(include_modetaenze=True, late_pd=False, **options),
            max_tracks=120)
        runs: list[list] = []
        for e in result:
            label = warmup_section(e)
            if runs and runs[-1][0] == label:
                runs[-1][1] += 1
            else:
                runs.append([label, 1])
        return runs

    def test_between_puts_a_social_round_after_every_competition_round(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                labels = [label for label, _n in self._runs(seed, round_pattern="S3 M1-2 L3 M1-2")]
                for a, b in zip(labels, labels[1:], strict=False):
                    self.assertTrue("Socialrunde" in (a, b),
                                    f"seed {seed}: {a} straight into {b}")

    def test_by_default_the_latin_round_follows_the_standard_round_directly(self):
        labels = [label for label, _n in self._runs(0)]
        pairs = set(zip(labels, labels[1:], strict=False))
        self.assertIn(("Standardrunde", "Lateinrunde"), pairs)

    def test_one_title_per_social_round(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                lengths = {n for label, n in self._runs(seed, round_pattern="S3 L3 M1")
                           if label == "Socialrunde"}
                self.assertEqual(lengths, {1})

    def test_two_titles_per_social_round(self):
        """Except behind a closing Paso, which keeps its single title (see
        WarmupPasoSocialTest); late_pd off lets Pasos come early, so the rest
        of the rounds must still all be doubles."""
        for seed in SEEDS:
            with self.subTest(seed=seed):
                random.seed(seed)
                codes = [warmup_code(e) for e in build_warmup_playlist(
                    _pool(social=40),
                    WarmupOptions(include_modetaenze=True, late_pd=False,
                                  round_pattern="S3 L3 M2"),
                    max_tracks=120)]
                i = 0
                while i < len(codes):
                    if codes[i] not in WARMUP_MODE:
                        i += 1
                        continue
                    j = i
                    while j < len(codes) and codes[j] in WARMUP_MODE:
                        j += 1
                    if i > 0 and codes[i - 1] != "PD":
                        self.assertEqual(j - i, 2, f"seed {seed}: run at {i}")
                    i = j

    def test_one_to_two_mixes_both_lengths(self):
        lengths = {n for seed in SEEDS
                   for label, n in self._runs(seed, round_pattern="S3 L3 M1-2")
                   if label == "Socialrunde"}
        self.assertEqual(lengths, {1, 2})


def _round_runs(result) -> list[tuple[str, list]]:
    """The list as (section, dance codes) runs of one section each."""
    runs: list[tuple[str, list]] = []
    for e in result:
        label = warmup_section(e)
        if runs and runs[-1][0] == label:
            runs[-1][1].append(warmup_code(e))
        else:
            runs.append((label, [warmup_code(e)]))
    return runs


class WarmupRoundPatternTest(unittest.TestCase):
    """The round order as a pattern: "S3 M1 L3 M1", "S3 L3 M2", "S5 L5 M2".
    Marcel 2026-12-01: "flexible to configure how much ballroom, latin and
    social dances and in which reihenfolge"."""

    def _runs(self, seed, pattern, cap=120):
        """Capped well below what the pools hold, so nothing runs dry."""
        random.seed(seed)
        return _round_runs(build_warmup_playlist(
            _pool(social=40),
            WarmupOptions(include_modetaenze=True, late_pd=False,
                          round_pattern=pattern),
            max_tracks=cap))

    def _shape(self, runs):
        return [(label[0], len(codes)) for label, codes in runs]

    # ===== Acceptance criteria =====

    def test_3_1_3_1_plays_a_social_title_after_every_round(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                shape = self._shape(self._runs(seed, "S3 M1 L3 M1"))[:12]
                self.assertEqual(shape, [("S", 3), ("S", 1), ("L", 3), ("S", 1)] * 3)

    def test_two_social_rounds_in_a_row_play_different_dances(self):
        """Marcel 2026-12-01: S, social, L, social with Discofox and Salsa
        ticked: Discofox first, so the second one is Salsa."""
        for seed in SEEDS:
            with self.subTest(seed=seed):
                random.seed(seed)
                runs = _round_runs(build_warmup_playlist(
                    _pool(social=40),
                    WarmupOptions(include_modetaenze=True, late_pd=False,
                                  modetaenze=["DISCOFOX", "SALSA"],
                                  round_pattern="S3 M1 L3 M1"),
                    max_tracks=120))
                socials = [codes for label, codes in runs if label == "Socialrunde"]
                self.assertGreater(len(socials), 10)
                for one, two in zip(socials, socials[1:], strict=False):
                    self.assertNotEqual(one, two, socials)

    def test_3_3_2_plays_two_social_titles_after_the_pair(self):
        """Behind a Paso that closes the Latin round the interlude holds one."""
        for seed in SEEDS:
            with self.subTest(seed=seed):
                runs = self._runs(seed, "S3 L3 M2")
                for i, (label, codes) in enumerate(runs[:-1]):
                    if label != "Socialrunde":
                        self.assertEqual(len(codes), 3, f"run {i}: {codes}")
                    elif runs[i - 1][1][-1] != "PD":
                        self.assertEqual(len(codes), 2, f"run {i}: {codes}")
                self.assertEqual([r[0][0] for r in runs[:6]], ["S", "L", "S"] * 2)

    def test_5_5_2_plays_every_dance_of_the_section_once_a_round(self):
        """Only the late Wiener Walzer and the Paso on its percentage may
        leave a round of five at four."""
        for seed in SEEDS:
            with self.subTest(seed=seed):
                runs = self._runs(seed, "S5 L5 M2", cap=200)
                for i, (label, codes) in enumerate(runs[:-1]):
                    if label == "Socialrunde":
                        continue
                    self.assertEqual(len(codes), len(set(codes)), f"run {i}: {codes}")
                    must = set(CORE_STD if label == "Standardrunde" else CORE_LAT)
                    self.assertLessEqual(must, set(codes), f"run {i}: {codes}")

    def test_the_pattern_sets_which_section_comes_first(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                shape = self._shape(self._runs(seed, "L3 M2 S3"))[:3]
                self.assertEqual([s for s, _n in shape], ["L", "S", "S"])
                self.assertEqual(shape[1], ("S", 2))

    # ===== Core behavior =====

    def test_two_social_rounds_never_touch_while_a_section_has_titles(self):
        """Latin unticked: S3 M1 L3 M1 must not put two socials together."""
        for seed in SEEDS:
            with self.subTest(seed=seed):
                random.seed(seed)
                runs = _round_runs(build_warmup_playlist(
                    _pool(social=40),
                    WarmupOptions(include_modetaenze=True, include_latin=False,
                                  round_pattern="S3 M1 L3 M1"),
                    max_tracks=60))
                self.assertEqual([len(c) for label, c in runs
                                  if label == "Socialrunde"], [1] * (len(runs) // 2))

    def test_leftover_social_titles_still_follow_at_the_end(self):
        random.seed(0)
        result = build_warmup_playlist(
            _pool(n=3, social=10),
            WarmupOptions(include_modetaenze=True, round_pattern="S3 M1 L3 M1"))
        socials = sum(1 for e in result if warmup_code(e) in WARMUP_MODE)
        self.assertEqual(socials, 10 * len(WARMUP_MODE))

    def test_the_default_pattern_builds_the_same_list_as_before(self):
        """S3 L3 M1-2 is the old default: same seed, same list."""
        random.seed(5)
        a = build_warmup_playlist(_pool(social=10), WarmupOptions(include_modetaenze=True))
        random.seed(5)
        b = build_warmup_playlist(_pool(social=10), WarmupOptions(
            include_modetaenze=True, round_pattern="S3 L3 M1-2"))
        self.assertEqual([e.title for e in a], [e.title for e in b])

    def test_the_parser_reads_the_usual_ways_of_writing_it(self):
        self.assertEqual(parse_round_pattern("s3, m1 → L3 > M1-2"),
                         [RoundBlock("S", "3"), RoundBlock("M", "1"),
                          RoundBlock("L", "3"), RoundBlock("M", "1-2")])

    def test_the_parser_refuses_what_it_cannot_build(self):
        for bad in ("", "M2", "X3", "S6", "S0", "M5", "S1-2", "M1-3", "S3 L3 S5",
                    "S3 S3 L3", "S3 M1 L3 M1 L3", "S3 L3 S3"):
            with self.subTest(bad=bad), self.assertRaises(RoundPatternError):
                parse_round_pattern(bad)

    def test_one_section_alone_may_repeat_its_rounds(self):
        self.assertEqual(len(parse_round_pattern("S3 M1 S3")), 3)

    def test_reshuffle_keeps_the_round_order(self):
        random.seed(1)
        built = build_warmup_playlist(_pool(n=10), WarmupOptions(round_pattern="S5 L5"))
        random.seed(2)
        again = reshuffle_warmup(built, round_pattern="S5 L5")
        self.assertTrue(all(len(c) >= 4 for _l, c in _round_runs(again)[:6]))

    def test_reshuffle_keeps_the_section_the_list_opens_with(self):
        random.seed(1)
        built = build_warmup_playlist(_pool(n=10), WarmupOptions(round_pattern="L3 S3"))
        again = reshuffle_warmup(built, round_pattern="S3 L3")
        self.assertEqual(warmup_section(again[0]), "Lateinrunde")

    # ===== Coverage and null checks =====

    def test_round_sizes_read_the_pattern(self):
        self.assertEqual(round_sizes("S5 L4 M2"), {"S": 5, "L": 4})
        self.assertEqual(round_sizes("L5 M1"), {"S": 3, "L": 5})
        self.assertEqual(round_sizes(None), {"S": 3, "L": 3})
        self.assertEqual(round_sizes("nonsense"), {"S": 3, "L": 3})


class WarmupProgressTest(unittest.TestCase):
    def test_progress_ends_at_the_real_length(self):
        seen = []
        random.seed(0)
        res = build_warmup_playlist(_pool(n=10),
                                    progress_cb=lambda d, t: seen.append((d, t)))
        self.assertEqual(seen[0], (0, 100))       # total known up front
        self.assertEqual(seen[-1], (len(res), len(res)))
        done = [d for d, _ in seen]
        self.assertEqual(done, sorted(done))      # never counts backwards

    def test_progress_total_respects_max_tracks(self):
        seen = []
        random.seed(0)
        build_warmup_playlist(_pool(), max_tracks=30,
                              progress_cb=lambda d, t: seen.append((d, t)))
        self.assertEqual(seen[0], (0, 30))

    def test_progress_total_ignores_unused_social_pools(self):
        """Mode pools stay in `pools` when Modetänze are off — they must not
        inflate the denominator."""
        seen = []
        random.seed(0)
        build_warmup_playlist(_pool(n=10, social=5), WarmupOptions(include_modetaenze=False),
                              progress_cb=lambda d, t: seen.append((d, t)))
        self.assertEqual(seen[0], (0, 100))       # not 100 + 30 social



class WarmupSeedTest(unittest.TestCase):
    """A warm-up built with its own seeded rng comes out the same every time
    and leaves the interpreter's global `random` alone (REVIEW 12-03/12-07)."""

    def build(self, seed):
        return [e.title for e in build_warmup_playlist(
            _pool(social=6), WarmupOptions(include_modetaenze=True),
            rng=random.Random(seed))]

    # ===== Acceptance criteria =====
    def test_the_same_seed_builds_the_same_list(self):
        self.assertEqual(self.build(5), self.build(5))

    def test_the_global_random_is_not_drawn_from(self):
        state = random.getstate()
        self.build(5)
        self.assertEqual(random.getstate(), state)


class EntryInStyleTest(unittest.TestCase):
    """The style folder of a library restored from Windows on macOS or Linux,
    where its path holds the whole Windows line as one name."""

    # ===== Acceptance criteria =====
    def test_a_windows_line_on_posix_is_in_its_style_folder(self):
        e = MusicEntry(path=PurePosixPath(r"C:\music\standardcd\T (TG 32).mp3"),  # pyright: ignore[reportArgumentType]
                       title="T", dance="TG", bpm=32)
        self.assertTrue(entry_in_style(e, "Standard"))
        self.assertFalse(entry_in_style(e, "Latin"))


if __name__ == "__main__":
    unittest.main()
