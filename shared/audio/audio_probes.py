"""The ffmpeg probes the desk and the evening both run on single files.

Where ffmpeg is, a track's loudness (EBU R128), its silent stretches, its noise
floor, its samples as mono PCM, and the Paso Doble highlight times worked out
from those samples. Plus the three QThreads that run one such probe while a
song plays: SilenceWorker, LoudnessWorker and PdHighlightWorker. The batch
passes over the whole library (gui.workers.LibraryPass) build on these.

Qt only for the threads; no widgets, no librosa, so the player build keeps it.
"""
import logging
import re
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from planner.config import INSTALL_DIR
from planner.music.db import SILENCE_NOISE_DB, SILENCE_TAIL_MIN_SECS
from planner.music.outline import Outline
from planner.music.paths import is_probeable
from shared.path_lookup import find_tool

log = logging.getLogger("dancesport.workers")

# ─────────────────────────────────────────────────────────────────────────────
# Loudness Analyzer (EBU R128 integrated loudness via ffmpeg)
# ─────────────────────────────────────────────────────────────────────────────

def unpacked_ffmpeg_builds(root: Path) -> list[Path]:
    """The ffmpeg.exe of every gyan essentials build unpacked in `root`, newest
    version first. The folder name carries the version, so any one is found."""
    def version(exe):
        return tuple(int(n) for n in re.findall(r"\d+", exe.parents[1].name))
    return sorted(root.glob("ffmpeg-*-essentials_build/bin/ffmpeg.exe"),
                  key=version, reverse=True)


# Locations of a bundled ffmpeg.exe, tried before PATH: next to the app / .exe
# (where a deployed build keeps it), then the full essentials build kept in the
# dev tree.
BUNDLED_FFMPEG = (
    INSTALL_DIR / "ffmpeg.exe",
    *unpacked_ffmpeg_builds(INSTALL_DIR),
    *unpacked_ffmpeg_builds(Path(__file__).parents[2]),
)
# After PATH, the package-manager prefixes a GUI launch does not have on PATH: a
# .app started from Finder or the Dock inherits launchd's /usr/bin:/bin:/usr/sbin:/sbin,
# NOT the shell's PATH, and a desktop launcher on Linux is no better — so a
# Homebrew ffmpeg is installed and still invisible to shutil.which. A path that
# cannot exist on the running platform simply never matches.
FFMPEG_CANDIDATES = (
    Path("/opt/homebrew/bin/ffmpeg"),                 # Homebrew, Apple silicon
    Path("/usr/local/bin/ffmpeg"),                    # Homebrew, Intel
    Path("/opt/local/bin/ffmpeg"),                    # MacPorts
    Path("/home/linuxbrew/.linuxbrew/bin/ffmpeg"),    # Homebrew on Linux
    Path.home() / ".linuxbrew" / "bin" / "ffmpeg",    # …its per-user install
)
# Last "I: -xx.x LUFS" line of the ebur128 stderr output = the integrated
# (whole-file) loudness summary; earlier I: lines are the running measurement.
# A digitally silent track reports "-inf".
LUFS_RE = re.compile(r"I:\s*(-inf|-?\d+(?:\.\d+)?)\s+LUFS")
# What "-inf" is stored as: ebur128's absolute gate, the quietest it measures.
SILENT_LUFS = -70.0
# 🔝 The summary's true peak (with peak=true): "Peak: -0.4 dBFS", signed when
# a master runs over full scale. The per-frame lines say "TPK:", not "Peak:".
# A silent track's "-inf" is stored as SILENT_LUFS too: as far under any
# ceiling as its loudness is under any target.
TP_RE = re.compile(r"Peak:\s*(-inf|[-+]?\d+(?:\.\d+)?)\s+dBFS")


def find_ffmpeg() -> str | None:
    """The copy bundled with the project, else ffmpeg on PATH (never one in
    the current folder), else the usual Homebrew / MacPorts prefixes, else None."""
    return find_tool("ffmpeg", BUNDLED_FFMPEG, FFMPEG_CANDIDATES)


filters: dict[str, bool] = {}


def ffmpeg_has_filter(name: str) -> bool:
    """Whether find_ffmpeg()'s copy has the filter `name`. A clear answer is
    kept for the session; a listing that failed or timed out (a cold disk, a
    virus scan) is not, so the next call asks again."""
    if name not in filters:
        exe = find_ffmpeg()
        found = False
        if exe:
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            try:
                listing = subprocess.run(
                    [exe, "-hide_banner", "-filters"], capture_output=True, text=True,
                    errors="replace", timeout=10, creationflags=flags).stdout
                found = any(line.split()[1:2] == [name] for line in listing.splitlines())
            except (OSError, subprocess.SubprocessError):
                return False
        filters[name] = found
    return filters[name]


