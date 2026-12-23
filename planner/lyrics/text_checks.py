"""📝 What a transcript says about a track: swear words, themes, whether it is
instrumental after all, and whether the transcriber ran into a loop.

Pure text work, no model and no database: planner.lyrics.analysis feeds it
the transcriber's segments and stores what comes out.

Measured in the lyrics spike (2026-11-30), and why the rules are as they are:
- Whisper masks or mishears swear words ("shush, shush" for a bitch), so a
  hit count under-reports. The kid flag therefore only ever says "known not
  suitable", never "suitable".
- An instrumental comes out as "Music" × 19 or "." × 21, so few distinct
  words or only filler lines mean instrumental, whatever no_speech_prob says.
- fw small looped on Stille Nacht for 312 s; a line repeated more than 10
  times running, or one segment repeating itself, stops the track.

Checked on 32 tracks of the library (2026-11-30): an unsure language guess
threw away real English swearing, and Whisper wrote Russian subtitle credits
over instrumentals; the rules below answer both.
"""
import hashlib
import json
import re
import zlib
from pathlib import Path

from planner.lyrics.themes import THEME_MIN_HITS, THEMES
from planner.music.parsing import title_marks_instrumental

LANGUAGES = ("en", "de", "es", "ru")


# The language the transcriber detected must be at least this sure, or only
# the English swear words are looked for (Stille Nacht was "detected" as
# Javanese, Danza Kuduro as Russian).
LANG_MIN_PROB = 0.5


# Fewer distinct words than this is an instrumental.
INSTRUMENTAL_MAX_WORDS = 8


# The loop guard: a segment whose own text compresses this well repeats itself
# ("san yorita sex" x 40 is 17). Whisper's own compression ratio covers its
# whole 30 s window, so a chorus sung in it passed 2.4 and cut real songs short.
LOOP_COMPRESSION_MAX = 6.0
LOOP_MIN_CHARS = 100


# ...and so is one line repeated more often than this in a row. In a row, not
# in all: Bad Habits sings its chorus line 9 times over the track, never 4
# times running, and both loops of the spike ran 12 and 18 times running.
LOOP_LINE_MAX = 10


WORDLISTS = Path(__file__).parent / "wordlists"


WORD = re.compile(r"[\w'’]+")


# A swear word the transcriber masked: letters, then asterisks, inside the
# word or at its end ("f***", "a***ole", "sh*t", "б***"). A line of bullets
# ("*", "***") has no letter before them and is no hit.
MASKED = re.compile(r"(?<![\w*])[^\W\d_]+\*+[^\W\d_]*(?![\w*])")


# A sound Whisper wraps in asterisks ("*Ouoh oh oh oh oh*"), dropped before
# MASKED looks: its closing asterisk made "oh*" a masked word.
SOUND_SPAN = re.compile(r"(?<![\w*])\*[^*\n]+\*(?![\w*])")


# English list words that are ordinary words in other languages: "negro" is
# the colour black in Spanish. They count only in lyrics surely sung in English.
ONLY_IN_ENGLISH = frozenset({"negro"})


# What Whisper writes over music without a voice.
FILLER_LINES = {"", "music", "[music]", "(music)", "♪", "♪♪", "thank you", "thanks for watching",
                "musik", "música", "музыка", "...", "."}


# ...and the subtitle credits and captions it learned from films: the Sicily
# tango came out as "ДИНАМИЧНАЯ МУЗЫКА", a remix as "Редактор субтитров ...",
# two anthems as "Don't forget to subscribe ... hit the bell" and "BF-WATCH TV".
SUBTITLE_PHRASES = re.compile(
    r"редактор субтитров|корректор|субтитры|продолжение следует"
    r"|(динамичная|спокойная|весёлая|веселая|напряж[её]нная|музыкальная) (музыка|заставка)"
    r"|untertitel|amara\.org|subtitles by|thank you for watching|sous-titr"
    r"|forget to subscribe|hit the bell|bf-watch", re.IGNORECASE)


KARAOKE_NAME = re.compile(r"karaoke", re.IGNORECASE)


EXPLICIT_NAME = re.compile(r"\bexplicit\b", re.IGNORECASE)


# Words in a folder or file name that name the language of the songs in it.
LANGUAGE_WORDS = {
    "en": ("english", "englisch"),
    "de": ("german", "deutsch", "schlager"),
    "es": ("spanish", "spanisch", "español", "espanol"),
    "ru": ("russian", "russisch", "русск"),
}


