"""📐 Where the window layout is kept: `window_layout` in gui_settings.json.

The window size and state, the 🎛 dock edge, every divider as its pane sizes
in pixels, the deck and wishlist view and the folded decks. Until 2026-12-21
this lived in a QSettings store (the registry on Windows, a plist on a Mac),
out of sight of the settings file; a layout found only there is read once
(`adopt_legacy_layout`) and from then on the settings file is the only store.
"""
import os

from PySide6.QtCore import QByteArray, QDataStream, QSettings

from planner.store import state_dir

LAYOUT_KEY = "window_layout"

# Where every kept divider sits on the first start, and where ↺ Reset window
# layout puts it back: pane sizes, left/top first. Qt scales them to the room
# there is, so only their ratios count.
DEFAULT_SPLITTER_SIZES = {
    "main": (295, 985),                 # 📝/▶ panel | decks
    "right": (560, 200, 160, 160),      # decks | warm-up | wishlists | library
    "cols": (500, 500), "col1": (500, 500), "col2": (500, 500),
    "cols2": (500, 500), "col3": (500, 500), "col4": (500, 500),
}
# 🎛 The cartwall dock's width on the first start and after the reset: the
# 📝/▶ panel's, so the decks sit between two sides of one width.
CART_DOCK_WIDTH = DEFAULT_SPLITTER_SIZES["main"][0]


def legacy_layout_settings() -> QSettings:
    """The store the layout had before it moved: the registry, or an INI file
    beside the rest of the state when DANCEPLAYLIST_STATE_DIR redirects it."""
    if os.environ.get("DANCEPLAYLIST_STATE_DIR"):
        return QSettings(str(state_dir() / "layout.ini"),
                         QSettings.Format.IniFormat)
    return QSettings("danceplaylist_ai", "planner")


def saved_splitter_sizes(state) -> list[int]:
    """The pane sizes in a QSplitter.saveState(), or [] when it isn't one.
    Its layout: int32 magic 0xff, int32 version, then the sizes as a list."""
    # Without an open mode the stream copies the bytes; with one it only points
    # at them, and Python has freed them by the first read.
    stream = QDataStream(QByteArray(state))
    if stream.readInt32() != 0xff:
        return []
    stream.readInt32()
    return [stream.readInt32() for _ in range(max(0, stream.readInt32()))]


def shuts_a_fixed_pane(split, sizes) -> bool:
    """Whether `sizes` would put a pane `split` keeps open at width 0: set,
    Qt widens it only to its minimum and hands the rest to its neighbour."""
    return any(size == 0 and not split.isCollapsible(i)
               for i, size in enumerate(sizes[:split.count()]))


def blob_text(data) -> str:
    """A Qt state blob (saveGeometry, saveState) as text for the JSON file."""
    return bytes(QByteArray(data).toBase64().data()).decode("ascii")


def text_blob(text) -> QByteArray | None:
    """The blob `blob_text` wrote, or None for anything that isn't one."""
    if not isinstance(text, str) or not text:
        return None
    return QByteArray.fromBase64(text.encode("ascii", "ignore"))


def legacy_layout(store: QSettings) -> dict:
    """What the old store held, in the shape `window_layout` keeps it."""
    out: dict = {}
    geo = store.value("win/geometry")
    if geo is not None:
        out["geometry"] = blob_text(geo)
    st = store.value("win/state")
    if st is not None:
        out["dock_state"] = blob_text(st)
    splitters = {}
    for key in store.allKeys():
        if key.startswith("split/"):
            sizes = saved_splitter_sizes(store.value(key))
            if sizes:
                splitters[key[len("split/"):]] = sizes
    if splitters:
        out["splitters"] = splitters
    for key in ("deck_count", "wish_state", "wish_grid", "wish_sizes", "folded",
                "dual_wish"):
        value = store.value(f"layout/{key}")
        if value is not None:
            out[key] = value
    return out


def adopt_legacy_layout(settings: dict) -> dict:
    """The settings' `window_layout`, taken over from the old store when the
    settings file has none yet (the first start after the move). An empty
    layout is kept too, so the old store is read only once."""
    layout = settings.get(LAYOUT_KEY)
    if not isinstance(layout, dict):
        layout = legacy_layout(legacy_layout_settings())
        settings[LAYOUT_KEY] = layout
    return layout
