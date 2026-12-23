"""Filename / tag parsing & detection helpers for the planner.

Extracted from dancesport_planner.py (logical split): the pure (mostly
filename-in, value-out) helpers that the scan and the competition importer
depend on — BPM/dance/year/Christmas detection, ID3 comment & class-tag reading
and tempo-fit formatting. Title cleaning and the song identity keys live in
planner.music.song_titles. Pinned by test_parsing.py.
"""
import io
import logging
import math
import os
import re
import sys
from pathlib import Path
from typing import cast

try:
    from mutagen import File as MutagenFile
    from mutagen import MutagenError
    from mutagen.apev2 import APEv2
    from mutagen.id3 import ID3

    from planner.music.foreign_tags import as_id3
    HAS_MUTAGEN = True
except ImportError:
    HAS_MUTAGEN = False

from planner.dances import BEATS_PER_BAR
from planner.models import (
    DANCE_PATTERNS,
    GENRE_TO_DANCE,
    TEMPO_RANGES,
    fold_text,
    round_half_up,
)
from planner.music.others_dance import others_dance_from_path
from planner.music.path_text import folder_names, path_stem

log = logging.getLogger("dancesport.parsing")

# What the scan takes as a title, and what a round folder of copied files is
# made of. The player plays them all; their tags are read as ID3
# (planner.music.foreign_tags), and only an MP3's can be edited.
LIBRARY_EXTS = (".mp3", ".flac", ".m4a", ".ogg", ".opus")

# Extensions the app treats as "a track". Also the allowlist for handing a path
# to the OS' open verb: an imported .m3u may name ANY path and nothing on that
# route checks the suffix, so without this a foreign playlist can point a row at
# a script and the double-click that means "preview this song" runs it.
# TableDragDropMixin uses the same tuple for external drops.
AUDIO_EXTS = (".mp3", ".m4a", ".m4b", ".flac", ".wav", ".ogg",
              ".oga", ".opus", ".aac", ".wma", ".aiff", ".aif")


# ── Class suitability from COMM tag ───────────────────────────────────────────
CLASS_CODES = {'D', 'C', 'B', 'A', 'S'}


INSTR_WORDS = {'instr', 'instrumental'}

# UltraMixer comments lead with the instr word: 'Instr AS', 'instr. AS'.
LEADING_INSTR_RE = re.compile(r'(instr|instrumental)\.?(?:\s+(.*))?', re.IGNORECASE)

# DJ Maksy (Casa Musica) glues the classes into one word after 'vocal'/'instr.':
# 'vocal AS', 'BAS', 'DC', 'DCB'. Upper case and in class order only, so the
# dance codes the same field carries ('SA', 'SB', 'CC') never read as classes.
GLUED_CLASS_RE = re.compile(r'D?C?B?A?S?')
LEADING_VOCAL_RE = re.compile(r'(vocal)\s+(\S+)', re.IGNORECASE)


def _glued_classes(part: str) -> list[str] | None:
    """'BAS' → ['B', 'A', 'S']; None when `part` is no glued class run."""
    if len(part) < 2 or not GLUED_CLASS_RE.fullmatch(part):
        return None
    return list(part)


def comment_parts(comment: str) -> list[str]:
    """The ';'-separated parts of a comment, a leading instr word split off
    its own part ('instr. AS' → 'instr', 'AS'), and 'vocal' off the classes
    glued after it ('vocal AS' → 'vocal', 'AS')."""
    parts: list[str] = []
    for part in (p.strip() for p in comment.split(';')):
        m = LEADING_INSTR_RE.fullmatch(part)
        if m:
            parts.append(m.group(1))
            part = (m.group(2) or '').strip()
        m = LEADING_VOCAL_RE.fullmatch(part)
        if m and _glued_classes(m.group(2)):
            parts.append(m.group(1))
            part = m.group(2)
        if part:
            parts.append(part)
    return parts

# Songs-DB writes a class floor, 'ab C' = class C and every class above it.
CLASS_ORDER = ('D', 'C', 'B', 'A', 'S')
AB_CLASS_RE = re.compile(r'ab\s+([dcbas])', re.IGNORECASE)


def _ab_classes(part: str) -> list[str] | None:
    """'ab C' → ['C', 'B', 'A', 'S']; None when `part` is no class floor."""
    m = AB_CLASS_RE.fullmatch(part.strip())
    if not m:
        return None
    return list(CLASS_ORDER[CLASS_ORDER.index(m.group(1).upper()):])


def part_classes(part: str) -> list[str] | None:
    """The class codes one comment part names — 'B', 'ab C', 'BAS' — or None."""
    if part.upper() in CLASS_CODES:
        return [part.upper()]
    return _ab_classes(part) or _glued_classes(part)

# Filename/title marker for instrumentals: '(Instr.)', '… Instrumental', '(inst)'.
# Word-bounded so 'instant'/'einst'/'Instruction' never match.
TITLE_INSTR_RE = re.compile(r'\b(?:instr|inst)\b|instrumental', re.IGNORECASE)


def title_marks_instrumental(text: str) -> bool:
    """True when a filename/title carries an 'instrumental' marker."""
    return bool(TITLE_INSTR_RE.search(text))


# iTunes / UltraMixer / ReplayGain etc. write technical data into their OWN COMM
# frames (desc='iTunNORM', 'iTunPGAP', …). They must never shadow the real comment.
COMMENT_JUNK_DESC = ('itun', 'ultramixer', 'replaygain', 'cddb')


