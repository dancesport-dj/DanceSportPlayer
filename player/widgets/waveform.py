"""〰 The waveform strip above the player card's seek bar.

The seek bar says where the song is; the strip says what is coming: a quiet
bridge, the break before a Paso Doble highlight, the dead air at the end that
the player skips anyway, and where the ⏳ fade-out of a timed cut begins.

The outline is decoded off the GUI thread. Not a QThread: quitting the app
while one still runs destroys it mid-run and takes the process down (the open
silence-probe issue), and a decode is not worth that risk. Two daemon threads, one that
reads the stored outlines and one that decodes, one title at a time each; they
die with the process instead, and hand the outline back through a signal,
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
    from planner.music.outline import Outline

log = logging.getLogger("dancesport.gui.waveform")

# Slices across the whole file; the strip is never wider than this in pixels
# on a desk monitor, and 600 floats per title is nothing to keep.
BINS = 600
# The outline needs no fidelity: 4 kHz decodes a song in a blink.
DECODE_SR = 4000
# What one slice of a part covers while a title is decoded: that of a
# three-minute title, so the strip hardly changes when the whole outline lands.
PART_SLICE_SECS = 0.3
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


def compute_outline(path: Path, part: Callable[[Outline, int], None]) -> Outline | None:
    """The outline of one file, or None when it cannot be decoded. While it is
    decoded, `part` gets the outline so far and the ms it covers."""
    from shared.audio.audio_probes import decode_pcm_mono, waveform_outline

    def on_part(samples):
        secs = samples.size / DECODE_SR
        so_far = waveform_outline(samples, min(BINS, max(1, round(secs / PART_SLICE_SECS))))
        if so_far:
            part(so_far, round(secs * 1000))
    return waveform_outline(decode_pcm_mono(path, DECODE_SR, on_part=on_part), BINS)


class WaveformLoader(QObject):
    """The outline per file: from the session, else — off the GUI thread — from
    the database or a decode that is then stored, so each title decodes only
    once. A stored title never waits for the decode of another one."""

    ready = Signal(str, object)     # path, Outline (None = could not decode)
    part = Signal(str, object, int)     # path, Outline so far, ms it covers

    def __init__(self, parent=None, compute=compute_outline,
                 cache_of: Callable[[], AudioCache | None] | None = None):
        super().__init__(parent)
        self.compute = compute
        # The window's AudioCache, looked up late: it arrives with the library.
        self.cache_of = cache_of or (lambda: None)
        self.cache: dict[str, Outline] = {}
        self.pending: set[str] = set()
        # Paths waiting for their outline, newest last: skipping
        # through a list wants the title it landed on, not the ones it passed.
        # Each thread ends when it has nothing to do and is started anew.
        self.waiting: list[str] = []
        # Titles to measure ahead, newest last: served once nothing waits.
        self.ahead: list[str] = []
        # Those of both queues the database was not asked for yet.
        self.unread: set[str] = set()
        self.lock = threading.Lock()
        self.reading = False
        self.decoding = False
        # First receiver, so the cache holds the outline before anyone asks again.
        self.ready.connect(self.store)

    def request(self, path: Path) -> Outline | None:
        """The outline if known this session, else None — and `ready` follows
        once read from the database or decoded."""
        key = str(path)
        if key in self.cache:
            return self.cache[key]
        self._enqueue(key, self.waiting)
        return None

    def prepare(self, path: Path):
        """Measure a title that is not on the deck yet, once nothing requested
        is waiting: the running title's strip comes first."""
        key = str(path)
        if key not in self.cache:
            self._enqueue(key, self.ahead)

    def _enqueue(self, key: str, queue: list[str]):
        """Hand `key` to the threads as the newest of `queue`. A title that
        waits already moves there, but never back from the requested ones."""
        with self.lock:
            if key in self.waiting and queue is self.ahead:
                return
            waits_in = next((q for q in (self.waiting, self.ahead) if key in q), None)
            if waits_in is not None:
                waits_in.remove(key)
            elif key in self.pending:   # being decoded, or about to land
                return
            else:
                self.pending.add(key)
                self.unread.add(key)
            queue.append(key)
        self._start_threads()

    def _start_threads(self):
        """Start each thread that has something to do and does not run."""
        with self.lock:
            read = bool(self.unread) and not self.reading
            decode = self._next_to_decode() is not None and not self.decoding
            self.reading = self.reading or read
            self.decoding = self.decoding or decode
        if read:
            threading.Thread(target=self._read_all, daemon=True,
                             name="waveform-read").start()
        if decode:
            threading.Thread(target=self._decode_all, daemon=True,
                             name="waveform-decode").start()

    def _next_to_read(self) -> str | None:
        """The newest title not looked up yet, the requested ones first."""
        return next((key for key in reversed(self.ahead + self.waiting)
                     if key in self.unread), None)

    def _next_to_decode(self) -> str | None:
        """The newest title not stored, the requested ones first. None while
        titles of its queue are still looked up: one of them may come first."""
        queue = self.waiting or self.ahead
        return queue[-1] if queue and self.unread.isdisjoint(queue) else None

    def _read_all(self):
        """On the reading thread: hand out what is stored; what is not stays
        in its queue for the decoding thread."""
        while True:
            with self.lock:
                key = self._next_to_read()
                if key is None:
                    self.reading = False
                    return
            outline = self._stored(Path(key))
            with self.lock:
                self.unread.discard(key)
                if outline is not None:
                    # Which queue is known only now: a request during the
                    # lookup moves a title measured ahead.
                    (self.waiting if key in self.waiting else self.ahead).remove(key)
            if outline is not None:
                self._land(key, outline)
            self._start_threads()

    def _decode_all(self):
        """On the decoding thread: one title after the other."""
        while True:
            with self.lock:
                key = self._next_to_decode()
                if key is None:
                    self.decoding = False
                    return
                (self.waiting or self.ahead).remove(key)
            outline = self._decode(key)
            if outline:     # None = no decode today, try again later
                self._put(key, outline)
            self._land(key, outline)

    def _land(self, key: str, outline: Outline | None):
        # RuntimeError: the card went away meanwhile.
        with contextlib.suppress(RuntimeError):
            self.ready.emit(key, outline)

    def _decode(self, key: str) -> Outline | None:
        def part(outline: Outline, ms: int):
            # RuntimeError: the card went away while it decoded.
            with contextlib.suppress(RuntimeError):
                self.part.emit(key, outline, ms)
        try:
            return self.compute(Path(key), part)
        except Exception as exc:        # a decode must never take the desk down
            log.warning("〰 Waveform decode failed\n"
                        "file: %s\n"
                        "error: %s", key, exc)
            return None

    def _stored(self, path: Path) -> Outline | None:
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

    def store(self, key: str, outline: Outline | None):
        """Runs on the GUI thread when `ready` lands: keep it for the session.
        A failed decode (None) is not kept: the next load of the title tries
        again, as _decode_all does not store it either."""
        self.pending.discard(key)
        if outline:
            self._remember(key, outline)

    def _put(self, key: str, outline: Outline):
        db = self.cache_of()
        if db is not None:
            try:
                db.put_waveform(Path(key), outline)
            except Exception as exc:
                log.warning("〰 Waveform not stored\n"
                            "file: %s\n"
                            "error: %s", key, exc)

    def _remember(self, key: str, outline: Outline):
        self.cache.pop(key, None)
        self.cache[key] = outline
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
        self.outline: Outline | None = None
        self.covers_ms: int | None = None   # a part reaches this far, None = the file
        self.kind = "average"  # ⚙ Settings: "average" level or "peaks"
        self.span = 0          # ms the strip spans (the seek bar's maximum)
        self.dur = 0           # ms of the whole file, which the outline covers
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

    def set_outline(self, outline: Outline | None, covers_ms: int | None = None):
        """The whole outline, or while it is decoded the part of the title up
        to `covers_ms`: the rest is flat until it comes."""
        self.outline = outline
        self.covers_ms = covers_ms
        self.heights = None
        self.update()

    def set_kind(self, kind: str | None):
        """What the strip draws: the "peaks", else the average level."""
        self.kind = "peaks" if kind == "peaks" else "average"
        self.heights = None
        self.update()

    @property
    def levels(self) -> list[float] | None:
        """The outline of the chosen kind, None while there is none."""
        if self.outline is None:
            return None
        return self.outline.peaks if self.kind == "peaks" else self.outline.average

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
        """The loudest slice under each pixel column, 0..1 — cached per size
        and span."""
        w = self.width()
        levels = self.levels or []
        key = (w, self.span, self.dur, id(self.outline), self.kind)
        if self.heights is not None and self.heights[0] == key:
            return self.heights[1]
        n = len(levels)
        out = []
        if n and self.dur > 0 and w > 0:
            per_ms = n / (self.covers_ms or self.dur)
            for x in range(w):
                a = int(self._ms_for(x) * per_ms)
                if self.covers_ms and a >= n:       # not decoded yet
                    out.append(0.0)
                    continue
                b = max(a + 1, int(self._ms_for(x + 1) * per_ms))
                out.append(max(levels[min(a, n - 1):min(b, n)] or [0.0]))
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
