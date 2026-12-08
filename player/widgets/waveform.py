"""〰 The waveform strip above the player card's seek bar.

The seek bar says where the song is; the strip says what is coming: a quiet
bridge, the break before a Paso Doble highlight, the dead air at the end that
the player skips anyway, and where the ⏳ fade-out of a timed cut begins.

The outline is decoded off the GUI thread. Not a QThread: quitting the app
while one still runs destroys it mid-run and takes the process down (the open
silence-probe issue), and a decode is not worth that risk. One daemon thread
reads the stored outline or decodes it, one title at a time; it
dies with the process instead, and hands the peaks back through a signal,
which Qt queues onto the GUI thread.
"""
import contextlib
import logging
import threading
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPolygonF
from PySide6.QtWidgets import QToolTip, QWidget

from player.widgets.player_parts import fmt_ms

if TYPE_CHECKING:
    from planner.music.audio_cache import AudioCache

log = logging.getLogger("dancesport.gui.waveform")

# Slices across the whole file; the strip is never wider than this in pixels
# on a desk monitor, and 600 floats per title is nothing to keep.
BINS = 600
# Peaks need no fidelity, only the outline: 4 kHz decodes a song in a blink.
DECODE_SR = 4000
# Titles of the session whose outline is already known (most recent last).
KEEP = 64

PLAYED = QColor("#5aa0ff")
AHEAD = QColor("#3d5578")
SILENCE = QColor(0, 0, 0, 110)
MARK = QColor("#b0762a")
MARK_ARMED = QColor("#ff9800")
FADE = QColor(216, 160, 160, 110)      # the card's fade-out colour, see-through
# 🌅 The fade-in, the fade-out's mirror in a dawn gold, and ⏩ where the title
# starts: a green line, the head it skips dimmed like skipped silence.
FADE_IN = QColor(240, 200, 110, 120)
START = QColor("#4caf50")
TROPHY = QColor("#ffc107")   # the 🥇 cup: where it went to the celebration
# The final seconds: the seek bar's red end warning, on the strip too.
PLAYED_END = QColor("#e53935")
AHEAD_END = QColor("#7a3035")
# Where playback is: a slim orange line with a cap at each edge — the caps
# make it read from across the desk and set it apart from a 🐂 mark.
HEAD = QColor("#ff9800")
HEAD_EDGE = QColor("#10141d")
HEAD_W = 1
CAP_W = 11
CAP_H = 6


def compute_peaks(path: Path) -> list[float]:
    """The outline of one file, or [] when it cannot be decoded."""
    from shared.audio.audio_probes import decode_pcm_mono, waveform_peaks
    return waveform_peaks(decode_pcm_mono(path, DECODE_SR), BINS)


