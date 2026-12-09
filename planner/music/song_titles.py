"""Song titles: how a title is cleaned for display and how a file name
or tag title becomes the keys that say two files are the same song
(stem, title, use and version keys).

Split off planner.music.parsing.
"""
import re
import unicodedata

from planner.music.parsing import DANCE_CODE_RE, DANCE_NAME_RE
from planner.music.path_text import file_stem


def _norm(p: str) -> str:
    return p.lower().replace('\\', '/')


def stem_key(name: str) -> str:
    """Match key for playlist co-occurrence: the bare filename (no folder, no
    extension), lower-cased. Matching by filename rather than full path means a
    track still matches even if the M3U points at a different drive/folder than
    the current library — giving 'likely' matches instead of exact-path-only.
    """
    return file_stem(name).lower().strip()


# The dance codes the title keys strip: all of parsing's. SW, WA and WV joined
# on 2026-12-04 (Marcel: they are dance codes); the playlist index cache, which
# stores these keys, was bumped to v7 for it (scan_caches.PlaylistIndexCache).
DANCE_CODES_RE = DANCE_CODE_RE.lower()


# Dance code glued directly to a BPM number, e.g. 'WW58', 'LW29', 'QS50'
# (the space-separated 'LW 29' form is handled by _clean_title).
DANCE_BPM_PREFIX = re.compile(
    rf'^(?:{DANCE_CODES_RE})\d{{1,3}}[\s_\-]*',
    re.IGNORECASE)


def title_key(name: str) -> str:
    """Match key derived from a filename's *title* (dance codes, BPM markers and
    punctuation stripped, alphanumeric-normalised). Lets a renamed file match an
    old playlist entry whose filename approximated the song title. Returns '' if
    nothing meaningful remains (callers must ignore empty keys)."""
    return title_key_of_stem(file_stem(name))


def title_key_of_stem(stem: str) -> str:
    """`title_key` of an already-split file name (no folder, no extension)."""
    stem = DANCE_BPM_PREFIX.sub('', stem)
    key = norm_title(clean_title(stem))
    return key if len(key) >= 3 else ''


# Decorations that mark the SAME song re-encoded for a different DJ / tempo and so
# should NOT make two copies look like different titles:
#   • a trailing "DJ <whatever>" tag                         → 'Upside Down DJ Ice'
#   • a parenthetical/bracket dance(+bpm) code               → 'Upside Down (JI43)'
#   • a glued dance+bpm token anywhere                       → 'Upside Down JI43'
#   (codes: DANCE_CODES_RE above)


DJ_TAG = re.compile(r'(?<=\S)\s+\bdj\b.*$', re.IGNORECASE)


# A word of three letters or more — what a title has and a 'S50' / '1-01SB' prefix hasn't.
TITLE_WORD = re.compile(r'[^\W\d_]{3,}')


PAREN_CODE = re.compile(
    rf'[\(\[]\s*(?:{DANCE_CODES_RE})\s*\d{{0,3}}\s*[\)\]]', re.IGNORECASE)


GLUED_CODE = re.compile(
    rf'\b(?:{DANCE_CODES_RE})\s?\d{{1,3}}\b', re.IGNORECASE)


# Full dance NAMES (German + English) used as a DJ-style filename prefix, e.g.
# 'jive(43) - Bim Bam' or 'Samba - Foo'. Only stripped when at the very start AND
# followed by a tag separator (paren / digit / dash / colon) so real titles that
# merely begin with a dance word ('Jive Bunny') are left intact.
DANCE_WORDS_RE = (
    r'langsamer\s+walzer|wiener\s+walzer|slow\s*fox(?:trott?)?|quick\s*step|'
    r'cha[\s-]*cha(?:[\s-]*cha)?|paso\s*doble|disco\s*fox|'
    r'walzer|waltz|tango|foxtrott?|quickstep|samba|rumba|rhumba|jive|salsa|'
    r'discofox|wcs'
)


LEAD_DANCE_PREFIX = re.compile(
    rf'^\s*(?:{DANCE_WORDS_RE})\s*(?=[\(\[\)\]\-_|:]|\d)', re.IGNORECASE)