def _kill_probe(proc):
    """Kill a probe subprocess if it is still up. Racing a process that just
    exited is normal here, not an error."""
    if proc is None:
        return
    try:
        if proc.poll() is None:
            proc.kill()
    except OSError:
        pass


def local_input(path) -> list[str]:
    """ffmpeg's `-i path`, allowed to open local files only.

    `_probeable` keeps a URL off the command line, but a local file named
    .mp3 can still hold an HLS or concat playlist whose lines are URLs, and
    ffmpeg follows them. The whitelist is inherited by every nested input."""
    return ["-protocol_whitelist", "file", "-i", str(path)]


def _probeable(path) -> bool:
    """True when `path` is a real file on disk.

    ffmpeg reads an input that isn't a local path as a URL and fetches it. These
    probes take their path from library entries and .m3u lines, and an imported
    playlist may name `http://…` — that line is no file, so it survives as a
    ghost entry carrying the URL. Such a target is refused instead of reaching
    `-i`. A missing file already produced None (ffmpeg just failed), so this
    only skips the pointless decode attempt."""
    return is_probeable(path)


def _ffmpeg_probe(args: list, path: Path, what: str,
                  on_proc=None) -> tuple[int, str] | None:
    """Run one decode-only ffmpeg pass; return (returncode, stderr) or None.

    `on_proc` is handed the Popen as soon as it exists, so a worker can kill
    the pass when it is cancelled — subprocess.run() offers no handle to kill,
    and these probes decode a whole track."""
    if not _probeable(path):
        return None
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    try:
        proc = subprocess.Popen(
            args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, errors="replace", creationflags=flags)
    except OSError as exc:
        log.warning("%s\nfile: %s\nerror: %s", what, path, exc)
        return None
    if on_proc is not None:
        on_proc(proc)
    try:
        _out, err = proc.communicate(timeout=120)
    except subprocess.TimeoutExpired as exc:
        proc.kill()
        proc.communicate()
        log.warning("%s\nfile: %s\nerror: %s", what, path, exc)
        return None
    return proc.returncode, err


def _summary_value(regex: re.Pattern, text: str) -> float | None:
    """The last `regex` value in ffmpeg's stderr — the summary's — with
    "-inf" read as SILENT_LUFS, or None where there is none."""
    matches = regex.findall(text)
    if not matches:
        return None
    return SILENT_LUFS if matches[-1] == "-inf" else float(matches[-1])


def measure_loudness(ffmpeg: str, path: Path,
                     on_proc=None) -> tuple[float, float | None] | None:
    """(integrated EBU R128 loudness in LUFS, true peak in dBTP) of one
    file, or None on failure; the peak alone is None where the summary
    names none.

    Decodes the file through ffmpeg's ebur128 filter (audio only, null output)
    and parses the summary block from stderr. A failed decode still prints
    one, measured over the fragment that decoded, so it counts only when
    ffmpeg exits cleanly."""
    res = _ffmpeg_probe(
        [ffmpeg, "-hide_banner", "-nostats", "-nostdin", *local_input(path),
         "-map", "a:0", "-af", "ebur128=peak=true", "-f", "null", "-"],
        path, "📊 Loudness probe failed", on_proc)
    if res is None or res[0] != 0:
        return None
    lufs = _summary_value(LUFS_RE, res[1] or "")
    if lufs is None:
        return None
    return lufs, _summary_value(TP_RE, res[1] or "")


PCM_TIMEOUT_SECS = 120.0
# The first part of a decode is handed on from here, the next ones each time it
# has grown by this factor: a few steps per title, and no more work than the
# whole takes for a mix of several hours.
PART_FIRST_SECS = 10
PART_GROWTH = 1.25


def _read_in_parts(proc, sr: int, on_part: Callable) -> bytes:
    """ffmpeg's float32 output, with `on_part` given the samples so far as
    they come. Raises TimeoutExpired like `communicate`, the process ended."""
    import numpy as np

    late = threading.Event()

    def give_up():
        late.set()
        _kill_probe(proc)
    timer = threading.Timer(PCM_TIMEOUT_SECS, give_up)
    timer.daemon = True
    timer.start()
    raw = bytearray()
    due = PART_FIRST_SECS * sr * 4
    try:
        while piece := proc.stdout.read1(1 << 16):
            raw += piece
            if len(raw) >= due:
                due = int(len(raw) * PART_GROWTH)
                on_part(np.frombuffer(bytes(raw[:len(raw) - len(raw) % 4]), dtype="<f4"))
        proc.wait()
    except BaseException:       # `on_part` raised: nobody reads on
        _kill_probe(proc)
        proc.communicate()
        raise
    finally:
        timer.cancel()
    if late.is_set():
        raise subprocess.TimeoutExpired(proc.args, PCM_TIMEOUT_SECS)
    proc.stdout.close()
    return bytes(raw)


