"""Spoken announcement of the next dance ("Nächster Tanz: Langsamer Walzer").

Split out of the player so the text building stays pure and testable — the Qt
speech engine is created lazily and only when the operator switches the feature
on in the play panel.

The announcement is made from RECORDED clips
(speech/announcements/{german,english}/{female,male}/),
generated once with speech/generate_announcements.py: a hall hears a real voice
instead of the Windows synthesiser. Clips are fragments — "Nächster Tanz" and
the dance name are separate files, played back to back with a breath between —
so the same pieces serve the pause cue and the over-the-music one. A dance with
no clip is not announced: the Windows synthesiser is no stand-in for the
recordings (Marcel: "it is really bad"), and an announcement that can't be
made must never break playback. The synthesiser is left to
tools/audio/announce_audition.py; the app no longer speaks through it.

Everything is spoken in the hall's language (planner.terms.hall_language),
dance names included: a hall announcement made half in another language reads
as a different speaker taking over mid-sentence, and Marcel wants one voice on
the microphone, as far as the recordings go: a clip that was never recorded in
English is played from the German set.
"""
import contextlib
import logging
import random
import re
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, QUrl

from planner import terms
from planner.models import DANCE_NAMES

log = logging.getLogger("dancesport.gui")

# What the announcement says for each dance — Marcel's wording, chosen by how
# it comes out of the synthesiser, not by how it is printed. Kept complete
# rather than as a diff against DANCE_NAMES so a display rename can never
# change what the hall hears. Codes not listed fall back to DANCE_NAMES.
SPOKEN = {
    'SA': 'Samba',
    # Written the way the German voice PRONOUNCES them, not the way the dance is
    # written: it read "Chachacha" out letter by letter and turned "Rumba" into
    # "Ramba" (English vowel). German spelling rules get both right — "tsch" is
    # [tʃ], "uh" is a long, unambiguous u. tools/audio/announce_audition.py speaks
    # candidates out loud; change these only after listening.
    'CC': 'Tscha Tscha',   # two, not three: the third is swallowed anyway
    'RB': 'Ruhmba',
    'PD': 'Paso doble',
    # Plain, and staying plain: the voice swallows the end of it, but Jivee,
    # Dschaiw, Jschaiw and the rest of the phonetic respellings all sounded
    # worse. Not a spelling problem — see --voices in
    # tools/audio/announce_audition.py before touching this again.
    'JI': 'Jive',
    'LW': 'Langsamer Walzer',
    'TG': 'Tango',
    'WW': 'Wiener Walzer',
    'QS': 'Quickstep',
    'SF': 'Slowfox',
    'DISCOFOX': 'Discofox',
    'SALSA': 'Salsa',
    'BACHATA': 'Bachata',
    'WCS': 'West Coast Swing',
    'KIZOMBA': 'Kizomba',
    'FORRO': 'Forro',      # the accent throws the synthesiser off
}
# No fragment takes this long. If the engine never reports back the music must
# still come out from under the duck.
WATCHDOG_MS = 8000

# ── Recorded announcements ────────────────────────────────────────────────────
# Beside the code, like the app icon: a frozen build unpacks them next to the
# modules, so this resolves in both.
CLIP_DIR = Path(__file__).resolve().parents[2] / "speech" / "announcements"
# One folder per language, a voice folder in each. German was recorded first:
# every clip another language does not have yet is taken from there.
CLIP_FALLBACK = "german"
# The voices that were recorded. Order matters: it decides the draw when the
# operator asks for a voice that isn't installed.
CLIP_GENDERS = ("female", "male")
CLIP_LEAD = "next_dance"
# "Heat" ("Gruppe" in German) and the spoken number that follows it, filed
# under the number itself ("3.mp3" says "drei"). Only 1-8 were recorded — see
# `heat_clips`.
CLIP_HEAT = "heat"
# The clips are named by the code the desk shows (terms.DANCE_SHORT: Samba SB,
# Jive JV); the social dances the app spells out are filed short (the
# generator's DANCE_NAMES).
CLIP_CODE = {
    'SA': 'SB', 'JI': 'JV',
    'SALSA': 'SL', 'DISCOFOX': 'DF', 'BACHATA': 'BA',
    'KIZOMBA': 'KZ', 'FORRO': 'FO',
}
# A breath between "Nächster Tanz" and the dance. Back to back they run into
# one word; much longer and it sounds like the announcer lost their place. The
# studio silence around each word is trimmed off (see below), so what is heard
# between two words is this plus the pre-roll ahead of the next one and the
# decay kept after the last: 0 + 210 + 30, the breath it always was. The
# pre-roll grew out of this gap until nothing was left of it.
CLIP_GAP_MS = 0

