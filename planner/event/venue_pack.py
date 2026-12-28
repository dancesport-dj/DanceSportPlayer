"""📦 Venue pack: the desk of one PC carried to another in one file.

Home is where the playlists are built; the venue laptop is where they are
played. A pack carries what the desk is made of — the settings, the decks of
the autosave, the 🎛 cartwall with its pads and keys, the 📝 notes — and, when asked, the
music those name, so the laptop needs nothing else.

It is a zip: the JSON documents deflated, the music stored (an MP3 does not
shrink), and a manifest saying which original path became which file inside.

An import is not written over the live files. Closing the window writes the
autosave and the settings one last time, so whatever replaced them while the
app ran would be gone after the restart that is meant to load it. The import is
staged next to them instead and applied at the next start, before anything
reads them — with a copy of what it replaces kept aside.
"""
import contextlib
import json
import logging
import os
import shutil
import tempfile
import time
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path, PurePath, PureWindowsPath
from typing import Any

from planner.config import (
    NOT_ON_WINDOWS,
    PICTURE_EXTS,
    PRESENTER_PICTURE_DIR,
    write_json_atomic,
)
from planner.music.parsing import AUDIO_EXTS  # the tracks a pack may bring
from planner.music.paths import (
    PathRemapper,
    home_search_roots,
    is_foreign_network,
    is_local_file,
    is_probeable,
    parse_remap_paths,
)

log = logging.getLogger("dancesport.venue_pack")

FORMAT = "danceplaylist-venue"
VERSION = 1
MANIFEST = "manifest.json"
SUFFIX = ".dpvenue"
STAGE_DIR = "venue_import"
STAGE_DONE = ".complete"   # written last: a stage without it was interrupted
BACKUP_PREFIX = "before-venue-import-"
BACKUPS_KEPT = 5   # older copies aside are pruned after a successful import
SETTINGS_FILE = "gui_settings.json"
# Limits on what a pack may declare: the sizes and counts come from the pack.
MAX_DOC_BYTES = 64 << 20    # one JSON document (the manifest included)
MAX_TRACKS = 50_000
# The only documents a pack may bring: the names come from the pack itself,
# and the app folder also holds the AI key and the planner config.
PACK_FILES = (SETTINGS_FILE, "autosave_playlist.json", "cartwall.json", "notepad.json")
# 🖼 The presenter's picture travels with the settings that name it, music or not.
PICTURE_SETTING = "presenter_picture"
PICTURE_FOLDER = "picture"

# Who may reach this desk from a phone: the remote PIN and whether the remote
# and the guest page are on, and whether a guest's title goes into the party
# list by itself (📨 auto mode). A pack never carries them, and one that does
# (written before they were left out) cannot switch them on here.
ACCESS_KEYS = ("remote_pin", "remote_mode", "remote_port",
               "guest_mode", "guest_port", "guest_auto_queue")

# What a pack must not decide for the machine it lands on: where the folders
# are (`paths_offline` re-points them and lets a share count as the user's
# own), where the daily backup goes, the two consents (updates, error
# reports), which only the operator gives, and the model name that goes onto
# the claude CLI's command line. Neither written nor imported.
LOCAL_ONLY_KEYS = ("paths_offline", "backup_dir", "update_check", "error_reports",
                   "ai_model")

# Settings that describe THIS machine — its folders, its screens, its audio
# backend, its sound cards and the audio profiles built on them — and stay as
# they are when another machine's settings come in.
MACHINE_KEYS = ("library_dir", "global_dir", "save_dir", "playlist_dir",
                "reference_path", "remap_paths", "open_dir", "import_dir",
                "ai_claude_config_dir", "presenter_screen",
                "presenter_screen_name", "media_backend",
                "audio_outputs", "audio_profiles", "audio_profile",
                # what the 🔕 mute must put back on THIS machine after a crash
                "system_sounds_muted",
                # the 📚 library view names this machine's folder and files
                "library_view",
                # 📝 the operator's own notes beside the decks
                "notepad_pane",
                # the window's size and dividers, made for this machine's screens
                "window_layout",
                ) + LOCAL_ONLY_KEYS + ACCESS_KEYS