def decode_pcm_mono(path: Path, sr: int = 22050, on_proc=None,
                    on_part: Callable | None = None):
    """The whole file as float32 mono samples at `sr`, decoded by ffmpeg.

    Stands in for `librosa.load`: the player build ships no librosa (and none
    of its numba/scipy stack), and the only thing librosa was doing here was
    turning an mp3 into samples — ffmpeg already decodes every other probe in
    this module. Returns an empty array when there is no ffmpeg, no readable
    file, or the decode failed; every caller treats that as 'no data'.
    `on_proc` gets the Popen, as for `_ffmpeg_probe`; `on_part` the samples
    decoded so far, several times while a longer file is read."""
    import numpy as np

    ffmpeg = find_ffmpeg()
    if ffmpeg is None or not _probeable(path):
        return np.empty(0, dtype=np.float32)
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    try:
        proc = subprocess.Popen(
            [ffmpeg, "-hide_banner", "-nostats", "-nostdin", "-v", "quiet",
             *local_input(path), "-map", "a:0", "-ac", "1", "-ar", str(sr),
             "-f", "f32le", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=flags)
    except OSError as exc:
        log.warning("🎚️ PCM decode failed\n"
                    "file: %s\n"
                    "error: %s", path, exc)
        return np.empty(0, dtype=np.float32)
    if on_proc is not None:
        on_proc(proc)
    try:
        if on_part is not None:
            raw = _read_in_parts(proc, sr, on_part)
        else:
            raw, _err = proc.communicate(timeout=PCM_TIMEOUT_SECS)
    except subprocess.TimeoutExpired as exc:
        proc.kill()
        proc.communicate()
        log.warning("🎚️ PCM decode timed out\n"
                    "file: %s\n"
                    "error: %s", path, exc)
        return np.empty(0, dtype=np.float32)
    if proc.returncode != 0 or not raw:
        return np.empty(0, dtype=np.float32)
    # A truncated final frame would make frombuffer refuse the whole buffer.
    return np.frombuffer(raw[:len(raw) - len(raw) % 4], dtype="<f4")


def waveform_outline(samples, bins: int) -> Outline | None:
    """Both outlines of one decode, or None when nothing was decoded."""
    peaks = waveform_peaks(samples, bins)
    return Outline(waveform_average(samples, bins), peaks) if peaks else None


def waveform_average(samples, bins: int) -> list[float]:
    """The average level (RMS) of each of `bins` equal slices, scaled so the
    loudest slice is 1.0; sliced like `waveform_peaks`."""
    import numpy as np

    x = np.asarray(samples, dtype=np.float32)
    if x.size == 0 or bins <= 0:
        return []
    # Slice by slice: squaring a mix of several hours at once takes a gigabyte.
    slices = np.split(x, _slice_starts(x.size, min(bins, x.size))[1:])
    return _scaled_to_loudest(np.sqrt([np.dot(s, s) / s.size for s in slices]))


def waveform_peaks(samples, bins: int) -> list[float]:
    """The loudest sample of each of `bins` equal slices, scaled so the
    loudest slice is 1.0 — the outline the player card's 〰 strip draws.

    Fewer samples than bins gives one slice per sample; no samples, no peaks;
    digital silence stays flat instead of dividing by zero."""
    import numpy as np

    x = np.abs(np.asarray(samples, dtype=np.float32))
    if x.size == 0 or bins <= 0:
        return []
    return _scaled_to_loudest(
        np.maximum.reduceat(x, _slice_starts(x.size, min(bins, x.size))))


def _slice_starts(size: int, bins: int):
    import numpy as np

    return np.linspace(0, size, bins + 1).astype(int)[:-1]


def _scaled_to_loudest(levels) -> list[float]:
    top = float(levels.max())
    if top <= 0:
        return [0.0] * len(levels)
    return [round(float(v), 4) for v in levels / top]


RMS_BLOCK = 256     # frames squared and averaged per step


def _rms_envelope(y, frame_length: int = 2048, hop_length: int = 512):
    """Per-frame RMS of `y` — what `librosa.feature.rms` returns for its own
    defaults, reproduced so the highlight thresholds below keep their meaning.

    librosa centres the frames, i.e. it zero-pads by half a frame on each side
    so frame k is centred on sample k*hop; the padding is what makes the frame
    count 1 + len(y) // hop rather than something shorter."""
    import numpy as np

    if y.size == 0:
        return np.empty(0, dtype=np.float32)
    pad = frame_length // 2
    padded = np.pad(np.asarray(y, dtype=np.float32), pad, mode="constant")
    n_frames = 1 + (padded.size - frame_length) // hop_length
    if n_frames <= 0:
        return np.empty(0, dtype=np.float32)
    frames = np.lib.stride_tricks.sliding_window_view(
        padded, frame_length)[::hop_length][:n_frames]
    # A few hundred frames at a time, in float64: the whole (frames x 2048)
    # float64 matrix was ~200 MB for a four-minute track.
    out = np.empty(n_frames, dtype=np.float32)
    for start in range(0, n_frames, RMS_BLOCK):
        block = frames[start:start + RMS_BLOCK].astype(np.float64)
        out[start:start + RMS_BLOCK] = np.sqrt(np.mean(block * block, axis=1))
    return out


# ── Silence detection (ffmpeg silencedetect) ────────────────────────────────
# The threshold lives in planner.music.db: the stored spans are keyed on it, so the
# database drops what an older one probed. 2 s minimum keeps musical breaks
# (Paso Doble stops!) out of the spans; only a span that reaches the end of the
# file, within the slack of the container's length, may be shorter.
_SILENCE_NOISE_DB = SILENCE_NOISE_DB
SILENCE_MIN_SECS = 2.0
SILENCE_END_SLACK = 0.25
SILENCE_START_RE = re.compile(r"silence_start:\s*(-?\d+(?:\.\d+)?)")
SILENCE_END_RE = re.compile(r"silence_end:\s*(-?\d+(?:\.\d+)?)")
FF_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d\d):(\d\d(?:\.\d+)?)")