# "No tags handed in: read them from the file." None can't say this - it is
# a real answer (the file has no ID3 tag).
UNREAD = object()


def _id3_of(path: Path, tags=UNREAD) -> ID3 | None:
    """`tags` when handed in, else the file's own ID3 tag; None when it has none.
    A FLAC, Ogg, Opus or M4A file's own tags come back as ID3 (foreign_tags),
    and so does the APEv2 tag of an MP3 that has no ID3 one."""
    if tags is not UNREAD:
        return cast("ID3 | None", tags)
    try:
        return ID3(path)
    except Exception:
        log.debug("🏷 No ID3 tag read\n"
                  "file: %s", path, exc_info=True)
    if path.suffix.lower() == '.mp3':
        return ape_of(path)
    try:
        audio = MutagenFile(path)
    except Exception:
        log.debug("🏷 Mutagen could not open the file\n"
                  "file: %s", path, exc_info=True)
        return None
    return as_id3(audio.tags) if audio is not None else None


def ape_of(path: Path) -> ID3 | None:
    """An MP3's APEv2 tag (foobar2000, mp3gain) as ID3; None when it has none."""
    try:
        return as_id3(APEv2(path))
    except Exception:
        log.debug("🏷 No APEv2 tag read\n"
                  "file: %s", path, exc_info=True)
        return None


class FailedRead(tuple):
    """`read_tags_once`'s answer when the file system refused (an AV lock, a
    cloud placeholder): (None, 0) like an untagged file, but it must not be
    cached as one, or the tags never come back until the file changes."""


def read_tags_once(path: Path) -> tuple:
    """(ID3 tag or None, duration in whole seconds) from ONE parse of the file.

    For the scan's slow path, which wants every tag field and the length: the
    helpers below each opened the file on their own, five parses a track. An
    MP3's tag comes out of `MutagenFile` as exactly what `ID3(path)` reads;
    anything else (no audio frame found, another format) asks `ID3` itself,
    so every answer stays what it was."""
    if not HAS_MUTAGEN:
        return None, 0
    try:
        audio = MutagenFile(path)
    except Exception as error:
        # mutagen re-raises its open()'s OSError as a MutagenError "from" it.
        if isinstance(error, OSError) or isinstance(error, MutagenError) \
                and isinstance(error.__cause__ or error.__context__, OSError):
            log.debug("🏷 File could not be opened, tags not read\n"
                      "file: %s", path, exc_info=True)
            return FailedRead((None, 0))
        log.debug("🏷 Mutagen could not open the file\n"
                  "file: %s", path, exc_info=True)
        audio = None
    secs = 0
    if audio is not None and audio.info is not None:
        length = audio.info.length
        secs = int(round(length)) if math.isfinite(length) else 0   # a damaged header says nan/inf
    if audio is not None and type(audio.tags) is ID3:
        return audio.tags, secs
    foreign = as_id3(audio.tags) if audio is not None else None
    return (foreign or _id3_of(path)), secs


def read_id3v1_comment(path: Path) -> str | None:
    """The raw ID3v1 'comment' field from the last 128 bytes ('TAG' magic). Some older
    files carry the class tag only here, so it's used as a last-resort fallback."""
    try:
        with open(path, 'rb') as f:
            f.seek(-128, 2)
            tag = f.read(128)
    except Exception:
        log.debug("🏷 No ID3v1 tail read\n"
                  "file: %s", path, exc_info=True)
        return None
    if len(tag) != 128 or tag[:3] != b'TAG':
        return None
    comment = tag[97:127]                       # 30-byte comment field
    if comment[28] == 0 and comment[29] != 0:   # ID3v1.1 keeps a track no. in byte 29
        comment = comment[:28]
    try:
        return comment.decode('latin-1').strip('\x00').strip() or None
    except Exception:
        return None


def get_comment_tag(path: Path, tags=UNREAD) -> str | None:
    """Return the most relevant comment for class-tag parsing.

    Skips iTunes / UltraMixer technical COMM frames (iTunNORM, iTunPGAP, …) that would
    otherwise shadow a real class tag like 'D;C;B;vocal_f'. Among the remaining comments
    it PREFERS one that actually carries class codes, searched in priority order:
    standard COMM (empty desc) → iTunes' ID3v1-comment frame → any other comment → the
    raw ID3v1 tail. So if the modern comment lacks codes, the OLD comment is used."""
    if not HAS_MUTAGEN:
        return None
    return pick_comment(comment_frames(_id3_of(path, tags)), read_id3v1_comment(path))


def comment_frames(tags) -> list[tuple[str, str]]:
    """(description, text) of every COMM frame with text, as written."""
    if tags is None:
        return []
    out = []
    for key, frame in tags.items():
        if not key.startswith('COMM') or not getattr(frame, 'text', None):
            continue
        txt = frame.text[0].strip()
        if txt:
            out.append((getattr(frame, 'desc', '') or '', txt))
    return out


def pick_comment(frames: list[tuple[str, str]], v1: str | None) -> str | None:
    """The comment `get_comment_tag` names, out of the COMM frames and the ID3v1 tail."""
    candidates: list[tuple[int, str]] = []   # (priority, text)
    for desc, txt in frames:
        desc = desc.lower()
        if any(j in desc for j in COMMENT_JUNK_DESC):
            continue
        prio = 0 if desc == '' else (1 if 'id3v1' in desc else 2)
        candidates.append((prio, txt))
    if v1:                                     # old ID3v1 tail → lowest priority
        candidates.append((3, v1))
    if not candidates:
        return None
    candidates.sort(key=lambda c: c[0])
    # Prefer the highest-priority comment that actually carries class codes; fall back
    # to the standard (highest-priority) comment when none of them do.
    for _prio, txt in candidates:
        classes, _ = parse_class_tag(txt)
        if classes:
            return txt
    return candidates[0][1]


