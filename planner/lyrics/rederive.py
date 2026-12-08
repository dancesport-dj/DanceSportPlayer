"""📝 The stored transcripts derived again when the word lists or the rules
changed (planner.lyrics.text_checks.RULES_STAMP).

The flags are derived once, when a track is transcribed, and stored; without
this pass a list edit changed the marks in the lyrics dialog, which checks
live, but not the kid filter, the Kids column or the generators. Only the
stored text is read, so a transcript merged from another machine, with no
file here, is derived again too. 6258 transcripts take about 30 s, so the
window runs it off the UI thread (gui.workers.LyricsRederiveWorker).
"""
import logging
from collections.abc import Callable

from planner.lyrics import store
from planner.lyrics import text_checks as tc

log = logging.getLogger("dancesport.lyrics")


def rederive_stale(cancelled: Callable[[], bool] = lambda: False) -> int:
    """Derive every stale transcript again and store it; how many were. A
    cancel stops between two transcripts and keeps the ones done."""
    fresh = {}
    titles = store.file_titles()
    for fp, text, derived in store.derivable():
        if cancelled():
            break
        new = tc.rederived(derived, text, titles.get(fp, ()))
        if new is not None:
            fresh[fp] = new
    if fresh:
        store.put_derived(fresh)
        log.info("📝 Lyrics: derived again under changed word lists\n"
                 "transcripts: %s", len(fresh))
    return len(fresh)