# ── Trimming the recorded silence off the clips ───────────────────────────────
# Every clip carries studio silence around the word: a beat before the voice
# starts and a longer one after it stops. Four fragments back to back add up to
# most of a second of nothing, and the announcement drags. So each clip is
# probed ONCE per session (ffmpeg silencedetect) for where its audio really
# begins and ends; playback seeks past the head and cuts to the next fragment at
# the tail instead of sitting through it. The files themselves are never
# touched, and a clip that could not be probed simply plays whole — the trim is
# an improvement, never a precondition.
TRIM_NOISE_DB = -45      # quieter than anything the voice does
TRIM_MIN_SECS = 0.05     # shorter than any pause inside a spoken word
TRIM_PAD_MS = 30         # keep a hair of attack and decay — a hard cut clicks
TRIM_MIN_KEEP_MS = 150   # below this the probe found nonsense; play it whole
# The silence kept AHEAD of the word, which is more than the hair kept after it.
# Qt's FFmpeg backend drops up to ~30 ms of audio somewhere in the first 80 ms
# after every start and every seek (measured on the loopback; plain WASAPI plays
# the same PCM clean). Seeking right up to the word put that hole into its first
# syllable: "e-eins". A clip started after a few seconds of quiet — the first
# word of a call — gets one more hole, ~2 ms, 150-178 ms after its start (9
# calls in 96). 210 ms of silence ahead gives both somewhere to fall: 0 in 72.
# The clips carry exactly this much (tools/audio/announce_eq.py pads or cuts
# them to it), so the seek past the head stays a few ms deep: seeking ~185 ms
# into a clip put the same 2 ms hole ~130 ms after the seek (23 calls in 72).
PREROLL_MS = 210
# What an UNMEASURED clip is worth when the announcement is being timed (see
# `clip_secs`). No recorded clip of either voice is longer — the longest is
# "West Coast Swing" at 1.567 s — so this over-states rather than cuts short,
# which is the right way round: too long a lead costs a beat more silence, too
# short a one puts the music back over the voice.
CLIP_ASSUMED_MS = 1700
DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d\d):(\d\d(?:\.\d+)?)")
# str(path) → (start_ms, end_ms). Session-lived: the clips ship with the app and
# a run that never announces never pays for the probe.
BOUNDS = {}
BOUNDS_PROBED = set()    # folders whose probe has been started


def spoken_fragment(text: str) -> str:
    """One fragment as it is handed to the engine.

    Trailing full stop: the engine cuts the tail off a short utterance — "Jive"
    came out of the hall PA without its end. A sentence mark gives it a beat of
    silence to cut into instead of the word. Text that already ends in
    punctuation is left alone.
    """
    return text + "." if text[-1:].isalnum() else text


# The sentence in each language the hall can be in (terms.hall_language): the
# lead-in and the word for a missing dance.
SENTENCE = {
    "de": {"next": "Nächster Tanz", "dance": "Tanz", "heat": "Gruppe"},
    "en": {"next": "Next dance", "dance": "Dance", "heat": "Heat"},
}


def spoken_language() -> str:
    """The language the announcement is made in: the hall's, where there is a
    sentence for it — English for any other, with the international names."""
    lang = terms.hall_language()
    return lang if lang in SENTENCE else "en"


def spoken_name(dance_code: str) -> tuple:
    """(what to say for this dance, the language it is said in — the hall's).

    English takes the screen's English names: the respellings in `SPOKEN`
    are written for a German voice. The social dances keep their own names.
    """
    code = (dance_code or "").upper()
    lang = spoken_language()
    if lang == "en":
        name = (terms.DANCE_NAMES_EN.get(code) or SPOKEN.get(code)
                or DANCE_NAMES.get(code) or code or SENTENCE[lang]["dance"])
        return name, lang
    name = SPOKEN.get(code) or DANCE_NAMES.get(code) or code or "Tanz"
    return name, "de"