# Everything in a comment that is NOT a class code or an instr marker is a free
# marker the user typed: 'vocal_f', 'classic', 'eintanzen', 'langes Vorspiel', …
# ~2800 of 3855 library files carry one, so they are worth keeping — but the same
# field also collects three kinds of noise, which these drop:
#   • the tempo, as a bare number ('29', 'qs-50')  → already in `bpm`
#   • a bare dance code ('rb', 'ww')                → already in `dance`
#   • converter / shop provenance ('www.mediahuman.com', 'made with suno',
#     'converted by convert2mp3.net', 'Erscheinungsdatum 2016')
#   • a release date or an artist credit ('1975 Riccardo Cocciante')
#   • the iTunes gapless blob ('00000000 000002a0 00000768 …'), which lands in
#     the comment field of files that went through iTunes
TAG_NOISE_RE = re.compile(
    r"""^(?:
          \d+(?:[.,]\d+)?                              # 29, 30.5
        | (?:lw|lwt|sw|tg|ta|ww|vw|sf|sfx|qs|qu|cc|ch|sa|sb|rb|ru|pd|ps|ji|jv)
          [\s\-]?\d*                                   # rb, QS-50
        | (?:www\.|https?://).*                        # www.mediahuman.com
        | (?:converted\s+by|made\s+with)\b.*
        | erscheinung\w*datum\b.*                     # 'erscheinungadatum' too
        | (?:19|20)\d{2}\b.*                          # 1975 Riccardo Cocciante
        | [0-9a-f]{6,}(?:\s+[0-9a-f]{4,})+            # 00000000 000002a0 …
      )$""",
    # DOTALL: the junk is sometimes several lines in one comment field, and a
    # trailing line must not save it from the filter.
    re.IGNORECASE | re.VERBOSE | re.DOTALL)


def is_marker_noise(text: str) -> bool:
    """True for a comment fragment that is not a marker at all — a tempo, a bare
    dance code, converter provenance, a release date or an artist credit, or the
    hex blob iTunes leaves behind."""
    return bool(TAG_NOISE_RE.match(text.strip().lower()))


def parse_comment_markers(comment: str) -> list[str]:
    """The free markers of a comment, lower-cased, in the order they were typed.

    Class codes, instr words and the noise above are left out — those are already
    carried by `classes_ok` / `is_instrumental` / `bpm` / `dance`."""
    out: list[str] = []
    for part in comment_parts(comment):
        if part_classes(part):
            continue
        low = part.lower()
        if low in INSTR_WORDS or is_marker_noise(low) or low in out:
            continue
        out.append(low)
    return out


def parse_class_tag(comment: str) -> tuple[list[str] | None, bool]:
    """Parse a comment like 'B;A;S;instr' or 'C;B;A;S;vocal_f;classic'.

    Returns (classes_ok, is_instrumental):
      classes_ok     – list of class codes the song is suited for, or None if
                       the comment contains no class codes at all
      is_instrumental – True when the comment contains 'instr' / 'instrumental'
    """
    parts = comment_parts(comment)
    classes: list[str] = []
    for p in parts:
        for code in part_classes(p) or []:
            if code not in classes:
                classes.append(code)
    is_instr = any(p.lower() in INSTR_WORDS for p in parts)
    return (classes if classes else None), is_instr


# ── Filename Helpers ───────────────────────────────────────────────────────────
# Matches dance codes directly concatenated with BPM, e.g. (RB24), SF29, QS51,
# SW29_Children (an underscore after the tempo ends it too; \b would not), and
# with one separator before a number that is a tempo (15-70): SW 29, RB_25.
CODE_BPM_PAT = re.compile(
    r'(?<![^\W_])(LW|LWT|SW|TG|TA|WW|VW|SF|SFX|QS|QU|CC|CH|SA|SB|RB|RU|PD|PS|JI|JV)'
    r'(?:\d{2,3}|[-_\s](?:1[5-9]|[2-6]\d|70))(?![A-Za-z0-9])',
    re.IGNORECASE,
)


CODE_ALIAS: dict[str, str] = {
    'LWT':'LW','SW':'LW','TA':'TG','VW':'WW','SFX':'SF','QU':'QS',
    'CH':'CC','SB':'SA','RU':'RB','PS':'PD','JV':'JI',
}


def detect_dance(name: str) -> str | None:
    for code, pat in DANCE_PATTERNS:
        if pat.search(name):
            return code
    # Fallback: dance code glued directly to BPM digits, e.g. (RB24), SF29
    m = CODE_BPM_PAT.search(name)
    if m:
        raw = m.group(1).upper()
        return CODE_ALIAS.get(raw, raw)
    return None


# Quality / round words appended to a dance folder's name ("Samba gut",
# "Samba nicht so gut", "Samba sehr gut") or forming their own subfolders
# inside it ("nicht gut", "vorrunden", "endrunden"). Stripped from the tail
# of a folder name so the dance name underneath still matches.
FOLDER_QUALIFIER_WORDS = frozenset((
    'gut', 'sehr', 'nicht', 'so', 'schlecht',
    'vorrunde', 'vorrunden', 'endrunde', 'endrunden',
))