# The only settings a pack carries, on writing and on importing: those of the
# evening and the venue (play values, cartwall, announcer, party and tournament
# sets, the room EQ, layout and looks). A setting not named here stays on the
# machine it was made on, so a new one is left out until it is added — the safe
# side, since a block list let every new setting through, a machine-bound one
# too. Every key with a default must be here or in MACHINE_KEYS
# (tests/gui/test_venue_pack_settings_keys.py).
PACK_KEYS = frozenset({
    "accent_color", "ai_brief", "ai_event_ai_check", "ai_event_new_share",
    "ai_event_rare_share", "ai_event_schedule", "ai_event_series",
    "ai_event_use_class", "ai_event_use_event", "ai_event_variants",
    "ai_event_variants_offered", "ai_flat_count", "ai_flat_kind", "ai_flat_prompts",
    "ai_mode_prompts", "ai_rules", "ai_wishes", "announce_advanced", "announce_heat",
    "announce_heat_only", "announce_lead", "announce_next",
    "announce_voice", "announce_wait", "app_mode", "ask_ai_history", "ask_ai_rules",
    "auto_advance", "button_scale", "cart_bg_fade_in_ms", "cart_bg_fade_out_ms",
    "cart_bg_fire_fade_ms", "cart_bg_hold_ms", "cart_bg_mode", "cart_bg_overlap",
    "cart_bg_pd_quiet", "cart_bg_volume_pct", "cart_cross_ms", "cart_duck_pct",
    "cart_fade_ms", "cart_loop_mode", "cart_pad_duck_pct", "cart_wall_colour",
    "cartwall_pane", "cartwall_volume", "celebrate_dip_pct", "celebrate_down_secs",
    "celebrate_hold_secs", "celebrate_mode", "celebrate_pct", "celebrate_up_secs",
    "ceremony_folders", "ceremony_words", "check_max_play_secs", "check_min_play_secs",
    "check_noise_floor_db", "check_tempo_dev_pct", "clock_time_only", "closing_song",
    "column_order", "column_widths", "columns_version", "compact", "controller",
    "dblclick_action", "dblclick_ask", "dblclick_plays", "desk_fade_ms", "desk_keys",
    "duck_down_ms", "duck_pct", "duck_up_ms", "eq_pitch_ok", "equalizer",
    "exclude_no_class", "fade_in_secs", "fade_inside", "fade_secs", "font_scale",
    "fullscreen_clock", "gemuetlich_max", "german_dance_terms", "global_search", "guest_qr_presenter",
    "hand_fade_secs", "hard_end_fade_secs", "hidden_columns", "hidden_folders",
    "keep_awake", "language", "library_col_widths", "library_columns",
    "library_date_only", "library_folded", "library_folder_view",
    "library_hidden_columns", "library_numbers", "library_pane", "library_pane_folded",
    "library_short_dances", "loudness_eq", "loudness_target", "m3u_format",
    "master_volume", "mute_system_sounds", "party_on", "party_prev",
    "party_round_presets", "party_set", "party_shuffle_dialog", "pause_enabled",
    "pause_secs", "pd_call_voice", "pd_highlight_n", "pd_highlight_stop",
    "pd_start_delay", "play_mode", "play_secs",
    "play_sets_version", "player_layout", "pre_roll_secs", "presenter_controls",
    "presenter_last_played", "presenter_picture", "presenter_picture_style",
    "presenter_theme", "presenter_theme_carried", "preview_player", "release_audio_idle",
    "remember_pos", "remove_played", "repeat_list", "resume_fade_secs", "screen_mode", "short_dances",
    "show_artwork", "show_waveform", "single_set_button", "sound_advanced_open",
    "stop_at_mode", "tapped_tempo_engine", "tempo_reset_per_track",
    "theme", "time_format", "timed_enabled", "totals_by_dance",
    "tournament_dance_secs", "tournament_on", "tournament_round_dance_secs",
    "tournament_round_pd_n", "tournament_set", "training_set", "tso_band",
    "tso_equalize", "vol_buttons", "warmup_dialog", "waveform_kind", "wish_grid",
    "wish_state",
    "xfade_curve", "xfade_on", "xfade_secs",
})


