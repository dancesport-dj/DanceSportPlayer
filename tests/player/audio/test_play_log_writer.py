"""📜 The play log's writer thread: every play posted lands, whatever one did."""
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from player.audio import play_log_writer
from player.audio.play_log_writer import Play, PlayLogWriter


def _play(name):
    return Play(started=datetime(2026, 12, 3, 20, 0), path=Path(name),
                artist="", title=name, dance="SW", list_name="", length=90.0,
                list_folder="")


class PlayLogWriterTest(unittest.TestCase):

    # ===== Core behavior =====

    def test_a_play_that_fails_any_way_does_not_stop_the_later_ones(self):
        recorded = []

        def record(started, path, *args, **kwargs):
            if path.name == "broken.mp3":
                raise ValueError("tag reader gave up")
            recorded.append(path.name)

        writer = PlayLogWriter()
        with mock.patch.object(play_log_writer.play_log, "record", side_effect=record), \
                mock.patch.object(play_log_writer.play_log, "composer_of", return_value=""):
            writer.post(_play("broken.mp3"))
            self.assertTrue(writer.drain(10.0))
            writer.post(_play("waltz.mp3"))
            self.assertTrue(writer.drain(10.0))
        self.assertEqual(recorded, ["waltz.mp3"])


if __name__ == "__main__":
    unittest.main()
