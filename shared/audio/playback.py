"""Playback arithmetic and machine state the desk and the evening share: the
loudness target, the idle hand-back of the sound device, the heat-equalize
floors, how many seconds the floor has really heard, the crossfade's curve, a
duck level in dB, and the OS wake lock that keeps the screen on through a long
set.
"""
import logging
import math
import os
import re
import subprocess
import sys
from typing import TYPE_CHECKING, Any, cast

from planner.settings_defaults import setting

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QAudioDevice

log = logging.getLogger("dancesport.gui")


# Loudness-equalization target (EBU R128 integrated). Tracks are pulled towards
# it, so where it sits decides how far below full scale the whole evening plays
# — and a sound card's noise floor does NOT come down with the music. Every dB
# of attenuation here is a dB of hiss the amplifier has to make up for, so the
# target is as high as the boost side safely allows.
#
# Measured over this library (4748 analyzed tracks, median −9.9 LUFS): at −14
# the typical track is attenuated 4.1 dB and 7 tracks want more boost than the
# +9 dB clamp allows — quiet anthems and soundtrack cues, not floor titles. The
# old −18 threw away 8.1 dB for headroom nothing was using; going further, to
# −12, would boost a quarter of the library: the true-peak cap below stops
# each boost at its own peak, but only on tracks measured with one.
TARGET_LUFS = -14.0

# 📊 What ⚙ Settings offers as "Equalize volume to" (setting
# "loudness_target", TARGET_LUFS when unset). Louder than −14 for a hall
# whose amplifier is already at its top: the cut on the loud majority
# shrinks, the true-peak cap below still guards every boost.
LOUDNESS_TARGETS = (-14.0, -12.0, -10.0, -9.0)

# 🔊 What one click on + at 100 % gives back of a title's loudness cut.
CUT_TAKE_BACK_DB = 1.0


def loudness_target(settings: dict) -> float:
    """📊 The level 🔊 Equalize volume brings every title to. A value that
    is no finite number (a hand-edited settings file) is the shipped target:
    it must neither stop a title from loading nor boost it to the clamp."""
    try:
        target = float(settings.get("loudness_target", TARGET_LUFS))
    except (TypeError, ValueError):
        return TARGET_LUFS
    return target if math.isfinite(target) else TARGET_LUFS

# 🔝 No title is sent past −1 dBTP: the gain is capped at the ceiling minus
# the track's measured true peak, so a master already over it comes down too.
TRUE_PEAK_CEILING = -1.0


# 🔇 How long everything has to stay silent before the sound device is handed
# back (setting "release_audio_idle"). Long enough that the two-second gap
# between an announcement and the music does not close and re-open the card,
# short enough that the hiss is gone before anyone in the hall notices it.
AUDIO_IDLE_S = 5.0

# 🎚 Qt's native backends: none hands the decoded audio over (QAudioBufferOutput
# is FFmpeg's alone), so none can have an EQ.
NATIVE_BACKENDS = ("windows", "darwin", "gstreamer", "android")


def eq_available() -> bool:
    """Whether this run plays through Qt's FFmpeg backend, the default on
    every desktop since Qt 6.5 (QT_MEDIA_BACKEND unset means it): the only
    one an EQ can be put on (player.audio.eq)."""
    backend = os.environ.get("QT_MEDIA_BACKEND", "").strip().lower()
    return backend not in NATIVE_BACKENDS


# 🔊 The sources that can each play on an output of their own (setting
# "audio_outputs": source → {"id": hex of the device id, "name": its
# description}). A source left out follows: the music the system default,
# every other source the music. SYSTEM_DEFAULT pins a source to the system
# default even while the music plays elsewhere.
OUTPUT_SOURCES = ("music", "cartwall", "announcer")
SYSTEM_DEFAULT = "system"

# 🔀 A choice may name a channel pair of a multichannel card as well ("pair":
# 1 is its outputs 3/4, see player.audio.pair_route); left out, the source
# plays on the whole device. In a picker the two travel as one key,
# "<id>#<pair>". Never for the music: see pair_route.
PAIR_SEP = "#"