# ID3 TLAN codes (ISO 639-2) and their two-letter form.
TLAN_CODES = {"eng": "en", "en": "en", "deu": "de", "ger": "de", "de": "de",
              "spa": "es", "es": "es", "rus": "ru", "ru": "ru"}


def _read_list(name: str, folder: Path = WORDLISTS) -> list[str]:
    lines = (folder / name).read_text(encoding="utf-8").splitlines()
    return [w.strip().casefold() for w in lines if w.strip() and not w.startswith("#")]


def _ignored() -> set[tuple[str, str]]:
    pairs = (line.split(":", 1) for line in _read_list("ignored.txt"))
    return {(pair[0], pair[1]) for pair in pairs if len(pair) == 2}


class Terms:
    """One language's words to look for: whole words, prefixes (written with a
    trailing *) and phrases."""

    def __init__(self, entries):
        self.words, self.prefixes, self.phrases = set(), [], []
        for entry in entries:
            if " " in entry or "-" in entry:
                # A phrase may end in a prefix too: "дед мороз*" is Дед Мороза.
                tail = "" if entry.endswith("*") else r"(?!\w)"
                self.phrases.append(re.compile(r"(?<!\w)" + re.escape(entry.rstrip("*")) + tail))
            elif entry.endswith("*"):
                self.prefixes.append(entry[:-1])
            else:
                self.words.add(entry)

    def _listed(self, token: str) -> bool:
        """The word or its plural: "asses" is ass, "shits" is shit."""
        return (token in self.words
                or (token.endswith("s") and (token[:-1] in self.words
                                             or (token.endswith("es") and token[:-2] in self.words))))

    def hits(self, tokens: list[str], low: str) -> list[str]:
        found = [t for t in tokens if self._listed(t)]
        found += [t for t in tokens if not self._listed(t)
                  and any(t.startswith(p) for p in self.prefixes)]
        for phrase in self.phrases:
            found += phrase.findall(low)
        return found


def _ru_stem(word: str) -> str:
    """A Russian list word without its ending, so its inflected forms hit; a
    stem shorter than four letters would hit unrelated words, so it stays whole."""
    stem = word.rstrip("аеёиоуыэюяьйъ")
    return stem + "*" if len(stem) >= 4 else word


def _profanity_terms() -> dict[str, Terms]:
    ignored = _ignored()
    out = {}
    for lang in LANGUAGES:
        entries = [w for w in _read_list(f"{lang}.txt") if (lang, w) not in ignored]
        if lang == "ru":
            # The Latin transliterations never turn up in Cyrillic lyrics.
            cyrillic = [w for w in entries if re.search("[а-яё]", w)]
            entries = [w if " " in w else _ru_stem(w) for w in cyrillic] + _read_list("ru_extra.txt")
        out[lang] = Terms(entries)
    return out


PROFANITY = _profanity_terms()


def _maybe_terms() -> dict[str, Terms]:
    by_lang: dict[str, list[str]] = {}
    for line in _read_list("maybe.txt"):
        lang, word = line.split(":", 1)
        by_lang.setdefault(lang, []).append(word)
    return {lang: Terms(words) for lang, words in by_lang.items()}


# The "maybe" words (sex, mild swear words): a flag of their own, not the kid flag.
MAYBE = _maybe_terms()


THEME_TERMS = {theme: {lang: Terms(words) for lang, words in by_lang.items()}
               for theme, by_lang in THEMES.items()}


# Bump when a rule in this module changes what derive finds (a pattern, the
# instrumental or loop rules); a list, a theme or ONLY_IN_ENGLISH changes the
# stamp by itself.
RULES_VERSION = 3


