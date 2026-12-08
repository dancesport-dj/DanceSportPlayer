"""📝 The lyrics as Ask AI reads them: per library entry, without Qt.

The window hands in how a path becomes its content fingerprint (the cache's
recorded one, no disk read); everything else comes from planner.lyrics.store,
read once per run. A language detected below the threshold carries no flags
(text_checks.derive left them out), and its language is not given either.
"""
from collections.abc import Callable
from pathlib import Path

from planner.lyrics import ai_check, store, verdict
from planner.lyrics.themes import THEME_MIN_HITS

# Why a title is a maybe for kids (LyricsLookup.maybe_why).
MAYBE_WORDS = verdict.MAYBE_WORDS
AI_CLEARED = verdict.AI_CLEARED


class LyricsLookup:

    def __init__(self, fp_of: Callable[[Path], str | None]):
        self.fp_of = fp_of
        self._derived: dict[str, tuple[dict, str]] | None = None
        self._overrides: dict[str, bool] = {}
        self._ai: dict[str, tuple[str, dict]] = {}

    def _all(self) -> dict[str, tuple[dict, str]]:
        if self._derived is None:
            self._derived = store.kid_rows()
            self._overrides = store.kid_overrides()
            self._ai = store.ai_all()
        return self._derived

    def _of(self, entry) -> tuple[str | None, dict | None]:
        fp = self.fp_of(entry.path)
        found = self._all().get(fp) if fp else None
        return fp, (found[0] if found else None)

    def kid_verdict(self, entry) -> str | None:
        """The Kids column's verdict: FINE, MAYBE, UNSUITABLE, or None when
        nothing is known (not analysed, or the transcriber failed)."""
        fp = self.fp_of(entry.path)
        if not fp:
            return None
        derived, status = self._all().get(fp) or (None, None)
        model, answers = self._ai.get(fp, ("", {}))
        return verdict.kid_verdict(derived, status, self._overrides.get(fp),
                                   answers if model == ai_check.MODEL else None)

    def known(self, entry) -> bool:
        """Analysed, or flagged by hand."""
        fp, derived = self._of(entry)
        return derived is not None or (fp in self._overrides)

    def kid_unsuitable(self, entry) -> bool | None:
        """True known not for kids, False cleared by hand, None otherwise."""
        fp = self.fp_of(entry.path)
        self._all()   # loads the overrides too
        if fp in self._overrides:
            return self._overrides[fp]
        return True if self.kid_verdict(entry) == verdict.UNSUITABLE else None

    def kid_maybe(self, entry) -> bool:
        """A maybe for kids (planner.lyrics.verdict) that nothing settles."""
        return self.kid_verdict(entry) == verdict.MAYBE

    def maybe_why(self, entry) -> str | None:
        """Why a maybe is one, where the AI's own reasons do not say it:
        MAYBE_WORDS a "maybe" word was heard (a mild or sexual one), AI_CLEARED a swear word
        was heard but the AI check reads the song as fine."""
        if not self.kid_maybe(entry):
            return None
        _fp, derived = self._of(entry)
        why = verdict.maybe_reason(derived)
        return None if why == verdict.AI_ONLY else why

    def ai_reasons(self, entry) -> list[str]:
        """Why the AI check marked the track not for kids ("profanity",
        "sexual", ...); empty when it did not, or the DJ's own flag decides."""
        fp, _derived = self._of(entry)
        if fp is None or fp in self._overrides:
            return []
        model, answers = self._ai.get(fp, ("", {}))
        return ai_check.reasons(answers) if model == ai_check.MODEL else []

    def themes(self, entry) -> list[str]:
        _fp, derived = self._of(entry)
        counts = (derived or {}).get("themes") or {}
        return sorted(t for t, n in counts.items() if n >= THEME_MIN_HITS)

    def language(self, entry) -> str | None:
        _fp, derived = self._of(entry)
        if not derived or derived.get("lang_uncertain"):
            return None
        return derived.get("lang")

    def singing(self, words: str) -> set[str]:
        """The fingerprints whose lyrics sing `words`."""
        return store.search(words)

    def flags(self, entry) -> str:
        """One short line for the rate prompt: "not for kids · christmas · de".
        Empty when nothing is known."""
        parts = []
        kid = self.kid_unsuitable(entry)
        if kid is True:
            parts.append("not for kids")
        elif kid is False:
            parts.append("fine for kids (DJ)")
        elif self.maybe_why(entry) == MAYBE_WORDS:
            parts.append("maybe not for kids (a mild or sexual word)")
        elif self.maybe_why(entry) == AI_CLEARED:
            parts.append("maybe not for kids (a swear word heard, the AI check disagrees)")
        reasons = self.ai_reasons(entry)
        if reasons:
            parts.append(f"AI: not for kids ({', '.join(reasons)})")
        parts += self.themes(entry)
        lang = self.language(entry)
        if lang:
            parts.append(f"sung in {lang}")
        return " · ".join(parts)