def ffmpeg_duration(stderr: str) -> float | None:
    """The stream length ffmpeg printed, in seconds, or None."""
    m = FF_DURATION_RE.search(stderr or "")
    if not m:
        return None
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def parse_silences(stderr: str) -> list:
    """Silence spans [[start, end], …] from ffmpeg silencedetect stderr, every
    one it reports: the announcement clips ask for far shorter ones than a title.

    A file that ENDS silent leaves the last silence_start unclosed — close it
    at the stream duration parsed from the same output."""
    text = stderr or ""
    # One pass in output order: an end closes the start before it. An end with
    # no start before it (ffmpeg can report one) pairs with nothing and must
    # not shift the spans after it.
    found = sorted([(m.start(), float(m.group(1)), True) for m in SILENCE_START_RE.finditer(text)]
                   + [(m.start(), float(m.group(1)), False) for m in SILENCE_END_RE.finditer(text)])
    spans = []
    open_start = None
    for _pos, value, is_start in found:
        if is_start:
            open_start = value
        elif open_start is not None:
            spans.append((open_start, value))
            open_start = None
    if open_start is not None:
        total = ffmpeg_duration(text)
        if total is not None:
            spans.append((open_start, total))
    return [[max(0.0, s), e] for s, e in spans if e > s]


def parse_title_silences(stderr: str) -> list:
    """`parse_silences` for a title: its probe asks for the shorter tail minimum,
    so what is short and does not run to the end is dropped here."""
    total = ffmpeg_duration(stderr)
    return [[s, e] for s, e in parse_silences(stderr)
            if e - s >= SILENCE_MIN_SECS
            or (total is not None and e >= total - SILENCE_END_SLACK)]


def detect_silences(ffmpeg: str, path: Path, on_proc=None) -> list | None:
    """Silent stretches in one file, ≥2 s or a shorter one that runs to its end,
    as [[start, end], …] (empty list — no
    silence), or None on failure. Decode-only ffmpeg pass, read-only."""
    res = _ffmpeg_probe(
        [ffmpeg, "-hide_banner", "-nostats", "-nostdin", *local_input(path),
         "-map", "a:0",
         "-af", f"silencedetect=noise={_SILENCE_NOISE_DB}dB:d={SILENCE_TAIL_MIN_SECS}",
         "-f", "null", "-"],
        path, "🔇 Silence probe failed", on_proc)
    if res is None or res[0] != 0:
        return None
    return parse_title_silences(res[1])


# ── Lead-in of a cartwall pad (ffmpeg silencedetect, short) ─────────────────
# A pad that skips its leading silence needs far shorter stretches than the
# title probe above sees: a Tusch opening with 300 ms of dead air sounds late.
# Only the first seconds are read, and only a stretch from the very top counts.
LEAD_PROBE_SECS = 10.0
LEAD_MIN_SECS = 0.05
LEAD_EDGE_SECS = 0.05   # the stretch must start this close to 0