def channel_pairs(device: QAudioDevice) -> int:
    """How many stereo pairs `device` carries: 1 for a stereo output, 2 for
    a four-channel card that Windows lists as ONE device (a UMC404HD)."""
    return max(1, device.preferredFormat().channelCount() // 2)


def pair_label(pair: int) -> str:
    """Pair 1 → "Out 3/4", the way the back of the card names it."""
    return "Out %d/%d" % (2 * pair + 1, 2 * pair + 2)


def choice_pair(choice: dict) -> int:
    """The channel pair an "audio_outputs" choice names; 0 (the whole
    device) when it names none, or something that is not one."""
    pair = choice.get("pair")
    return pair if isinstance(pair, int) and pair > 0 else 0


def output_key(dev_id: str, pair: int) -> str:
    """A picker's data for `dev_id`, or for its channel pair `pair`."""
    return "%s%s%d" % (dev_id, PAIR_SEP, pair) if pair else dev_id


def split_output_key(key: str) -> tuple[str, int]:
    """output_key's other way round: (device id, pair)."""
    dev_id, _, pair = key.partition(PAIR_SEP)
    return dev_id, int(pair) if pair.isdigit() else 0


# TSO floor overrides for the heat-equalize clamp. Empty since the Rumba
# minimum moved down to T24 (the old 24.5 practice-floor covered the T25 era).
TSO_FLOOR_OVERRIDE: dict[str, float] = {}


def audible_played_secs(position_ms: int, offset_ms: int, rate: float,
                        shift_secs: float = 0.0) -> float:
    """Wall-clock seconds of music the floor has actually heard.

    Two corrections on the raw player position, both of which the timed cut
    needs:

    * `offset_ms` — silence the 🔇 stillness skip jumped over. It IS file
      position but nobody danced to it, so a 1:45 play length on a track with
      an 8 s silent intro must still give 1:45 of music.
    * `rate` — the tempo fader. At +16 % the position advances 16 % faster than
      the clock, so 105 raw seconds are only 90 s on the floor. "Play length
      1:45" is a promise about how long the couples dance.

    `shift_secs` — the tempo's history (see tempo_shift_secs): music danced
    before a tempo change keeps the floor time it took at its own tempo."""
    heard = max(0.0, (position_ms - offset_ms) / 1000.0)
    return max(0.0, heard / max(0.01, float(rate or 1.0)) + shift_secs)


def tempo_shift_secs(position_ms: int, offset_ms: int, old_rate: float,
                     new_rate: float) -> float:
    """What a tempo change at `position_ms` adds to audible_played_secs'
    `shift_secs`, so the music heard so far stays what it was: read at the
    new rate it would suddenly be more (slower) or less (faster) floor time,
    and a late −16 % ends the title at once."""
    return (audible_played_secs(position_ms, offset_ms, old_rate)
            - audible_played_secs(position_ms, offset_ms, new_rate))


# A position this far before a tempo change is a seek back, not the backend
# reporting a few ms early after it.
REWIND_SLACK_MS = 250


def note_tempo_change(marks: list, shift: float, position_ms: int, offset_ms: int,
                      old_rate: float, new_rate: float) -> tuple[list, float]:
    """A tempo change at `position_ms`: the new shift (tempo_shift_secs added),
    and the change kept in `marks` as (position, shift before, rate before)
    so rewind_tempo_history can undo it."""
    marks, shift = rewind_tempo_history(marks, shift, position_ms, offset_ms, old_rate)
    marks.append((position_ms, shift, old_rate))
    return marks, shift + tempo_shift_secs(position_ms, offset_ms, old_rate, new_rate)


def rewind_tempo_history(marks: list, shift: float, position_ms: int, offset_ms: int,
                         rate: float) -> tuple[list, float]:
    """After a seek back to `position_ms`: the changes past it never happened.
    The music up to it keeps the tempo it was danced at, from it on `rate`
    counts. Playing on (no change past the position) leaves both as they are."""
    kept = [m for m in marks if m[0] <= position_ms + REWIND_SLACK_MS]
    if len(kept) == len(marks):
        return marks, shift
    _pos, shift_before, old_rate = marks[len(kept)]   # the earliest one undone
    kept.append((position_ms, shift_before, old_rate))
    return kept, shift_before + tempo_shift_secs(position_ms, offset_ms, old_rate, rate)


# ⏩ The longest pre-roll: past that it cuts into the music, not the intro.
PRE_ROLL_MAX_SECS = 30


def pre_roll_secs(settings: dict) -> int:
    """⏩ How far into each title the big player starts, set under ⚙ Settings
    ▸ Sound & player; 0 = off. A broken value counts as off."""
    try:
        secs = int(setting(settings, "pre_roll_secs") or 0)
    except (TypeError, ValueError):
        return 0
    return max(0, min(PRE_ROLL_MAX_SECS, secs))


def crossfade_levels(t: float, curve: str = "equal") -> tuple[float, float]:
    """🔀 (outgoing, incoming) level at fraction `t` (0…1) of a crossfade.

    - "equal" — equal power, cos/sin: two unrelated songs add in power, so
      the floor hears one steady level all the way across.
    - "linear" — two straight lines. At half level each they add up to about
      −3 dB: a dip in the middle, the way a plain mixer fader does it.
    - "scurve" — equal power too, but eased in and out: it leaves both ends
      slowly and goes quickly through the middle, so the new title is barely
      there at first and the old one lingers at the end.

    An unknown name is equal power. The panel's picture draws these same
    curves."""
    t = max(0.0, min(1.0, t))
    if curve == "linear":
        return 1.0 - t, t
    if curve == "scurve":
        t = t * t * (3.0 - 2.0 * t)
    return math.cos(t * math.pi / 2), math.sin(t * math.pi / 2)


def duck_db_text(pct: int) -> str:
    """A duck level in percent as the dB it comes to, for beside the spin box.
    Qt's volume is a linear amplitude factor, so the level is 20·log10 of it:
    10 % is −20 dB, 20 % about −14 dB, half about −6 dB — not a tenth or a
    fifth as loud to the ear."""
    if pct <= 0:
        return "−∞ dB"
    db = round(20 * math.log10(pct / 100))
    return ("≈ %d dB" % db).replace("-", "−")


def _awake_windows(on: bool) -> bool:
    """Windows: SetThreadExecutionState declares the process busy.

    ES_CONTINUOUS makes the declaration hold until it is taken back, so
    `on=False` restores the normal timers (and the process ending does the same
    by itself)."""
    ES_CONTINUOUS = 0x80000000
    ES_SYSTEM_REQUIRED = 0x00000001
    ES_DISPLAY_REQUIRED = 0x00000002
    flags = ES_CONTINUOUS | ((ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED) if on else 0)
    import ctypes
    fn = ctypes.windll.kernel32.SetThreadExecutionState
    fn.argtypes = [ctypes.c_uint]
    fn.restype = ctypes.c_uint
    # Every success answers with the PREVIOUS state; 0 is the only failure.
    if not fn(flags):
        log.warning("☀️ Windows refused the wake lock (on=%s)", on)
        return False
    return True


def power_status() -> tuple[bool, int | None] | None:
    """🔋 (on mains, battery percent or None when it is not known); None where
    nobody can tell: off Windows, or when Windows does not know itself. A
    desktop has no battery and reports mains."""
    if sys.platform != "win32":
        return None
    import ctypes

    class SystemPowerStatus(ctypes.Structure):
        _fields_ = [("ACLineStatus", ctypes.c_ubyte),
                    ("BatteryFlag", ctypes.c_ubyte),
                    ("BatteryLifePercent", ctypes.c_ubyte),
                    ("SystemStatusFlag", ctypes.c_ubyte),
                    ("BatteryLifeTime", ctypes.c_ulong),
                    ("BatteryFullLifeTime", ctypes.c_ulong)]

    status = SystemPowerStatus()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
        return None
    if status.ACLineStatus not in (0, 1):   # 255: unknown
        return None
    percent = status.BatteryLifePercent
    return status.ACLineStatus == 1, None if percent == 255 else percent


# The macOS helper process while the screen is held, None while it is not.
CAFFEINATE: subprocess.Popen | None = None


def _awake_macos(on: bool) -> bool:
    """macOS: `caffeinate`, the tool the system ships for exactly this.

    `-d` is the display assertion and `-i` keeps the machine itself from going
    idle — the pair of the two Windows flags. `-w <our pid>` ties the helper's
    life to ours: if the app is killed or crashes, the assertion goes with it
    instead of pinning the screen on until somebody reboots.

    An IOPMAssertion through ctypes would save the process, at the price of
    hand-rolled IOKit plumbing that has to be right on a machine this code is
    not developed on. caffeinate is the same assertion with Apple holding the
    end of it.
    """
    global CAFFEINATE
    if not on:
        if CAFFEINATE is not None:
            try:
                CAFFEINATE.terminate()
            except Exception as ex:
                log.debug("😴 caffeinate was already gone: %s", ex)
            CAFFEINATE = None
        return True
    if CAFFEINATE is not None and CAFFEINATE.poll() is None:
        return True                       # still holding from an earlier arm
    CAFFEINATE = subprocess.Popen(
        ["caffeinate", "-d", "-i", "-w", str(os.getpid())])
    return True


# The private session-bus connection that holds the Linux inhibit, by name.
INHIBIT_BUS = "dancesport-wake-lock"
INHIBITED = False


def _awake_linux(on: bool) -> bool:
    """Linux: org.freedesktop.ScreenSaver.Inhibit, the call GNOME, KDE, Xfce,
    Cinnamon and MATE answer, on X11 and Wayland alike. (systemd-inhibit's
    idle lock is no substitute: GNOME blanks the screen regardless.)

    The inhibit belongs to the bus connection that asked for it, and the
    desktop drops it when that connection goes away. So it is asked on a
    private connection, and closing that connection is the release: no cookie
    to hand back (UnInhibit wants a uint32 PySide has no way to name), and if
    the app dies the hold dies with it, like caffeinate's -w on macOS."""
    global INHIBITED
    from PySide6.QtDBus import QDBusConnection, QDBusInterface, QDBusMessage
    if not on:
        if INHIBITED:
            QDBusConnection.disconnectFromBus(INHIBIT_BUS)
            INHIBITED = False
        return True
    if INHIBITED:
        return True
    bus = QDBusConnection.connectToBus(QDBusConnection.BusType.SessionBus,
                                       INHIBIT_BUS)
    if not bus.isConnected():
        log.warning("☀️ No session bus, the screen cannot be kept awake")
        QDBusConnection.disconnectFromBus(INHIBIT_BUS)
        return False
    screensaver = QDBusInterface("org.freedesktop.ScreenSaver",
                                 "/org/freedesktop/ScreenSaver",
                                 "org.freedesktop.ScreenSaver", bus)
    reply = screensaver.call("Inhibit", "DanceSport Player",
                             "Music is playing or the presenter screen is up")
    if reply.type() == QDBusMessage.MessageType.ErrorMessage:
        log.warning("☀️ The desktop refused the wake lock\n"
                    "error: %s", reply.errorMessage())
        QDBusConnection.disconnectFromBus(INHIBIT_BUS)
        return False
    INHIBITED = True
    return True


def keep_display_awake(on: bool) -> bool:
    """Hold the screensaver and the display timeout off while the desk works —
    or hand the machine back to its normal idle timers.

    Both systems count idle time from the mouse and the keyboard, never from
    what comes out of the speakers. An hour of music with nobody touching the
    desk therefore blanks the screen and starts the screensaver, over the
    presenter beamer as well — which is the one screen the hall is looking at.

    Returns True when the state was really applied."""
    fn = {"win32": _awake_windows, "darwin": _awake_macos,
          "linux": _awake_linux}.get(sys.platform)
    if fn is None:
        return False
    try:
        if not fn(on):
            return False
    except Exception as ex:
        log.warning("☀️ Wake lock unavailable\n"
                    "on: %s\n"
                    "error: %s", on, ex)
        return False
    log.info("☀️ Screen kept awake" if on else
             "😴 Screen released to the normal timeout")
    return True


# 🔇 FFmpeg's log, once turned off (see quiet_ffmpeg_log).
FFMPEG_QUIET = False


def device_id(device: QAudioDevice) -> bytes:
    """A device's id as bytes, to compare or store. bytes() reads the
    QByteArray fine; the Qt stubs just don't declare it a buffer."""
    return bytes(cast(Any, device.id()))


# 🔊 Windows numbers a USB card's instance — "(2- ESI Audio Device …)" — and
# when it enumerates the card afresh (another port, a driver reload) the card
# gets a new endpoint id and the next number. Neither is its identity then:
# its name without the number is.
INSTANCE_NO = re.compile(r"\(\d+- ")


def plain_output_name(name: str) -> str:
    """A device's name with Windows' instance number left out:
    "Ch12 (3- ESI Audio Device)" → "Ch12 (ESI Audio Device)"."""
    return INSTANCE_NO.sub("(", name)


def match_output(outputs: list[tuple[str, str]], want: str,
                 name: str | None) -> str | None:
    """The id among the plugged-in `outputs` ((id, name) pairs) that a saved
    choice of `want` / `name` means: `want` itself while it is there, else
    the one output whose name matches with Windows' instance number left out.
    None when neither — or when two cards of that name are plugged in."""
    if any(i == want for i, _ in outputs):
        return want
    if not name:
        return None
    key = plain_output_name(name)
    hits = [i for i, n in outputs if plain_output_name(n) == key]
    return hits[0] if len(hits) == 1 else None


def quiet_ffmpeg_log() -> None:
    """Turn off the log of Qt Multimedia's FFmpeg — call before the first
    QMediaPlayer.

    On Windows those DLLs carry a C runtime of their own, and its stderr is
    the OS handle they found when they loaded. A `dup2(…, 2)` anywhere in the
    process (quiet_native_stderr, pytest's capture) closes that handle; the
    next file opened can get the same number, and every "Input #0, mp3 …"
    FFmpeg prints when it opens a track then lands inside that file — in
    the test suite in the middle of audio_features.db ("database disk image
    is malformed"). On macOS and Linux FFmpeg shares the process's stderr,
    which a dup2 never leaves dangling."""
    global FFMPEG_QUIET
    if FFMPEG_QUIET or sys.platform != "win32":
        return
    FFMPEG_QUIET = True
    try:
        import ctypes
        from pathlib import Path

        import PySide6
        dll = next(Path(PySide6.__file__).parent.glob("avutil-*.dll"))
        ctypes.CDLL(str(dll)).av_log_set_level(-8)   # AV_LOG_QUIET
    except Exception as ex:
        log.debug("🔇 FFmpeg log left on\n"
                  "error: %s", ex)


def _no_op() -> None:
    pass


def prime_disconnect_notify(*objects) -> None:
    """Make PySide look up `disconnectNotify` once now, on the main thread —
    call on every QMediaPlayer and QAudioOutput made here.

    When the FFmpeg backend drops its audio renderer, the renderer's ~QObject
    calls disconnectNotify on the QAudioOutput it listened to, on its own
    thread and with a Qt signal-slot mutex held. On an object made in Python,
    PySide first asks Python for an override and waits for the GIL; the main
    thread, holding the GIL in stop() or a seek, waits for that mutex: a hang
    for good. PySide remembers that there is no override and from then on
    skips the GIL, so one disconnect here closes the window."""
    for obj in objects:
        obj.destroyed.connect(_no_op)
        obj.destroyed.disconnect(_no_op)
