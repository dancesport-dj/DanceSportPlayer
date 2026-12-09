#!/usr/bin/env python3
"""Reading a path that arrived as text from another machine.

A playlist, a venue pack or the library database written on Windows carries
`D:\\music\\Tango\\T (TG 32).mp3`. On macOS and Linux `Path` takes the
backslash for a letter of the name, so `.stem` there answers the whole line
and the folder names are empty. `PureWindowsPath` splits on both `\\` and `/`
on every system, and on Windows it gives exactly what `Path` gave before,
so keys built from these names stay the same there.
"""

from pathlib import PurePath, PureWindowsPath


def file_name(text: str) -> str:
    """The last part of the line: `T (TG 32).mp3`, or a folder's own name."""
    return PureWindowsPath(text).name


def file_stem(text: str) -> str:
    """The file name without its extension: `T (TG 32)` for the line above."""
    return PureWindowsPath(text).stem


def path_stem(path: PurePath) -> str:
    """`path.stem`, also for a Path that holds Windows text on macOS or Linux.

    There the whole line is one name, so its stem still carries the folders:
    only then is the name after the last backslash taken. On Windows a stem
    never holds one, so the hot paths (46k entries) pay one `in` check."""
    stem = path.stem
    return file_name(stem) if "\\" in stem else stem


def path_parts(path: PurePath) -> tuple[str, ...]:
    """`path.parts`, also for a Path that holds Windows text on macOS or Linux.

    Guarded like `path_stem`: only a name that still holds a backslash is
    split again, so the per-entry style and category checks stay cheap."""
    return PureWindowsPath(str(path)).parts if "\\" in path.name else path.parts


def folder_names(text: str) -> tuple[str, ...]:
    """The parts before the file name, drive or root first, on any system."""
    return PureWindowsPath(text).parts[:-1]