def parse_lead_silence(stderr: str) -> list:
    """The silent stretch at the top of the probed window, as [[start, end]],
    or [] when the music starts at once. A stretch that runs to the end of
    the window (or the file) is no lead: where the music starts is unknown."""
    total = ffmpeg_duration(stderr)
    window = min(LEAD_PROBE_SECS, total) if total is not None else LEAD_PROBE_SECS
    for start, end in parse_silences(stderr):
        if start <= LEAD_EDGE_SECS and end < window - 0.01:
            return [[start, end]]
        break
    return []


def detect_lead_silence(ffmpeg: str, path: Path, on_proc=None) -> list | None:
    """`parse_lead_silence` of one file's first seconds, or None on failure.
    Decode-only ffmpeg pass, read-only."""
    res = _ffmpeg_probe(
        [ffmpeg, "-hide_banner", "-nostats", "-nostdin",
         "-t", f"{LEAD_PROBE_SECS:g}", *local_input(path),
         "-map", "a:0",
         "-af", f"silencedetect=noise={_SILENCE_NOISE_DB}dB:d={LEAD_MIN_SECS}",
         "-f", "null", "-"],
        path, "🔇 Lead probe failed", on_proc)
    if res is None or res[0] != 0:
        return None
    return parse_lead_silence(res[1])


def parse_tail_silence(stderr: str) -> list:
    """The silent stretch that runs to the end of the file, as [[start, end]]
    in the file's seconds, or [] when the music plays to the last sample. The
    pass reads the last LEAD_PROBE_SECS only (-sseof), and ffmpeg times that
    window from 0; on a shorter file it reads the whole file. A stretch that
    fills the window is no tail: where the music stops is unknown."""
    total = ffmpeg_duration(stderr)
    if total is None:
        return []
    window = min(LEAD_PROBE_SECS, total)
    spans = parse_silences(stderr)
    if not spans:
        return []
    start, end = spans[-1]
    if start <= LEAD_EDGE_SECS or end < window - 0.05:
        return []
    return [[round(total - window + start, 3), total]]


def detect_tail_silence(ffmpeg: str, path: Path, on_proc=None) -> list | None:
    """`parse_tail_silence` of one file's last seconds, or None on failure.
    Decode-only ffmpeg pass, read-only."""
    res = _ffmpeg_probe(
        [ffmpeg, "-hide_banner", "-nostats", "-nostdin",
         "-sseof", f"-{LEAD_PROBE_SECS:g}", *local_input(path),
         "-map", "a:0",
         "-af", f"silencedetect=noise={_SILENCE_NOISE_DB}dB:d={LEAD_MIN_SECS}",
         "-f", "null", "-"],
        path, "🔇 Tail probe failed", on_proc)
    if res is None or res[0] != 0:
        return None
    return parse_tail_silence(res[1])


def detect_edge_silence(ffmpeg: str, path: Path, on_proc=None) -> list | None:
    """🔇 The lead-in and the tail of a cartwall pad's file, in one list
    (see CartVoices.set_edges), or None when both passes failed."""
    lead = detect_lead_silence(ffmpeg, path, on_proc)
    tail = detect_tail_silence(ffmpeg, path, on_proc)
    if lead is None and tail is None:
        return None
    return (lead or []) + (tail or [])


# ── Hard end (ffmpeg volumedetect) ──────────────────────────────────────────
# A title cut off in full sound: "Warum hast du nicht nein gesagt" reads 0 dB in
# its last 20 ms, the loudest of 150 random library tracks −36 dB. A window of
# 50 ms already flagged a title that is quiet by the time it stops.
# Window 0.1 s: "anonimo veneziano rumba" and "saboreando" (Show) stay at
# -4 / -8 dB until ~50 ms before the end and are quiet in the last 20 ms, so
# the hall hears a cut that 20 ms missed. Of 80 random library tracks, 0 are
# up at 20 ms and 1 (a genuine cut) at 100 ms.
HARD_END_TAIL_SECS = 0.1
HARD_END_DB = -30.0
MAX_VOLUME_RE = re.compile(r"max_volume:\s*(-?\d+(?:\.\d+)?) dB")


def parse_hard_end(stderr: str) -> bool | None:
    """Whether ffmpeg volumedetect stderr shows the level still up, or None when
    the output holds no measure."""
    m = MAX_VOLUME_RE.search(stderr or "")
    return float(m.group(1)) >= HARD_END_DB if m else None


