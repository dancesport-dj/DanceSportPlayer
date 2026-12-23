"""🖥 Presenter themes of your own: saved in ⚙ Settings → 🖥 Presenter, kept
in presenter_themes.json.

A theme of your own is one the screen already wore, copied under a name: the
picture theme of the evening with the AI's colours and font ("Winterwonderland"),
or a built-in palette re-coloured by hand. It keeps the colours it shows, not
the way they were found, so the picture is not measured again and the AI not
asked again. Marcel, 2026-12-18: "make sure we can save a presenter theme",
"for the other themes i would like to have an editor to change colors by hand".

The file is checked entry by entry when read: an entry that does not hold
together is left out with a warning naming the field, and the screen carries
on with the others. Modelled on shared/appearance/user_looks.py.
"""
import base64
import binascii
import json
import logging
import re
from dataclasses import replace
from pathlib import Path, PurePath

from PySide6.QtGui import QImage

from planner import config
from planner.store import JsonStore
from shared.appearance import presenter_picture
from shared.appearance.presenter_theme import OWN, PICTURE_KEY, THEMES, Theme
from shared.appearance.user_looks import entry_key, slug, still_left_out

log = logging.getLogger("dancesport.gui.presenter")

STORE = JsonStore("presenter_themes.json", note="using the built-in presenter themes only")
VERSION = 1
KEY_PREFIX = "own_"
# What an exported file says it is, so an import can tell it from any other JSON.
FILE_MARK = "danceplaylist_presenter_theme"
# A theme is a few hundred bytes; its picture travels inside, as base64. A
# flyer or a photo fits many times over; anything near this is not a theme.
MAX_FILE_BYTES = 60_000_000

COLOURS = ("bg", "hero", "sub", "div", "past", "up", "left", "end", "track", "fill")
# The two forms the built-in themes are written in: #rrggbb, and rgba() with
# the alpha as a fraction, for the hairlines and the progress bar's track.
COLOUR = re.compile(r"#[0-9a-f]{6}|rgba\(\d{1,3},\d{1,3},\d{1,3},(?:0|1|0?\.\d+|1\.0+)\)")
# The veil over a picture, #AARRGGBB as presenter_picture lays it.
VEIL = re.compile(r"#[0-9a-f]{8}")
TRANSPARENT = "transparent"
# The entries of the file this build cannot read, written back with every save
# (see user_looks.LEFT_OUT).
LEFT_OUT: list = []


def to_dict(theme: Theme) -> dict:
    return {"key": theme.key, "name": theme.label,
            "colours": {field: getattr(theme, field) for field in COLOURS},
            "font": list(theme.hero_families), "picture": theme.picture,
            "veil": theme.veil}


def from_dict(data) -> Theme:
    """The theme a dict describes. ValueError, naming the field, when it does
    not describe one."""
    if not isinstance(data, dict):
        raise ValueError("not a presenter theme")
    key = str(data.get("key") or "")
    if not key.startswith(KEY_PREFIX) or key != slug(key):
        raise ValueError(f"key: {key!r}")
    name = str(data.get("name") or "").strip()
    if not name:
        raise ValueError("name")
    picture = data.get("picture") or ""
    if not isinstance(picture, str):
        raise ValueError(f"picture: {picture!r}")
    veil = str(data.get("veil") or "").lower()
    if bool(picture) != bool(VEIL.fullmatch(veil)):
        raise ValueError(f"veil: {veil!r}")
    colours = _colours(data.get("colours"), picture)
    font = data.get("font") or []
    if not isinstance(font, list) or not all(isinstance(f, str) and f.strip() for f in font):
        raise ValueError("font")
    return Theme(key=key, label=name, **colours,
                 hero_families=tuple(f.strip() for f in font),
                 picture=picture, veil=veil if picture else "")


def _colours(raw, picture: str) -> dict:
    """The ten colours, checked and in one spelling. Only a theme with a
    picture may leave its ground transparent: the picture is the ground."""
    if not isinstance(raw, dict):
        raise ValueError("colours")
    out = {}
    for field in COLOURS:
        value = raw.get(field)
        plain = value.replace(" ", "").lower() if isinstance(value, str) else ""
        if not (COLOUR.fullmatch(plain)
                or (field == "bg" and picture and plain == TRANSPARENT)):
            raise ValueError(f"colours.{field}: {value!r}")
        out[field] = plain
    return out


def new_key(name: str) -> str:
    """A key for a new theme of that name that no theme uses yet."""
    base = KEY_PREFIX + (slug(name) or "theme")
    key, n = base, 2
    while (key in THEMES or key in OWN or key == PICTURE_KEY
           or key in map(entry_key, LEFT_OUT)):
        key, n = f"{base}_{n}", n + 1
    return key


