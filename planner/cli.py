"""Interactive command-line entry point for the planner.

Extracted from dancesport_planner.py (logical split): the text menus/prompts,
the playlist display and refine loop and main(). The GUI does not use this.
"""
import logging
import re
import sys
from dataclasses import dataclass

from planner.generate.scoring import (  # auto-resolved
    STRATEGIES,
    STRATEGY_HELP,
    STRATEGY_LABELS,
    resolve_strategy,
)
from planner.generate.suggester import (  # auto-resolved
    PlaylistSuggester,
)
from planner.models import (  # auto-resolved
    ALLOW_REPEAT,
    DANCE_NAMES,
    DANCE_STYLES,
    DEFAULT_DANCES,
    Playlist,
    RoundConfig,
    RoundTier,
    note_class_tag_use,
    round_names,
    tier_by_position,
)
from planner.music import cache_writer
from planner.music.audio_cache import AudioCache
from planner.music.library import (  # auto-resolved
    MusicLibrary,
)
from planner.music.parsing import (  # auto-resolved
    fmt_bpm,
)
from planner.playlist.m3u import (  # auto-resolved
    export_m3u,
)

log = logging.getLogger("dancesport.cli")


# ── CLI Helpers ────────────────────────────────────────────────────────────────
LINE = "─" * 64


DLINE = "═" * 64


def hdr(title: str) -> None:
    print(f"\n{DLINE}\n  {title}\n{DLINE}")


def sep(label: str = "") -> None:
    if label:
        pad = max(0, 64 - len(label) - 4)
        print(f"── {label} " + "─" * pad)
    else:
        print(LINE)


def ask_choice(prompt: str, options: list[str], default: str | None = None) -> str:
    print(f"\n{prompt}")
    for i, o in enumerate(options, 1):
        marker = "  ← default" if o == default else ""
        print(f"  {i}. {o}{marker}")
    while True:
        raw = input("  Choice: ").strip()
        if not raw and default:
            return default
        upper = [o.upper() for o in options]
        if raw.upper() in upper:
            return options[upper.index(raw.upper())]
        try:
            idx = int(raw) - 1
            if 0 <= idx < len(options):
                return options[idx]
        except ValueError:
            pass
        print(f"  Please enter 1–{len(options)} or the option text.")


def ask_dances(style: str, default: list[str]) -> list[str]:
    all_d = list(DEFAULT_DANCES[style]['S'])
    print(f"\n  Dance selection: {', '.join(DANCE_NAMES[d] for d in default)}")
    if input("  Modify? [y/N]: ").strip().lower() != 'y':
        return default
    print("  Available:")
    for i, d in enumerate(all_d, 1):
        print(f"    {i}. {DANCE_NAMES[d]}")
    while True:
        raw = input("  Numbers (comma-separated, e.g. 1,2,4): ").strip()
        try:
            nums = [int(x) for x in raw.split(',') if x.strip()]
            if nums and all(1 <= n <= len(all_d) for n in nums) \
                    and len(set(nums)) == len(nums):
                return [all_d[n - 1] for n in nums]
        except (ValueError, IndexError):
            pass
        print("  Invalid, try again.")


def ask_rounds_with_heats() -> list[RoundConfig]:
    print()
    print("  Enter heats per round, first round → last round (Finale).")
    print("  Format: numbers separated by dash or space.")
    print("  Example:  6-3-2-1  means 4 rounds with 6 / 3 / 2 / 1 heats.")
    print("  Each number = how many different songs are needed per dance in that round.")
    while True:
        raw = input("\n  Heats per round: ").strip()
        parts = re.split(r'[-,\s]+', raw)
        try:
            counts = [int(p) for p in parts if p]
            if counts and all(1 <= c <= 30 for c in counts):
                break
        except ValueError:
            pass
        print("  Please enter positive integers, e.g.  6-3-2-1")

    n = len(counts)
    names = round_names(n)
    cfgs = []
    for i, (name, heats) in enumerate(zip(names, counts, strict=True)):
        tier = tier_by_position(i, n)
        # Default strategy: pre_semi prefers fresh; everything else prefers proven
        prefer_fresh = (tier == RoundTier.PRE_SEMI)
        cfgs.append(RoundConfig(name=name, heats=heats, tier=tier,
                                prefer_fresh=prefer_fresh))

    print("\n  Round plan:")
    for rc in cfgs:
        print(f"    {rc.name:<22} {rc.heats} heat(s)  [{rc.tier}]")

    # Ask the song-pool strategy for every round (each defaults to its tier's natural choice)
    _num_to_strat = {str(i + 1): s for i, s in enumerate(STRATEGIES)}
    print("\n  Song pool per round:")
    print("    " + "  ".join(f"{n}={STRATEGY_LABELS[s]}" for n, s in _num_to_strat.items()))
    for s in STRATEGIES:
        print(f"      • {STRATEGY_LABELS[s]}: {STRATEGY_HELP[s]}")
    for rc in cfgs:
        default = resolve_strategy(rc.tier, rc.prefer_fresh, rc.strategy)
        default_num = {v: k for k, v in _num_to_strat.items()}[default]
        raw = input(
            f"    {rc.name:<22}  [{default_num}={STRATEGY_LABELS[default]}]: ").strip()
        # lock in the resolved default explicitly
        rc.strategy = _num_to_strat.get(raw, default)

    return cfgs


