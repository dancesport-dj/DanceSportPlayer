"""The presenter window's building blocks: the scrolling labels, the progress bar and the timetable view."""
from datetime import datetime, timedelta

from PySide6.QtCore import (
    QRectF,
    Qt,
    QTimer,
)
from PySide6.QtGui import (
    QColor,
    QFontMetrics,
    QPainter,
    QPixmap,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from planner import i18n
from shared.appearance.presenter_theme import DEFAULT_KEY, logo_paths, theme_for


def baseline_pads(mono, text) -> tuple:
    """Top padding for two fonts so their first lines sit on one baseline.

    A label aligned to the top of its box draws its first line one ascent down,
    and two faces set to the same pixel size do not share an ascent: Consolas
    at 33 px rises 30, Segoe UI 36. Top-align both and the time stands six
    pixels above the line it belongs to — small, and impossible to un-see once
    noticed. Pad whichever of them starts higher by the difference."""
    d = QFontMetrics(mono).ascent() - QFontMetrics(text).ascent()
    return max(0, -d), max(0, d)

def _qcolor(spec: str) -> QColor:
    """A theme colour as a QColor, including the `rgba(r,g,b,a)` form QColor
    itself doesn't parse (it wants the alpha as a byte, CSS wants a fraction)."""
    s = str(spec).strip()
    if s.lower().startswith("rgba("):
        parts = [p.strip() for p in s[5:s.rindex(")")].split(",")]
        r, g, b = (int(float(p)) for p in parts[:3])
        a = float(parts[3]) if len(parts) > 3 else 1.0
        return QColor(r, g, b, int(round(a * 255)) if a <= 1 else int(a))
    return QColor(s)

class Label(QLabel):
    """A QLabel that shows its text as text. The default AutoText would render
    a file name or a typed programme line such as `<img src="file:///...">` as
    rich text on the hall screen."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setTextFormat(Qt.TextFormat.PlainText)

class ScrollLabel(Label):
    """A line that scrolls sideways when it is too long for the screen.

    Nothing is cut off and nothing shrinks: the whole title reaches the floor,
    it just takes a moment. Short lines are plain labels — the scroll timer
    only runs while something really doesn't fit."""

    GAP = 120        # px of clear space before the text comes round again
    STEP_MS = 30
    STEP_PX = 2

    ICON_GAP = 0.25   # air between an icon and its word, in icon widths

    def __init__(self, color: str, css: str = "", parent=None):
        super().__init__(parent)
        self.color = QColor(color)
        self.css = css
        self.full = ""
        self.icon = None
        self.offset = 0
        self.setStyleSheet(f"color:{color};{css}")
        # Ignored: at these font sizes one album-length title would otherwise
        # widen the window right off the screen.
        self.setSizePolicy(QSizePolicy.Policy.Ignored,
                           QSizePolicy.Policy.Preferred)
        self.timer = QTimer(self)
        self.timer.setInterval(self.STEP_MS)
        self.timer.timeout.connect(self._advance)

    def full_text(self) -> str:
        return self.full

    def set_color(self, color: str):
        """Recolour the line (the last seconds of a title blink red)."""
        if QColor(color) != self.color:
            self.restyle(color)

    def restyle(self, color: str, css: str | None = None):
        """Colour and, on a theme change, the rest of the line's CSS too."""
        if css is not None:
            self.css = css
        self.color = QColor(color)
        self.setStyleSheet(f"color:{color};{self.css}")
        self.update()

    def set_full_text(self, text: str):
        if text != self.full:
            self.full = text
            self.offset = 0
            # Every line this label carries is data — the song, the artist, the
            # dance, the one played before. `QLabel.setText` is translated on
            # its way into Qt, and a track really called "Time" would come out
            # as "Zeit" on the screen the hall is reading.
            with i18n.verbatim():
                super().setText(text)
        self.sync_scroll()

    def set_icon(self, pixmap):
        """A glyph in front of the word, on the same line (the break's ⏸).
        `None` takes it away again. Beside the text, not over it: stacked, the
        two together are a head taller than the hero line is meant to be."""
        if pixmap is self.icon:
            return
        self.icon = pixmap
        self.sync_scroll()   # …which repaints

    def icon_width(self) -> int:
        """What the icon costs the text — itself plus the air behind it."""
        if self.icon is None:
            return 0
        dpr = self.icon.devicePixelRatio() or 1.0
        w = self.icon.width() / dpr
        return int(w * (1 + self.ICON_GAP))

    def _text_width(self) -> int:
        return (QFontMetrics(self.font()).horizontalAdvance(self.full)
                + self.icon_width())

    def sync_scroll(self):
        """Start / stop the scroll for the current text, font and width."""
        if self._text_width() > self.width():
            if not self.timer.isActive():
                self.timer.start()
        else:
            self.timer.stop()
            self.offset = 0
        self.update()

    def _advance(self):
        self.offset = (self.offset + self.STEP_PX) % max(
            1, self._text_width() + self.GAP)
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.sync_scroll()

    def _draw_run(self, p: QPainter, x: int, span: int):
        """One pass of icon + text, with its left edge at x."""
        if self.icon is not None:
            dpr = self.icon.devicePixelRatio() or 1.0
            h = self.icon.height() / dpr
            p.drawPixmap(int(x), int((self.height() - h) / 2), self.icon)
        p.drawText(x + self.icon_width(), 0, span, self.height(),
                   int(Qt.AlignmentFlag.AlignVCenter
                       | Qt.AlignmentFlag.AlignLeft), self.full)

    def paintEvent(self, event):
        if self.icon is None and not self.timer.isActive():
            super().paintEvent(event)   # fits — plain label, honours alignment
            return
        span = self._text_width() + self.GAP
        p = QPainter(self)
        p.setFont(self.font())
        p.setPen(self.color)
        if self.timer.isActive():
            for x in (-self.offset, -self.offset + span):
                self._draw_run(p, x, span)
            return
        # Icon and word are centred as one block — the icon is part of the
        # line, so the pair sits where the word alone would have.
        self._draw_run(p, int((self.width() - self._text_width()) / 2), span)

class ProgressBar(QWidget):
    """How far the title has run, as the iPad app's capsule: a dim track with
    a white fill. Read-only — this screen presents, it doesn't scrub."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.frac = 0.0
        self.track = QColor(255, 255, 255, 51)     # white @ 20 %
        self.fill = QColor("#ffffff")
        self.setFixedHeight(8)

    def set_colors(self, track: str, fill: str):
        self.track = _qcolor(track)
        self.fill = QColor(fill)
        self.update()

    def set_fraction(self, frac: float):
        frac = max(0.0, min(1.0, float(frac)))
        if abs(frac - self.frac) > 0.001:
            self.frac = frac
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.PenStyle.NoPen)
        r = self.height() / 2
        p.setBrush(self.track)
        p.drawRoundedRect(QRectF(0, 0, self.width(), self.height()), r, r)
        if self.frac > 0:
            p.setBrush(self.fill)
            p.drawRoundedRect(
                QRectF(0, 0, self.width() * self.frac, self.height()), r, r)

class TimetableView(QWidget):
    """🕒 The evening's running order as the presenter's second page.

    One row per entry: the time in the mono face on the left, what happens next
    to it, an optional note under that. The row the evening is standing on is
    the accent colour, everything before it is spent and greyed — the same
    reading the up-next column already uses, so the two pages answer "where are
    we" in one language.

    It builds its rows when it is handed a timetable and sizes them off the
    window height: a programme of twelve lines has to fit the same screen a
    programme of four does."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.table = None
        self.theme = theme_for(DEFAULT_KEY)
        # Which rows were last drawn as (stood on, happening) — -2 = never
        # drawn. Two numbers because the accent can go out while the evening
        # keeps standing where it stands.
        self.cur = -2
        # How far the page's reading of the clock is moved from the machine's.
        # Zero on a normal evening; see `set_now_offset`.
        self.offset = timedelta()
        self.rows = []     # (row widget, time lbl, what lbl, note lbl or None)
        self.entry_at = []  # for each of them, its place in table.entries

        self.lyt = lyt = QVBoxLayout(self)
        lyt.setContentsMargins(0, 0, 0, 0)
        lyt.setSpacing(0)
        # No stretch above the mark: the page stands at the top of the screen
        # and the air is left under it, where the lines are. Centred, the
        # heading came down into the middle of the screen and took the rows
        # with it.
        # 💍 The theme's mark, crowning the heading. Two labels rather than one
        # composed image: the rings and the lettering are separate files and
        # want different heights, the way the print pieces set them.
        self.logo_lbls = []
        for _ in range(2):
            lbl = Label()
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setVisible(False)
            lyt.addWidget(lbl)
            self.logo_lbls.append(lbl)
        self.logo_src = []     # the QPixmaps at full size, scaled per repaint
        self.title_lbl = Label("")
        self.title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lyt.addWidget(self.title_lbl)
        lyt.addSpacing(10)
        self.col = QWidget()
        self.col_lyt = QVBoxLayout(self.col)
        self.col_lyt.setContentsMargins(0, 0, 0, 0)
        self.col_lyt.setSpacing(0)
        # …and under the rows, the sign that the evening goes on below them.
        # Four lines out of twelve look like the whole programme otherwise, and
        # a guest reading "Mitternachtssnack" as the last thing of the night is
        # reading the window, not the evening. Shaped like a row so it stands
        # under the same column: an empty time cell, then the mark.
        self.more = QWidget()
        ml = QHBoxLayout(self.more)
        ml.setContentsMargins(0, 6, 0, 6)
        ml.setSpacing(18)
        self.more_pad = Label("")
        self.more_lbl = Label("…")
        ml.addWidget(self.more_pad)
        ml.addWidget(self.more_lbl, 1)
        self.col_lyt.addWidget(self.more)
        centred = QHBoxLayout()
        centred.addStretch(1)
        centred.addWidget(self.col)
        centred.addStretch(1)
        lyt.addLayout(centred)
        lyt.addStretch(1)

    def set_timetable(self, table):
        """Take a new programme and rebuild the rows for it."""
        self.table = table
        # The programme's own name, typed by whoever built it — data, not chrome.
        with i18n.verbatim():
            self.title_lbl.setText(table.title if table is not None else "")
        for row, *_ in self.rows:
            row.setParent(None)
        self.rows, self.entry_at = [], []
        for i, entry in enumerate(table.entries if table is not None else []):
            if not (entry.time.strip() or entry.what.strip()):
                continue        # a blank line typed and left behind
            self.rows.append(self._build_row(entry))
            self.entry_at.append(i)
        # Last in the column again, whatever was added above it.
        self.col_lyt.removeWidget(self.more)
        self.col_lyt.addWidget(self.more)
        self.cur = -2
        self.apply_theme(self.theme)

    def _build_row(self, entry):
        row = QWidget()
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, 6, 0, 6)
        rl.setSpacing(18)
        time_lbl = Label(entry.time)
        time_lbl.setAlignment(Qt.AlignmentFlag.AlignRight
                              | Qt.AlignmentFlag.AlignTop)
        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        what_lbl = Label(entry.what)
        what_lbl.setSizePolicy(QSizePolicy.Policy.Ignored,
                               QSizePolicy.Policy.Preferred)
        col.addWidget(what_lbl)
        note_lbl = None
        if entry.note.strip():
            note_lbl = Label(entry.note)
            note_lbl.setSizePolicy(QSizePolicy.Policy.Ignored,
                                   QSizePolicy.Policy.Preferred)
            col.addWidget(note_lbl)
        rl.addWidget(time_lbl)
        rl.addLayout(col, 1)
        self.col_lyt.addWidget(row)
        return (row, time_lbl, what_lbl, note_lbl)

    def set_column_width(self, width: int):
        """The same centred column the up-next list stands in, so the two pages
        line up rather than jumping sideways under the fade."""
        self.col.setFixedWidth(width)

    def apply_theme(self, theme):
        self.theme = theme
        # The heading is the page's own name, not a caption under something —
        # so it takes the theme's strong text colour, the same one the rows
        # still to come are set in, rather than the grey of a subtitle.
        self.title_lbl.setStyleSheet(f"color:{theme.hero};font-weight:600;")
        self._load_logo(theme)
        self.more_lbl.setStyleSheet(f"color:{theme.sub};")
        self.cur = -2    # every row's colour is the theme's — redraw all
        self.sync_now()

    def _load_logo(self, theme):
        """Read the theme's marks once, at full size. They are re-scaled on
        every font pass, and scaling down from the original each time is what
        keeps the thin gold rings from going to mush."""
        self.logo_src = []
        for path in logo_paths(theme):
            pix = QPixmap(str(path))
            if not pix.isNull():
                self.logo_src.append(pix)
        for i, lbl in enumerate(self.logo_lbls):
            if i >= len(self.logo_src):
                lbl.clear()
                lbl.setVisible(False)

    def _window_start(self, cur: int) -> int:
        """The first of the rows the screen shows.

        Anchored one line behind the evening, and pulled back off the end so
        the block stays full: the last line of a programme standing alone under
        the heading reads as a screen that has lost its content."""
        return max(0, min(cur - presenter.TT_PAST, len(self.rows) - presenter.TT_ROWS))

    def set_now_offset(self, offset):
        """Run the page on a clock of its own, `offset` away from the machine's.

        An evening that started late is the reason: told "it is only 20:00" at
        20:45, the page carries that three-quarter hour for the rest of the
        night rather than standing still on one minute. None puts it back on
        the machine's clock."""
        self.offset = offset or timedelta()
        self.cur = -2     # the clock moved under it — redraw
        self.sync_now()

    def sync_now(self, now=None):
        """Recolour for the wall clock and move the window with it: the row the
        evening stands on, the one behind it spent, the next two still to come,
        and the rest of the programme off the screen under a "…". Cheap and
        idempotent — nothing is touched while the clock says the same thing.

        One row carries the accent and it is the row that has begun and not
        ended — it holds the window, and it keeps the gold until something
        else takes it. Which rows are behind it is a second answer, not the
        same one: an opening dance written under the party it happens inside
        is over while the party runs on, so it is drawn spent even though it
        stands below the line with the accent."""
        # The offset moves the reading, not the source: a time handed in is
        # shifted the same way the machine's clock is, so the page answers on
        # one clock however it was asked.
        now = (now or datetime.now()) + self.offset
        if self.table is not None:
            cur, spent = self.table.state(now)
        else:
            cur, spent = -1, set()
        key = (cur, tuple(sorted(spent)))
        if key == self.cur:
            return
        self.cur = key
        # The clock answers in entries, the screen holds rows, and the rows
        # skip whatever was typed and cleared again — so the answers are
        # carried across before they colour anything.
        cur = self.entry_at.index(cur) if cur in self.entry_at else -1
        spent = {self.entry_at.index(i) for i in spent if i in self.entry_at}
        first = self._window_start(cur)
        self.more.setVisible(first + presenter.TT_ROWS < len(self.rows))
        t = self.theme
        for i, (row, time_lbl, what_lbl, note_lbl) in enumerate(self.rows):
            row.setVisible(first <= i < first + presenter.TT_ROWS)
            if i == cur:
                col, weight = t.up, "700"
            elif i in spent:
                col, weight = t.past, "400"
            else:
                col, weight = t.hero, "400"
            time_lbl.setStyleSheet(f"color:{t.up if i == cur else t.sub};")
            what_lbl.setStyleSheet(f"color:{col};font-weight:{weight};")
            if note_lbl is not None:
                note_lbl.setStyleSheet(
                    f"color:{t.past if i in spent else t.sub};")

    def apply_fonts(self, h: int, scale: float):
        """Size the page off the window height — and off how many rows there
        are: twelve lines have to stand on the same screen four do, so the rows
        give up size before the column gives up a line."""
        title_px = max(9, int(h * 0.075 * scale))
        logo_h = self._scale_logo(h, scale)
        top = max(6, int(h * 0.035 * scale))
        self.lyt.setContentsMargins(0, top, 0, 0)
        # Off what the screen shows, not off what was typed: the window holds
        # five lines however long the programme is, so the tenth entry no longer
        # costs the first five their size.
        n = max(1, min(len(self.rows), presenter.TT_ROWS))
        # What those rows weigh, in units of the type size being looked for: a
        # line each, plus 0.62 of a line again under every one that carries a
        # note. Sizing off that rather than off a fraction guessed for the
        # average row is what lets the type fill the screen — five lines of
        # which two carry a note leave room for a good deal more than five
        # that do not.
        #
        # Counted over the whole programme rather than over the five on the
        # screen, and capped at five: the window moves through the evening, and
        # a size that depended on which notes it happened to be standing over
        # would change under the hall for no reason it could see.
        notes = min(n, sum(1 for r in self.rows if r[3] is not None))
        # The "…" costs a line of its own whenever the programme is longer than
        # the window. Counted off the programme rather than off whether it is
        # showing this minute, for the same reason the notes are: the size must
        # not change under the hall as the window moves.
        more = 1 if len(self.rows) > presenter.TT_ROWS else 0
        weight = (n + more) * presenter.LINE + notes * presenter.LINE * 0.62
        pad = (n + more) * 12   # the 6 px above and below each row
        # What the page has left after the mark, the heading and their air.
        # 0.88 of the window rather than all of it: the foot row and the bar
        # take the rest, and the model above is an estimate — measured, a
        # programme whose every line carries a note lands ten pixels inside
        # the page at 1280×720 and one at 1920×1080. Anything over and the
        # last line of the evening is cut off at the bottom of the screen.
        room = max(1, int(h * 0.88 * scale)
                   - top - int(title_px * presenter.LINE) - 10 - logo_h - pad)
        row_px = max(9, min(int(h * 0.075 * scale), int(room / weight)))
        f = self.title_lbl.font()
        f.setPixelSize(title_px)
        f.setFamilies(list(self.theme.hero_families) or [self.font().family()])
        self.title_lbl.setFont(f)
        for _row, time_lbl, what_lbl, note_lbl in self.rows:
            for lbl, px in ((time_lbl, row_px), (what_lbl, row_px),
                            (note_lbl, max(9, int(row_px * 0.62)))):
                if lbl is None:
                    continue
                lf = lbl.font()
                lf.setPixelSize(px)
                # The time's own face, carried on the font rather than left to
                # the stylesheet: the baseline below is measured off this font,
                # and a family that only arrives with the polish is not in it
                # yet when it is measured.
                if lbl is time_lbl:
                    lf.setFamilies(list(presenter.MONO))
                lbl.setFont(lf)
            # …and the two of them on one line, which the mono face otherwise
            # breaks by rising less far than the one beside it.
            t_pad, w_pad = baseline_pads(time_lbl.font(), what_lbl.font())
            time_lbl.setContentsMargins(0, t_pad, 0, 0)
            what_lbl.setContentsMargins(0, w_pad, 0, 0)
        # One width for every time, so the column is a column — but taken from
        # the widest one actually typed, not from "HH:MM": "ca. 02 Uhr" is a
        # time somebody really writes, and it may not come out as ". 02 Uhr".
        mf = self.more_lbl.font()
        mf.setPixelSize(row_px)
        self.more_lbl.setFont(mf)
        wide = max((lbl.sizeHint().width() for _r, lbl, *_ in self.rows),
                   default=0)
        wide = max(wide, int(row_px * 4.2))
        for _row, time_lbl, *_ in self.rows:
            time_lbl.setFixedWidth(wide)
        # The mark stands where the names do, not where the times do.
        self.more_pad.setFixedWidth(wide)

    def _scale_logo(self, h: int, scale: float) -> int:
        """Fit the theme's marks to the window and say how much height they
        took, so the rows can be sized off what is left. The rings get more room
        than the lettering — they are the taller shape, and a name set as big as
        the rings stops being a mark and becomes a second heading."""
        total = 0
        for i, lbl in enumerate(self.logo_lbls):
            if i >= len(self.logo_src):
                continue
            src = self.logo_src[i]
            want = max(12, int(h * (0.14 if i == 0 else 0.055) * scale))
            # Scale at the device ratio and tell Qt about it, or the thin gold
            # ring lands on a low-res pixmap and stipples on a HiDPI screen.
            dpr = self.devicePixelRatioF() or 1.0
            pix = src.scaledToHeight(int(want * dpr),
                                     Qt.TransformationMode.SmoothTransformation)
            pix.setDevicePixelRatio(dpr)
            lbl.setPixmap(pix)
            lbl.setVisible(True)
            # Air under the last mark, so rings-over-lettering read as one
            # block and the heading below as the next. Without it all three
            # sit at the same distance and the mark stops being a mark.
            gap = int(want * 0.35) if i == len(self.logo_src) - 1 else 0
            lbl.setContentsMargins(0, 0, 0, gap)
            total += want + gap
        return total


# Imported last: player.presenter.presenter imports this module's code back, and the code
# above reads its names only when it runs, so either module can be imported first.
from player.presenter import presenter  # noqa: E402