def announce_text(dance_code: str, now: bool = False, heat: int | None = None,
                  heat_only: bool = False) -> str:
    """The whole sentence as one string — what gets logged.

    `heat` (the heat number) is appended only when the operator asked for it —
    it tells the couples which round they are in.
    `now=True` drops the "Nächster Tanz" framing: spoken over the first bars of
    the music, the dance isn't next any more, it is running.
    `heat_only=True` (a practice evening) says the heat alone, "Gruppe 1".
    """
    name, lang = spoken_name(dance_code)
    words = SENTENCE[lang]
    if heat_only and heat:
        return f"{words['heat']} {int(heat)}"
    text = name if now else f"{words['next']}: {name}"
    if heat:
        text += f", {words['heat']} {int(heat)}"
    return text


def clip_language() -> str:
    """The clip folder the announcement is made from: the spoken language
    (`spoken_language` — English on any screen but a German one unless the
    German dance terms are kept), German otherwise."""
    return "english" if spoken_language() == "en" else CLIP_FALLBACK


def clip_folders(gender: str, root: Path | None = None,
                 language: str | None = None) -> list[Path]:
    """Where this voice's clips are looked for, in order: the language's own
    folder, then the German one — a recorded German clip beats the synthesiser.
    """
    root = root if root is not None else CLIP_DIR
    language = language or clip_language()
    return [root / lang / (gender or "")
            for lang in dict.fromkeys((language, CLIP_FALLBACK))]


def find_clip(folders, stem: str) -> Path | None:
    """The first recording of `stem` in these folders, or None.

    Clip by clip, not folder by folder: an English set that has the dances
    but not yet the numbers still says the dance in English.
    """
    if ".." in stem or any(c in stem for c in "/\\:"):
        return None     # a name, never a path out of the folder
    for folder in folders:
        path = folder / f"{stem}.mp3"
        if path.is_file():
            return path
    return None


def clip_genders(root: Path | None = None, language: str | None = None) -> tuple:
    """The recorded voices actually installed, in `CLIP_GENDERS` order."""
    return tuple(g for g in CLIP_GENDERS
                 if any(f.is_dir() for f in clip_folders(g, root, language)))


def pick_clip_gender(mode: str, available, last: str | None = None) -> str | None:
    """Which recorded voice makes this announcement.

    `mode` is the operator's choice — 'female', 'male' or 'random' for a mixed
    evening. Mixed ALTERNATES: `last` is the voice of the previous announcement
    and the other one takes this turn, so the evening reads she, he, she, he
    instead of drawing the same voice four times in a row; only the very first
    announcement (no `last`) is a draw. A voice that was asked for but never
    recorded falls back to what IS there rather than dropping to the
    synthesiser: the wrong gender still beats the robot. None when nothing is
    installed.
    """
    pool = [g for g in CLIP_GENDERS if g in (available or ())]
    if not pool:
        return None
    if mode in pool:
        return mode
    others = [g for g in pool if g != last]
    return random.choice(others or pool)


def heat_clips(folders, heat: int | None = None) -> list[Path]:
    """["heat.mp3", "3.mp3"] — the two fragments that say "Heat drei".

    Empty unless BOTH were recorded. The numbers stop at 8, so a field big
    enough to need a ninth heat keeps the dance and drops the number rather
    than calling "Heat" into nothing; the announcement log names the clips that
    did play.
    """
    if not heat:
        return []
    word, number = find_clip(folders, CLIP_HEAT), find_clip(folders, str(int(heat)))
    return [word, number] if word and number else []


def announce_clips(dance_code: str, gender: str, now: bool = False,
                   root: Path | None = None, heat: int | None = None,
                   language: str | None = None,
                   heat_only: bool = False) -> list[Path]:
    """The recorded fragments of this announcement, in the order they play.

    Empty when the dance was never recorded — it is then not announced.
    `now=True` (spoken over the first bars) drops the "Nächster Tanz" lead in,
    exactly as the spoken sentence does. `heat_only=True` says just "Gruppe
    1" — unless the heat cannot be said (none, or past the recorded 8), when
    the dance is called as usual rather than nothing. Each fragment comes from
    `language` when it was recorded there, from German otherwise.
    """
    folders = clip_folders(gender, root, language)
    if heat_only and heat_clips(folders, heat):
        return heat_clips(folders, heat)
    code = (dance_code or "").upper()
    name = find_clip(folders, CLIP_CODE.get(code, code))
    if name is None:
        return []
    lead = find_clip(folders, CLIP_LEAD)
    return (([] if now or lead is None else [lead]) + [name]
            + heat_clips(folders, heat))