# A bare parenthetical / bracketed number with no dance code, e.g. '(43)' or '[50]'.
BARE_PAREN_NUM = re.compile(r'[\(\[]\s*\d{1,3}\s*[\)\]]')


# Leading track-number / index prefixes glued to the front of a title, possibly
# several in a row: '08 ', '2-14 ', '08 1-16 ', '03. '. Common in this library
# ('08 1-16 El Sonador' vs the playlist's '1-16 El Sonador'). Only stripped when real
# title text follows (the caller's >=3-char guard / raw fallback protects number-titles).
LEAD_TRACK_NUM = re.compile(r'^\s*(?:\d+[\s._\-]+)+')


# Trailing 'cut' tournament-edit marker, stripped only in the dedup key (see
# `_song_title_key`), not in `_clean_title`'s displayed title.
CUT_TRIM_RE = re.compile(r'[\s_(\[]+cut\b[\s)\]]*$', re.IGNORECASE)


def song_title_key(name: str) -> str:
    """Aggressively normalise a track title so re-encoded copies of the SAME song
    collapse together — e.g. 'Upside Down DJ Ice' and 'Upside Down (JI43)' both
    become 'upside down'. Strips a trailing DJ tag, parenthetical/glued dance+bpm
    codes, then reuses `_clean_title`/`_norm_title`. Falls back to the plain
    normalised title if nothing meaningful survives (so distinct songs whose whole
    title looks like a tag, e.g. 'DJ Got Us Fallin In Love', stay distinct).
    Used by the Similar-window 'hide duplicate copies' filter."""
    return song_title_key_of_stem(file_stem(name))


def song_title_key_of_stem(raw: str) -> str:
    """`_song_title_key` of an already-split file name (no folder, no extension)."""
    s = PAREN_CODE.sub(' ', raw)
    dj = DJ_TAG.search(s)
    # Only a TRAILING tag: in 'S50  DJ Eiffel. Dancando Na Rua' the DJ is the artist
    # in front of the title, and cutting there would leave just the tempo code.
    if dj and TITLE_WORD.search(s[:dj.start()]):
        s = s[:dj.start()]
    s = GLUED_CODE.sub(' ', s)
    s = LEAD_DANCE_PREFIX.sub(' ', s)   # strip a leading 'Jive(.. / Samba - / Tango:' tag
    s = BARE_PAREN_NUM.sub(' ', s)      # strip a leftover bare '(43)' / '[50]'
    s = LEAD_TRACK_NUM.sub(' ', s)      # strip leading track-number(s): '08 1-16 ', '2-14 '
    s = s.strip(' -_|')                  # drop separators the prefix-strip left behind
    cleaned = clean_title(s)
    # A trailing 'cut' tournament-edit marker, however separated ('… cut', '… (cut)';
    # the '_cut' form is already gone via _clean_title). Stripped only here in the
    # dedup KEY (not in _clean_title) so the displayed title 'The Final Cut' stays
    # intact while a 'Creepin cut' copy still collapses onto 'Creepin'. End-anchored.
    cleaned = CUT_TRIM_RE.sub('', cleaned)
    key = norm_title(cleaned)
    return key if len(key) >= 3 else norm_title(clean_title(raw))


DASH_SPLIT_RE = re.compile(r'\s+-\s+')


def song_use_keys(name: str) -> list[str]:
    """Keys for the STRICT no-repeat (a song already played, planned or excluded): the
    full title key plus, for a spaced ' - ' name, the key of the title side (the last
    part, after the DJ-export 'Artist - Title' delimiter). Unlike `song_title_keys`
    the artist side is left out: with it, one used track would make every other track
    by that artist count as used. The duplicate finder keeps the wider list."""
    keys: list[str] = []
    full = song_title_key(name)
    if full:
        keys.append(full)
    stem = file_stem(name)
    if DASH_SPLIT_RE.search(stem):
        side = _side_key(DASH_SPLIT_RE.split(stem))
        if side and side not in keys:
            keys.append(side)
    return keys