def _strip_folder_qualifiers(folded: str) -> str:
    words = folded.split()
    while words and words[-1] in FOLDER_QUALIFIER_WORDS:
        words.pop()
    return ' '.join(words)


# "Waltz" / "Walzer" without a kind, and what makes it the Viennese one after all
# ("Vienna Waltz", "V-Waltz", "Walzer aus Wien").
WALTZ_ALONE = re.compile(r'(?<![^\W_])(?:waltz|walzer)(?![^\W\d_])', re.IGNORECASE)
VIENNESE_HINT = re.compile(r'(?<![^\W_])(?:vien|wien|[vw][-_.\s]*wal[tz])', re.IGNORECASE)


def slow_waltz_alone(text: str) -> str | None:
    """'LW' for a text that says just "Waltz" or "Walzer": in the ballroom that
    is the Slow Waltz. For when nothing clearer names a dance."""
    return 'LW' if WALTZ_ALONE.search(text) and not VIENNESE_HINT.search(text) else None


def dance_from_folders(path: Path) -> str | None:
    """Fallback dance detection from the FOLDER structure, for libraries organised
    like  my music/standard/LW/…  instead of tagged files or coded filenames.

    Each parent folder name (deepest first, so the most specific wins) is matched
    whole against the known dance codes and names (GENRE_TO_DANCE — 'LW', 'Samba',
    'Langsamer Walzer', …), accent-folded. A trailing quality/round qualifier is
    stripped before a second try, so 'Samba gut' / 'Samba nicht so gut' match too;
    pure qualifier subfolders ('nicht gut', 'vorrunden', 'endrunden') match
    nothing themselves and the walk simply continues to their dance parent.
    Only consulted when neither the genre tag nor the filename yielded a dance.
    Returns the dance code, or None."""
    for part in reversed(folder_names(str(path))):
        folded = fold_text(part.strip())
        code = GENRE_TO_DANCE.get(folded)
        if code is None:
            bare = _strip_folder_qualifiers(folded)
            code = GENRE_TO_DANCE.get(bare) or ('LW' if bare in ('waltz', 'walzer') else None)
        if code:
            return code
    return None


def dance_from_path(path: Path, genre: str) -> str | None:
    """The dance once tag and file name named none for certain: the folder's,
    else the Slow Waltz for a bare "Waltz" in the genre tag or the file name.
    A folder outranks that word: "The Last Waltz" under Wiener Walzer is one."""
    dance = dance_from_folders(path) or slow_waltz_alone(genre)
    if dance or others_dance_from_path(path):
        return dance
    return slow_waltz_alone(path_stem(path))


# Age-class tokens as they appear in playlist names → the GUI age-combo label.
# Order matters: longer / more specific patterns are tried first.
AGE_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("Senioren V",   re.compile(r'\b(?:sen(?:ioren)?|mas(?:ters)?)[\s._-]*(?:5|v)\b', re.I)),
    ("Senioren IV",  re.compile(r'\b(?:sen(?:ioren)?|mas(?:ters)?)[\s._-]*(?:4|iv)\b', re.I)),
    ("Senioren III", re.compile(r'\b(?:sen(?:ioren)?|mas(?:ters)?)[\s._-]*(?:3|iii)\b', re.I)),
    ("Senioren II",  re.compile(r'\b(?:sen(?:ioren)?|mas(?:ters)?)[\s._-]*(?:2|ii)\b', re.I)),
    ("Senioren I",   re.compile(r'\b(?:sen(?:ioren)?|mas(?:ters)?)[\s._-]*(?:1|i)\b', re.I)),
    ("Senioren I",   re.compile(r'\b(?:sen(?:ioren)?|mas(?:ters)?)\b', re.I)),   # bare → I
    ("Hauptgruppe",  re.compile(r'\b(?:hauptgruppe|hgr|hauptgr|hg)\b', re.I)),
    ("Jugend",       re.compile(r'\b(?:jugend|jgd|jug)\b', re.I)),
    ("Junioren",     re.compile(r'\b(?:junioren|jun|jr|u21|u16|u14|u12)\b', re.I)),
    ("Kinder",       re.compile(r'\b(?:kinder|kin|kd|u10|u8)\b', re.I)),
]


# Style tokens (filename) → the GUI style-combo label.
STYLE_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("Latin",    re.compile(r'\b(?:latin|latein|lat)\b', re.I)),
    ("Standard", re.compile(r'\b(?:standard|std|stt|st)\b', re.I)),
]


# Start-class token (filename) → the GUI class-combo letter. Matches an explicit
# "Kl./Klasse/Startklasse X" or the app's own  Age_X_Style  middle field, or a
# bare standalone D/C/B/A/S letter. Style abbreviations (STD/LAT) are stripped first.
CLASS_EXPLICIT = re.compile(
    r'\b(?:start)?kl(?:asse)?[\s._-]*([sabcd])\b', re.I)


CLASS_BARE = re.compile(r'(?<![A-Za-z])([SABCD])(?![A-Za-z])')


SPACED_SEP_RE = re.compile(r'[._\-]+')
STYLE_WORDS_RE = re.compile(r'\b(?:latin|latein|lat|standard|std)\b', re.I)