def _silencedetect(ffmpeg: str, path: Path) -> str | None:
    """ffmpeg's stderr for one clip, or None when the probe didn't run."""
    from shared.audio.audio_probes import local_input  # local: keeps import order free
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    try:
        proc = subprocess.run(
            [ffmpeg, "-hide_banner", "-nostats", "-nostdin", *local_input(path), "-map", "a:0",
             "-af", f"silencedetect=noise={TRIM_NOISE_DB}dB:d={TRIM_MIN_SECS}",
             "-f", "null", "-"],
            capture_output=True, text=True, errors="replace",
            timeout=20, creationflags=flags)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:    # died half way: its silences are only a prefix
        return None
    return proc.stderr


def parse_bounds(stderr: str) -> tuple | None:
    """(start_ms, end_ms) of the spoken audio from silencedetect stderr.

    Only silence at the very head and the very tail counts — a pause inside
    "West Coast Swing" is part of the announcement, not padding. None when the
    output carried no duration to measure against, and the untrimmed span when
    the probe left less than a word behind (something was misread; better a
    slow announcement than a clipped one).
    """
    from shared.audio.audio_probes import parse_silences  # local: keeps import order free
    m = DURATION_RE.search(stderr or "")
    if not m:
        return None
    h, mi, s = m.groups()
    total = int(round((int(h) * 3600 + int(mi) * 60 + float(s)) * 1000))
    start, end = lead_silence_ms(stderr), total
    for span_start, span_end in parse_silences(stderr):
        head, tail = int(span_start * 1000), int(span_end * 1000)
        if tail >= total - TRIM_PAD_MS:
            end = min(end, head)
    # Judged on the word with a hair either side, as before the pre-roll grew:
    # the silence kept ahead of it is not evidence that there is a word.
    if end - start + 2 * TRIM_PAD_MS < TRIM_MIN_KEEP_MS:
        return (0, total)
    return max(0, start - PREROLL_MS), min(total, end + TRIM_PAD_MS)


def lead_silence_ms(stderr: str) -> int:
    """How long a clip is silent before its word, from silencedetect stderr.

    0 when the word starts at once — a silence shorter than `TRIM_MIN_SECS`
    is not reported at all — or the probe said nothing. A click shorter than
    `TRIM_PAD_MS` splits the silence in two without ending it.
    """
    from shared.audio.audio_probes import parse_silences  # local: keeps import order free
    lead = 0
    for start, end in sorted(parse_silences(stderr)):
        if start * 1000 > lead + TRIM_PAD_MS:
            break
        lead = max(lead, int(round(end * 1000)))
    return lead


def clip_bounds(path: Path) -> tuple:
    """(start_ms, end_ms|None) to play of a clip — (0, None) means play it whole.

    Reads the session cache only; `prime_clip_bounds` is what fills it.
    """
    return BOUNDS.get(str(path)) or (0, None)


def clip_secs(clips) -> float:
    """How long these fragments take to speak, breaths included.

    The trimmed span is what actually plays — playback seeks past the head
    silence and cuts at the tail — so a measured clip is timed exactly. One
    nobody has measured yet plays whole, and is counted at `CLIP_ASSUMED_MS`.
    """
    clips = list(clips)
    if not clips:
        return 0.0
    total = 0
    for path in clips:
        start, end = clip_bounds(path)
        total += (end - start) if end else CLIP_ASSUMED_MS
    return (total + CLIP_GAP_MS * (len(clips) - 1)) / 1000.0


def announce_secs(dance_code: str, now: bool = False, heat: int | None = None,
                  root: Path | None = None, language: str | None = None,
                  heat_only: bool = False) -> float:
    """How long this announcement will run, or 0.0 when that cannot be known.

    The pause needs this to start the voice early enough to be finished before
    the music comes in. It is the LONGER of the installed voices: a mixed
    evening only draws the voice at the moment it speaks, and a lead that fits
    one of them is no lead at all.

    0.0 for a dance that was never recorded — it is not announced, and the
    caller falls back to its fixed lead.
    """
    language = language or clip_language()
    return max((clip_secs(announce_clips(dance_code, gender, now, root, heat,
                                         language, heat_only))
                for gender in clip_genders(root, language)), default=0.0)