def _side_key(parts: list[str], part_keys: list[str] | None = None) -> str | None:
    """The key of the last dash part that still reads as a title: a tail like
    'Samba', 'rumba remix' or 'DJ Mitya' is skipped, and so is the first part (the
    artist or a dance prefix like 'LW - ') — a tag shared by hundreds of files must
    not become a key that ties them together. `part_keys` are the parts' keys when
    the caller has them already."""
    for i in range(len(parts) - 1, 0, -1):
        k = part_keys[i] if part_keys else song_title_key_of_stem(parts[i])
        if _is_title_key(k, parts[i]):
            return k
    return None


# A part that opens with a tempo code glued by a hyphen to the words behind it, the
# 'CC 31-Ross Mitchell' of 'Title - CC 31-Ross Mitchell': the words are the artist.
CODE_ARTIST_TAIL_RE = re.compile(r'\s*[A-Za-z]{1,3} ?\d{1,3}\s*-\s*\S')


def _is_title_key(key: str, part: str) -> bool:
    """False for a dash part that is a tag, not a song title."""
    return (len(key) >= 3 and any(c.isalpha() for c in key)
            and key != 'bpm' and not key.startswith('dj ')
            and not DANCE_WORD_KEY_RE.fullmatch(key)
            and not TEMPO_CODE_KEY_RE.fullmatch(key)
            and not CODE_ARTIST_TAIL_RE.match(part)
            and not VERSION_WORD_RE.search(part))


def song_title_keys(name: str) -> list[str]:
    """Candidate dedup keys for a track: the full title key, PLUS — when the name has
    a spaced ' - ' (the DJ-export Artist–Title delimiter) — a key for each side. A
    bare 'Rhythm' then shares the 'rhythm' candidate of 'Casey … - Rhythm' WITHOUT the
    full 'Higher - Faster' ever collapsing to 'faster' (its full key stays too). The
    caller treats a match on ANY shared candidate as the same song — recall over
    precision, so a possible duplicate is mentioned rather than missed. Order: full
    key first, then the dash parts; de-duplicated, empties dropped."""
    keys: list[str] = []
    full = song_title_key(name)
    if full:
        keys.append(full)
    stem = file_stem(name)
    if DASH_SPLIT_RE.search(stem):
        for part in DASH_SPLIT_RE.split(stem):
            k = song_title_key_of_stem(part)   # a part is no file name: its dots stay
            if k and k not in keys:
                keys.append(k)
    return keys


TEMPO_CODE_KEY_RE = re.compile(r'[a-z]{1,3} ?\d{1,3}( ?bpm)?|\d{1,3} ?(?:bpm|kb(?:ps)?)')


def song_extra_keys(name: str) -> list[str]:
    """The dash-part keys `song_title_keys` has and `song_use_keys` leaves out: an
    artist for an 'Artist - Title' name, the title for a 'Title - Artist' one. Dance
    words and tempo codes ('QS50') are dropped, they tie unrelated songs together.
    Which of the two an extra key is can't be told from one name; `title_twins` asks
    the whole library."""
    return song_use_and_extra_keys(name)[1]


def song_use_and_extra_keys(name: str) -> tuple[list[str], list[str]]:
    """`song_use_keys(name)` and `song_extra_keys(name)` in one pass over the name:
    the library-wide twin map asks for both of 58k names, and the two calls ran the
    key cleaning three times over."""
    full = song_title_key(name)
    use = [full] if full else []
    stem = file_stem(name)
    if not DASH_SPLIT_RE.search(stem):
        return use, []
    parts = DASH_SPLIT_RE.split(stem)
    part_keys = [song_title_key_of_stem(part) for part in parts]
    side = _side_key(parts, part_keys)
    if side and side not in use:
        use.append(side)
    extra: list[str] = []
    for k in part_keys:
        if (k not in use and k not in extra and len(k) >= 3 and any(c.isalpha() for c in k)
                and not DANCE_WORD_KEY_RE.fullmatch(k) and not TEMPO_CODE_KEY_RE.fullmatch(k)):
            extra.append(k)
    return use, extra


# A remix, cover or other version of a song: the word, a bracket that holds it
# ('(DJ Maksy Viennese Waltz Remix)', '[Salsa Version]') and a dash part that
# holds it ('Adele - Rolling in the deep - rumba remix - (Dj Mitya)').
VERSION_WORDS = r'remix|rmx|mix|edit|version|bootleg|rework|mashup|cover|remake'


