"""The test suite, one package per side of the app.
"""
import atexit
import gc
import os
import shutil
import sys
import tempfile

# Test windows enter Playing mode; they must not mute the system sounds of the
# machine the suite runs on (see player.audio.system_sounds.default_backend).
os.environ.setdefault("DANCEPLAYLIST_KEEP_SYSTEM_SOUNDS", "1")

# No test may read or overwrite the real key in the OS credential store
# (planner.secret_store); the one test of the store itself switches it back on.
os.environ.setdefault("DANCEPLAYLIST_NO_SECRET_STORE", "1")

# A test window must not pop the modal headset-volume warning of the machine the
# suite runs on (player.audio.headset_guard); the guard's own tests switch it on.
os.environ.setdefault("DANCEPLAYLIST_NO_HEADSET_GUARD", "1")
# …nor the 🔈 quiet-volume question (player.audio.quiet_guard): many test windows
# start titles with the fader low.
os.environ.setdefault("DANCEPLAYLIST_NO_QUIET_GUARD", "1")

# Settings go to disk on the caller's thread, not shared.stores' writer thread:
# many tests read gui_settings.json right after a click. The writer's own tests
# switch the thread on (tests/shared/test_settings_writer.py).
os.environ.setdefault("DANCEPLAYLIST_SYNC_SETTINGS", "1")

# The audio cache's GUI-thread writes run on the caller's thread too, not on
# planner.music.cache_writer's: many tests read the database right after a
# put. The writer's own tests switch the thread on (tests/planner/music/
# test_cache_writer.py).
os.environ.setdefault("DANCEPLAYLIST_SYNC_CACHE", "1")

# Every temp folder of this test process — the modules' mkdtemp scratch, Qt's
# temp files, those of the processes it starts — lands in one root, removed when
# the run ends. The modules never remove their own.
temp_root = tempfile.mkdtemp(prefix="dp_suite_")
tempfile.tempdir = temp_root
os.environ["TMP"] = os.environ["TEMP"] = os.environ["TMPDIR"] = temp_root

# Everything the app writes — audio_features.db, backups/, caches — goes to a
# throwaway folder, never the real one (see planner.config._env_data_dir).
if not os.environ.get("DANCEPLAYLIST_DATA_DIR"):
    os.environ["DANCEPLAYLIST_DATA_DIR"] = tempfile.mkdtemp(prefix="dp_suite_data_")


def remove_temp_root():
    """Remove this process's temp root. At exit under unittest; pytest-xdist
    workers end without running atexit, so the root conftest.py calls it too.

    Windows deletes no file that is still open: the main thread's database
    connection is closed first; a thread's own is closed as the thread ends."""
    db = sys.modules.get("planner.music.db")
    conn = getattr(db.DB_LOCAL, "conn", None) if db else None
    if conn is not None:
        db.DB_LOCAL.conn = None
        conn.close()
    gc.collect()
    shutil.rmtree(temp_root, ignore_errors=True)


atexit.register(remove_temp_root)
