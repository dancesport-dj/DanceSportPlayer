#!/usr/bin/env python3
"""An old database upgrades to the same columns, in the same order, as a fresh one.

Run:  py -m unittest tests.planner.music.test_db_upgrade_column_order -v

Every column added after a table first shipped comes in by `ALTER TABLE … ADD
COLUMN`, which always appends. scan_meta / global_meta are read and written by
position (`META_COLS`, `meta_to_row`), so the migrations must append in exactly
the order of the fresh DDL; their docstrings say so ("MUST run after …"), no
test held them to it. A database of every age is built here by cutting columns
off the end of the fresh schema, the way each release appended them.
"""

import os
import re
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_db_upgrade_"))

import planner.music.db as pdb
from planner import config as planner_config

# Columns each table gained after it first shipped, in the order they came.
ADDED = {
    "scan_meta": ["duration", "tag_album", "comment_tags", "rating", "custom",
                  "tag_bpm", "tag_comment", "tag_genre"],
    "global_meta": ["duration", "tag_album", "comment_tags", "rating", "custom",
                    "tag_bpm", "tag_comment", "tag_genre"],
    "tag_edits": ["custom", "title", "tag_artist", "tag_album", "year", "genre",
                  "tag_comment"],
    "playlist_index": ["fkeys", "skeys"],
    "features": ["mfcc_mean", "mfcc_cov"],
    "pd_highlights": ["manual"],
    "loudness": ["tp"],
    "waveforms": ["average"],
    "play_log": ["composer", "list_folder"],
}


def _split_top_level(body: str) -> list[str]:
    """The comma-separated parts of a CREATE TABLE body, commas inside ( ) kept."""
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(body):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(body[start:i].strip())
            start = i + 1
    parts.append(body[start:].strip())
    return parts


def _without_columns(create_sql: str, dropped: set[str]) -> str:
    """`create_sql` with the definitions of the `dropped` columns removed."""
    head, _, rest = create_sql.partition("(")
    body = rest[:rest.rindex(")")]
    kept = [part for part in _split_top_level(body)
            if re.match(r"\w+", part).group(0) not in dropped]
    return f"{head}({', '.join(kept)})"


class DbUpgradeColumnOrderTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_db_upgrade_"))
        saved = (planner_config.AUDIO_DB_FILE, pdb.DB_LOCAL, pdb.DB_INITIALIZED)
        self.addCleanup(self._restore, saved)
        # Its own thread-local first: _close() must never close the shared one.
        pdb.DB_LOCAL = threading.local()
        self.fresh_schema = self._open(self.dir / "fresh.db")
        self.fresh_tables = {name: self._columns(self.dir / "fresh.db", name)
                             for name in ADDED}

    def _restore(self, saved):
        self._close()
        planner_config.AUDIO_DB_FILE, pdb.DB_LOCAL, pdb.DB_INITIALIZED = saved

    def _close(self):
        conn = getattr(pdb.DB_LOCAL, "conn", None)
        if conn is not None:
            conn.close()

    def _open(self, path: Path) -> dict[str, str]:
        """Run the startup migration on `path`; the CREATE statement of each table."""
        self._close()
        planner_config.AUDIO_DB_FILE = path
        pdb.DB_LOCAL = threading.local()
        pdb.DB_INITIALIZED = False
        conn = pdb.db()
        schema = dict(conn.execute(
            "SELECT name, sql FROM sqlite_master WHERE type = 'table'").fetchall())
        self._close()
        return schema

    def _columns(self, path: Path, table: str) -> list[tuple[str, str]]:
        conn = sqlite3.connect(str(path))
        try:
            return [(r[1], r[2]) for r in conn.execute(f"PRAGMA table_info({table})")]
        finally:
            conn.close()

    def _old_database(self, path: Path, missing: int) -> None:
        """A database whose tables lack the last `missing` added columns each."""
        conn = sqlite3.connect(str(path))
        virtual = [n for n, sql in self.fresh_schema.items() if sql.startswith("CREATE VIRTUAL")]
        for name, sql in self.fresh_schema.items():
            # A word index (FTS5) makes its own shadow tables.
            if any(name.startswith(v + "_") for v in virtual):
                continue
            added = ADDED.get(name, [])
            dropped = set(added[len(added) - missing:]) if missing else set()
            conn.execute(_without_columns(sql, dropped))
        # The detect-version markers of a current database, so the upgrade
        # does not also clear the cached rows as stale.
        conn.execute("ATTACH DATABASE ? AS fresh", (str(self.dir / "fresh.db"),))
        conn.execute("INSERT INTO app_meta SELECT * FROM fresh.app_meta")
        conn.commit()
        conn.execute("DETACH DATABASE fresh")
        conn.execute(f"PRAGMA user_version = {pdb.SCHEMA_VERSION}")
        conn.commit()
        conn.close()

    # ===== Acceptance criteria =====

    def test_a_database_of_every_age_upgrades_to_the_fresh_column_order(self):
        longest = max(len(cols) for cols in ADDED.values())
        for missing in range(1, longest + 1):
            with self.subTest(missing_columns=missing):
                path = self.dir / f"old_{missing}.db"
                self._old_database(path, missing)
                self._open(path)
                for table, fresh in self.fresh_tables.items():
                    self.assertEqual(self._columns(path, table), fresh, table)

    # ===== Core behavior =====

    def test_a_cached_row_keeps_its_values_through_the_upgrade(self):
        path = self.dir / "old_meta.db"
        self._old_database(path, missing=len(ADDED["scan_meta"]))
        conn = sqlite3.connect(str(path))
        conn.execute("INSERT INTO scan_meta (ckey, title, dance, bpm) "
                     "VALUES ('abc::song', 'Moon River', 'WW', 29)")
        conn.commit()
        conn.close()

        self._open(path)

        conn = sqlite3.connect(str(path))
        row = conn.execute(f"SELECT {', '.join(pdb.META_COLS)} FROM scan_meta "
                           "WHERE ckey = 'abc::song'").fetchone()
        conn.close()
        values = dict(zip(pdb.META_COLS, row, strict=True))
        self.assertEqual((values["title"], values["dance"], values["bpm"]),
                         ("Moon River", "WW", 29))
        self.assertIsNone(values["tag_genre"])

    # ===== Coverage and null checks =====

    def test_the_test_schema_cut_drops_only_the_named_columns(self):
        sql = "CREATE TABLE t (a TEXT, b INTEGER DEFAULT 0, PRIMARY KEY (a, b), c REAL)"
        self.assertEqual(_without_columns(sql, {"c"}),
                         "CREATE TABLE t (a TEXT, b INTEGER DEFAULT 0, PRIMARY KEY (a, b))")


if __name__ == "__main__":
    unittest.main(verbosity=2)
