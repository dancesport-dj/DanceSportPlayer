"""🖼 A presenter theme made from a picture of the user's own.

A flyer, a screenshot or a photo of the evening's decoration fills the
presenter screen, under a veil, and the lines are set in colours that read on
it: dark type under a light veil on a light picture, light type under a dark
veil on a dark one, and the accent (the next dance, the progress bar) in the
picture's own main colour. Marcel, 2026-12-18: "allow a sceenshot as
background for theme of the presenter. f.e. i want it made for the
winterwonderland"; his picks: one picture theme chosen in ⚙ Settings →
🎨 Look, the picture filling the screen under a veil.

Qt reads and measures the picture, not PIL: the player build ships without
PIL, and Qt's own JPEG and PNG readers are there for the cover art anyway.
"""
import base64
import hashlib
import json
import logging
import re
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QColor, QFontDatabase, QImage

from planner import config
from planner.music.paths import is_foreign_network, is_probeable
from shared.appearance.presenter_theme import (
    DEFAULT_KEY,
    PICTURE_KEY,
    PICTURE_LABEL,
    THEMES,
    Theme,
    theme_for,
)

log = logging.getLogger("dancesport.gui.presenter")

# Where a chosen picture is kept: a copy, so the flyer may leave the desktop.
PICTURE_DIR = config.PRESENTER_PICTURE_DIR
PICTURE_FILTER = f"Pictures ({' '.join('*' + ext for ext in config.PICTURE_EXTS)})"

MAX_STEM = 100         # of a kept picture's file name; Windows ends at 255 with the rest
SAMPLE = 48            # the picture is measured at 48×48 pixels
LIGHT_FROM = 0.5       # mean luminance from which a picture counts as light
SATURATED = 0.2        # a pixel with less saturation has no colour to give
COLOURED_SHARE = 0.05  # below this share of coloured pixels: the fallback accent
HUE_BINS = 12          # 30° each

# Veils over the picture, #AARRGGBB: 55 % white or black.
LIGHT_VEIL = "#8cffffff"
DARK_VEIL = "#8c000000"
VEIL_ALPHA = 0x8c / 255

# 🤖 The AI's colours and font. The picture goes to it at most STYLE_SIDE
# pixels long, as a JPEG. Each colour must keep a WCAG contrast against the
# veiled picture: the text as body text, the accent as large type and bars.
STYLE_SIDE = 1024
STYLE_QUALITY = 85
TEXT_CONTRAST = 4.5
ACCENT_CONTRAST = 3.0
HEX_COLOUR = re.compile(r"#[0-9a-fA-F]{6}")
STYLE_SYSTEM = (
    "You dress a full-screen display for a dance evening. The picture you are "
    "shown fills the screen under a %(veil)s veil. On it stand the dance now "
    "playing in big letters, the song title, the playing time and the next "
    "dances. Answer with one JSON object and nothing else: "
    '{"text": "#rrggbb", "secondary": "#rrggbb", "accent": "#rrggbb", '
    '"font": "<family>"}. text: the dance name and the times. secondary: song '
    "titles and headings. accent: the next dance and the progress bar, taken "
    "from the picture's own colours. All three are %(ink)s, so they read on "
    "the %(veil)s veil from across the hall.")
STYLE_ASK = ("Pick the font for the dance name from these installed fonts. It "
             "suits the picture's mood and reads from far away:\n")

# 🤖 The flyer painted again by an image model: wide, and without its text.
LANDSCAPE_MODEL = "google/gemini-3.1-flash-image"
LANDSCAPE_PROMPT = (
    "Turn this event flyer into a wide 16:9 background picture for a projector "
    "screen at a dance evening. Keep its scenery, colours, light and mood, and "
    "extend the scene to the wide format. Remove all text completely: titles, "
    "dates, times, prices, names, logos and any other lettering or numbers. "
    "Leave no letters anywhere. Keep the middle calm, without strong detail, "
    "because big text will be set over it.")


def chosen_theme(key, picture: str = "", style: dict | None = None) -> Theme:
    """The theme the settings name. The picture theme without a readable
    picture is the default one: a lost file costs the picture, not the screen.
    A `style` the AI made for this picture dresses it (see `styled`). A
    theme of your own whose picture is gone is the default one too."""
    if key != PICTURE_KEY:
        theme = theme_for(key)
        if theme.picture and not is_probeable(theme.picture):
            log.warning("🖼 Presenter picture missing\n"
                        "theme: %s\n"
                        "file: %s", theme.key, theme.picture)
            return THEMES[DEFAULT_KEY]
        return theme
    made = picture_theme(picture) if picture else None
    return styled(made, style) if made else THEMES[DEFAULT_KEY]