def detect_hard_end(ffmpeg: str, path: Path) -> bool | None:
    """Whether one file stops while its music is still up, or None on failure."""
    res = _ffmpeg_probe(
        [ffmpeg, "-hide_banner", "-nostats", "-nostdin", "-sseof", f"-{HARD_END_TAIL_SECS}",
         *local_input(path), "-map", "a:0", "-af", "volumedetect", "-f", "null", "-"],
        path, "✂️ Hard end probe failed")
    if res is None or res[0] != 0:
        return None
    return parse_hard_end(res[1])


# ── Noise floor (ffmpeg astats) ─────────────────────────────────────────────
# astats' "Noise floor" is the quietest local peak in the whole file: a clean
# digital track gets down to its lead-in silence, while a tape or vinyl rip
# never gets below its own hiss. Measured over 150 random library tracks: half
# reach true silence (−inf), the median is −78 dB, and only ~3 % stay above
# −50 dB — old medleys and anthem rips, exactly the ones that hiss in a quiet
# hall. Nothing is filtered: the number only feeds the 🔇 Check-Music warning.
NOISE_FLOOR_RE = re.compile(r"Noise floor dB:\s*(-?\d+(?:\.\d+)?|-?inf)")


def parse_noise_floor(stderr: str) -> float | None:
    """Noise floor in dBFS from ffmpeg astats stderr, or None when the output
    holds none. '-inf' (the track reaches digital silence) comes back as
    -math.inf, which compares below every threshold — as it should."""
    m = NOISE_FLOOR_RE.search(stderr or "")
    if not m:
        return None
    return float(m.group(1))


def measure_noise_floor(ffmpeg: str, path: Path) -> float | None:
    """Noise floor of one file in dBFS, or None on failure. Decode-only ffmpeg
    pass, read-only — the whole file, since the quietest moment can sit
    anywhere in it."""
    if not _probeable(path):
        return None
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    try:
        proc = subprocess.run(
            [ffmpeg, "-hide_banner", "-nostats", "-nostdin", *local_input(path),
             "-map", "a:0", "-af", "astats=measure_perchannel=none",
             "-f", "null", "-"],
            capture_output=True, text=True, errors="replace",
            timeout=120, creationflags=flags)
    except (OSError, subprocess.TimeoutExpired) as exc:
        log.warning("🔇 Noise probe failed\n"
                    "file: %s\n"
                    "error: %s", path, exc)
        return None
    if proc.returncode != 0:
        return None
    return parse_noise_floor(proc.stderr)


class SilenceWorker(QThread):
    """Probes one file's silent stretches in the background, so playback can
    arm the silence skip without blocking the GUI while the song plays."""
    done = Signal(str, list)   # (path as str, spans [[start, end], …])
    error = Signal(str, str)   # (path as str, error message)

    def __init__(self, path: Path, ffmpeg: str, key: str | None = None, parent=None,
                 probe=None):
        """`path` is the file to read; the spans are reported under `key`, the path
        the deck knows the title by (it differs when the file was found elsewhere),
        else under `path` itself. `probe` replaces detect_silences, for a
        cartwall pad's edges (detect_edge_silence)."""
        super().__init__(parent)
        self.probe = probe
        self._path = Path(path)
        self._key = key if key is not None else str(self._path)
        self.ffmpeg = ffmpeg
        self._cancel = False
        self.proc = None

    @property
    def path(self) -> Path:
        return self._path

    @property
    def key(self) -> str:
        return self._key

    def cancel(self):
        """Kill the ffmpeg pass. run() is a single blocking probe, so unlike
        the batch analyzers there is no per-item loop to check a flag in."""
        self._cancel = True
        _kill_probe(self.proc)

    def _adopt(self, proc):
        self.proc = proc
        if self._cancel:      # cancelled before ffmpeg was even up
            _kill_probe(proc)

    def run(self):
        spans = (self.probe or detect_silences)(self.ffmpeg, self._path, on_proc=self._adopt)
        if self._cancel:
            return
        if spans is None:
            self.error.emit(self._key, "silence probe failed")
        else:
            self.done.emit(self._key, spans)


class HardEndWorker(QThread):
    """Asks how one file ends. A moment's work, so there is nothing to cancel;
    no answer leaves the title without the fade."""
    done = Signal(str, bool)   # (key, stops in full sound)

    def __init__(self, path: Path, ffmpeg: str, key: str | None = None, parent=None):
        """`path` is the file to read; the answer is reported under `key`, the
        path the deck knows the title by (it differs when the file was found
        elsewhere), else under `path` itself."""
        super().__init__(parent)
        self._path = Path(path)
        self.ffmpeg = ffmpeg
        self.key = key if key is not None else str(self._path)

    def run(self):
        hard = detect_hard_end(self.ffmpeg, self._path)
        if hard is not None:
            self.done.emit(self.key, hard)