# ── Display ────────────────────────────────────────────────────────────────────
def _round_label(rc: RoundConfig) -> str:
    strat = resolve_strategy(rc.tier, rc.prefer_fresh, rc.strategy)
    return f'  [→ {STRATEGY_LABELS[strat].lower()} songs]'


def display_playlist(playlist: Playlist, dances: list[str],
                     rounds: list[RoundConfig], dance_class: str = "C",
                     suggester: PlaylistSuggester | None = None) -> None:
    rc_map = {rc.name: rc for rc in rounds}

    for round_name, heats in playlist.items():
        rc = rc_map.get(round_name)
        tier = rc.tier if rc else RoundTier.EARLY
        total = sum(1 for h in heats for e in h if e is not None)
        sep()
        label = _round_label(rc) if rc else ''
        print(f"  {round_name.upper()}  ({len(heats)} heat(s), {total} songs){label}")
        sep()

        multi = len(heats) > 1
        for d_idx, dance in enumerate(dances):
            dn = DANCE_NAMES.get(dance, dance)
            print(f"  {dn}:")
            for h_idx, heat in enumerate(heats, 1):
                entry = heat[d_idx]
                prefix = f"    Heat {h_idx}:  " if multi else "    "
                if entry:
                    bpm_s = fmt_bpm(entry.bpm, dance, dance_class)
                    pop_s = f" ★{entry.popularity}" if entry.popularity else "  ✦new"
                    src_s = f"  ← {entry.source_info}" if entry.source_info and tier in (RoundTier.SEMI, RoundTier.FINAL) else ""
                    sim = suggester.similarity(entry, round_name) if suggester else None
                    sim_s = " ≈" if (sim is not None and sim >= 0.7) else ""
                    cls_s = f" [{','.join(entry.classes_ok)}]" if entry.classes_ok else ""
                    title = entry.title[:40]
                    print(f"{prefix}{title}{bpm_s}{pop_s}{sim_s}{cls_s}{src_s}")
                else:
                    print(f"{prefix}⚠  No suitable song found!")
            print()


# ── Interactive Refinement ─────────────────────────────────────────────────────
def interactive_refine(
    playlist: Playlist,
    dances: list[str],
    dance_class: str,
    rounds: list[RoundConfig],
    suggester: PlaylistSuggester,
    style: str | None = None,
) -> Playlist:
    tier_map = {rc.name: rc.tier for rc in rounds}

    while True:
        if input("Replace a song? [y/N]: ").strip().lower() != 'y':
            break

        round_labels = list(playlist.keys())
        print("\n  Rounds:")
        for i, r in enumerate(round_labels, 1):
            n_heats = len(playlist[r])
            print(f"    {i}. {r}  ({n_heats} heat(s))")

        r_raw = input("  Select round (number): ").strip()
        try:
            r_idx = int(r_raw) - 1
            if not (0 <= r_idx < len(round_labels)):
                raise ValueError
        except ValueError:
            print("  Invalid."); continue
        round_name = round_labels[r_idx]
        heats = playlist[round_name]

        h_idx = 0
        if len(heats) > 1:
            h_raw = input(f"  Select heat (1–{len(heats)}): ").strip()
            try:
                h_idx = int(h_raw) - 1
                if not (0 <= h_idx < len(heats)):
                    raise ValueError
            except ValueError:
                print("  Invalid."); continue

        heat = heats[h_idx]
        print(f"\n  Songs in {round_name}, Heat {h_idx+1}:")
        for i, (dance, entry) in enumerate(zip(dances, heat, strict=True), 1):
            dn = DANCE_NAMES.get(dance, dance)
            title = entry.title[:40] if entry else "(none)"
            print(f"    {i}. {dn}: {title}")

        d_raw = input(f"  Select dance (1–{len(dances)}): ").strip()
        try:
            d_idx = int(d_raw) - 1
            if not (0 <= d_idx < len(dances)):
                raise ValueError
        except ValueError:
            print("  Invalid."); continue

        dance = dances[d_idx]
        tier = tier_map.get(round_name, RoundTier.EARLY)

        # Build full exclusion set (all currently used paths). The current
        # song is only the fallback when no alternative exists: left in the
        # draw, it came back about once in as many tries as the dance has titles.
        exclude = {
            str(e.path)
            for hs in playlist.values()
            for h in hs
            for e in h
            if e is not None
        }
        current = heat[d_idx]

        new_entry = suggester.regenerate(dance, dance_class, tier, exclude,
                                         round_name=round_name, style=style)
        if not new_entry and current and dance not in ALLOW_REPEAT:
            exclude.discard(str(current.path))
            new_entry = suggester.regenerate(dance, dance_class, tier, exclude,
                                             round_name=round_name, style=style)
        if new_entry:
            heat[d_idx] = new_entry
            bpm_s = fmt_bpm(new_entry.bpm, dance, dance_class)
            print(f"  Replaced with: {new_entry.title}{bpm_s}")
        else:
            print("  No alternative found.")

        print()
        display_playlist(playlist, dances, rounds, dance_class, suggester)

    return playlist


