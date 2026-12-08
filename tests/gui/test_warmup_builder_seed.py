"""🎲 A warm-up list can be built again from the seed in the log.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.test_warmup_builder_seed -v

The tournament generator logs its seed and draws only from its own rng, so a
playlist someone reports can be rebuilt. The warm-up worker drew from the
interpreter's global `random` (REVIEW 2026-12-03 / 2026-12-07): now it makes a
seed per build, logs it, and hands the builder a Random of its own.
"""
import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_warmup_seed_"))

from PySide6.QtWidgets import QApplication

from gui.workers import WarmupBuilder
from planner.generate import warmup
from planner.models import MusicEntry

app = QApplication.instance() or QApplication([])

MODES = {
    "etds": {"include_latin": False},
    "class": {"style": "Standard", "dance_class": "S"},
    "competition": {"style": "Standard", "dance_class": "S",
                    "dances": ["LW", "TG", "SF"], "heats": 2, "rounds": 2, "final_heats": 1},
}


def _entries():
    return [MusicEntry(path=Path(f"C:/m/standardcd/{d}{i}.mp3"), title=f"{d} {i}",
                       dance=d, popularity=5, duration=180)
            for d in ("LW", "TG", "WW", "SF", "QS") for i in range(12)]


class WarmupBuilderSeedTest(unittest.TestCase):

    def build(self, mode, global_seed):
        random.seed(global_seed)   # a different global state each time
        worker = WarmupBuilder(_entries(), mode, MODES[mode])
        out, errors = [], []
        worker.done.connect(out.append)
        worker.error.connect(errors.append)
        with mock.patch.object(warmup.secrets, "randbits", return_value=4711), \
                self.assertLogs("dancesport.suggester", "INFO") as logs:
            worker.run()
        self.assertEqual(errors, [])
        return [e.title for e in out[0]], "\n".join(logs.output)

    # ===== Acceptance criteria =====
    def test_the_same_seed_rebuilds_the_same_list_whatever_the_global_random(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                first, _ = self.build(mode, 1)
                again, _ = self.build(mode, 2)
                self.assertEqual(first, again)

    def test_the_seed_is_logged(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                _, logged = self.build(mode, 1)
                self.assertIn("seed: 4711", logged)


if __name__ == "__main__":
    unittest.main()