VERSION_WORD_RE = re.compile(rf'\b(?:{VERSION_WORDS})\b', re.IGNORECASE)


VERSION_GROUP_RE = re.compile(
    rf'[\(\[][^\(\)\[\]]*\b(?:{VERSION_WORDS})\b[^\(\)\[\]]*[\)\]]', re.IGNORECASE)


VERSION_DASH_RE = re.compile(
    rf'\s+-\s+[^-]*\b(?:{VERSION_WORDS})\b[^-]*?(?=\s+-\s+|$)', re.IGNORECASE)


DANCE_WORD_KEY_RE = re.compile(rf'(?:{DANCE_WORDS_RE})', re.IGNORECASE)


def is_version(name: str) -> bool:
    """True when a file name marks a remix, cover, edit or other version."""
    return bool(VERSION_WORD_RE.search(file_stem(name)))


def version_base_keys(name: str) -> list[str]:
    """For a version of a song ('Willow (DJ Maksy Viennese Waltz Remix)'), the
    `_song_title_keys` of the song without the version part — [] for a name
    that is no version, or whose version word is the whole title ('Party Mix
    I'). A key that is only a dance word ('Samba - … (New Mix)') is dropped."""
    stem = file_stem(name)
    base = VERSION_DASH_RE.sub(' ', VERSION_GROUP_RE.sub(' ', stem))
    if base.strip() == stem.strip():
        return []
    return [k for k in song_title_keys(base + '.mp3')
            if not DANCE_WORD_KEY_RE.fullmatch(k)]


# Compiled once — `_clean_title` runs on every filename during a scan, and re.sub()
# with a raw pattern string still pays a cache-lookup on every call even when the
# compiled pattern itself is cached.
CT_LEAD_NUM = re.compile(r'^\d+(?:[.\-_]\d+)*[.\-_\s]+')


CT_LEAD_CODE = re.compile(r'^(?:' + DANCE_CODE_RE + r')\s+', re.IGNORECASE)


CT_GLUED_T_UPPER = re.compile(r'(?-i:[A-Z]{0,3}T)\d{2,3}\w*')


CT_GLUED_T = re.compile(r'\b[A-Z]{0,3}[Tt]\d{2,3}\w*')


CT_PAREN_TEMPO = re.compile(
    r'\(\s*[A-Za-z][A-Za-z.\s-]*?\s+\d{2,3}\s*(?:T[\s_]?M|bpm)?\s*\)', re.IGNORECASE)


CT_PAREN_NUM = re.compile(r'\(\s*\d{2,3}\s*\)')


CT_BPM_SUFFIX = re.compile(r'\d{2,3}[\s-]*bpm\b', re.IGNORECASE)


CT_CODE_NUM = re.compile(
    r'\b(?:' + DANCE_CODE_RE + r')[\s-]*\d{2,3}[a-z]*\b', re.IGNORECASE)


CT_NAME_NUM = re.compile(
    r'\b(?:' + DANCE_NAME_RE + r')[\s-]*\d{2,3}[a-z]*\b', re.IGNORECASE)


# 'andV', 'dpit' and 'pitch' are short enough to sit inside real words
# ('Pitch Perfect', 'Brandvorst'), so they count only when glued to what
# precedes them (a digit, '_', '-' or a closing bracket), the way the tool
# that writes them appends them.
CT_EDIT_MARKERS = re.compile(
    r'(_cut|_gepitched.*|normalisiert|andereVersion|downpitch|tempoangepasst'
    r'|(?<=[\d_)\]-])(?:andV|dpit|pitch))',
    re.IGNORECASE)


CT_EMPTY_BRACKETS = re.compile(r'[(\[]\s*[)\]]')


CT_MULTI_WS = re.compile(r'[\s_]{2,}')