def detect_playlist_meta(name: str) -> dict[str, str | None]:
    """Best-effort age class / start class / dance style from a playlist file name.

    Recognises this app's own  `Age_Class_Style`  export naming plus common
    German tournament conventions (HGR, Sen II, Jun, Kl. A, STD/LAT …). Returns a
    dict with keys 'age', 'cls', 'style' — each None when nothing matched, so the
    caller can keep its existing default for that field."""
    stem = name or ""
    # Strip only a known playlist extension — Path.stem would also truncate at any
    # internal '.' (e.g. "Jugend Kl. D Latein"), losing the class/style tokens.
    low = stem.lower()
    for ext in (".m3u8", ".m3u"):
        if low.endswith(ext):
            stem = stem[:-len(ext)]
            break
    # Spaced-out copy so word boundaries work across _ . - separators too.
    spaced = SPACED_SEP_RE.sub(' ', stem)

    age = None
    for label, pat in AGE_PATTERNS:
        if pat.search(spaced):
            age = label
            break

    style = None
    for label, pat in STYLE_PATTERNS:
        if pat.search(spaced):
            style = label
            break

    cls = None
    m = CLASS_EXPLICIT.search(spaced)
    if m:
        cls = m.group(1).upper()
    else:
        # Drop style words first so their letters can't masquerade as a class.
        cleaned = STYLE_WORDS_RE.sub(' ', spaced)
        hits = CLASS_BARE.findall(cleaned)
        if len(hits) == 1:        # a single unambiguous letter
            cls = hits[0].upper()

    return {"age": age, "cls": cls, "style": style}


# Glued class tokens `detect_playlist_meta` can't see (it needs word boundaries):
#   'DLAT_2' / 'senCLAT' / 'SEN4SSTD'  – class letter fused to the style word
#   'LAT_HGR_c' / 'hgr2CLAT' / 'sen3s' – class letter right after the age group
# Both require tight context (group word / style word adjacent), so a stray letter
# in a normal word can't masquerade as a class.
CLS_GLUED = (
    re.compile(r'\b(?:hgr|sen)\s*\d?\s*[_\- ]?([dcbas])(?=$|[_\-. ]|lat|std)', re.I),
    re.compile(r'(?:^|[_\-. ])([dcbas])(?:lat|std)', re.I),
)


def playlist_class_of(m3u: Path) -> str | None:
    """Start class an M3U was run as, parsed from its FILE name — falling back to
    the parent folder name (tournament lists are often organized as
    'HGR S Lat\\Finale.m3u'). None when neither carries a recognizable class."""
    for name in (m3u.name, m3u.parent.name):
        cls = detect_playlist_meta(name)["cls"]
        if cls:
            return cls
        for pat in CLS_GLUED:
            m = pat.search(name)
            if m:
                return m.group(1).upper()
    return None


def get_raw_genre_tag(path: Path, tags=UNREAD) -> str | None:
    """Return the raw TCON genre string from the MP3 ID3 tag, or None."""
    if not HAS_MUTAGEN:
        return None
    tags = _id3_of(path, tags)
    if tags is None:
        return None
    try:
        if 'TCON' in tags:
            return str(tags['TCON']).strip()
    except Exception:
        log.debug("🏷 Genre tag unreadable\n"
                  "file: %s", path, exc_info=True)
    return None


def get_um_dance(tags) -> str | None:
    """The dance UltraMixer's own TXXX 'ultramixer_dancestyle' names ('SW'),
    or None without the frame or for a style that is no competition dance."""
    return um_dance_of(um_style(tags))


def um_style(tags) -> str:
    """The text of UltraMixer's TXXX 'ultramixer_dancestyle', '' without one."""
    if tags is None:
        return ''
    for frame in tags.getall('TXXX'):
        if frame.desc.lower() == 'ultramixer_dancestyle' and frame.text:
            return str(frame.text[0]).strip()
    return ''


def um_dance_of(style: str) -> str | None:
    """The competition dance an UltraMixer dance style names, None for none."""
    return GENRE_TO_DANCE.get(fold_text(style)) if style else None


def _open_letting_go(path: Path):
    """The file opened for reading in a way that never blocks its deletion.

    A plain open on Windows refuses a delete or a replace for as long as the
    handle lives, and a header read on a sleeping NAS lives for seconds: a
    user throwing a cartwall sample away while its length was read got "file
    in use". Opened with delete sharing, the delete just goes through."""
    if sys.platform != "win32":
        return open(path, "rb")
    import _winapi
    import msvcrt
    share_all = 0x1 | 0x2 | 0x4    # FILE_SHARE_READ, _WRITE, _DELETE
    handle = _winapi.CreateFile(str(path), _winapi.GENERIC_READ, share_all,
                                0, _winapi.OPEN_EXISTING, 0, 0)
    raw = io.FileIO(msvcrt.open_osfhandle(handle, os.O_RDONLY), "rb")
    # The name too: mutagen tells an untagged file's format by it.
    raw.name = str(path)
    return io.BufferedReader(raw)


def read_duration(path: Path) -> int:
    """Track length in whole seconds from the audio header (0 = unknown).

    Uses mutagen's generic File so it works for any format in the library;
    the MPEG header parse is cheap (no frame decoding)."""
    if not HAS_MUTAGEN:
        return 0
    try:
        with _open_letting_go(path) as fileobj:
            audio = MutagenFile(fileobj)
        if audio is not None and audio.info is not None:
            return int(round(audio.info.length))
    except Exception:
        log.debug("⏱ No length from the header\n"
                  "file: %s", path, exc_info=True)
    return 0


# POPM (Popularimeter) ratings, 0–255. Windows Explorer / Media Player write the
# stars as 1/64/128/196/255 under this e-mail; other programs use their own e-mail
# (Songs-DB: 'no@email') and the same scale, so any POPM counts.
WMP_POPM_EMAIL = 'Windows Media Player 9 Series'
STARS_POPM = {1: 1, 2: 64, 3: 128, 4: 196, 5: 255}