class LoudnessWorker(QThread):
    """Measures one file's EBU R128 loudness in the background, so a track that
    was never analyzed still gets levelled — a second or two into playing."""
    done = Signal(str, float, object)   # (key, LUFS, dBTP or None)
    error = Signal(str, str)    # (key, error message)

    def __init__(self, path: Path, ffmpeg: str, key: str | None = None, parent=None):
        """`path` is the file to read; the numbers are reported under `key`, the
        path the deck knows the title by (it differs when the file was found
        elsewhere), else under `path` itself."""
        super().__init__(parent)
        self._path = Path(path)
        self._key = key if key is not None else str(self._path)
        self.ffmpeg = ffmpeg
        self._cancel = False
        self.proc = None

    @property
    def path(self) -> Path:
        return self._path

    @property
    def key(self) -> str:
        return self._key

    def cancel(self):
        """Kill the ffmpeg pass — see SilenceWorker.cancel."""
        self._cancel = True
        _kill_probe(self.proc)

    def _adopt(self, proc):
        self.proc = proc
        if self._cancel:
            _kill_probe(proc)

    def run(self):
        res = measure_loudness(self.ffmpeg, self._path, on_proc=self._adopt)
        if self._cancel:
            return
        if res is None:
            self.error.emit(self._key, "loudness probe failed")
        else:
            self.done.emit(self._key, *res)


# ─────────────────────────────────────────────────────────────────────────────
# Paso Doble highlight detection
# ─────────────────────────────────────────────────────────────────────────────

def detect_pd_highlights(path: Path, on_proc=None) -> list | None:
    """The three choreographed highlight times (seconds) of a Paso Doble track,
    as `[h1, h2, h3]` — h1/h2 may be None when no clear candidate is found,
    h3 falls back to the end of the track. None when nothing could be decoded
    (no ffmpeg, an unreadable file, a timeout): that is "not analysed", to be
    tried again, and must not be stored as the `[]` of a track without one.

    A PD highlight is the climax where the music crescendos and then drops away
    dramatically (the couples hit their pose on the crash). Tournament edits
    follow a standardized phrase structure — highlight 1 at roughly one third,
    highlight 2 at two thirds, highlight 3 at the very end — so detection first
    collects "crash" candidates on the smoothed RMS envelope (a loud passage
    collapsing into a sustained deep dip), then picks the strongest candidate
    inside each expected position window (verified on several España Cañí /
    Spanish Gypsy Dance tournament recordings).
    """
    import numpy as np

    sr = 22050
    hop = 512
    y = decode_pcm_mono(path, sr, on_proc=on_proc)
    if y.size == 0:
        return None
    rms = _rms_envelope(y, hop_length=hop)
    if rms.size == 0:
        return []
    win = max(1, int(round(0.3 * sr / hop)))   # ~0.3 s smoothing
    sm = np.convolve(rms, np.ones(win) / win, mode="same")
    ref = float(np.percentile(sm, 95))
    if ref <= 0:
        return []
    norm = sm / ref
    frame_t = hop / sr
    total = len(norm) * frame_t

    pre_w = int(round(2.0 / frame_t))     # the crash needs a loud run-up
    build_w = int(round(5.0 / frame_t))   # crescendo strength context
    cands = []                            # (time, dip seconds, dip depth, build)
    i = pre_w
    while i < len(norm):
        if norm[i] < 0.40 and float(np.max(norm[i - pre_w:i])) >= 0.7:
            j = i
            while j < len(norm) and norm[j] < 0.55:
                j += 1
            dur = (j - i) * frame_t
            depth = float(np.min(norm[i:j])) if j > i else float(norm[i])
            if dur >= 0.5 and depth <= 0.35:
                build = float(np.mean(norm[max(0, i - build_w):i]))
                # a real crash follows a sustained crescendo — dips inside an
                # extended quiet passage have a weak run-up and are skipped
                if build >= 0.55:
                    cands.append((i * frame_t, dur, depth, build))
            i = j + 1
        else:
            i += 1

    def pick(lo: float, hi: float):
        """Strongest candidate inside a relative position window: long, deep
        dips after a sustained crescendo beat short rhythmic breaks."""
        best, best_score = None, 0.0
        for t, dur, depth, build in cands:
            if lo <= t / total <= hi:
                score = min(dur, 2.5) * (0.55 - depth) + 0.25 * build
                if score > best_score:
                    best, best_score = round(t, 2), score
        return best

    h1 = pick(0.25, 0.48)
    h2 = pick(0.52, 0.75)
    h3 = None
    for t, _dur, _depth, _build in cands:   # last crash = the finale
        if t / total >= 0.85:
            h3 = round(t, 2)
    final_crash = h3 is not None
    if h3 is None:
        h3 = round(total, 2)
    return fill_phrased_highlights([h1, h2, h3], Path(path).name, final_crash)