def copy_of(source: Theme, name: str) -> Theme:
    """A new theme of your own, starting as `source` under `name`. The marks
    of a built-in theme stay with it: they are its own."""
    return replace(source, key=new_key(name), label=name, logo=())


def mine() -> list[Theme]:
    """The themes of your own, in the order they were saved."""
    return list(OWN.values())


# ── The file ────────────────────────────────────────────────────────────────

def load_themes() -> list[Theme]:
    """Read presenter_themes.json into the registry beside the built-in
    themes, before a screen or the settings ask for one by its key."""
    OWN.clear()
    LEFT_OUT.clear()
    doc = STORE.read({})
    entries = doc.get("themes") if isinstance(doc, dict) else None
    for entry in entries if isinstance(entries, list) else []:
        try:
            theme = from_dict(entry)
        except ValueError as exc:
            log.warning("🖥 Own presenter theme left out\n"
                        "file: %s\n"
                        "error: %s", STORE.name, exc)
            LEFT_OUT.append(entry)
            continue
        if theme.key in OWN:
            log.warning("🖥 Own presenter theme left out\n"
                        "file: %s\n"
                        "error: the key %s is taken", STORE.name, theme.key)
            continue
        OWN[theme.key] = theme
    return mine()


def _save_or_undo(before: dict) -> bool:
    """Save; when the file cannot be written, put the registry back as it was,
    so the themes the settings offer are the ones on disk."""
    LEFT_OUT[:] = still_left_out(LEFT_OUT, before.keys() | OWN.keys())
    if STORE.write({"version": VERSION, "themes": [to_dict(t) for t in mine()] + LEFT_OUT}):
        return True
    OWN.clear()
    OWN.update(before)
    return False


def put(theme: Theme) -> bool:
    """Add a theme of your own, or replace the one with its key, and save."""
    if not theme.key.startswith(KEY_PREFIX):
        raise ValueError(f"not an own presenter theme: {theme.key}")
    before = dict(OWN)
    OWN[theme.key] = theme
    return _save_or_undo(before)


def remove(key: str, in_use: tuple[str, ...] = ()) -> bool:
    """Remove a theme of your own and save. Its picture goes too, unless
    another theme of yours or a picture in `in_use` (the picture theme's)
    still shows it."""
    if key not in OWN:
        return False
    before = dict(OWN)
    gone = OWN.pop(key)
    if not _save_or_undo(before):
        return False
    _drop_unused_picture(gone.picture, in_use)
    return True


def _drop_unused_picture(picture: str, in_use: tuple[str, ...]) -> None:
    """Delete a kept picture nothing shows any more. Only the app's own copies
    go: a picture outside its folder is the user's file."""
    if not picture:
        return
    path = Path(picture)
    shown = {Path(p) for p in (*in_use, *(t.picture for t in OWN.values())) if p}
    if path in shown or path.parent != Path(presenter_picture.PICTURE_DIR):
        return
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        log.warning("🖥 Picture of a removed presenter theme left behind\n"
                    "file: %s\n"
                    "error: %s", path, exc)


# ── One theme as a file, to pass on ─────────────────────────────────────────

class NotSaved(OSError):
    """The theme was fine but presenter_themes.json could not be written."""


def export(theme: Theme, path: Path) -> None:
    """Write one theme to `path`, its picture inside: the PC it goes to has
    no copy of the flyer. OSError when it cannot be read or written."""
    config.write_json_atomic(Path(path), _payload(theme))


def _payload(theme: Theme) -> dict:
    """The theme as it travels, its picture inside. OSError when the picture
    cannot be read."""
    data = {FILE_MARK: VERSION, **to_dict(theme)}
    if theme.picture:
        data["picture"] = presenter_picture.picture_name(theme.picture)
        data["picture_data"] = base64.b64encode(
            Path(theme.picture).read_bytes()).decode("ascii")
    return data


def import_file(path: Path) -> Theme:
    """Read a theme exported elsewhere and add it as one of yours, its picture
    kept with the app's pictures. A name already taken gets a number.
    ValueError when the file is not a theme, OSError when it cannot be read,
    NotSaved (taken out again) when it cannot be kept."""
    if Path(path).stat().st_size > MAX_FILE_BYTES:
        raise ValueError("too big for a presenter theme")
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"not JSON: {exc}") from exc
    except (RecursionError, MemoryError) as exc:
        # Neither is a ValueError, and the import runs inside a Qt slot.
        raise ValueError("not a presenter theme: nested or sized beyond reason") from exc
    if not isinstance(data, dict) or FILE_MARK not in data:
        raise ValueError("not an exported presenter theme")
    theme = _unpacked(data)
    taken = {t.label for t in (*THEMES.values(), *OWN.values())}
    name, n = theme.label, 2
    while name in taken:
        name, n = f"{theme.label} ({n})", n + 1
    theme = replace(theme, label=name, key=new_key(name))
    if not put(theme):
        raise NotSaved(STORE.name)
    return theme