class WaveformLoader(QObject):
    """Peaks per file: from the session, else — on the one worker thread —
    from the database or a decode that is then stored, so each title decodes
    only once."""

    ready = Signal(str, object)     # path, peaks ([] = could not decode)

    def __init__(self, parent=None, compute=compute_peaks,
                 cache_of: Callable[[], AudioCache | None] | None = None):
        super().__init__(parent)
        self.compute = compute
        # The window's AudioCache, looked up late: it arrives with the library.
        self.cache_of = cache_of or (lambda: None)
        self.cache: dict[str, list[float]] = {}
        self.pending: set[str] = set()
        # Paths waiting for the one worker thread, newest last: skipping
        # through a list wants the title it landed on, not the ones it passed.
        # The worker ends when nothing waits, the next request starts another.
        self.waiting: list[str] = []
        self.lock = threading.Lock()
        self.working = False
        # First receiver, so the cache holds the peaks before anyone asks again.
        self.ready.connect(self.store)

    def request(self, path: Path) -> list[float] | None:
        """The peaks if known this session, else None — and `ready` follows
        once read from the database or decoded."""
        key = str(path)
        if key in self.cache:
            return self.cache[key]
        if key not in self.pending:
            self.pending.add(key)
            with self.lock:
                self.waiting.append(key)
                start = not self.working
                self.working = True
            if start:
                threading.Thread(target=self._serve, daemon=True,
                                 name="waveform").start()
        return None

    def _serve(self):
        while True:
            with self.lock:
                if not self.waiting:
                    self.working = False
                    return
                key = self.waiting.pop()
            self._load(key)

    def _load(self, key: str):
        """On the worker thread: the stored outline, else a decode that is
        then stored."""
        peaks = self._stored(Path(key))
        if peaks is None:
            peaks = self._decode(key)
            if peaks:       # [] = no decode today, try again later
                self._put(key, peaks)
        # RuntimeError: the card went away while it decoded.
        with contextlib.suppress(RuntimeError):
            self.ready.emit(key, peaks)

    def _decode(self, key: str) -> list[float]:
        try:
            return self.compute(Path(key))
        except Exception as exc:        # a decode must never take the desk down
            log.warning("〰 Waveform decode failed\n"
                        "file: %s\n"
                        "error: %s", key, exc)
            return []

    def _stored(self, path: Path) -> list[float] | None:
        db = self.cache_of()
        if db is None:
            return None
        try:
            return db.get_waveform(path)
        except Exception as exc:        # a broken cache only costs the decode
            log.warning("〰 Stored waveform unreadable\n"
                        "file: %s\n"
                        "error: %s", path, exc)
            return None

    def store(self, key: str, peaks: list[float]):
        """Runs on the GUI thread when `ready` lands: keep it for the session.
        A failed decode ([]) is not kept: the next load of the title tries
        again, as _load does not store it either."""
        self.pending.discard(key)
        if peaks:
            self._remember(key, peaks)

    def _put(self, key: str, peaks: list[float]):
        db = self.cache_of()
        if db is not None:
            try:
                db.put_waveform(Path(key), peaks)
            except Exception as exc:
                log.warning("〰 Waveform not stored\n"
                            "file: %s\n"
                            "error: %s", key, exc)

    def _remember(self, key: str, peaks: list[float]):
        self.cache.pop(key, None)
        self.cache[key] = peaks
        while len(self.cache) > KEEP:
            self.cache.pop(next(iter(self.cache)))


