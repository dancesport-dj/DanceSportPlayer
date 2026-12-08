#!/usr/bin/env python3
"""
Dancesport Playlist Planner, command line: py dancesport_planner.py

The interactive text planner lives in planner.cli; this file only starts it.
Code imports the planner module that owns a name, never this file
(tests/app/test_facade_imports.py).
"""

import io
import sys

# ── UTF-8 fix for Windows console ─────────────────────────────────────────────
# A windowed (no-console) build — pythonw or a PyInstaller GUI .exe — has no
# stdout at all (sys.stdout is None), so guard before touching its encoding.
if (isinstance(sys.stdout, io.TextIOWrapper) and sys.stdout.encoding
        and sys.stdout.encoding.lower() not in ('utf-8', 'utf-8-sig')):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from planner.cli import main  # noqa: E402  (after the console is UTF-8)

if __name__ == "__main__":
    main()