# "España Cañí phrasing, 3 highlights": highlight 1 to 2 is 35 bars, 2 to the
# final crash 43.5 — as the crash search measures them on the edits it does
# read (43.65 / 78.69 / 121.67 s at 60 bars a minute), and as the hand marks
# on 7 edits put it: 43 ran late on 6 of them, though the tempo in the name
# is exact. The half bar is the arrangement, the final dip trailing the hit.
PHRASING_3_RE = re.compile(
    r"espa[nñ]a[\W_]*ca[nñ][ií][\W_]*phrasing[\W_]+3\s*highlights", re.IGNORECASE)
# "Spanish Gipsy Dance" is the same piece under its English title, and its
# tournament edits follow the same phrasing — mostly without the tag. Only the
# short edits differ, and their names say so.
SPANISH_GIPSY_RE = re.compile(r"spanish[\W_]+g[iy]psy", re.IGNORECASE)
SHORT_EDIT_RE = re.compile(r"short|2\s*highlights", re.IGNORECASE)
BARS_H1_TO_H2 = 35
BARS_H2_TO_H3 = 43.5


def fill_phrased_highlights(times: list, name: str, final_crash: bool) -> list:
    """Count the highlights the crash search missed back from the final crash,
    for a track whose name says it follows the España Cañí phrasing with three
    highlights. Some arrangements play on through highlights 1 and 2, so there
    is no dip to hear; the finale crash still is one, and the phrasing fixes
    how many bars lie before it. The bar length is the tempo in the name.

    A highlight the search found within a bar of its phrasing position is
    kept — it is the crash itself, sharper than the count, so the other one is
    counted from it rather than from the end. One further off is an earlier
    or later accent the search mistook for it (by ear: the phrasing hits,
    those picks mostly don't), so the phrasing position replaces it.

    Most tournament Paso Dobles share this phrasing, whatever the name says
    (El Bailador, Vamos Amigos, …). On a track without the tag, a highlight
    landing on its phrasing position is what shows it does."""
    h1, h2, h3 = times
    if not final_crash or SHORT_EDIT_RE.search(name):
        return times
    from planner.music.parsing import detect_bpm
    bpm = detect_bpm(name)
    if not bpm:
        return times
    bar = 60.0 / bpm

    def near(t, pos):
        return t is not None and abs(t - pos) <= bar

    p2 = h3 - BARS_H2_TO_H3 * bar
    p1 = p2 - BARS_H1_TO_H2 * bar
    ok2 = near(h2, p2)
    if ok2:
        p1 = h2 - BARS_H1_TO_H2 * bar
    ok1 = near(h1, p1)
    if ok1 and not ok2:
        p2 = h1 + BARS_H1_TO_H2 * bar
    tagged = PHRASING_3_RE.search(name) or SPANISH_GIPSY_RE.search(name)
    if not (tagged or ok1 or ok2):
        return times
    # A count that falls before the start of the file is no highlight (#13): the
    # edit is too short for the phrasing, so what the search found stays.
    return [h1 if ok1 or p1 < 0 else round(p1, 2),
            h2 if ok2 or p2 < 0 else round(p2, 2), h3]


class PdHighlightWorker(QThread):
    """Detects the highlights of one Paso Doble file in the background, so
    arming the highlight stop never blocks the GUI while the song plays."""
    done = Signal(str, list)   # (key, highlight times in seconds)
    error = Signal(str, str)   # (key, error message)

    def __init__(self, path: Path, key: str | None = None, parent=None):
        """`path` is the file to read; the highlights are reported under `key`,
        the path the deck knows the title by, else under `path` itself."""
        super().__init__(parent)
        self._path = Path(path)
        self.path = self._path
        self.key = key if key is not None else str(self._path)
        self._cancel = False
        self.proc = None

    def cancel(self):
        """Kill the ffmpeg decode — see SilenceWorker.cancel."""
        self._cancel = True
        _kill_probe(self.proc)

    def _adopt(self, proc):
        self.proc = proc
        if self._cancel:
            _kill_probe(proc)

    def run(self):
        try:
            times = detect_pd_highlights(self._path, on_proc=self._adopt)
            if self._cancel:
                return
            if times is None:
                raise OSError("no audio decoded")
            self.done.emit(self.key, times)
        except Exception as exc:
            log.warning("🐂 Paso Doble highlight detection failed\n"
                        "file: %s\n"
                        "error: %s", self._path, exc)
            self.error.emit(self.key, str(exc))