class WaveformStrip(QWidget):
    """The outline across the same span as the seek bar: 0 to where playback
    actually ends (the cut, the stop, or the file's end)."""

    seekRequested = Signal(int)     # ms the user let go at
    scrubbed = Signal(int)          # ms under the mouse while it is held
    scrubCancelled = Signal()       # the scrub ended without a seek

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(34)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)     # the time under the mouse
        self.setToolTip(
            "The waveform of the title — what has played is blue, all of it\n"
            "red in the final seconds. The broad orange bar is where it plays.\n"
            "Shaded: silence the player skips · thin orange: Paso Doble\n"
            "highlights · red-tinted: the fade-out of a timed cut · gold: the\n"
            "fade-in · green line: where the title starts · golden line: where\n"
            "a final's title faded out into the celebration.\n"
            "Click to jump there.")
        self.peaks: list[float] | None = None
        self.span = 0          # ms the strip spans (the seek bar's maximum)
        self.dur = 0           # ms of the whole file, which the peaks cover
        self._pos = 0
        self.silences: list[tuple[float, float]] = []
        self.marks: list[int] = []
        self.armed: int | None = None
        self.fade_at: int | None = None
        self.start_at = 0      # ms where the title starts, 0 = the top
        self.fade_in_end: int | None = None    # ms the fade-in is through
        self.celebrate_at: int | None = None   # ms it went to the celebration
        self.ending = False    # in the final seconds: drawn red
        self.heights: tuple | None = None     # (key, per-pixel heights)
        self.scrubbing = False     # the mouse holds the playhead

    # ── Fed by the card ──

    def set_peaks(self, peaks):
        self.peaks = list(peaks) if peaks is not None else None
        self.heights = None
        self.update()

    def set_span(self, span_ms: int, dur_ms: int):
        span, dur = max(0, int(span_ms)), max(0, int(dur_ms))
        if (span, dur) != (self.span, self.dur):
            self.span, self.dur = span, dur
            self.heights = None
            self.update()

    def set_position(self, ms: int):
        if self.scrubbing:     # the mouse has the playhead, not playback
            return
        self._move_head(ms)

    def _move_head(self, ms: int):
        before = self._x_for(self._pos)
        self._pos = max(0, int(ms))
        if self._x_for(self._pos) != before:     # repaint only when it moves
            self.update()

    def set_silences(self, spans_secs):
        self.silences = [(float(a), float(b)) for a, b in (spans_secs or [])]
        self.update()

    def set_marks(self, marks_ms, armed_ms=None):
        self.marks = [int(m) for m in (marks_ms or [])]
        self.armed = int(armed_ms) if armed_ms else None
        self.update()

    def set_fade_start(self, ms):
        self.fade_at = int(ms) if ms is not None else None
        self.update()

    def set_start(self, start_ms, fade_in_end_ms=None):
        """⏩ Where the title starts (file ms, 0 = the top) and 🌅 where its
        fade-in is through (None = no fade-in)."""
        self.start_at = max(0, int(start_ms or 0))
        self.fade_in_end = (int(fade_in_end_ms)
                             if fade_in_end_ms is not None else None)
        self.update()

    def set_celebrate_mark(self, ms):
        """🥇 Where the title faded out and went to the celebration (file ms,
        None = it did not)."""
        ms = int(ms) if ms is not None else None
        if ms != self.celebrate_at:
            self.celebrate_at = ms
            self.update()

    def set_ending(self, on: bool):
        """Red while the title is in its final seconds, like the seek bar."""
        on = bool(on)
        if on != self.ending:
            self.ending = on
            self.update()

    # ── Geometry ──

    def _x_for(self, ms: float) -> int:
        if self.span <= 0:
            return 0
        return round(min(1.0, max(0.0, ms / self.span)) * self.width())

    def _ms_for(self, x: float) -> int:
        w = max(1, self.width())
        return round(min(1.0, max(0.0, x / w)) * self.span)

    def _column_heights(self) -> list[float]:
        """The peak under each pixel column, 0..1 — cached per size and span."""
        w = self.width()
        key = (w, self.span, self.dur, id(self.peaks))
        if self.heights is not None and self.heights[0] == key:
            return self.heights[1]
        peaks = self.peaks or []
        n = len(peaks)
        out = []
        if n and self.dur > 0 and w > 0:
            per_ms = n / self.dur
            for x in range(w):
                a = int(self._ms_for(x) * per_ms)
                b = max(a + 1, int(self._ms_for(x + 1) * per_ms))
                out.append(max(peaks[min(a, n - 1):min(b, n)] or [0.0]))
        self.heights = (key, out)
        return out

    # ── Qt ──

    # Scrubbed like the seek bar: the playhead follows the held mouse —
    # clamped, so a drag off the left edge is the very start — and the
    # player seeks once, where the mouse lets go.

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.span > 0:
            self.scrubbing = True
            self._scrub_to(event)
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.span > 0:
            QToolTip.showText(event.globalPosition().toPoint(),
                              fmt_ms(self._ms_for(event.position().x())), self)
        if self.scrubbing:
            if not event.buttons() & Qt.MouseButton.LeftButton:
                # The grab was lost (a dialog took the mouse): no release
                # will come, so the scrub ends here, without a seek.
                self.cancel_scrub()
                return
            self._scrub_to(event)
            return
        super().mouseMoveEvent(event)

    def cancel_scrub(self):
        """End a scrub in progress without seeking: playback has the playhead
        again. For a lost grab, a hidden strip, another title loading."""
        if self.scrubbing:
            self.scrubbing = False
            self.scrubCancelled.emit()

    def hideEvent(self, event):
        self.cancel_scrub()
        super().hideEvent(event)

    def mouseReleaseEvent(self, event):
        if self.scrubbing and event.button() == Qt.MouseButton.LeftButton:
            self.scrubbing = False
            ms = self._ms_for(event.position().x())
            self._move_head(ms)
            self.seekRequested.emit(ms)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def _scrub_to(self, event):
        ms = self._ms_for(event.position().x())
        self._move_head(ms)
        self.scrubbed.emit(ms)
        event.accept()

    def event(self, event):
        """A moving mouse gets the bare time; at rest the explanation joins it."""
        if event.type() == QEvent.Type.ToolTip and self.span > 0:
            time = fmt_ms(self._ms_for(event.pos().x()))
            QToolTip.showText(event.globalPos(),
                              f"{time}\n\n{self.toolTip()}", self)
            return True
        return super().event(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setPen(Qt.PenStyle.NoPen)
        w, h = self.width(), self.height()
        mid = h / 2
        heights = self._column_heights()
        head = self._x_for(self._pos)
        played, ahead = ((PLAYED_END, AHEAD_END) if self.ending
                         else (PLAYED, AHEAD))
        if heights:
            for x, v in enumerate(heights):
                bar = max(1.0, v * (h - 4))
                p.setBrush(played if x < head else ahead)
                p.drawRect(QRectF(x, mid - bar / 2, 1, bar))
        else:
            # Not decoded (yet): a hairline, so the strip is not a hole.
            p.setBrush(ahead)
            p.drawRect(QRectF(0, mid - 0.5, w, 1))
        p.setBrush(SILENCE)
        for a, b in self.silences:
            xa, xb = self._x_for(a * 1000), self._x_for(b * 1000)
            if xb > xa:
                p.drawRect(QRectF(xa, 0, xb - xa, h))
        if self.fade_at is not None and 0 <= self.fade_at < self.span:
            xa = self._x_for(self.fade_at)
            grad = QLinearGradient(xa, 0, w, 0)
            grad.setColorAt(0.0, QColor(FADE.red(), FADE.green(), FADE.blue(), 0))
            grad.setColorAt(1.0, FADE)
            p.setBrush(grad)
            p.drawRect(QRectF(xa, 0, w - xa, h))
        self._paint_start(p, h)
        if self.celebrate_at is not None and 0 < self.celebrate_at <= self.span:
            p.setBrush(TROPHY)
            p.drawRect(QRectF(self._x_for(self.celebrate_at) - 1, 0, 2, h))
        for m in self.marks:
            if not 0 <= m <= self.span:
                continue
            hot = self.armed is not None and m == self.armed
            mw = 3 if hot else 2
            p.setBrush(MARK_ARMED if hot else MARK)
            p.drawRect(QRectF(self._x_for(m) - mw / 2, 0, mw, h))
        if self.span > 0:
            self._paint_head(p, min(max(head, 1), w - 1), h)
        p.end()

    def _paint_start(self, p: QPainter, h: int):
        """🌅 The fade-in, tinted from the start and clearing as it comes up,
        and ⏩ the start itself: the skipped head dimmed, a green line."""
        xs = self._x_for(self.start_at)
        if self.fade_in_end is not None and self.fade_in_end > self.start_at:
            xe = self._x_for(self.fade_in_end)
            grad = QLinearGradient(xs, 0, xe, 0)
            grad.setColorAt(0.0, FADE_IN)
            grad.setColorAt(1.0, QColor(FADE_IN.red(), FADE_IN.green(),
                                        FADE_IN.blue(), 0))
            p.setBrush(grad)
            p.drawRect(QRectF(xs, 0, xe - xs, h))
        if self.start_at > 0 and xs > 0:
            p.setBrush(SILENCE)
            p.drawRect(QRectF(0, 0, xs, h))
            p.setBrush(START)
            p.drawRect(QRectF(xs - 1, 0, 2, h))

    def _paint_head(self, p: QPainter, x: float, h: int):
        """The playhead: an orange line the full height, capped top and bottom
        by a small triangle, outlined dark so it stands out on blue and red."""
        p.setPen(HEAD_EDGE)
        p.setBrush(HEAD)
        # The outline takes a pixel each side; the orange inside is HEAD_W.
        p.drawRect(QRectF(x - HEAD_W // 2 - 1, 0, HEAD_W + 1, h - 1))
        half = CAP_W / 2
        p.drawPolygon(QPolygonF([QPointF(x - half, 0), QPointF(x + half, 0),
                                 QPointF(x, CAP_H)]))
        p.drawPolygon(QPolygonF([QPointF(x - half, h - 1),
                                 QPointF(x + half, h - 1),
                                 QPointF(x, h - 1 - CAP_H)]))
        p.setPen(Qt.PenStyle.NoPen)