class VenuePackError(Exception):
    """The file is not a venue pack this version can read."""


# What zipfile raises on a pack it cannot read, besides OSError: damaged bytes
# or CRC, a member it cannot unpack (newer zip version, unknown compression:
# NotImplementedError), a name flagged UTF-8 that is not (UnicodeDecodeError).
# A member flagged encrypted would raise RuntimeError, which is far too broad to
# catch (RecursionError is one): `_open_member` refuses it before opening.
UNREADABLE_ZIP = (zipfile.BadZipFile, zlib.error, NotImplementedError,
                   UnicodeDecodeError)
ENCRYPTED = 0x1     # general purpose flag bit 0


class VenuePackCancelled(Exception):
    """The operator cancelled; nothing half-done is left behind."""


@dataclass
class PackResult:
    tracks: int = 0
    missing: list[str] = field(default_factory=list)


@dataclass
class Pack:
    docs: dict
    music: dict          # original path -> name inside the zip
    created: str = ""
    skipped: list[str] = field(default_factory=list)   # music not unpacked, by original path


# ── Paths inside the documents ───────────────────────────────────────────────

def _is_track(s) -> bool:
    if not isinstance(s, str) or not s.lower().endswith(AUDIO_EXTS):
        return False
    return PureWindowsPath(s).is_absolute() or s.startswith("/")