def prime_clip_bounds(folder: Path):
    """Probe every clip of one voice in the background, once per session.

    Off the GUI thread and off the announcement's critical path: the first
    announcement of a run plays its clips whole and every later one is trimmed,
    which is worth far more than making the operator wait for ffmpeg.
    """
    key = str(folder)
    if key in BOUNDS_PROBED or not folder.is_dir():
        return
    BOUNDS_PROBED.add(key)
    threading.Thread(target=_prime_clip_bounds, args=(folder,),
                     name="announce-trim", daemon=True).start()


def _prime_clip_bounds(folder: Path):
    from shared.audio.audio_probes import find_ffmpeg
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        log.info("🔈 No ffmpeg — the announcement clips play with their "
                 "recorded silence around each word")
        return
    trimmed = 0
    for clip in sorted(folder.glob("*.mp3")):
        stderr = _silencedetect(ffmpeg, clip)
        bounds = parse_bounds(stderr) if stderr is not None else None
        if bounds is None:
            continue
        BOUNDS[str(clip)] = bounds
        trimmed += 1
    log.info("🔈 Announcement clips measured\n"
             "language: %s\n"
             "voice: %s\n"
             "clips: %s", folder.parent.name, folder.name, trimmed)


def pick_voice(voices, QLocale, QVoice, language=None):
    """The voice to announce with: the wanted language, female if there is one.

    A hall announcement is a woman's voice in nearly every tournament, and the
    German voices Windows ships (Katja, Hedda) are female anyway — this just
    makes sure a male voice installed alongside them doesn't win by order.
    `language` is a QLocale.Language and defaults to German.
    Returns None when there is nothing to choose from.
    """
    language = language if language is not None else QLocale.Language.German
    matching = [v for v in voices if v.locale().language() == language]
    for pool in (matching, voices):
        for v in pool:
            if v.gender() == QVoice.Gender.Female:
                return v
        if pool:
            return pool[0]
    return None