def rules_stamp(folder: Path) -> str:
    """A short hash of what derive reads: the word lists in `folder` as
    parsed, so a CRLF and an LF checkout agree, the themes, ONLY_IN_ENGLISH
    and RULES_VERSION. A stored transcript with another stamp is stale."""
    lists = {p.name: _read_list(p.name, folder) for p in sorted(folder.glob("*.txt"))}
    blob = json.dumps([RULES_VERSION, lists, THEMES, sorted(ONLY_IN_ENGLISH)],
                      sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


RULES_STAMP = rules_stamp(WORDLISTS)


def _tokens(text: str) -> tuple[list[str], str]:
    low = text.casefold()
    return WORD.findall(low), low


def _hits(lists: dict[str, Terms], text: str, lang: str) -> list[str]:
    """The words of `lists` in `text`: its own language's list plus the
    English one, which dance tracks mix in. Mixed in, the English list leaves
    out ONLY_IN_ENGLISH."""
    tokens, low = _tokens(text)
    found = []
    for list_lang in dict.fromkeys((lang, "en")):
        if list_lang in lists:
            found += lists[list_lang].hits(tokens, low)
    if lang != "en":
        found = [w for w in found if w not in ONLY_IN_ENGLISH]
    return found


def profanity_hits(text: str, lang: str) -> list[str]:
    """The listed swear words in `text`."""
    return _hits(PROFANITY, text, lang)


def maybe_hits(text: str, lang: str) -> list[str]:
    """The "maybe" words in `text`."""
    return _hits(MAYBE, text, lang)


def masked_hits(text: str) -> list[str]:
    """The masked swear words in `text`, in any language."""
    return MASKED.findall(SOUND_SPAN.sub(" ", text))


def theme_counts(text: str, lang: str) -> dict[str, int]:
    """Keyword hits per theme, in the track's own language only: the English
    "die" is the German article, and it made Atemlos a violent song. Themes
    without a hit are left out."""
    tokens, low = _tokens(text)
    counts = {}
    for theme, by_lang in THEME_TERMS.items():
        n = len(by_lang[lang].hits(tokens, low)) if lang in by_lang else 0
        if n:
            counts[theme] = n
    return counts


def themes_present(counts: dict[str, int]) -> list[str]:
    return sorted(t for t, n in counts.items() if n >= THEME_MIN_HITS)


def instrumental_by_name(name: str) -> bool:
    """Before transcribing: the title or path says it has no singing."""
    return title_marks_instrumental(name) or bool(KARAOKE_NAME.search(name))


def explicit_by_name(name: str) -> bool:
    """The title or path marks the explicit version."""
    return bool(EXPLICIT_NAME.search(name))


def instrumental_by_text(lines: list[str]) -> bool:
    """After transcribing: fewer than INSTRUMENTAL_MAX_WORDS distinct words,
    or nothing but filler lines."""
    words = {w for line in lines for w in WORD.findall(line.casefold())}
    if len(words) < INSTRUMENTAL_MAX_WORDS:
        return True
    return only_filler(lines)


def only_filler(lines: list[str]) -> bool:
    return all(_filler(line) for line in lines)


def _filler(line: str) -> bool:
    return (line.strip().casefold().strip(" .!,") in FILLER_LINES or not WORD.search(line)
            or bool(SUBTITLE_PHRASES.search(line)))


class LoopGuard:
    """Watches the segments as they come and says when the transcriber is
    looping: one too repetitive segment, or one line repeated too often in a
    row. Filler ("Music" over an instrumental) is no loop: it is how an
    instrumental reads, and instrumental_by_text says so."""

    def __init__(self):
        self.last = None
        self.run = 0

    def looping(self, text: str) -> bool:
        if _repeats_itself(text):
            return True
        if _filler(text):
            return False
        line = text.strip().casefold()
        self.run = self.run + 1 if line == self.last else 1
        self.last = line
        return self.run > LOOP_LINE_MAX


def _repeats_itself(text: str) -> bool:
    raw = text.strip().encode("utf-8")
    return len(raw) >= LOOP_MIN_CHARS and len(raw) / len(zlib.compress(raw)) > LOOP_COMPRESSION_MAX


def language_from_name(name: str) -> str | None:
    """The language a folder or file name gives, like "(russian)"."""
    low = name.casefold()
    for lang, words in LANGUAGE_WORDS.items():
        if any(re.search(r"(?<![^\W\d_])" + re.escape(w), low) for w in words):
            return lang
    return None


def language_from_tag(tlan: str | None) -> str | None:
    """The language an ID3 TLAN frame gives (its first code)."""
    first = re.split(r"[/,; ]", (tlan or "").strip().casefold())[0]
    return TLAN_CODES.get(first)


def lists_language(lang: str | None, uncertain: bool) -> str:
    """The language whose word lists a transcript is checked against: its own
    when it has lists and was not a guess below LANG_MIN_PROB, else "" (only
    the English list, mixed in as in every language)."""
    return lang if lang in LANGUAGES and not uncertain else ""


def derive(lines: list[str], lang: str | None, lang_prob: float | None, *, name: str,
           title: str = "") -> dict:
    """The derived data of one transcript. `lang_prob` is None when the app
    gave the language, so it was not guessed. A language detected below
    LANG_MIN_PROB, or one with no lists, gets no themes and only the English
    swear words: rap verses are English, and the guess is often unsure of them
    (Blurred Lines 39 %, Yeah 3x "Korean" from one word). `title` is the
    file's name without its folders, read against the same lists."""
    return _derive(lines, lang, lang_prob, explicit_by_name(name), title)


def derive_skipped(name: str, title: str) -> dict:
    """The derived data of a title skipped by its name (an instrumental or a
    karaoke): no transcript, only what its name says."""
    out = {"lang": None, "lang_prob": None, "lang_uncertain": False, "instrumental": True,
           "rules": RULES_STAMP, "explicit_name": explicit_by_name(name),
           **title_flags(title, None, False)}
    return {**out, **_flags_from_name(out)}


def title_flags(title: str, lang: str | None, uncertain: bool) -> dict:
    """The title read against the lyrics' lists, counted apart from them: the
    lyrics' counts say what was heard, and Jev may clear a misheard word,
    never one the title prints (Marcel 2026-12-06: "if kids valid read the
    music title too, so naked could be flagged")."""
    text = title.replace("_", " ")      # "Naked_cut" is two words
    list_lang = lists_language(lang, uncertain)
    return {"title": title,
            "title_swear": len(profanity_hits(text, list_lang) + masked_hits(text)),
            "title_maybe": len(maybe_hits(text, list_lang))}


# Counts a re-derive takes from the text alone, never from the old row.
TEXT_COUNTS = ("profanity", "masked", "maybe", "themes")


def rederived(derived: dict, text: str, titles=()) -> dict | None:
    """A stored transcript's derived data under today's lists and rules, or
    None when it was derived under them already. The file name is not stored:
    a row from before `explicit_name` was recorded and flagged without a word
    was flagged for its name (checked on Marcel's library 2026-12-01: the
    3 such rows all have "Explicit" in it). `titles` are the names of the
    files this database knows for the transcript; without one, the title it
    recorded is read again (a row merged from another machine)."""
    if derived.get("rules") == RULES_STAMP:
        return None
    explicit = derived.get("explicit_name")
    if explicit is None:
        explicit = (bool(derived.get("kid_unsuitable"))
                    and not derived.get("profanity") and not derived.get("masked"))
    title = " / ".join(dict.fromkeys(titles)) if titles else derived.get("title", "")
    lines = text.split("\n") if text else []
    # _derive leaves out what the text no longer has (an instrumental counts
    # no words, an uncertain language no themes): the old counts must go too.
    kept = {k: v for k, v in derived.items() if k not in TEXT_COUNTS}
    return {**kept, **_derive(lines, derived.get("lang"), derived.get("lang_prob"),
                              explicit, title)}


def _flags_from_name(out: dict) -> dict:
    """The kid flags of a title nobody sang: only its name can set them."""
    return {"kid_unsuitable": True if out["explicit_name"] or out["title_swear"] else None,
            "kid_maybe": True if out["title_maybe"] else None}


def _derive(lines: list[str], lang: str | None, lang_prob: float | None,
            explicit_name: bool, title: str) -> dict:
    text = "\n".join(lines)
    uncertain = lang_prob is not None and lang_prob < LANG_MIN_PROB
    listed = lang in LANGUAGES and not uncertain
    # Few words in a misheard language say nothing about singing (the explicit
    # samba, "detected" as Russian, came out as four words); only filler does.
    instrumental = ((True if only_filler(lines) else None) if uncertain
                    else instrumental_by_text(lines))
    out = {"lang": lang, "lang_prob": lang_prob, "lang_uncertain": uncertain,
           "instrumental": instrumental, "words": len(set(WORD.findall(text.casefold()))),
           "rules": RULES_STAMP, "explicit_name": explicit_name,
           **title_flags(title, lang, uncertain)}
    named = _flags_from_name(out)
    if instrumental:
        out.update(named)
        return out
    list_lang = lists_language(lang, uncertain)
    swear = profanity_hits(text, list_lang)
    masked = masked_hits(text)
    maybe = maybe_hits(text, list_lang)
    out.update(profanity=len(swear), masked=len(masked), maybe=len(maybe),
               kid_unsuitable=True if (swear or masked or named["kid_unsuitable"]) else None,
               kid_maybe=True if (maybe or named["kid_maybe"]) else None)
    if listed and lang is not None:
        out["themes"] = theme_counts(text, lang)
    return out
