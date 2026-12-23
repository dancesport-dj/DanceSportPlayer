"""A build never deletes the database and settings kept in its output folder.

Run:  py -m unittest tests.app.test_dist_guard -v

Review 2026-12-22 BU2: BUILD.md and the build script said the app's data stays
next to the .exe in the dist folder, and the next build emptied that folder
without asking.
"""
import re
import tempfile
import unittest
from pathlib import Path

from tools.dev import dist_guard

ROOT = Path(__file__).resolve().parents[2]
APP = "DanceSport-Player"


class DistGuardTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dist = Path(tmp.name)
        self.folder = self.dist / APP

    def fill(self, *names):
        self.folder.mkdir()
        for name in names:
            (self.folder / name).write_text("x", encoding="utf-8")

    # ===== Acceptance criteria =====
    def test_a_folder_with_user_data_stops_the_build(self):
        self.fill(f"{APP}.exe", "audio_features.db", "gui_settings.json")
        (self.folder / "playlists").mkdir()
        with self.assertRaises(SystemExit) as stopped:
            dist_guard.refuse_user_data(str(self.dist), APP)
        for name in ("audio_features.db", "gui_settings.json", "playlists"):
            self.assertIn(name, str(stopped.exception))
        self.assertNotIn(f"{APP}.exe\n", str(stopped.exception))

    def test_a_build_that_was_only_started_or_never_made_is_replaced(self):
        dist_guard.refuse_user_data(str(self.dist), APP)
        self.fill(f"{APP}.exe", APP, "ffmpeg.exe", "fpcalc.exe", "Manual.pdf", "Handbuch.pdf",
                  "README.txt", "build_commit.txt", "session.log", "app.lock")
        (self.folder / "_internal").mkdir()
        (self.folder / "Licenses").mkdir()
        dist_guard.refuse_user_data(str(self.dist), APP)

    def test_the_spec_asks_before_it_builds(self):
        spec = (ROOT / "dancesport.spec").read_text(encoding="utf-8")
        asks = spec.index("\nrefuse_user_data(DISTPATH, app_name)")
        self.assertLess(asks, spec.index(" = Analysis("))
        self.assertLess(asks, spec.index("COLLECT("))

    # ===== Core behavior =====
    def test_the_message_prints_on_a_windows_console(self):
        self.fill("Größe 🎵.m3u")
        with self.assertRaises(SystemExit) as stopped:
            dist_guard.refuse_user_data(str(self.dist), APP)
        str(stopped.exception).split("\n", 1)[1].encode("ascii")

    def test_everything_the_scripts_copy_in_is_known(self):
        """A file a script puts there and the guard does not know would stop
        every second build."""
        copied = set()
        bat = (ROOT / "build_exe.bat").read_text(encoding="utf-8")
        copied |= set(re.findall(r'%APP_NAME%\\([\w.]+)', bat))
        sh = (ROOT / "build_linux.sh").read_text(encoding="utf-8")
        copied |= set(re.findall(r'dist/\$APP_NAME/([\w.]+)', sh))
        self.assertGreater(len(copied), 5)
        self.fill(*copied)
        self.assertEqual(dist_guard.user_data(self.folder, APP), [])


if __name__ == "__main__":
    unittest.main()
