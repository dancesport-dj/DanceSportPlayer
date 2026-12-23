"""The working playlist's autosave: writing it with its backup chain, keeping a copy aside, and reading it back."""
import logging
from pathlib import Path


def _autosave_backup_path(n: int) -> Path:
    live = dialogs.AUTOSAVE.path
    return live.with_name(f"{live.stem}.{n}.json")

def _rotate_autosave_backups() -> None:
    """Shift autosave_playlist.json into the .1 … .5 backup chain (best-effort).

    Skipped while the newest backup is still fresh (< AUTOSAVE_BACKUP_MIN_AGE),
    so bursts of grid edits don't flush the whole history with near-identical
    copies — the chain keeps ≥25 minutes of session history to fall back to."""
    if not dialogs.AUTOSAVE.exists():
        return
    newest = _autosave_backup_path(1)
    try:
        import time
        if newest.exists() and time.time() - newest.stat().st_mtime < dialogs.AUTOSAVE_BACKUP_MIN_AGE:
            return
        # Nothing changed since the last backup: another copy would only push
        # an older state out of the chain.
        if newest.exists() and newest.read_bytes() == dialogs.AUTOSAVE.path.read_bytes():
            return
        for n in range(dialogs.AUTOSAVE_BACKUPS - 1, 0, -1):
            src = _autosave_backup_path(n)
            if src.exists():
                src.replace(_autosave_backup_path(n + 1))
        # Copy (not move) the current file into slot 1: a failure between rotate
        # and the new write must never leave us without a current autosave.
        # copyfile, not copy2: the backup's mtime is when it was cut, which is
        # what the throttle above measures.
        import shutil
        shutil.copyfile(dialogs.AUTOSAVE.path, newest)
    except Exception as exc:
        dialogs.log.warning("⚠️ Autosave backup rotation failed: %s", exc)

def save_autosave(state: dict) -> bool:
    """Persist the current working-playlist state (best-effort, never raises).

    Written atomically so a crash mid-save can't corrupt the previous autosave;
    time-spaced backup copies (.1 … .5) keep older session states recoverable.
    False when the file did not land — the caller decides what to tell the user."""
    _rotate_autosave_backups()
    return dialogs.AUTOSAVE.write(state)

def autosave_kept_path() -> Path:
    """Where the autosave goes when a launch could not bring all of it back."""
    live = dialogs.AUTOSAVE.path
    return live.with_name(f"{live.stem}.incomplete-restore.json")

def keep_autosave_copy() -> Path | None:
    """Copy the autosave aside before the thinned-out desk of an incomplete
    restore gets written over it — F: unplugged at launch drops every track on
    it, and the .1 … .5 chain rotates the good file out within half an hour.
    A copy is never overwritten: the next launch with the drive still gone sees
    the thinned desk the last one wrote back, so it goes to `….2.json`, `….3.json`
    and so on (unless an existing copy already holds exactly these bytes).
    Only the newest KEPT_RESTORE_COPIES stay; older ones are removed.
    Returns the copy, or None when there was nothing to copy."""
    if not dialogs.AUTOSAVE.exists():
        return None
    first = autosave_kept_path()
    try:
        import shutil
        live = dialogs.AUTOSAVE.path.read_bytes()
        # Pruning leaves gaps in the numbering, so every copy is compared.
        older = list(first.parent.glob(f"{first.stem}*{first.suffix}"))
        for kept in older:
            try:
                if kept.read_bytes() == live:
                    return kept
            except OSError as exc:   # locked or damaged: the new copy is made all the same
                dialogs.log.warning("⚠️ Could not read an older kept session\n"
                                    "file: %s\n"
                                    "error: %s", kept.name, exc)
        kept = first
        n = 1
        while kept.exists():
            n += 1
            kept = first.with_name(f"{first.stem}.{n}{first.suffix}")
        shutil.copy2(dialogs.AUTOSAVE.path, kept)
    except OSError as exc:
        dialogs.log.warning("⚠️ Could not keep the autosave aside: %s", exc)
        return None
    _prune_kept_copies(older)
    return kept

def _prune_kept_copies(older: list[Path]):
    """Remove all but the newest kept copies, the one just made counted in.
    copy2 carries the autosave's mtime, so the age is the session's age."""
    try:
        by_age = sorted(older, key=lambda p: p.stat().st_mtime, reverse=True)
        for old in by_age[dialogs.KEPT_RESTORE_COPIES - 1:]:
            old.unlink(missing_ok=True)
            dialogs.log.info("🗑️ Removed an old kept session\n"
                     "file: %s", old.name)
    except OSError as exc:
        dialogs.log.warning("⚠️ Could not remove old kept sessions: %s", exc)

def load_autosave() -> dict | None:
    """Read the autosaved playlist state, or None when absent / unreadable."""
    data = dialogs.AUTOSAVE.read()
    # Accept the current envelope, earlier envelope versions (they simply
    # lack the newer keys) and the legacy single-playlist file (v1);
    # _restore_playlist normalises them all.
    if isinstance(data, dict) and data.get("version") in (1, 2, 3, dialogs.AUTOSAVE_VERSION):
        for key in validate_env(data):
            logging.warning("🗂️ Autosave: dropped %r, it has the wrong type", key)
        return data
    if isinstance(data, dict):
        # A newer build's file: not restored, and the first edit would write the
        # default desk over it. (An unparseable file is kept aside by the store.)
        kept = keep_autosave_copy()
        logging.warning("🗂️ Autosave: version %r is not known to this build\n"
                        "kept as: %s", data.get("version"), kept)
    return None

def validate_env(data: dict) -> list[str]:
    """Drop the top-level parts of an autosave whose container type is wrong.

    The version number says nothing about the contents of a file that is
    hand-edited or copied between machines; a part that is not the dict or list
    the restore expects is removed, so it restores as absent instead of
    failing the whole restore. Returns the dropped keys (#28). A part saved as
    null is a deck with no playlist, which the writer produces on its own: it
    restores as absent too, and is no wrong type.
    """
    dropped = []
    for keys, kind in ((dialogs.ENV_DICTS, dict), (dialogs.ENV_LISTS, list)):
        for key in keys:
            if key in data and data[key] is None:
                del data[key]
            elif key in data and not isinstance(data[key], kind):
                del data[key]
                dropped.append(key)
    return dropped


# Imported last: gui.dialogs imports this module's code back, and the code
# above reads its names only when it runs, so either module can be imported first.
from gui import dialogs  # noqa: E402
