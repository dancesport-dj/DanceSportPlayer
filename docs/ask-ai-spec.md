# ✨ Ask AI: free questions about the music library

Agreed with Marcel on 2026-11-29 (grilling session). Branch `feature/ask-ai`.

## Goal

In planning mode, a `✨ Ask AI…` button next to `🤖 AI Playlist…` opens a dialog where the
operator types a free request about the music, for example:

> Find all music newly added to my favorites for LW, CC, RB, JV that suits kids, show it
> with pre-hear buttons and a hint how suitable it is, sorted by suitability. Mark what was
> on last year's Kinder playlist.

The code is generic for this family of questions: search the library, compare against a
list, check for duplicates, let the AI rate titles, show the result and put a choice into a
playlist.

## Decisions

1. **Where:** planning mode only (app mode "planner" and "both"), button `✨ Ask AI…` beside
   `🤖 AI Playlist…` in `gui/config_panel.py`, disabled until the library has loaded, like
   its neighbour. Non-modal dialog.
2. **How the AI works: a toolbox, not code.** The AI answers with a JSON plan built from a
   fixed set of operations; the app runs the plan locally. It extends the existing
   search-turn contract (`SEARCH_CONTRACT`, `llm_catalog.run_queries`) rather than native
   tool calling, so both backends (`claude -p` and the OpenAI-compatible host) keep working.
   The AI never writes code, and Ask AI never writes to the DB or to tags (read only).
3. **Operations (v1):**
   - `filter`: root (favorites = `library_dir`, or the whole repository = `global_dir`),
     dances, added since, created since, release year, tempo, energy, tags, used/unused,
     text. A whole-repository request loads it through the existing `_ensure_global_lib`
     (from cache, a scan only when there is none), the way 🌐 whole library does.
   - `reference`: an M3U from `playlist_dir`, found by year and age class, or one or more
     files the operator picks (📂 Reference… button), read as one list. The plan prompt
     names the picked files (names only).
   - `compare`: in / not in the reference.
   - `duplicates`: audio-fingerprint and title twins, within the result and against the
     reference (reuse `checks.pair_dups` / `deck_dedup_index`).
   - `rate`: the AI scores each title 1-5 with a one-line hint.
   - `sort`, `limit`.
4. **Time frames:** the **"Added" column is the main selector**: `MusicEntry.added`
   (`files.first_seen`, falling back to the file's creation time, `library.py:574`). The
   file's creation time (`MusicEntry.created`) and the release year from the tag (only the
   year is stored; a whole year counts) are the other bases, chosen by the wording. The
   operator can give a frame like "18 months". **When the request leaves the frame or the
   basis unclear, the AI asks back** (a `clarify` reply in the contract) instead of guessing.
5. **Suitability** comes from the model's own knowledge of the song plus the measured data
   and tags sent in the catalog row. A song the model does not know gets "unknown" and is
   ranked low with that hint, never "suitable" by default. No lyrics download in v1.
6. **Rating budget:** the local filter runs at once; before rating, the dialog shows the
   count ("84 titles, rate them?") and Enter confirms. At most 200 titles per run, rated in
   batches of 50. More matches: say so and suggest narrowing, never cut silently.
7. **Reference M3U:** used to exclude, to mark ("last year" column) or as examples of what
   fits ("suitable like these"), by the wording. Default when the wording does not say:
   mark.
8. **Result dialog**, top to bottom: request field with the last 20 questions in a
   dropdown; the plan as readable lines ("Favorites · LW CC RB JV · added since 2025-05-29
   → 84 titles; reference Kinder_2025.m3u → 12 marked; AI rated"); the result table with
   the library's columns (▶ pre-hear, dance, artist, title, BPM, length, popularity, class,
   added) plus AI hint, "last year" and checkbox, sorted by rating, sortable by header,
   Space plays the selected row, an All / Standard / Latin filter. An unrated title's hint
   is what it matched ("Rumba · added 2025-06"); the column hides when no row has one. A
   follow-up field that keeps the previous result as context; the AI conversation in a
   fold-out area of the same dialog. **Actions:** add the checked titles to a target the
   operator picks each time (wishlist, the active deck, a new flat list), save as M3U,
   copy as text.
9. **House rules:** an optional saved "My rules" text (settings, empty at first), editable
   in the dialog, appended to every Ask AI request.
10. **Backend and data:** same backend order and model/login choice as the AI playlist
    (`llm._ask`). Only catalog rows go out (dance, tempo, sound, popularity, year, artist –
    title), never file paths.
11. **i18n and manual:** UI strings through `i18n.t` with the project's languages; a section
    in docs/manual-planner (English; the planner manual has no German version) with a
    screenshot as the branch's last commit.

## Reuse map (existing code to build on)

- Button and dialog wiring: `gui/config_panel.py:412-422` (🤖 AI Playlist), `gui/window/main_build.py:48`, `gui/window/main_ai.py`.
- Worker: copy `AiPlaylistWorker` (`gui/workers.py:415`): QThread, signals done/error/step/cancelled, cancel check.
- LLM call: `planner/generate/llm.py` `_ask` (backend order, retries), `llm_reply.parse_queries`/`parse_reply` (lenient JSON).
- Catalog rows and queries: `planner/generate/llm_catalog.py` (`_row` :205, `SEARCH_CONTRACT` :369, `run_queries` :525).
- Library data: `MusicEntry` (`planner/models.py:635`): added, created, year, dance, bpm, tags, popularity.
- M3U: `planner/playlist/m3u_import.read_m3u_tracks`, `planner/music/playlist_index.playlist_year`, `lib.playlist_year`.
- Duplicates: `planner/playlist/checks.py` (`pair_dups`, `recording_matches`), `gui/window/main_dupes.py` (`deck_dedup_index`, `_exact_key`).
- Pre-hear: the dialog takes `play_cb`; ▶/■ per row and stop on close as in `SimilarTracksDialog._stop_own_preview` (`gui/dialogs/similar_dialog.py:800`).
- Into a list: `table._entries_for_paths`, `append_entry`, `load_theme` + `become_player_list` (as `_on_ai_playlist_done`, `main_ai.py:302-309`).
- Transcript bubbles: `gui/dialogs/ai_transcript.py`.

## Tests that must exist

- Plan execution on a fake library: each operation, and the example request end to end.
- The built prompt contains no file path.
- An unclear time frame yields a `clarify` question, not a guessed window.
- Rating: batches of 50, the 200 cap with its message, "unknown" ranked low.
- Dialog: ▶ pre-hear calls `play_cb` and stops on close; each add target receives the checked titles.
- Dialog: no cell widget per row; 400 and 5000 rows fill within a bound; header sort, Space and the
  Standard / Latin filter; several reference files reach the prompt and mark their titles.
- No test calls a real LLM: mock at the `llm._ask` seam.