def _walk(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _walk(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _walk(v)
    else:
        yield obj


def track_paths(*docs) -> list[str]:
    """Every absolute audio path the documents name, once, in order of first
    appearance — as values and as keys (per-title sections are keyed by path)."""
    seen: dict[str, None] = {}
    for doc in docs:
        for s in _walk(doc):
            if _is_track(s):
                seen.setdefault(s, None)
    return list(seen)


def remap(obj: Any, mapping: dict) -> Any:
    """A copy of `obj` with every string found in `mapping` replaced —
    values and dict keys alike."""
    if isinstance(obj, dict):
        return {mapping.get(k, k) if isinstance(k, str) else k: remap(v, mapping)
                for k, v in obj.items()}
    if isinstance(obj, list):
        return [remap(v, mapping) for v in obj]
    if isinstance(obj, str):
        return mapping.get(obj, obj)
    return obj


def _exists(path: str) -> bool:
    return is_local_file(path)


def relink(docs: dict, settings: dict) -> tuple[dict, int]:
    """`docs` with every track this machine lacks re-rooted to the copy its own
    folders hold — the 🧭 Fix paths search: Reference path, search folders, the
    library and, away from Windows, the home folder. A path is only rewritten
    to a file that exists. Returns the documents and how many paths moved."""
    roots = [settings.get("reference_path") or ""]
    roots += settings.get("remap_paths") or []
    roots += [settings.get("library_dir") or "", settings.get("global_dir") or ""]
    remapper = PathRemapper([*roots, *home_search_roots()])
    mapping = {}
    if remapper:
        for t in track_paths(*docs.values()):
            if not _exists(t):
                hit = remapper.remap(t)
                if hit is not None:
                    mapping[t] = str(hit)
    if not mapping:
        return docs, 0
    return {name: remap(obj, mapping) for name, obj in docs.items()}, len(mapping)


def merge_settings(local: dict, imported: dict) -> dict:
    """This machine's settings with the pack's values for PACK_KEYS on top;
    whatever else the pack holds is left out."""
    return {**local, **pack_settings(imported)}


def pack_settings(settings: dict) -> dict:
    """The part of `settings` a pack may carry."""
    return {k: v for k, v in settings.items() if k in PACK_KEYS}


# ── Writing ──────────────────────────────────────────────────────────────────

def _pure(path: str) -> PurePath:
    return PureWindowsPath(path) if "\\" in path or ":" in path[:2] else PurePath(path)


def _pack_roots(settings) -> list[PurePath]:
    """The folders the music sits under: the Reference path, then the search folders."""
    if not isinstance(settings, dict):
        return []
    roots = [settings.get("reference_path") or "",
             *parse_remap_paths(settings.get("remap_paths"))]
    return [_pure(r) for r in parse_remap_paths(roots)]


def _folders(p: PurePath, roots: list[PurePath]) -> str:
    """The folders kept for one track: from a root's own folder on (`tanzcds/
    lateincd/vlt`), so the other PC can join a path back onto that root;
    outside every root its own folder only, since a dance can be told by it.
    One folder for all once lost the chain: `vlt/x.mp3` matched nothing here."""
    for root in roots:
        if root.name and type(p) is type(root) and p.is_relative_to(root):
            return "/".join(p.parent.relative_to(root.parent).parts)
    return p.parent.name or "music"


def _portable(name: str) -> str:
    """A file or folder name every PC can write."""
    return NOT_ON_WINDOWS.sub("_", name)


def _arcname(path: str, taken: set, roots: list[PurePath]) -> str:
    """music/<folders>/<file> with `_portable` names, numbered when two
    tracks would share one."""
    p = _pure(path)
    folder = _portable(_folders(p, roots))
    file = PurePath(_portable(p.name))
    stem, ext = file.stem, file.suffix
    name, n = f"music/{folder}/{file.name}", 2
    while name.lower() in taken:
        name = f"music/{folder}/{stem} ({n}){ext}"
        n += 1
    taken.add(name.lower())
    return name


def write_pack(dest: Path, docs: dict, include_music: bool,
               progress=None, cancelled=None) -> PackResult:
    """Write `docs` (file name -> JSON object) and, if asked, their music to
    `dest`. The file appears only when complete; cancelling removes it."""
    dest = Path(dest)
    roots = _pack_roots(docs.get(SETTINGS_FILE))   # before pack_settings drops them
    if isinstance(docs.get(SETTINGS_FILE), dict):
        docs = {**docs, SETTINGS_FILE: pack_settings(docs[SETTINGS_FILE])}
    res = PackResult()
    music: dict[str, str] = {}
    picture: dict[str, str] = {}
    tracks = track_paths(*docs.values()) if include_music else []
    present: list[str] = []
    for t in tracks:
        (present if is_probeable(t) else res.missing).append(t)
    manifest = {"format": FORMAT, "version": VERSION,
                "created": time.strftime("%Y-%m-%d %H:%M:%S"),
                "files": sorted(docs), "music": music, "picture": picture,
                "missing": res.missing}
    fd, tmp = tempfile.mkstemp(prefix=dest.name + ".", suffix=".tmp",
                               dir=dest.parent)
    os.close(fd)
    try:
        # Not strict: a zip has no date before 1980, and nobody reads it here.
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
            for name, obj in docs.items():
                z.writestr(name, json.dumps(obj, indent=2, ensure_ascii=False))
            taken: set[str] = set()
            for i, t in enumerate(present, 1):
                if cancelled and cancelled():
                    raise VenuePackCancelled()
                arc = _arcname(t, taken, roots)
                try:
                    z.write(t, arc, compress_type=zipfile.ZIP_STORED)
                except OSError:
                    # Locked or gone since the check above: reported as
                    # missing, the rest of the pack is still worth having.
                    res.missing.append(t)
                else:
                    music[t] = arc
                    res.tracks += 1
                if progress:
                    progress(i, len(present))
            _write_picture(z, _settings_picture(docs), picture, res)
            if cancelled and cancelled():
                raise VenuePackCancelled()
            z.writestr(MANIFEST, json.dumps(manifest, indent=2, ensure_ascii=False))
        os.replace(tmp, dest)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    log.info("📦 Venue pack written\n"
             "file: %s\n"
             "tracks: %d\n"
             "missing: %d", dest.name, res.tracks, len(res.missing))
    return res


def _settings_picture(docs: dict) -> str:
    settings = docs.get(SETTINGS_FILE)
    picture = settings.get(PICTURE_SETTING) if isinstance(settings, dict) else None
    return picture if isinstance(picture, str) else ""


def _write_picture(z: zipfile.ZipFile, picture: str, packed: dict,
                   res: PackResult) -> None:
    """The presenter's picture as picture/<name>: on the venue PC the
    setting alone would name a file that is not there."""
    if not picture:
        return
    if not is_probeable(picture):
        res.missing.append(picture)
        return
    arc = f"{PICTURE_FOLDER}/{_portable(_pure(picture).name)}"
    try:
        z.write(picture, arc)
    except OSError:
        res.missing.append(picture)
    else:
        packed[picture] = arc


# ── Reading ──────────────────────────────────────────────────────────────────

def _open_member(z: zipfile.ZipFile, info: zipfile.ZipInfo):
    """A member for reading; a pack never encrypts one, so a member flagged
    so is a damaged or foreign pack (zipfile would ask for a password)."""
    if info.flag_bits & ENCRYPTED:
        raise VenuePackError(f"encrypted entry: {info.filename}")
    return z.open(info)


def _read_json(z: zipfile.ZipFile, name: str):
    """One JSON member, read only when its declared size is sane: the size
    comes from the pack, so it is checked before anything is inflated."""
    info = z.getinfo(name)
    if info.file_size > MAX_DOC_BYTES:
        raise VenuePackError(f"entry too large: {name}")
    with _open_member(z, info) as f:
        data = f.read(MAX_DOC_BYTES + 1)
    if len(data) > MAX_DOC_BYTES:
        raise VenuePackError(f"entry too large: {name}")
    return json.loads(data.decode("utf-8-sig"))


def _manifest(z: zipfile.ZipFile) -> dict:
    try:
        m = _read_json(z, MANIFEST)
    except (KeyError, ValueError) as exc:
        raise VenuePackError("no venue pack manifest") from exc
    if not isinstance(m, dict) or m.get("format") != FORMAT:
        raise VenuePackError("not a venue pack")
    if not isinstance(m.get("version"), int) or m["version"] > VERSION:
        raise VenuePackError("made by a newer version of the app")
    files = m.get("files")
    if files is not None and not (isinstance(files, list) and all(
            isinstance(n, str) for n in files)):
        raise VenuePackError("damaged file list")
    music = m.get("music")
    if music is not None and not (isinstance(music, dict) and all(
            isinstance(k, str) and isinstance(v, str) for k, v in music.items())):
        raise VenuePackError("damaged music list")
    if music and len(music) > MAX_TRACKS:
        raise VenuePackError("too many tracks")
    picture = m.get("picture")
    if picture is not None and not (isinstance(picture, dict) and len(picture) <= 1
                                    and all(isinstance(k, str) and isinstance(v, str)
                                            for k, v in picture.items())):
        raise VenuePackError("damaged picture entry")
    return m


def read_pack(src: Path) -> Pack:
    """The documents and the music index of a pack; VenuePackError if it is not one."""
    try:
        with zipfile.ZipFile(src) as z:
            m = _manifest(z)
            docs = {}
            for name in m.get("files") or []:
                if name not in PACK_FILES:
                    log.warning("⚠️ Venue pack entry ignored\n"
                                "file: %s", name)
                    continue
                try:
                    docs[name] = _read_json(z, name)
                except (KeyError, ValueError) as exc:
                    raise VenuePackError(f"damaged entry: {name}") from exc
                if name == SETTINGS_FILE and not isinstance(docs[name], dict):
                    raise VenuePackError(f"damaged entry: {name}")
    except (*UNREADABLE_ZIP, OSError) as exc:
        raise VenuePackError(str(exc)) from exc
    return Pack(docs=docs, music=dict(m.get("music") or {}),
                created=str(m.get("created", "")))


def _crc32(path: Path) -> int | None:
    crc = 0
    try:
        with open(path, "rb") as f:
            while chunk := f.read(1 << 20):
                crc = zlib.crc32(chunk, crc)
    except OSError:
        return None
    return crc


def _landing(target: Path, info: zipfile.ZipInfo) -> Path:
    """Where a packed track goes: a copy already there (same size and CRC) is
    reused, and a different file under that name is left alone — the track
    takes "name (2)" instead."""
    stem, ext, n = target.stem, target.suffix, 2
    cand = target
    while cand.is_file():
        if (cand.stat().st_size == info.file_size
                and _crc32(cand) == info.CRC):
            return cand
        cand = target.with_name(f"{stem} ({n}){ext}")
        n += 1
    return cand


def _check_room(z: zipfile.ZipFile, music: dict, dest_dir: Path) -> None:
    """The declared size of the music against the free space, before a byte
    is written: a pack saying 10 TB must not fill the disk first."""
    infos = {i.filename: i.file_size for i in z.infolist()}
    need = sum(infos.get(arc, 0) for arc in set(music.values()))
    probe = dest_dir
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    try:
        free = shutil.disk_usage(probe).free
    except OSError:
        return
    if need > free:
        raise VenuePackError("not enough free space for the music")


def extract_music(src: Path, dest_dir: Path, progress=None, cancelled=None) -> dict:
    """Unpack the music under `dest_dir`; original path -> new path. A file
    already there with the same content is taken as the same file, so importing
    a pack twice copies nothing twice; another file under the name is never
    overwritten (see `_landing`). Cancelling removes what this call wrote."""
    dest_dir = Path(dest_dir)
    mapping, written = {}, []
    try:
        with zipfile.ZipFile(src) as z:
            music = _manifest(z).get("music") or {}
            _check_room(z, music, dest_dir)
            for i, (orig, arc) in enumerate(music.items(), 1):
                if cancelled and cancelled():
                    raise VenuePackCancelled()
                # The names come from the pack itself: a crafted one could
                # carry "C:" (drive-relative, joins outside dest_dir), ".." or
                # a .bat, so anything but a plain audio file name is skipped.
                parts = PurePath(arc).parts[1:]
                if (not parts or any(p in ("..", "") or ":" in p for p in parts)
                        or not parts[-1].lower().endswith(AUDIO_EXTS)):
                    continue
                target = dest_dir.joinpath(*map(_portable, parts))
                if not target.resolve().is_relative_to(dest_dir.resolve()):
                    continue                    # never write outside dest_dir
                try:
                    info = z.getinfo(arc)
                except KeyError as exc:     # cut-short or hand-edited pack
                    raise VenuePackError(f"damaged entry: {arc}") from exc
                target = _landing(target, info)
                if not target.is_file():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with _open_member(z, info) as fsrc, open(target, "wb") as fdst:
                        written.append(target)
                        shutil.copyfileobj(fsrc, fdst, 1 << 20)
                mapping[orig] = str(target)
                if progress:
                    progress(i, len(music))
    except BaseException as err:
        for t in written:
            try:
                t.unlink(missing_ok=True)
            except OSError as exc:
                # A locked file must not hide why we are here, nor spare the rest.
                log.warning("⚠️ Cancelled import left a file behind\n"
                            "file: %s\n"
                            "error: %s", t, exc)
        # Damaged compressed bytes, a bad CRC, a member zipfile cannot unpack:
        # the dialogs know only VenuePackError (and OSError) as "this pack
        # cannot be read".
        if isinstance(err, UNREADABLE_ZIP):
            raise VenuePackError(f"damaged pack: {err}") from err
        raise
    return mapping


def _picture_name(arc: str) -> str | None:
    """The file name of a packed picture, or None for anything but one plain
    picture name right under picture/: the name comes from the pack itself."""
    parts = PurePath(arc).parts
    if len(parts) != 2 or parts[0] != PICTURE_FOLDER:
        return None
    name = parts[1]
    if ":" in name or name in (".", "..") or not name.lower().endswith(PICTURE_EXTS):
        return None
    return _portable(name)


def extract_picture(src: Path, dest_dir: Path) -> dict:
    """Unpack the presenter's picture into `dest_dir`; original path -> new
    path. The same picture already there is reused (see `_landing`)."""
    dest_dir = Path(dest_dir)
    mapping = {}
    try:
        with zipfile.ZipFile(src) as z:
            for orig, arc in (_manifest(z).get("picture") or {}).items():
                name = _picture_name(arc)
                if name is None:
                    continue
                try:
                    info = z.getinfo(arc)
                except KeyError as exc:
                    raise VenuePackError(f"damaged entry: {arc}") from exc
                if info.file_size > MAX_DOC_BYTES:
                    raise VenuePackError(f"entry too large: {arc}")
                target = _landing(dest_dir / name, info)
                if not target.is_file():
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    with _open_member(z, info) as fsrc, open(target, "wb") as fdst:
                        shutil.copyfileobj(fsrc, fdst, 1 << 20)
                mapping[orig] = str(target)
    except UNREADABLE_ZIP as err:
        raise VenuePackError(f"damaged pack: {err}") from err
    return mapping


# ── Staged import, applied at the next start ─────────────────────────────────

def has_pending(state_dir: Path) -> bool:
    return (Path(state_dir) / STAGE_DIR).is_dir()


def stage_import(src: Path, state_dir: Path, music_dir: Path | None,
                 progress=None, cancelled=None, only=None,
                 picture_dir: Path | None = None) -> Pack:
    """Read the pack, unpack its music into `music_dir` (None: leave it), point
    the documents at it and park them for apply_pending(). `only` names the
    documents to take over (None: all of them); the rest of the pack is left.
    The returned pack names the music it could not unpack (`skipped`).
    Taken settings bring the presenter's picture into `picture_dir` (None:
    the app's own picture folder)."""
    pack = read_pack(src)
    docs = pack.docs
    if only is not None:
        docs = {n: o for n, o in docs.items() if n in only}
        if not docs:
            raise VenuePackError("none of the chosen parts is in the pack")
    if music_dir is not None and pack.music:
        mapping = extract_music(src, music_dir, progress, cancelled)
        pack.skipped = [track for track in pack.music if track not in mapping]
        docs = {name: remap(obj, mapping) for name, obj in docs.items()}
    if SETTINGS_FILE in docs:
        pictures = extract_picture(src, picture_dir or PRESENTER_PICTURE_DIR)
        docs = {**docs, SETTINGS_FILE: remap(docs[SETTINGS_FILE], pictures)}
        if is_foreign_network(_settings_picture(docs)):
            # The presenter would open it at every start. This PC keeps its own.
            del docs[SETTINGS_FILE][PICTURE_SETTING]
    stage = Path(state_dir) / STAGE_DIR
    # Built next to the old stage and swapped in once complete: a crash or a
    # full disk half way must not take an import that is still waiting with it.
    building = stage.with_name(STAGE_DIR + ".new")
    shutil.rmtree(building, ignore_errors=True)
    building.mkdir(parents=True)
    try:
        for name, obj in docs.items():
            (building / PurePath(name).name).write_text(
                json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
        (building / STAGE_DONE).write_text("", encoding="utf-8")
        _drop_stage(stage)
        building.rename(stage)
    except BaseException:
        shutil.rmtree(building, ignore_errors=True)
        raise
    return pack


def _drop_stage(stage: Path) -> None:
    """Remove a stage, its done marker first: a file a virus scanner holds
    may keep the folder, and a marker left in it would apply the pack again
    at every start, over whatever the user changed since."""
    with contextlib.suppress(OSError):
        (stage / STAGE_DONE).unlink()
    shutil.rmtree(stage, ignore_errors=True)


def apply_pending(state_dir: Path) -> list[str]:
    """Put a staged import in place: the live files are copied aside first, the
    settings are merged so this machine keeps its own folders, and the tracks
    this machine lacks are looked up under those folders (`relink`). Returns
    the file names replaced ([] when nothing was staged)."""
    state_dir = Path(state_dir)
    stage = state_dir / STAGE_DIR
    if not stage.is_dir():
        return []
    if not (stage / STAGE_DONE).exists():
        # A crash or a full disk stopped the staging half way: applying it
        # would merge some documents and leave the rest at their old values.
        log.warning("⚠️ Venue import was interrupted while staging, discarded\n"
                    "stage: %s", stage)
        shutil.rmtree(stage, ignore_errors=True)
        return []
    docs = {}
    for src in sorted(p for p in stage.iterdir() if p.name in PACK_FILES):
        try:
            docs[src.name] = json.loads(src.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            log.warning("⚠️ Venue import entry skipped\n"
                        "file: %s\n"
                        "error: %s", src.name, exc)
    # Settings that are no object cannot be merged. Raised from here they
    # would leave the stage in place, and every start would fail on it again.
    if SETTINGS_FILE in docs and not isinstance(docs[SETTINGS_FILE], dict):
        log.warning("⚠️ Venue import entry skipped\n"
                    "file: %s\n"
                    "error: not a JSON object", SETTINGS_FILE)
        del docs[SETTINGS_FILE]
    live_settings = state_dir / SETTINGS_FILE
    try:
        local = json.loads(live_settings.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        local = {}
    except (OSError, ValueError):
        local = None
    if local is not None and not isinstance(local, dict):
        local = None
    if local is None:
        # This machine's folders are in a file that did not read: merging into
        # nothing would put the pack's folders in their place.
        if SETTINGS_FILE in docs:
            log.warning("⚠️ Venue import entry skipped\n"
                        "file: %s\n"
                        "error: this machine's settings are unreadable, not merged",
                        SETTINGS_FILE)
            del docs[SETTINGS_FILE]
        local = {}
    if SETTINGS_FILE in docs:
        docs[SETTINGS_FILE] = merge_settings(local, docs[SETTINGS_FILE])
    docs, relinked = relink(docs, docs.get(SETTINGS_FILE, local))
    backup = state_dir / (BACKUP_PREFIX + time.strftime("%Y%m%d-%H%M%S"))
    # All or nothing: every live file is copied aside before the first one is
    # replaced, and a failed write puts the ones already replaced back. The
    # stage stays, so the next start tries again (a file locked by a sync
    # client or a virus scanner usually is not locked for long).
    applied = []
    try:
        backup.mkdir(exist_ok=True)
        for name in docs:
            if (state_dir / name).exists():
                shutil.copy2(state_dir / name, backup / name)
        for name, obj in docs.items():
            write_json_atomic(state_dir / name, obj)
            applied.append(name)
    except OSError as exc:
        _roll_back(state_dir, backup, applied)
        log.warning("⚠️ Venue pack not applied, tried again next start\n"
                    "error: %s", exc)
        return []
    _drop_stage(stage)
    _prune_backups(state_dir)
    log.info("📥 Venue pack applied\n"
             "files: %s\n"
             "paths relinked: %d\n"
             "backup: %s", ", ".join(applied) or "none", relinked, backup.name)
    return applied


def _prune_backups(state_dir: Path) -> None:
    """Keep only the newest BACKUPS_KEPT folders of replaced files; the time
    stamp in the name sorts like the time itself."""
    for old in sorted(state_dir.glob(BACKUP_PREFIX + "*"))[:-BACKUPS_KEPT]:
        shutil.rmtree(old, ignore_errors=True)


def _roll_back(state_dir: Path, backup: Path, written: list[str]) -> None:
    """Put back the files a half-done apply_pending already replaced: the
    backed-up copy where there was one, else the new file goes again. The backup
    is only removed when every file came back: after a failure it is the one
    intact copy left."""
    failed = False
    for name in written:
        try:
            if (backup / name).exists():
                shutil.copy2(backup / name, state_dir / name)
            else:
                (state_dir / name).unlink()
        except OSError as exc:
            log.error("🗄️ Venue import roll-back failed\n"
                      "file: %s\n"
                      "error: %s", name, exc)
            failed = True
    if failed:
        log.error("🗄️ Venue import backup kept for recovery\n"
                  "backup: %s", backup)
        return
    shutil.rmtree(backup, ignore_errors=True)