def stars_popm(stars: int) -> int:
    """1–5 stars → the POPM byte Windows writes for them."""
    return STARS_POPM[stars]


def popm_stars(tags) -> int | None:
    """1–5 stars from the file's POPM frames, or None when it is unrated.

    The Windows frame wins when there are several; otherwise the highest rating.
    The bands follow Windows' own reading of a raw byte (1–31 = ★, 32–95 = ★★, …)."""
    return stars_of(popm_ratings(tags))


def popm_ratings(tags) -> list[tuple[str, int]]:
    """(e-mail, rating byte) of every POPM frame with a rating."""
    if tags is None:
        return []
    try:
        frames = tags.getall('POPM')
    except Exception:
        log.debug("⭐ Rating frames unreadable", exc_info=True)
        return []
    return [(f.email, f.rating) for f in frames if getattr(f, 'rating', 0)]


def stars_of(ratings: list[tuple[str, int]]) -> int | None:
    """`popm_stars` over the frames `popm_ratings` read."""
    if not ratings:
        return None
    wmp = [r for email, r in ratings if email == WMP_POPM_EMAIL]
    raw = (wmp or [max(r for _email, r in ratings)])[0]
    return 1 if raw < 32 else 2 if raw < 96 else 3 if raw < 160 else 4 if raw < 224 else 5


def get_title_artist_tags(path: Path, tags=UNREAD) -> tuple[str | None, str | None, str | None]:
    """Return (ID3 title TIT2, artist TPE1, album TALB) for the file, or (None, None, None)."""
    if not HAS_MUTAGEN:
        return None, None, None
    tags = _id3_of(path, tags)
    if tags is None:
        return None, None, None
    try:
        title = str(tags['TIT2']).strip() if 'TIT2' in tags else None
        artist = str(tags['TPE1']).strip() if 'TPE1' in tags else None
        album = str(tags['TALB']).strip() if 'TALB' in tags else None
        return (title or None), (artist or None), (album or None)
    except Exception:
        log.debug("🏷 Title/artist/album tags unreadable\n"
                  "file: %s", path, exc_info=True)
        return None, None, None


def get_tag_bpm(path: Path, tags=UNREAD) -> float | None:
    """Return the ID3 BPM frame (TBPM) as a float, or None. This is the BPM written
    into the file's metadata (typically beats/min, as DJ tools store it) — distinct
    from the tempo encoded in the file NAME and from a measured tempo."""
    if not HAS_MUTAGEN:
        return None
    return bpm_of_text(tbpm_text(_id3_of(path, tags)))


def tbpm_text(tags) -> str:
    """The TBPM frame's text, '' without one."""
    try:
        if tags is not None and 'TBPM' in tags:
            return str(tags['TBPM']).strip()
    except Exception:
        log.debug("🥁 BPM tag unreadable", exc_info=True)
    return ''


def bpm_of_text(text: str) -> float | None:
    """The tempo a TBPM text says, None for none or for junk."""
    val = text.replace(',', '.')   # '128,5' from a German locale
    try:
        bpm = float(val) if val else None
    except ValueError:
        log.debug("🥁 BPM tag unreadable\n"
                  "text: %s", text)
        return None
    return bpm if bpm is not None and math.isfinite(bpm) else None   # "nan"/"1e999"


YEAR_PAT = re.compile(r'\b(19[3-9]\d|20[0-4]\d)\b')


def detect_year(name: str, path: Path, tags=UNREAD) -> int | None:
    """Best-effort release year: ID3 year tag first, then a 4-digit year in the filename."""
    return year_of(name, year_frames(_id3_of(path, tags) if HAS_MUTAGEN else None))


YEAR_FRAMES = ('TDRC', 'TYER', 'TDOR', 'TORY', 'TDRL')


def year_frames(tags) -> dict[str, str]:
    """The text of each year frame the file has, in the order they are asked."""
    out: dict[str, str] = {}
    if tags is None:
        return out
    try:
        for key in YEAR_FRAMES:
            if key in tags:
                out[key] = str(tags[key])
    except Exception:
        log.debug("📅 Year tag unreadable", exc_info=True)
    return out


def year_of(name: str, frames: dict[str, str]) -> int | None:
    """Best-effort release year: a year frame first, then a 4-digit year in the name."""
    for key in YEAR_FRAMES:
        m = YEAR_PAT.search(frames.get(key, ''))
        if m:
            return int(m.group(1))
    m = YEAR_PAT.search(name)
    return int(m.group(1)) if m else None


# A name only counts when the word starts where a word starts (not Chanoel) and,
# for the short ones, ends there too: Santana, Noelle, Kerstin, Adventure are
# not Christmas. Underscores separate words in file names, so they are no letters.
XMAS_GENRE_PAT = re.compile(r'\b(?:christmas|x-?mas)\b')
XMAS_NAME_PAT = re.compile(
    r'(?<![^\W_])(?:'
    r'christmas|weihnacht|jingle.bell|silent.night|rudolph|frosty|'
    r'sleigh|heilige.nacht|stille.nacht|oh.tannenbaum|navidad|'
    r'feliz.natal|buon.natale|'
    r'santa(?:.s)?[ ._-]+(?:claus|baby|tell|is|coming|comin|helper|workshop)|'
    r'advent(?:s\w*)?(?![^\W_])|noel(?![^\W_])|kerst(?:mis|lied\w*|fest)?(?![^\W_])'
    r')',
    re.IGNORECASE,
)