# ── In a venue pack ─────────────────────────────────────────────────────────

# The setting a venue pack carries the themes of your own in: the venue PC
# has neither them nor their pictures. Taken in at the next start there. A
# list of themes; a pack written before every theme travelled holds one.
CARRIED_KEY = "presenter_theme_carried"


def with_carried_theme(settings: dict) -> dict:
    """`settings` for a venue pack: with every theme of your own, each with
    its picture inside, so any of them can be picked at the venue. A theme
    whose picture is gone stays home; the picked one then shows the default
    there."""
    carried = []
    for theme in OWN.values():
        try:
            carried.append(_payload(theme))
        except OSError as exc:
            log.warning("🖥 Presenter theme not put into the venue pack\n"
                        "theme: %s\n"
                        "error: %s", theme.label, exc)
    return {**settings, CARRIED_KEY: carried} if carried else settings


def adopt_carried_theme(settings: dict) -> bool:
    """Take the themes a venue pack carried into the themes of your own, and
    point `settings` at the picked one; True when `settings` changed. The same
    theme coming again (key and name alike) replaces its copy, so a pack
    taken in every evening leaves one each. A theme of this PC under that key
    stays, and the carried one gets a key of its own, the same one every
    evening (`_earlier_copy`). A damaged theme is left
    out. One whose picture cannot be written stays in the settings, and the
    next start tries again; so does everything the pack carried when
    presenter_themes.json cannot be written."""
    data = settings.get(CARRIED_KEY)
    if data is None:
        return False
    waiting = []
    for item in data if isinstance(data, list) else [data]:
        try:
            if not isinstance(item, dict):
                raise ValueError("not a presenter theme")
            theme = _unpacked(item)
        except ValueError as exc:
            log.warning("🖥 Presenter theme from the venue pack left out\n"
                        "error: %s", exc)
            continue
        except OSError as exc:
            log.warning("🖥 Presenter theme from the venue pack not kept, tried again at the next start\n"
                        "theme: %s\n"
                        "error: %s", item.get("name"), exc)
            waiting.append(item)
            continue
        here = OWN.get(theme.key)
        if here is not None and here.label != theme.label:
            theme = replace(theme, key=_earlier_copy(theme.label) or new_key(theme.label))
        if not put(theme):
            return False
        if settings.get("presenter_theme") == item.get("key"):
            settings["presenter_theme"] = theme.key
    if waiting:
        settings[CARRIED_KEY] = waiting
    else:
        del settings[CARRIED_KEY]
    return True


def _earlier_copy(name: str) -> str | None:
    """The key of the theme called `name` that got its key from that name, as
    a carried theme in conflict does: the copy the last evening's pack left."""
    own_key = re.compile(re.escape(KEY_PREFIX + (slug(name) or "theme")) + r"(_\d+)?")
    return next((key for key, own in OWN.items()
                 if own.label == name and own_key.fullmatch(key)), None)


def _unpacked(data: dict) -> Theme:
    """The theme a travelling payload describes, its picture checked and kept
    with the app's pictures. ValueError when it describes none."""
    data = dict(data)
    carried = data.pop("picture_data", None)
    picture = None
    if carried is not None or data.get("picture"):
        picture = _carried_picture(data.get("picture"), carried)
    theme = from_dict(data)
    if picture is not None:
        theme = replace(theme, picture=presenter_picture.keep_picture_data(
            data["picture"], picture))
    return theme


def _carried_picture(name, encoded) -> bytes:
    """The picture a file carries, checked: a plain picture name (it becomes
    a file name here) and data Qt reads as a picture. ValueError otherwise."""
    if (not isinstance(name, str) or PurePath(name).name != name
            or ":" in name or "\\" in name
            or not name.lower().endswith(config.PICTURE_EXTS)):
        raise ValueError(f"picture: {name!r}")
    if not isinstance(encoded, str):
        raise ValueError("picture_data")
    try:
        data = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(f"picture_data: {exc}") from exc
    if QImage.fromData(data).isNull():
        raise ValueError("picture: not a picture")
    return data
