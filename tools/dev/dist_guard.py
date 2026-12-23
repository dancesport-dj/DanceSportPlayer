"""Stops a build before PyInstaller empties an output folder with data in it.

A one-folder build keeps the app's database, settings and playlists beside the
executable, and PyInstaller deletes the whole folder on every build, with
--noconfirm without asking. dancesport.spec calls `refuse_user_data` before it
builds anything, so every way to start a build is covered.
"""
from fnmatch import fnmatch
from pathlib import Path

# What the build and its scripts put there, and logs nobody misses.
BUILT = ("_internal", "ffmpeg.exe", "fpcalc.exe", "manual.pdf", "handbuch.pdf",
         "licenses", "readme.txt", "build_commit.txt", "app.lock", "*.log")


def user_data(folder: Path, app_name: str) -> list[str]:
    """The names in `folder` that no build of `app_name` put there."""
    if not folder.is_dir():
        return []
    built = (*BUILT, app_name.lower(), app_name.lower() + ".exe")
    return sorted(p.name for p in folder.iterdir()
                  if not any(fnmatch(p.name.lower(), name) for name in built))


def refuse_user_data(dist: str, app_name: str) -> None:
    """End the build with a message when the output folder holds user data."""
    folder = Path(dist) / app_name
    if found := user_data(folder, app_name):
        # Plain ASCII: this prints through a cp1252 Windows console.
        names = "\n".join("  " + ascii(name)[1:-1] for name in found)
        raise SystemExit(
            f"ERROR: {folder} holds files the build did not make:\n{names}\n"
            "Building again would delete them for good. Move them to another\n"
            "folder first (and back afterwards), or delete them yourself.")