def is_christmas(filename_stem: str, genre_tag: str) -> bool:
    """Return True for Christmas/seasonal songs that should not appear in playlists."""
    genre_l = genre_tag.lower()
    # A word, not a substring: the genre may be a NUL-joined list ("Pop\0Xmas").
    if 'weihn' in genre_l or XMAS_GENRE_PAT.search(genre_l):
        return True
    return bool(XMAS_NAME_PAT.search(filename_stem))


# Dance abbreviations (codes) and full dance names used to ANCHOR a tempo number in a
# filename. SW = Slow Waltz, WA = Walzer, JV = Jive (all map to a valid bars/min).
DANCE_CODE_RE = r'LW|TG|TA|WW|VW|WV|SF|QS|QU|CC|SA|SB|RB|RU|PD|JI|SW|WA|JV'


# Full names (DE + EN), longest/multi-word variants first so e.g. 'slow foxtrot' wins over
# 'fox'. '[\s-]*' between words so 'slow-foxtrot' / 'cha-cha' parse like spaced forms.
DANCE_NAME_RE = (
    r'slow[\s-]*fox(?:trot)?|slowfox|langsamer?[\s-]*foxtrott?|'
    r'slow[\s-]*walt?z|slowwalt?z|langsamer?[\s-]*walzer|langs\.?[\s-]*walzer|'
    r'viennese[\s-]*waltz|wiener[\s-]*walzer|'
    r'quick[\s-]*step|paso[\s-]*doble|pasodoble|'
    r'cha[\s-]*cha(?:[\s-]*cha)?|chacha|'
    r'tango|samba|rumba|jive'
)


# Compiled once (not per `_detect_bpm` call — the same 13-pattern list used to be
# rebuilt from source strings and recompiled on every call, which is most of every
# library scan's regex time).
BPM_PATTERNS = [re.compile(pat, re.IGNORECASE) for pat in [
    # Glued UPPERCASE 'T' tempo marker, e.g. '...CattailsT28', 'Diosa marinaT32'
    # — no word boundary before the T, so the '\b'-anchored pattern below misses it.
    # (?-i:...) forces an uppercase T so it never fires on a lowercase 't' in a word.
    r'(?-i:[A-Z]{0,3}T)(\d{2,3})(?:\D|$)',
    # The prefix letters are forced UPPERCASE (a code like 'SFT29'): matched
    # case-insensitively they read 'Hit50' / 'Best40' / 'Feat30' as a takt.
    r'\b(?-i:[A-Z]{0,3})[Tt](\d{2,3})(?:[^0-9]|$)',
    # Parenthetical "(<dance name> <bpm>)" — the name may be MULTIPLE words, so
    # '(Slow Waltz 29)' / '(Paso Doble 60)' parse like '(Samba 50)' / '(LW 29)'.
    r'\(\s*[A-Za-z][A-Za-z.\s]*?\s+(\d{2,3})\s*\)',
    # Parenthetical with a '-' separator and/or a trailing 'TM'/'T_M'/'bpm'
    # tournament-tempo marker, e.g. '(Langsamer Walzer 29 TM)', '(Tango - 33 T_M)',
    # '(Samba 51 TM)' — anchored to a known dance name so a catalog number can't slip in.
    r'\(\s*(?:' + DANCE_NAME_RE + r')[A-Za-z._\s-]*?(\d{2,3})\s*(?:T[\s_]?M|bpm)?\s*\)',
    # Bare parenthetical tempo, e.g. 'viennese waltz(58)' — the dance word sits
    # OUTSIDE the parens so the number stands alone inside them.
    r'\(\s*(\d{2,3})\s*\)',
    # Bracketed takt with a trailing 'TM'/'T_M'/'bpm' marker, e.g. '[31 TM]'
    # (the dance name sits in a separate '(Slow Waltz)' group). The marker is
    # REQUIRED — a bare '[31]' is a track number, not a takt.
    r'\[\s*(\d{2,3})\s*(?:T[\s_]?M|bpm)\s*\]',
    r'(\d{2,3})[\s-]*bpm',
    # Dance CODE + optional '-'/space separator + number, tolerating a glued suffix
    # after the number (the trailing '(?!\d)' replaces a '\b' that fails when a letter
    # is fused on), e.g. '[TG-32]', 'WW-59', 'Rb 25gepitched', 'sb51andV', 'sw29', 'WA29'.
    # No leading '\b' on purpose, so a code fused onto a word ('…ChernyeWW58') still parses.
    # '_' is allowed as a separator too, e.g. 'PD_58' / 'JI_42' (the '(?!\d)' still
    # blocks a 4-digit year like 'RB_2024' from reading as a takt).
    r'(?:' + DANCE_CODE_RE + r')[\s_-]*(\d{2,3})(?!\d)',
    # Parenthetical NUMBER + dance code (the reverse order), e.g. '(29 SF)',
    # '(58VW)' glued, and '(29W)' where a lone 'W' = Walzer. Kept inside parens on
    # purpose: a bare 'NN CODE' at a name's start is a TRACK NUMBER + dance folder
    # code ('63 RU El Reloj', '16 LW …'), NOT a takt, so it must not match here.
    r'\(\s*(\d{2,3})[\s-]*(?:' + DANCE_CODE_RE + r'|W)\s*\)',
    # 'CH' is the ChaCha code but too common a letter pair to drop into the
    # boundary-less alternation above (it would let 'March 31' read as bpm 31).
    # Anchor it to a word start so only 'CH31' / 'CH 31' / 'CH-31' parse.
    r'\bCH[\s-]*(\d{2,3})(?!\d)',
    # Lone single-letter dance codes glued to a takt: 'W29' (Walzer/Slow Waltz),
    # 'Q50' (Quickstep), 'J43' (Jive). Forced UPPERCASE + word-anchored + glued
    # (no separator) so a lowercase letter inside a word, or a spaced 'W 29'
    # coincidence, can't fire — single letters are far too common to allow loosely.
    # 'DJ50' is safe: there's no word boundary before the 'J' in 'DJ'.
    r'\b(?-i:[WQJLR])(\d{2,3})(?!\d)',
    # Full dance NAME + number (glued or separated), e.g. 'Tango32', 'Samba50',
    # 'ChaCha 30', 'Rumba 25', 'slow-foxtrot-28'.
    r'\b(?:' + DANCE_NAME_RE + r')[\s-]*(\d{2,3})(?!\d)',
    # Pitched-edit takt: '…_cut_pitch_24.5', '…pitch 27' — these are tempo-shifted
    # versions whose trailing number is the resulting takt. Anchored to 'pitch' so a
    # bare decimal can't slip in; the integer part is kept (.5 truncates harmlessly).
    r'pitch[\s_-]*(\d{2,3})',
]]