def styled(theme: Theme, style) -> Theme:
    """`theme` in the AI's colours and font. A style made for another picture
    is ignored, and a colour that would not read on the veil keeps the derived
    one: that field only, the rest of the answer still counts."""
    if not isinstance(style, dict) or style.get("picture") != theme.picture:
        return theme
    light = theme.veil == LIGHT_VEIL
    changes = {}
    if text := _readable(style.get("text"), light, TEXT_CONTRAST):
        changes.update(hero=text, left=text)
    if secondary := _readable(style.get("secondary"), light, TEXT_CONTRAST):
        changes["sub"] = secondary
    if accent := _readable(style.get("accent"), light, ACCENT_CONTRAST):
        changes.update(up=accent, fill=accent)
    if isinstance(font := style.get("font"), str) and font:
        # Alone in the chain: a venue PC without it sets the line in the
        # system font, as for any theme whose font is missing.
        changes["hero_families"] = (font,)
    return replace(theme, **changes)


def style_question(path: str, families: list[str]) -> tuple[str, list[dict]] | None:
    """What to ask the AI about the picture at `path`: the system text, and
    the parts of the user message (the fonts to pick from, the picture).
    None when the picture can't be read."""
    theme = picture_theme(path)
    if theme is None:
        return None
    light = theme.veil == LIGHT_VEIL
    system = STYLE_SYSTEM % {"veil": "light" if light else "dark",
                             "ink": "dark" if light else "light"}
    return system, [{"type": "text", "text": STYLE_ASK + "\n".join(families)},
                    {"type": "image_url", "image_url": {"url": _data_url(path)}}]


def parse_style(reply: str, picture: str, families) -> dict | None:
    """The style in the AI's `reply`, for `picture`: the JSON object in it,
    even inside prose or a code fence, with only #rrggbb colours and a font
    from `families` kept. None when the reply holds no object."""
    match = re.search(r"\{.*\}", reply, re.DOTALL)
    try:
        answer = json.loads(match.group()) if match else None
    except ValueError:
        return None
    if not isinstance(answer, dict):
        return None
    style = {"picture": picture}
    for field in ("text", "secondary", "accent"):
        value = answer.get(field)
        if isinstance(value, str) and HEX_COLOUR.fullmatch(value.strip()):
            style[field] = value.strip().lower()
    if isinstance(font := answer.get("font"), str) and font in families:
        style["font"] = font
    return style


def offered_fonts() -> list[str]:
    """The installed font families, without the vertical "@" faces Windows lists."""
    return [f for f in QFontDatabase.families() if not f.startswith("@")]


def _read_picture(path: str) -> QImage:
    """The picture at `path`, a null one when it can't be read. A foreign
    share is not asked: its host would get the user's Windows login."""
    return QImage() if is_foreign_network(path) else QImage(path)


def picture_theme(path: str) -> Theme | None:
    """The theme made from the picture at `path`, or None when it can't be read."""
    image = _read_picture(path)
    if image.isNull():
        log.warning("🖼 Presenter picture unreadable\n"
                    "file: %s", path)
        return None
    pixels = _sample(image)
    light = sum(_luminance(c) for c in pixels) / len(pixels) >= LIGHT_FROM
    accent = _accent(pixels, light)
    if light:
        return Theme(
            key=PICTURE_KEY, label=PICTURE_LABEL, bg="transparent",
            hero="#2b2b2b", sub="#4a4a4a", div="rgba(0,0,0,0.25)", past="#7a7a7a",
            up=accent, left="#2b2b2b", end="#b03a2e",
            track="rgba(0,0,0,0.15)", fill=accent, picture=path, veil=LIGHT_VEIL)
    return Theme(
        key=PICTURE_KEY, label=PICTURE_LABEL, bg="transparent",
        hero="#ffffff", sub="#d1d1d6", div="rgba(255,255,255,0.30)", past="#a1a1a6",
        up=accent, left="#ffffff", end="#ff3b30",
        track="rgba(255,255,255,0.20)", fill=accent, picture=path, veil=DARK_VEIL)


def veiled_ground(veil: str) -> str:
    """The picture under `veil` at its least favourable, as a grey #rrggbb:
    what a line on it has to read against (see `_backdrop`)."""
    level = _veiled_level(veil == LIGHT_VEIL)
    return QColor.fromRgbF(level, level, level).name()


def keep_picture(source: str) -> str:
    """A copy of `source` in the app's folder; its path. The name carries a
    hash of the content, so another picture under the same name is another
    file, and an open screen sees the change."""
    return keep_picture_data(Path(source).name, Path(source).read_bytes())


def picture_name(kept: str) -> str:
    """The name a kept picture came with: flyer.jpg for flyer-<hash>.jpg."""
    path = Path(kept)
    return path.stem.rsplit("-", 1)[0] + path.suffix