def clean_title(name: str) -> str:
    # Leading track number, incl. a disc-track token like '1-11' / '02-01' / '3.07'
    # (numbers joined by . - _ ). Space-joined numbers are NOT swallowed, so a title
    # such as '05 1 2 3 4' keeps its '1 2 3 4' after the '05' track number goes.
    name = CT_LEAD_NUM.sub('', name)
    name = CT_LEAD_CODE.sub('', name)
    name = CT_GLUED_T_UPPER.sub('', name)
    name = CT_GLUED_T.sub('', name)
    # Parenthetical tempo tag, incl. a '-' separator and trailing 'TM'/'T_M'/'bpm'.
    name = CT_PAREN_TEMPO.sub('', name)
    name = CT_PAREN_NUM.sub('', name)
    name = CT_BPM_SUFFIX.sub('', name)
    # Inline 'CODE[-/ ]NN' / 'Name NN' tempo tags (with any glued pitch suffix).
    name = CT_CODE_NUM.sub('', name)
    name = CT_NAME_NUM.sub('', name)
    name = CT_EDIT_MARKERS.sub('', name)
    # Drop now-empty brackets left behind after stripping a glued tempo tag, e.g. '()' / '[]'.
    name = CT_EMPTY_BRACKETS.sub('', name)
    name = CT_MULTI_WS.sub(' ', name)
    return name.strip(' -_|')


TRAILING_COPY_NUM_RE = re.compile(r'\s+\d{1,2}$')


TAG_AFTER_BRACKET_RE = re.compile(r'[)\]]\s*\d{1,2}$')


ALL_DIGITS_WS_RE = re.compile(r'[\d\s]+')


# A store-download slug: no spaces, at least one '_' or '-' between word parts.
SLUG_STEM_RE = re.compile(r'[^\s_-]+(?:[_-]+[^\s_-]+)+')


def title_for(stem: str, tag_title: str | None = None) -> str:
    """Display title for a track. Starts from the cleaned filename, then resolves a
    trailing bare copy index that the cleaner leaves behind (e.g. '16-Timber (Sf29) 1'
    → 'Timber 1'): if in the original filename that number sat right after a ()/[]
    tempo tag it's a copy index and dropped; otherwise the ID3 title tag is preferred
    when it carries a real (non-numeric) title.

    A slug filename (no spaces, words glued by '_' or '-', as store downloads come)
    was never named by hand, so a spaced ID3 title wins over it."""
    t = clean_title(stem)
    if SLUG_STEM_RE.fullmatch(stem.strip()):
        tt = clean_title(tag_title or '')
        if ' ' in tt and not ALL_DIGITS_WS_RE.fullmatch(tt):
            return tt
    if TRAILING_COPY_NUM_RE.search(t):
        if TAG_AFTER_BRACKET_RE.search(stem):
            stripped = TRAILING_COPY_NUM_RE.sub('', t).strip()
            if stripped:
                return stripped
        tt = clean_title(tag_title or '')
        if tt and not ALL_DIGITS_WS_RE.fullmatch(tt):
            return tt
    return t


# Anything that is not a letter or digit of ANY script ('_' counts as a separator).
NON_ALNUM_RE = re.compile(r'[\W_]+')


# Latin letters with no combining form, so NFKD leaves them whole.
NO_DECOMPOSITION = str.maketrans({'ø': 'o', 'ł': 'l', 'đ': 'd', 'ð': 'd', 'þ': 'th',
                                   'ß': 'ss', 'æ': 'ae', 'œ': 'oe', 'ı': 'i'})


def norm_title(s: str) -> str:
    # Transliterate accents to ASCII first (é→e, ó→o, ñ→n…) so a title tagged
    # 'Ai Que Dó' and a filename 'Ai Que Do' normalise to the SAME key — otherwise
    # the accented char was dropped wholesale ('dó'→'d') and the two never matched.
    # Other scripts (Cyrillic, Greek …) stay as they are: dropping them made every
    # such title the same empty key. The decomposition can bring capitals of its
    # own ('℃' → '°C', 'Ⅻ' → 'XII'), so it is lowered once more after it, and
    # letters the table spells out ('𐞃' → 'æ'), so the table runs once more too.
    s = unicodedata.normalize('NFKD', s.lower().translate(NO_DECOMPOSITION))
    s = s.lower().translate(NO_DECOMPOSITION)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return NON_ALNUM_RE.sub(' ', s).strip()