class DanceAnnouncer:
    """Plays the recorded fragments of an announcement, ducking the music
    under them. The QtTextToSpeech engine it can still build (`engine`) is
    only used by tools/audio/announce_audition.py.

    Silently does nothing when the module or an engine is unavailable — an
    announcement that can't be made must never break playback.
    """

    def __init__(self, parent=None, on_speaking=None, voice: str = "female"):
        self.tts = None
        self.parent = parent
        self.failed = False
        self.on_speaking = on_speaking   # ducks the music under the voice
        # Told when the card refused the EQ or the channel pair (AudioDevice).
        self.on_output_lost: Callable[[], None] | None = None
        self.voices: dict[str, tuple | None] = {}    # 'de' / 'en' → (QLocale, QVoice)
        self.token = 0      # invalidates the watchdog of an older fragment
        self.state = None   # QTextToSpeech.State, once there is an engine
        self.speaking = False   # polled by the pause-music ducking
        # Recorded clips: which voice to use, the player they run through (built
        # on first use) and the fragments of the running announcement.
        self.voice_mode = voice or "female"
        self.last_gender = None   # so a mixed evening alternates the voices
        self.clip_player = None
        self.clip_out = None
        self.device = None     # 🔊 the output chosen for announcements, if any
        self.pair = 0          # 🔀 …and its channel pair, 0 for all of it
        self.clip_route = None
        self.eq = None         # 🎚 the voice's EQ bands, None = Qt's own output
        self.clip_end = None   # QMediaPlayer.MediaStatus.EndOfMedia, once built
        self.clip_ready = ()   # …the statuses at which a seek sticks
        self.clip_loaded = None   # …and LoadedMedia alone (see _on_clip_status)
        self.clip_queue: list[Path] = []
        self.clips_failed = False
        # Where the running clip's audio really starts and ends (see BOUNDS),
        # and whether that clip has already been placed / already ended.
        self.clip_start_ms = 0
        self.clip_stop_ms = None
        self.clip_seeked = False
        self.clip_over = False
        self.clip_playing = False

    def set_voice(self, mode: str):
        """Which recorded voice announces from here on — 'female', 'male' or
        'random' for a mixed evening (the voices then alternate). Takes effect
        on the next announcement; one already running is left to finish in the
        voice it started in."""
        self.voice_mode = mode or "female"

    def find_voice(self, tts, QLocale, QVoice, language):
        """(locale, voice) the engine speaks `language` with, or None.

        availableVoices() only ever lists the *current* locale, so finding a
        second language means walking the locales; the engine is left on
        whichever one the search stopped at, and the caller sets the one it
        wants to keep.
        """
        for loc in tts.availableLocales():
            if loc.language() != language:
                continue
            tts.setLocale(loc)
            v = pick_voice(tts.availableVoices(), QLocale, QVoice, language)
            if v is not None:
                return loc, v
        return None

    def engine(self):
        if self.tts is not None or self.failed:
            return self.tts
        try:
            from PySide6.QtCore import QLocale
            from PySide6.QtTextToSpeech import QTextToSpeech, QVoice
        except ImportError as exc:
            self.failed = True
            log.warning("🔈 No text-to-speech module available: %s", exc)
            return None
        try:
            engines = [e for e in QTextToSpeech.availableEngines() if e != "mock"]
            # Engines do NOT all ship the same voices, and one without a German
            # one would read the announcement in whatever it has. So try them in
            # order and keep the first that speaks German, falling back to the
            # first that works at all.
            tts, german = None, None
            for name in (engines or [None]):
                cand = QTextToSpeech(name, self.parent) if name \
                    else QTextToSpeech(self.parent)
                de = self.find_voice(cand, QLocale, QVoice, QLocale.Language.German)
                if tts is None or (de is not None and german is None):
                    if tts is not None:
                        tts.deleteLater()
                    tts, german = cand, de
                else:
                    cand.deleteLater()
                if german is not None:
                    break
            if tts is None:
                raise RuntimeError("no text-to-speech engine")
            # An English hall (terms.hall_language) is read by an English
            # voice; without one the German voice reads the English sentence.
            english = self.find_voice(tts, QLocale, QVoice,
                                       QLocale.Language.English)
            self.voices = {"de": german, "en": english}
            if german is not None:
                tts.setLocale(german[0])
                tts.setVoice(german[1])
            else:
                tts.setLocale(QLocale(QLocale.Language.German,
                                      QLocale.Country.Germany))
            self.state = QTextToSpeech.State
            tts.stateChanged.connect(self._on_state)
            self.tts = tts
            log.info("🔈 Announcer ready\n"
                     "engine: %s (of %s)\n"
                     "german voice: %s\n"
                     "english voice: %s", tts.engine(), ", ".join(engines) or "default",
                     german[1].name() if german else "—",
                     english[1].name() if english else "—")
            if german is None:
                log.warning("🔈 No German voice installed — the announcement is "
                            "read by whatever voice the engine defaults to.\n"
                            "Fix: Windows Settings → Time & language → Speech → "
                            "Manage voices → add a German voice")
        except Exception as exc:              # engine init is platform-dependent
            self.failed = True
            log.warning("🔈 Text-to-speech unavailable: %s", exc)
        return self.tts

    def _clip_engine(self):
        """The player the recorded clips run through, built on first use.

        Its own player, not the deck's: the announcement plays OVER the music
        that is being ducked for it.
        """
        if self.clip_player is not None or self.clips_failed:
            return self.clip_player
        try:
            from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

            from player.audio.pair_route import PairRoute
            from shared.audio.playback import prime_disconnect_notify, quiet_ffmpeg_log
            quiet_ffmpeg_log()
            player = QMediaPlayer(self.parent)
            out = QAudioOutput(self.parent)
            prime_disconnect_notify(player, out)
            player.setAudioOutput(out)
            route = PairRoute(player, out, self.parent)
            route.on_gave_up = self._output_lost
            if self.device is not None:
                route.set_device(self.device, self.pair)
            if self.eq is not None:
                route.set_eq(self.eq)
            player.mediaStatusChanged.connect(self._on_clip_status)
            player.errorOccurred.connect(self._on_clip_error)
            self.clip_end = QMediaPlayer.MediaStatus.EndOfMedia
            self.clip_loaded = QMediaPlayer.MediaStatus.LoadedMedia
            self.clip_ready = (QMediaPlayer.MediaStatus.LoadedMedia,
                                QMediaPlayer.MediaStatus.BufferedMedia)
            self.clip_player, self.clip_out = player, out
            self.clip_route = route
        except Exception as exc:          # multimedia is platform-dependent
            self.clips_failed = True
            log.warning("🔈 Recorded announcements unavailable: %s", exc)
        return self.clip_player

    def set_device(self, device, pair: int = 0) -> None:
        """🔊 The output the recorded clips play on, or its channel pair
        `pair` (see AudioDevice.sync). Kept for the player that is only
        built on first use."""
        self.device, self.pair = device, pair
        if self.clip_route is not None:
            self.clip_route.set_device(device, pair)

    def set_eq(self, bands) -> None:
        """🎚 The announcement voice's EQ (see PairRoute.set_eq). Kept for the
        player that is only built on first use."""
        self.eq = None if bands is None else tuple(bands)
        if self.clip_route is not None:
            self.clip_route.set_eq(self.eq)

    def _output_lost(self) -> None:
        if self.on_output_lost is not None:
            self.on_output_lost()

    def release_outputs(self) -> None:
        """🔇 Idle audio release (see AudioDevice.release): once built, the
        clip player holds the card for the rest of the evening."""
        if self.clip_route is not None:
            self.clip_route.release()

    def restore_outputs(self) -> None:
        """Take the device back; the window asks before an announcement starts
        (see _on_announcer_speaking)."""
        if self.clip_route is not None:
            self.clip_route.restore()

    def _clips_for(self, dance_code: str, now: bool, heat: int | None = None,
                   heat_only: bool = False) -> list[Path]:
        """The recorded fragments for this dance, or [] when there are none."""
        if self.clips_failed:
            return []
        language = clip_language()
        gender = pick_clip_gender(self.voice_mode, clip_genders(None, language),
                                  self.last_gender)
        if gender is None:
            return []
        self.last_gender = gender
        for folder in clip_folders(gender, None, language):
            prime_clip_bounds(folder)   # so the NEXT one is trimmed
        return announce_clips(dance_code, gender, now, heat=heat,
                              language=language, heat_only=heat_only)

    def _later(self, ms: int, call):
        """Run `call` in `ms`, unless the window has gone by then: its clip
        player goes with it, and this is no QObject to be a timer's context."""
        if isinstance(self.parent, QObject):
            QTimer.singleShot(ms, self.parent, call)
        else:
            QTimer.singleShot(ms, call)

    def _start_clip(self, path: Path):
        self.token += 1
        token = self.token
        self._later(WATCHDOG_MS, lambda: self._give_up(token))
        self.clip_start_ms, self.clip_stop_ms = clip_bounds(path)
        self.clip_seeked = False   # this clip's media hasn't been placed yet
        self.clip_over = False     # …and its end has not been acted on
        self.clip_playing = False  # …and its audio has not started
        player = self.clip_player
        if player is None:
            return          # the watchdog gives the announcement up
        player.setSource(QUrl.fromLocalFile(str(path)))
        player.play()

    def _play_clips(self, clips: list[Path]) -> bool:
        if self._clip_engine() is None:
            return False
        self.clip_queue = list(clips[1:])
        # Duck before the first clip, exactly as the spoken path does: the
        # player reports back a moment later, and between clips it reports the
        # end of one — neither must let the music jump back up mid-announcement.
        self._set_speaking(True)
        self._start_clip(clips[0])
        return True

    def _next_clip(self, token: int):
        if token != self.token or not self.clip_queue:
            return
        self._start_clip(self.clip_queue.pop(0))

    def _on_clip_status(self, status):
        """The media of the running fragment reports in.

        Both halves run ONCE per fragment. The backend repeats a status (loaded
        then buffered, a stray end from the clip that was cut short), and acting
        on a repeat would seek a fragment that is already playing or pull the
        NEXT one out of the queue unheard — which is a word missing from the
        announcement, not a glitch anybody can hear as one.
        """
        if status in self.clip_ready:
            if not self.clip_seeked:
                self.clip_seeked = True
                self.clip_playing = status != self.clip_loaded
                # Skip the recorded silence in front of the word. Only here: a
                # seek before the media is loaded is dropped by the backend.
                if self.clip_start_ms and self.clip_player is not None:
                    self.clip_player.setPosition(self.clip_start_ms)
                if self.clip_stop_ms:
                    self._arm_tail_cut(self.token,
                                       self.clip_stop_ms - self.clip_start_ms)
                return
            if status != self.clip_loaded:
                self.clip_playing = True    # the word is running
            elif self.clip_playing:
                # …and now it is not. WMF never reports EndOfMedia for a clip
                # that runs to its own end — it falls back to LoadedMedia — so a
                # clip nobody measured yet (the first announcement of a voice,
                # before the ffmpeg trim probe lands, or every one of them where
                # there is no ffmpeg) would hang here until the 8 s watchdog:
                # eight seconds of music under the duck, with the fragments
                # after this one never spoken.
                self._clip_done(self.token)
            return
        if status == self.clip_end:
            self._clip_done(self.token)

    def _arm_tail_cut(self, token: int, after_ms: int, retried: bool = False):
        """Move on when the word is over instead of sitting through the silence
        the recording ends in.

        Timed rather than watched: the player reports its position on the
        backend's own schedule, and a position left over from the fragment
        BEFORE this one would cut this one before it was ever heard. The one
        re-check covers a slow start — the clock ran while the media was still
        opening, so ask the player where it really is before cutting.
        """
        self._later(max(0, int(after_ms)), lambda: self._cut_tail(token, retried))

    def _cut_tail(self, token: int, retried: bool):
        player = self.clip_player
        if token != self.token or self.clip_over or not self.clip_stop_ms or player is None:
            return
        left = self.clip_stop_ms - player.position()
        if left > 50 and not retried:
            self._arm_tail_cut(token, left, retried=True)
            return
        if self.clip_route is not None:
            self.clip_route.finish()    # the word is heard to its end
        player.stop()
        self._clip_done(token)

    def _clip_done(self, token: int):
        """One fragment is over — the next one, or the end of the whole run."""
        if token != self.token or self.clip_over:
            return
        self.clip_over = True
        lag_ms = self.clip_route.lag_ms if self.clip_route is not None else 0
        if self.clip_queue:
            self._later(CLIP_GAP_MS, lambda: self._next_clip(token))
        elif lag_ms:
            self._later(lag_ms, lambda: self._last_word_heard(token))
        else:
            self._set_speaking(False)

    def _last_word_heard(self, token: int):
        if token == self.token:
            self._set_speaking(False)

    def _on_clip_error(self, err, msg):
        log.warning("🔈 Announcement clip failed\n"
                    "error: %s\n"
                    "detail: %s", err, msg)
        self.clip_queue = []
        self._set_speaking(False)

    def _set_speaking(self, on: bool):
        """The duck spans the whole run, so this only flips at its ends."""
        if on == self.speaking:
            return
        self.speaking = on
        if self.on_speaking is not None:
            try:
                self.on_speaking(on)
            except RuntimeError:
                # The listener's Qt objects are already deleted — a teardown
                # this didn't get told about. Nothing left to duck; stop asking.
                self.on_speaking = None

    def _on_state(self, state):
        states = self.state
        if states is None:
            return
        if state == states.Speaking:
            self._set_speaking(True)
        elif state in (states.Ready, states.Error):
            self._set_speaking(False)

    def _give_up(self, token: int):
        """The engine never said the fragment was over — let the music back up
        rather than leaving it ducked behind a voice that isn't coming. And
        silence that voice: arriving late, it would talk over the music at
        full level."""
        if token != self.token or not self.speaking:
            return
        log.warning("🔈 Announcement never finished — restoring the music")
        self.stop()

    def speak(self, dance_code: str, now: bool = False,
              heat: int | None = None, heat_only: bool = False) -> bool:
        """Say the dance from the recordings. Returns False when nothing was
        spoken — a dance without a clip is not read by the synthesiser.
        `heat_only`: just "Gruppe 1", for a practice evening."""
        clips = self._clips_for(dance_code, now, heat, heat_only)
        if clips:
            log.info("🔈 Announcing dance from the recordings\n"
                     "text: %s\n"
                     "clips: %s\n"
                     "over the music: %s",
                     announce_text(dance_code, now, heat, heat_only),
                     ", ".join(c.stem for c in clips), now)
            return self._play_clips(clips)
        log.info("🔈 Dance not announced\n"
                 "dance: %s\n"
                 "why: no recording for it", dance_code)
        return False

    def stop(self):
        self.clip_queue = []
        self.clip_stop_ms = None   # no tail cut owed on a clip that is gone
        self.token += 1        # whatever was pending is no longer wanted
        if self.tts is not None:
            self.tts.stop()
        if self.clip_player is not None:
            self.clip_player.stop()
        self._set_speaking(False)

    def shutdown(self):
        """The window is going away — stop talking and forget the duck callback.

        The engine is a child of that window and emits one last state change
        while it is being destroyed. By then the player's timers are gone, and
        calling back into them raises RuntimeError out of the deleted C++
        objects, which surfaces as an uncaught exception on quit."""
        self.on_speaking = None
        self.clip_queue = []
        self.speaking = False
        for engine in (self.tts, self.clip_player):
            if engine is not None:
                # RuntimeError: already deleted — nothing left to silence.
                with contextlib.suppress(RuntimeError):
                    engine.stop()