def keep_picture_data(name: str, data: bytes) -> str:
    """The picture `data`, named `name`, kept in the app's folder; its path."""
    src = Path(name)
    digest = hashlib.sha1(data).hexdigest()[:10]
    stem = config.NOT_ON_WINDOWS.sub("_", src.stem)[:MAX_STEM]
    kept = PICTURE_DIR / f"{stem}-{digest}{src.suffix.lower()}"
    # A copy cut short by a full disk or a kill has the name of a whole one.
    # By its size: opening it fails while another program holds it.
    if not kept.is_file() or kept.stat().st_size != len(data):
        PICTURE_DIR.mkdir(parents=True, exist_ok=True)
        with config.replacing_file(kept) as tmp:
            tmp.write_bytes(data)
    return str(kept)


def landscape_references(path: str) -> list[dict] | None:
    """The flyer at `path` as the image model's reference picture, or None
    when it can't be read."""
    if _read_picture(path).isNull():
        return None
    return [{"type": "image_url", "image_url": {"url": _data_url(path)}}]


def check_painted(flyer: str, data: bytes) -> None:
    """Raise ValueError unless `data` is a picture other than `flyer` itself."""
    if QImage.fromData(data).isNull():
        raise ValueError("the painted file is no picture")
    if data == Path(flyer).read_bytes():
        raise ValueError("the painted file is the flyer, unchanged")


def keep_landscape(flyer: str, data: bytes) -> str:
    """The picture the model painted from `flyer`, kept beside it as
    <flyer>-landscape; its path. JPEG or PNG, as the bytes say."""
    suffix = ".jpg" if data.startswith(b"\xff\xd8") else ".png"
    return keep_picture_data(Path(picture_name(flyer)).stem + "-landscape" + suffix, data)


def _sample(image: QImage) -> list[QColor]:
    small = image.scaled(SAMPLE, SAMPLE, Qt.AspectRatioMode.IgnoreAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    return [small.pixelColor(x, y) for y in range(SAMPLE) for x in range(SAMPLE)]


def _luminance(c: QColor) -> float:
    return 0.2126 * c.redF() + 0.7152 * c.greenF() + 0.0722 * c.blueF()


def _accent(pixels: list[QColor], light: bool) -> str:
    """The picture's main colour, dark enough to read on a light veil and
    light enough on a dark one; the light or default theme's accent for a
    picture without colour."""
    bins: list[list[int]] = [[] for _ in range(HUE_BINS)]
    for c in pixels:
        if c.hsvSaturationF() >= SATURATED and c.hsvHue() >= 0:
            bins[c.hsvHue() * HUE_BINS // 360].append(c.hsvHue())
    main = max(bins, key=len)
    if len(main) < COLOURED_SHARE * len(pixels):
        return THEMES["light" if light else DEFAULT_KEY].up
    hue = round(sum(main) / len(main))
    return QColor.fromHsl(hue, 170, 90 if light else 175).name()


def _readable(colour, light: bool, least: float) -> str | None:
    """`colour` as #rrggbb when it reads on the veiled picture: dark on a
    light veil, light on a dark one, with at least `least` contrast."""
    if not isinstance(colour, str) or not QColor(colour).isValid():
        return None
    ink = _relative_luminance(QColor(colour))
    behind = _backdrop(light)
    if (ink < behind) != light:
        return None
    contrast = (max(ink, behind) + 0.05) / (min(ink, behind) + 0.05)
    return QColor(colour).name() if contrast >= least else None


def _backdrop(light: bool) -> float:
    """The veiled picture at its least favourable, as relative luminance: a
    light picture as dark as it may be under the white veil, a dark one as
    light as it may be under the black one."""
    return _linear(_veiled_level(light))


def _veiled_level(light: bool) -> float:
    """The same veiled picture as an sRGB grey level, 0 … 1."""
    return VEIL_ALPHA + (1 - VEIL_ALPHA) * LIGHT_FROM if light else (
        (1 - VEIL_ALPHA) * LIGHT_FROM)


def _relative_luminance(c: QColor) -> float:
    """WCAG relative luminance."""
    return (0.2126 * _linear(c.redF()) + 0.7152 * _linear(c.greenF())
            + 0.0722 * _linear(c.blueF()))


def _linear(v: float) -> float:
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _data_url(path: str) -> str:
    """The picture at `path` as a JPEG data URL, at most STYLE_SIDE long."""
    image = QImage(path)
    if max(image.width(), image.height()) > STYLE_SIDE:
        image = image.scaled(STYLE_SIDE, STYLE_SIDE, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "JPG", STYLE_QUALITY)  # pyright: ignore[reportCallIssue, reportArgumentType]  # the stub wants bytes, PySide6 only takes str
    return "data:image/jpeg;base64," + base64.b64encode(data.data()).decode("ascii")