# ── Main ───────────────────────────────────────────────────────────────────────
def main() -> None:
    """Run the planner; a closed stdin or Ctrl+C at any prompt ends it without a traceback."""
    try:
        _plan_until_quit()
    except (EOFError, KeyboardInterrupt):
        print("\nBye.")


def _plan_until_quit() -> None:
    # Bare-message handler on stdout so log output blends with the CLI UI prints.
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    hdr("Dancesport Playlist Planner")
    print()
    # No GUI to keep responsive, and the scan below holds the write lock on
    # this thread: its fingerprint rows must not wait for it on the writer's
    # own connection.
    cache_writer.CACHE_WRITER.inline = True
    cache = AudioCache()
    lib = MusicLibrary()
    lib.scan(cache)
    note_class_tag_use(lib.entries)
    _print_library_summary(lib)
    while _iterate_playlists(lib, _ask_tournament()):
        pass
    print("\nGood luck with your tournament!\n")


def _print_counts(counts) -> None:
    """One line per (label, count): the label, the count and a bar of it."""
    for label, n in counts:
        bar = '█' * min(n // 5, 30)
        print(f"  {label:<22} {n:>4}  {bar}")


def _print_library_summary(lib: MusicLibrary) -> None:
    """Titles per competition dance, the other genres, the untagged rest and
    how many titles have their audio analysed."""
    summary = lib.summary()
    other_summary = lib.other_genre_summary()
    sep()
    print("  Competition dances:")
    _print_counts((DANCE_NAMES[code], summary[code]) for code in DANCE_NAMES
                  if summary.get(code, 0) > 0)
    if other_summary:
        print("\n  Other genres (not used for playlists):")
        _print_counts(sorted(other_summary.items(), key=lambda x: -x[1]))
    untagged = summary.get('?', 0) - sum(other_summary.values())
    if untagged > 0:
        print(f"\n  No dance detected        {untagged:>4}")
    has_audio = sum(1 for e in lib.entries if e.features)
    if has_audio:
        print(f"\n  Audio features available: {has_audio}/{len(lib.entries)} files")
    sep()


@dataclass(frozen=True)
class TournamentSetup:
    """What one competition's playlist is planned for."""
    style: str
    age_group: str
    dance_class: str
    dances: list
    rounds: list


def _ask_tournament() -> TournamentSetup:
    hdr("Tournament Configuration")
    style = ask_choice("Dance style:", list(DANCE_STYLES), default="Latin")
    age_group = ask_choice("Age class:", [
        "Kinder", "Junioren", "Jugend",
        "Hauptgruppe", "Senioren I", "Senioren II", "Senioren III",
        "Senioren IV", "Senioren V",
    ], default="Hauptgruppe")
    dance_class = ask_choice("Start class:", ["D","C","B","A","S"], default="S")
    dances = ask_dances(style, DEFAULT_DANCES[style][dance_class])
    return TournamentSetup(style, age_group, dance_class, dances, ask_rounds_with_heats())


def _iterate_playlists(lib: MusicLibrary, setup: TournamentSetup) -> bool:
    """Plan, refine and save playlists for `setup` until the operator asks for
    a new configuration (True) or quits (False)."""
    suggester = PlaylistSuggester(lib)
    iteration = 1
    while True:
        _plan_once(suggester, setup, iteration)
        nxt = input("\nAnother iteration (same settings) [Y] / New config [c] / Quit [n]: ").strip().lower()
        if nxt == 'n':
            return False
        if nxt == 'c':
            return True
        iteration += 1  # re-run with same settings


def _plan_once(suggester: PlaylistSuggester, setup: TournamentSetup, iteration: int) -> None:
    """One playlist: drawn, shown, refined and, unless declined, saved."""
    dances, rounds, dance_class = setup.dances, setup.rounds, setup.dance_class
    heats = sum(rc.heats for rc in rounds)
    print(f"\n  Generating playlist … "
          f"{heats} heats × {len(dances)} dances"
          f" = {heats * len(dances)} songs total"
          + (f"  (iteration {iteration})" if iteration > 1 else ""))

    playlist = suggester.suggest(dance_class, rounds, dances, style=setup.style)

    hdr(f"Suggested Playlist  ·  {setup.age_group} {dance_class} {setup.style}"
        + (f"  #{iteration}" if iteration > 1 else ""))
    display_playlist(playlist, dances, rounds, dance_class, suggester)

    playlist = interactive_refine(playlist, dances, dance_class, rounds, suggester,
                                  style=setup.style)

    ans = input("Save as M3U file? [Y/n]: ").strip().lower()
    if ans != 'n':
        suffix = f"_v{iteration}" if iteration > 1 else ""
        basename = f"{setup.age_group.replace(' ','_')}_{dance_class}_{setup.style}{suffix}"
        out = export_m3u(playlist, dances, basename, dance_class)
        print(f"  Saved: {out}")