def detect_bpm(name: str) -> int | None:
    for pat in BPM_PATTERNS:
        for m in pat.finditer(name):
            bpm = int(m.group(1))
            # Floor at 15 (not 20) so slow 'Nicht TSO Turniertempo' versions — e.g. a
            # Rumba at 19 bars/min — are PARSED, hence get tempo-filtered out, instead of
            # reading as bpm=None and slipping past the in-tempo filter as 'unknown'.
            # finditer (not search): skip an out-of-range first hit and keep looking, so
            # e.g. a track-number 'WW 10 … vw59' yields 59, not None.
            if 15 <= bpm <= 70:
                return bpm
    return None


def takt_from_tag_bpm(tag_bpm: float | None, dance: str | None) -> int | None:
    """Takt (bars/min) from an ID3 BPM tag, or None when it can't be trusted.

    DJ tools write beats/min (a Slow Waltz at 87), some taggers the takt itself
    (29), and beat trackers often land on half or double time. Each reading is
    tried in that order and the first one within ±10% of the dance's TSO window
    middle wins (about ±2 takt around the window) — none of them that close is a
    tag that doesn't fit the dance. Measured on 1,618 library files whose name
    also carries the takt: ±10% takes 1,434 right and 19 wrong readings, ±25%
    1,477 right but 64 wrong (analyser misreads such as a Slow Waltz at 158)."""
    bpb = BEATS_PER_BAR.get(dance or "")
    rng = TEMPO_RANGES.get(dance or "", {}).get('S')
    if not tag_bpm or tag_bpm <= 0 or not bpb or not rng:
        return None
    mid = (rng[0] + rng[1]) / 2
    for reading in (tag_bpm, tag_bpm / bpb, tag_bpm / bpb / 2, tag_bpm / bpb * 2):
        takt = round_half_up(reading)
        if abs(takt - mid) <= mid * 0.10:
            return takt
    return None


def detect_bpm_tagged(stem: str, tag_title: str | None,
                       tag_bpm: float | None = None,
                       dance: str | None = None) -> int | None:
    """BPM from the filename, then the ID3 BPM tag (TBPM, converted for the
    dance), then the ID3 title tag text. The title fallback covers files whose
    name was truncated (e.g. '...(RB 2.mp3') while the full '(RB 25)' survives
    in the title tag."""
    bpm = detect_bpm(stem)
    if bpm is None:
        bpm = takt_from_tag_bpm(tag_bpm, dance)
    if bpm is None and tag_title:
        bpm = detect_bpm(tag_title)
    return bpm


def bpm_source(entry) -> str:
    """Where an entry's takt came from, by the `_detect_bpm_tagged` precedence:
    'name', 'tag' (TBPM), 'title' (title tag text) — '' when there is no takt
    or none of them gives it (an in-app tag edit)."""
    bpm = getattr(entry, 'bpm', None)
    if not bpm:
        return ''
    if detect_bpm(Path(entry.path).stem) == bpm:
        return 'name'
    if takt_from_tag_bpm(getattr(entry, 'tag_bpm', None), entry.dance) == bpm:
        return 'tag'
    tag_title = getattr(entry, 'tag_title', None)
    if tag_title and detect_bpm(tag_title) == bpm:
        return 'title'
    return ''


def _tempo_lo(dance: str, dance_class: str) -> int:
    """Return the standard minimum BPM for this dance + class."""
    lo, _ = TEMPO_RANGES.get(dance, {}).get(dance_class, (20, 70))
    return lo


def fmt_bpm(bpm: int | None, dance: str, dance_class: str) -> str:
    """Format BPM tag; adds * if below the class minimum (needs pitching)."""
    if bpm is None:
        return " [?BPM]"
    star = "*" if bpm < _tempo_lo(dance, dance_class) else ""
    return f" [T{bpm}{star}]"


def bpm_fit(bpm: int | None, lo: int, hi: int) -> float:
    if bpm is None:
        return 0.4
    if lo <= bpm <= hi:
        ideal = (lo + hi) / 2
        return 1.0 - abs(bpm - ideal) / max(1, hi - lo)
    return 0.0
