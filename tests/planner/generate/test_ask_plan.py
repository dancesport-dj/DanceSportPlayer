#!/usr/bin/env python3
"""✨ Ask AI: the plan contract and the local executor (planner.generate.ask_plan).

Run:  py -m unittest tests.planner.generate.test_ask_plan -v

The model answers with a plan from a fixed toolbox; the app runs it on the
library. No test here reaches a model: `llm._ask` is patched where a turn is
asked, everything else is the pure executor on a fake library.
"""

import json
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_askplan_"))

from planner.generate import ask_ai, ask_plan, llm, llm_catalog, llm_reply
from planner.models import MusicEntry
from planner.playlist.planned import path_key

NOW = datetime(2026, 11, 29, 12, 0).timestamp()
LIB = "C:/SECRETFOLDER/tanzcds"


def day(text: str) -> float:
    return datetime.strptime(text, "%Y-%m-%d").timestamp()


def entry(dance, title, added="2026-01-10", created="2010-01-01", year=2020,
          artist="Band", folder="fav"):
    return MusicEntry(path=Path(f"{LIB}/{folder}/{dance}/{title}.mp3"), title=title,
                      dance=dance, bpm=30, year=year, tag_artist=artist,
                      added=day(added), created=day(created))


def library():
    return [
        entry("LW", "Moon River"),
        entry("LW", "Old Waltz", added="2020-03-01"),
        entry("CC", "Cha One"),
        entry("RB", "Rumba One", added="2025-06-01"),
        entry("JV", "Jive One"),
        entry("SA", "Samba One"),
        entry("JV", "Old Jive", added="2024-01-01"),
    ]


def sources(entries, **kw):
    by_key = {path_key(e.path): e for e in entries}
    return ask_plan.AskSources(favorites=entries, now=NOW,
                               resolve=lambda p: by_key.get(path_key(p)), **kw)


def titles(run):
    return [it.entry.title for it in run.items]


def write_m3u(folder: Path, name: str, entries) -> Path:
    path = folder / name
    lines = ["#EXTM3U"] + [str(e.path) for e in entries]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


EXAMPLE_PLAN = {"plan": [
    {"op": "filter", "root": "favorites", "dances": ["LW", "CC", "RB", "JV"],
     "added_since": "2025-05-29"},
    {"op": "reference", "year": 2025, "age_class": "Kinder"},
    {"op": "rate", "criteria": "suits children"},
    {"op": "sort", "by": "rating"},
], "notes": "new favorites for kids"}


class AskPlanTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.playlists = Path(tmp.name)
        self.lib = library()

    def event(self, name: str) -> Path:
        folder = self.playlists / name
        folder.mkdir(exist_ok=True)
        return folder

    def ask(self, reply: dict, request="find new music"):
        setup = ask_ai.AskSetup(today="2026-11-29", summary="LW 2 tracks")
        with mock.patch.object(llm, "_ask", return_value=(json.dumps(reply), "fake")) as asked:
            got = ask_ai.ask_for_plan(request, setup)
        return got, asked

    # ===== Acceptance criteria =====
    def test_the_example_request_runs_end_to_end(self):
        write_m3u(self.playlists, "Kinder_2025.m3u", [self.lib[0]])
        reply, _ = self.ask(EXAMPLE_PLAN)
        run = ask_plan.run_plan(reply["plan"], sources(self.lib, playlist_dir=self.playlists))
        self.assertEqual(titles(run), ["Moon River", "Cha One", "Rumba One", "Jive One"])
        self.assertEqual([it.last_year for it in run.items], [True, False, False, False])
        self.assertEqual(run.rate["criteria"], "suits children")
        for it, score in zip(run.items, (2, 5, 4, 3), strict=True):
            it.rating = score
        ask_plan.finish_plan(run, sources(self.lib))
        self.assertEqual(titles(run), ["Cha One", "Rumba One", "Jive One", "Moon River"])
        self.assertIn("Favorites · LW CC RB JV · added since 2025-05-29 → 4 titles", run.lines)
        self.assertIn("reference Kinder_2025.m3u → 1 marked", run.lines)

    def test_an_unclear_time_frame_comes_back_as_a_question(self):
        reply, asked = self.ask({"clarify": "Added to the library, or released? Since when?"},
                                request="new music for kids")
        self.assertEqual(reply, {"clarify": "Added to the library, or released? Since when?"})
        self.assertIn('"clarify"', asked.call_args.args[0])

    def test_a_time_frame_nobody_can_read_asks_instead_of_guessing(self):
        run = ask_plan.run_plan([{"op": "filter", "added_since": "lately"}], sources(self.lib))
        self.assertIn("lately", run.question)
        self.assertEqual(run.items, [])

    def test_the_plan_prompt_carries_no_file_path(self):
        summary = llm_catalog.library_summary(self.lib)
        setup = ask_ai.AskSetup(today="2026-11-29", summary=summary,
                                previous="Previous request: kids music", house_rules="no Samba")
        system, user = ask_ai.build_plan_prompt("new LW for kids", setup)
        for text in (system, user):
            self.assertNotIn("SECRETFOLDER", text)
            self.assertNotIn(".mp3", text)
            self.assertNotIn(":/", text)

    def test_class_letters_sent_as_tags_filter_by_the_class_tag(self):
        # Marcel's plan: "tags": ["C", "D"] came back empty, the letters were
        # read as comment markers instead of the class tag.
        lib = library()
        lib[0].classes_ok, lib[2].classes_ok, lib[3].classes_ok = ["D", "C"], ["D"], ["B", "A"]
        previous = [ask_plan.AskItem(e) for e in lib[:4]]
        run = ask_plan.run_plan([{"op": "filter", "root": "previous", "tags": ["C", "D"]}],
                                sources(lib, previous=previous))
        self.assertEqual(titles(run), ["Moon River", "Old Waltz"])

    def test_class_takes_a_list_and_every_class_must_be_cleared(self):
        lib = library()
        lib[0].classes_ok, lib[2].classes_ok = ["D", "C"], ["D"]
        run = ask_plan.run_plan([{"op": "filter", "dances": ["LW", "CC"], "class": ["C", "D"]}],
                                sources(lib))
        self.assertEqual(titles(run), ["Moon River", "Old Waltz"])

    def test_a_follow_up_filter_without_a_root_narrows_the_previous_result(self):
        # Marcel: "only CC RB JI" after a result gave back the whole library.
        lib = library()
        previous = [ask_plan.AskItem(e) for e in (lib[0], lib[2], lib[3])]
        run = ask_plan.run_plan([{"op": "filter", "dances": ["CC", "RB", "JV"]}],
                                sources(lib, previous=previous))
        self.assertEqual(titles(run), ["Cha One", "Rumba One"])

    def test_a_follow_up_with_only_a_sort_sorts_the_previous_result(self):
        lib = library()
        previous = [ask_plan.AskItem(e) for e in (lib[2], lib[0])]
        run = ask_plan.run_plan([{"op": "sort", "by": "title"}], sources(lib, previous=previous))
        self.assertEqual(titles(run), ["Cha One", "Moon River"])

    def test_jive_is_found_as_jv_and_as_ji(self):
        # Marcel: JV is the official code, the library says JI; both must work.
        lib = library() + [entry("JI", "Library Jive")]
        for code in ("JV", "JI", "ji"):
            with self.subTest(code=code):
                run = ask_plan.run_plan([{"op": "filter", "dances": [code]}], sources(lib))
                self.assertEqual(sorted(titles(run)), ["Jive One", "Library Jive", "Old Jive"])

    def test_a_new_list_starts_from_the_playlists_of_the_described_events(self):
        # Marcel 2026-12-02: "take titles from widafe and old kids and teens
        # thropy to make a new list", without picking the files himself.
        write_m3u(self.event("Widafe 2024"), "KIN_C_STD.m3u", [self.lib[0]])
        write_m3u(self.event("Widafe 2024"), "HGR_D_STD.m3u", [self.lib[1]])
        write_m3u(self.event("10.11.2024 Kids and Teen Throphy"), "Bambini_Kids_Teens_LAT.m3u",
                  [self.lib[2], self.lib[0]])
        plan = [{"op": "reference", "events": ["widafe", "throphy"], "names": ["KIN", "Kids"]},
                {"op": "filter", "root": "reference"}]
        run = ask_plan.run_plan(plan, sources(self.lib, playlist_dir=self.playlists))
        self.assertEqual(sorted(titles(run)), ["Cha One", "Moon River"])
        self.assertEqual(run.reference_files, ["10.11.2024 Kids and Teen Throphy/Bambini_Kids_Teens_LAT.m3u",
                                               "Widafe 2024/KIN_C_STD.m3u"])
        self.assertFalse(any(it.last_year for it in run.items))

    def test_drafts_and_leftover_lists_are_read_only_when_asked(self):
        folder = self.event("Widafe 2025")
        write_m3u(folder, "KIN_C_STD.m3u", [self.lib[0]])
        write_m3u(folder, "reste.m3u", [self.lib[1]])
        write_m3u(folder, "ExportUnused.m3u", [self.lib[2]])
        (folder / "alt").mkdir()
        write_m3u(folder / "alt", "KIN_JUG_STD.m3u", [self.lib[3]])
        for drafts, wanted in ((False, ["Moon River"]),
                               (True, ["Cha One", "Moon River", "Old Waltz", "Rumba One"])):
            with self.subTest(drafts=drafts):
                plan = [{"op": "reference", "events": ["widafe"], "drafts": drafts},
                        {"op": "filter", "root": "reference"}]
                run = ask_plan.run_plan(plan, sources(self.lib, playlist_dir=self.playlists))
                self.assertEqual(sorted(titles(run)), wanted)

    def test_the_folder_list_goes_to_the_model_without_the_playlist_folder(self):
        self.event("Widafe 2024")
        self.event("10.11.2024 Kids and Teen Throphy")
        events = ask_plan.event_folders(self.playlists)
        self.assertEqual(events, ["10.11.2024 Kids and Teen Throphy", "Widafe 2024"])
        setup = ask_ai.AskSetup(today="2026-11-29", summary="LW 2 tracks", events=tuple(events))
        system, user = ask_ai.build_plan_prompt("kids music from widafe", setup)
        self.assertIn("Widafe 2024", user)
        self.assertIn('"events"', system)
        self.assertNotIn(str(self.playlists), user)

    def test_the_recipe_for_a_list_from_earlier_events_keeps_its_titles(self):
        """Review 2026-12-22 PG4: the plan the contract itself tells the model
        to write gave an empty list, each title being its own duplicate."""
        copy = entry("LW", "Moon River", folder="copies")
        lib = [*self.lib, copy]
        write_m3u(self.event("Widafe 2024"), "KIN.m3u", [self.lib[0], self.lib[2], copy])
        plan = [{"op": "reference", "events": ["Widafe"], "names": ["KIN"]},
                {"op": "filter", "root": "reference"},
                {"op": "duplicates", "exclude": True}]
        run = ask_plan.run_plan(plan, sources(lib, playlist_dir=self.playlists))
        self.assertEqual(titles(run), ["Moon River", "Cha One"])

    # ===== Core behavior =====
    def test_years_pick_the_event_by_the_year_in_its_folder_name(self):
        write_m3u(self.event("Widafe 2023"), "KIN.m3u", [self.lib[0]])
        write_m3u(self.event("Widafe 2025"), "KIN.m3u", [self.lib[2]])
        plan = [{"op": "reference", "events": ["widafe"], "years": "2024-2025"},
                {"op": "filter", "root": "reference"}]
        run = ask_plan.run_plan(plan, sources(self.lib, playlist_dir=self.playlists))
        self.assertEqual(titles(run), ["Cha One"])

    def test_a_search_wins_over_the_files_picked_by_hand(self):
        picked = write_m3u(self.playlists, "my pick.m3u", [self.lib[1]])
        write_m3u(self.event("Widafe 2024"), "KIN.m3u", [self.lib[0]])
        plan = [{"op": "reference", "events": ["widafe"]}, {"op": "filter", "root": "reference"}]
        run = ask_plan.run_plan(plan, sources(self.lib, playlist_dir=self.playlists,
                                              picked_references=(picked,)))
        self.assertEqual(titles(run), ["Moon River"])

    def test_min_lists_keeps_the_titles_played_at_several_events(self):
        write_m3u(self.event("Widafe 2023"), "KIN.m3u", [self.lib[0], self.lib[2]])
        write_m3u(self.event("Widafe 2024"), "KIN.m3u", [self.lib[0], self.lib[3]])
        write_m3u(self.event("Widafe 2025"), "KIN.m3u", [self.lib[0], self.lib[3]])
        plan = [{"op": "reference", "events": ["widafe"]},
                {"op": "filter", "root": "reference", "min_lists": 2},
                {"op": "sort", "by": "lists"}]
        run = ask_plan.run_plan(plan, sources(self.lib, playlist_dir=self.playlists))
        self.assertEqual(titles(run), ["Moon River", "Rumba One"])
        self.assertEqual([it.lists for it in run.items], [3, 2])

    def test_a_playlist_line_the_library_does_not_know_is_kept_and_counted(self):
        stranger = entry("SW", "Unknown Waltz", folder="elsewhere")
        write_m3u(self.event("Widafe 2024"), "KIN.m3u", [self.lib[0], stranger])
        plan = [{"op": "reference", "events": ["widafe"]}, {"op": "filter", "root": "reference"}]
        run = ask_plan.run_plan(plan, sources(self.lib, playlist_dir=self.playlists))
        self.assertEqual(titles(run), ["Moon River", "Unknown Waltz"])
        self.assertIn("1 not in the library", run.lines[-1])

    def test_no_matching_event_asks_the_operator(self):
        self.event("Widafe 2024")
        run = ask_plan.run_plan([{"op": "reference", "events": ["bailando"]}],
                                sources(self.lib, playlist_dir=self.playlists))
        self.assertIn("bailando", run.question)

    def test_the_reference_root_without_a_reference_step_asks_the_operator(self):
        run = ask_plan.run_plan([{"op": "filter", "root": "reference"}], sources(self.lib))
        self.assertTrue(run.question)

    def test_starting_from_playlists_loads_the_repository_first(self):
        # Playlist lines are matched to the repository too, so it must be loaded.
        self.assertTrue(ask_plan.needs_repository([{"op": "filter", "root": "reference"}]))

    def test_filter_counts_months_back_from_today(self):
        run = ask_plan.run_plan([{"op": "filter", "dances": "JV", "added_since": "18 months"}],
                                sources(self.lib))
        self.assertEqual(titles(run), ["Jive One"])

    def test_filter_by_creation_time_and_release_year(self):
        lib = [entry("LW", "A", created="2026-02-01", year=1999),
               entry("LW", "B", created="2026-02-01", year=2023),
               entry("LW", "C", created="2001-02-01", year=2023)]
        run = ask_plan.run_plan([{"op": "filter", "created_since": "2026-01-01",
                                  "year": "2020-2024"}], sources(lib))
        self.assertEqual(titles(run), ["B"])

    def test_the_repository_root_reads_the_whole_repository(self):
        whole = self.lib + [entry("LW", "Elsewhere", folder="repo")]
        plan = [{"op": "filter", "root": "repository", "dances": ["LW"]}]
        self.assertTrue(ask_plan.needs_repository(plan))
        run = ask_plan.run_plan(plan, sources(self.lib, repository=whole))
        self.assertIn("Elsewhere", titles(run))

    def test_the_previous_root_keeps_the_ratings(self):
        previous = [ask_plan.AskItem(self.lib[0], rating=5, hint="lovely"),
                    ask_plan.AskItem(self.lib[2], rating=2)]
        run = ask_plan.run_plan([{"op": "filter", "root": "previous", "dances": ["LW"]}],
                                sources(self.lib, previous=previous))
        self.assertEqual([(it.entry.title, it.rating, it.hint) for it in run.items],
                         [("Moon River", 5, "lovely")])

    def test_a_second_filter_narrows_the_result(self):
        plan = [{"op": "filter", "dances": ["LW", "JV"]},
                {"op": "filter", "added_since": "2025-01-01"}]
        run = ask_plan.run_plan(plan, sources(self.lib))
        self.assertEqual(sorted(titles(run)), ["Jive One", "Moon River"])

    def test_reference_found_by_year_and_age_class(self):
        write_m3u(self.playlists, "Kinder_2024.m3u", [self.lib[2]])
        write_m3u(self.playlists, "Junioren_2025.m3u", [self.lib[3]])
        write_m3u(self.playlists, "Kinder_2025.m3u", [self.lib[4]])
        plan = [{"op": "filter", "dances": ["CC", "RB", "JV"]},
                {"op": "reference", "year": 2025, "age_class": "kinder", "use": "exclude"}]
        run = ask_plan.run_plan(plan, sources(self.lib, playlist_dir=self.playlists))
        self.assertEqual(sorted(titles(run)), ["Cha One", "Old Jive", "Rumba One"])

    def test_a_missing_reference_asks_the_operator(self):
        run = ask_plan.run_plan([{"op": "reference", "year": 2019, "age_class": "Kinder"}],
                                sources(self.lib, playlist_dir=self.playlists))
        self.assertIn("Reference", run.question)

    def test_the_picked_reference_file_is_used(self):
        picked = write_m3u(self.playlists, "my pick.m3u", [self.lib[0]])
        plan = [{"op": "filter", "dances": ["LW"]}, {"op": "reference", "file": "picked"},
                {"op": "compare", "keep": "in"}]
        run = ask_plan.run_plan(plan, sources(self.lib, picked_references=(picked,)))
        self.assertEqual(titles(run), ["Moon River"])

    def test_several_picked_files_are_one_reference_list(self):
        first = write_m3u(self.playlists, "a.m3u", [self.lib[0], self.lib[2]])
        second = write_m3u(self.playlists, "b.m3u", [self.lib[2], self.lib[3]])
        run = ask_plan.run_plan([{"op": "filter"}, {"op": "reference", "file": "picked"}],
                                sources(self.lib, picked_references=(first, second)))
        self.assertEqual([e.title for e in run.reference], ["Moon River", "Cha One", "Rumba One"])
        self.assertEqual(run.reference_name, "a.m3u, b.m3u")
        self.assertEqual([it.entry.title for it in run.items if it.last_year],
                         ["Moon River", "Cha One", "Rumba One"])

    def test_compare_keeps_what_is_not_on_the_reference(self):
        picked = write_m3u(self.playlists, "ref.m3u", [self.lib[0]])
        plan = [{"op": "filter", "dances": ["LW"]},
                {"op": "reference", "file": "picked", "use": "examples"},
                {"op": "compare", "keep": "not_in"}]
        run = ask_plan.run_plan(plan, sources(self.lib, picked_references=(picked,)))
        self.assertEqual(titles(run), ["Old Waltz"])

    def test_duplicates_marks_a_second_copy_of_one_song(self):
        lib = self.lib + [entry("LW", "Moon River", folder="copy", artist="Other")]
        run = ask_plan.run_plan([{"op": "filter", "dances": ["LW"]}, {"op": "duplicates"}],
                                sources(lib))
        twins = [it for it in run.items if it.twin]
        self.assertEqual(len(twins), 1)
        self.assertIn("Moon River", twins[0].twin)

    def test_duplicates_against_the_reference_can_leave_them_out(self):
        copy = entry("LW", "Moon River", folder="copy")
        picked = write_m3u(self.playlists, "ref.m3u", [copy])
        plan = [{"op": "filter", "dances": ["LW"]},
                {"op": "reference", "file": "picked", "use": "examples"},
                {"op": "duplicates", "exclude": True}]
        run = ask_plan.run_plan(plan, sources(self.lib, picked_references=(picked,)))
        self.assertEqual(titles(run), ["Old Waltz"])

    def test_an_unrated_title_hints_the_filter_values_it_matched(self):
        from planner.terms import dance_name
        run = ask_plan.run_plan([{"op": "filter", "dances": ["RB"], "added_since": "18 months"}],
                                sources(library()))
        self.assertEqual([ask_plan.match_hint(it) for it in run.items],
                         [f"{dance_name('RB')} · added 2025-06"])

    def test_the_previous_result_keeps_what_its_titles_matched(self):
        first = ask_plan.run_plan([{"op": "filter", "dances": ["JV"]}], sources(library()))
        run = ask_plan.run_plan([{"op": "filter", "root": "previous"}],
                                sources(library(), previous=first.items))
        self.assertEqual([ask_plan.match_hint(it) for it in run.items],
                         [ask_plan.match_hint(it) for it in first.items])
        self.assertTrue(all(ask_plan.match_hint(it) for it in run.items))

    def test_a_follow_up_does_not_pass_a_filter_echo_off_as_a_rating(self):
        run = ask_plan.run_plan([{"op": "filter", "dances": ["RB"]}], sources(library()))
        self.assertNotIn("rated", ask_ai.previous_text("rumbas", run).split("titles")[-1])

    def test_sort_and_limit(self):
        plan = [{"op": "filter", "dances": ["LW", "CC", "JV"]},
                {"op": "sort", "by": "title"}, {"op": "limit", "n": 2}]
        run = ask_plan.run_plan(plan, sources(self.lib))
        self.assertEqual(titles(run), ["Cha One", "Jive One"])

    def test_steps_after_rate_wait_for_the_ratings(self):
        plan = [{"op": "filter", "dances": ["LW"]}, {"op": "rate", "criteria": "x"},
                {"op": "limit", "n": 1}]
        run = ask_plan.run_plan(plan, sources(self.lib))
        self.assertEqual(len(run.items), 2)
        run.items[1].rating = 5
        ask_plan.finish_plan(run, sources(self.lib))
        self.assertEqual(titles(run), ["Old Waltz"])

    def test_the_plan_lines_follow_the_language(self):
        from planner import i18n
        self.addCleanup(i18n.set_active)
        i18n.set_active("de")
        plan = [{"op": "filter", "dances": ["LW"], "added_since": "2026-01-01"},
                {"op": "sort", "by": "title"}]
        run = ask_plan.run_plan(plan, sources(self.lib))
        self.assertEqual(run.lines, ["Favoriten · LW · hinzugefügt seit 2026-01-01 → 1 Titel",
                                     "sortiert nach title"])

    def test_skipping_the_rating_still_runs_the_steps_after_it(self):
        plan = [{"op": "filter", "dances": ["LW"]}, {"op": "rate", "criteria": "x"},
                {"op": "limit", "n": 1}]
        run = ask_plan.run_plan(plan, sources(self.lib))
        ask_plan.skip_rating(run, sources(self.lib))
        self.assertEqual(titles(run), ["Moon River"])
        self.assertEqual(run.lines[-2:], ["not rated", "first 1"])
        self.assertIsNone(run.rate)

    def test_a_step_after_the_rating_that_cannot_run_asks_too(self):
        """Review 2026-12-24 DP6: it was left out without a word."""
        plan = [{"op": "filter", "dances": ["LW"]}, {"op": "rate", "criteria": "x"},
                {"op": "filter", "added_since": "lately"}, {"op": "limit", "n": 1}]
        for finish in (ask_plan.skip_rating, ask_plan.finish_plan):
            with self.subTest(finish.__name__):
                run = ask_plan.run_plan(plan, sources(self.lib))
                before = len(run.items)
                finish(run, sources(self.lib))
                self.assertIn("lately", run.question)
                self.assertEqual(len(run.items), before)     # the limit waits for the answer
                self.assertIsNone(run.rate)

    def test_an_unknown_title_ranks_below_every_rated_one(self):
        items = [ask_plan.AskItem(self.lib[0], rating=4, unknown=True),
                 ask_plan.AskItem(self.lib[1], rating=1)]
        run = ask_plan.AskRun(items=items)
        ask_plan.finish_plan(run, sources(self.lib))
        self.assertEqual(titles(run), ["Old Waltz", "Moon River"])

    def test_parse_plan_drops_unknown_operations(self):
        got = llm_reply.parse_plan('```json\n{"plan": [{"op": "rm -rf"}, '
                                   '{"op": "limit", "n": 3}], "notes": "ok"}\n```')
        self.assertEqual(got, {"plan": [{"op": "limit", "n": 3}], "notes": "ok"})

    def test_a_question_back_wins_over_a_plan(self):
        got = llm_reply.parse_plan('{"plan": [{"op": "limit", "n": 3}]} '
                                   '{"clarify": "Which year?"}')
        self.assertEqual(got, {"clarify": "Which year?"})

    def test_a_frame_that_reaches_back_past_1970_takes_everything(self):
        """Review 2026-12-22 PG5: Windows has no unix time for it, and the run
        ended with "[Errno 22] Invalid argument"."""
        for frame in ("1970-01-01", "1970-01-02", "1960-01-01", "100 years", "9999 weeks"):
            with self.subTest(frame):
                self.assertEqual(llm_catalog.since_cutoff(frame, NOW), 0.0)

    def test_a_frame_no_clock_can_hold_is_unreadable(self):
        # Only Windows refuses the last day of 9999.
        last_day = ("9999-12-31",) if os.name == "nt" else ()
        for frame in (*last_day, "9999 years"):
            with self.subTest(frame), self.assertRaises(ValueError):
                llm_catalog.since_cutoff(frame, NOW)

    # ===== Coverage and null checks =====
    def test_an_answer_without_a_plan_raises(self):
        with self.assertRaises(RuntimeError):
            llm_reply.parse_plan("I would look for waltzes.")

    def test_run_queries_drops_a_query_with_an_unreadable_frame(self):
        got = llm_catalog.run_queries([{"added_since": "soon"}], self.lib, now=NOW)
        self.assertEqual(got, [])

    def test_since_cutoff_clamps_the_day_to_the_month(self):
        got = llm_catalog.since_cutoff("1 month", datetime(2026, 3, 31).timestamp())
        self.assertEqual(datetime.fromtimestamp(got).date().isoformat(), "2026-02-28")


if __name__ == "__main__":
    unittest.main(verbosity=2)
