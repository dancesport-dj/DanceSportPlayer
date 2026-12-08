"""The lyrics worker's real protocol with a fake transcriber, for the client
tests (test_lyrics_worker.ClientTest). Run from the repo root."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from planner.lyrics import worker  # noqa: E402
from tests.planner.lyrics.test_lyrics_analysis import SONG, FakeTranscriber, _segs  # noqa: E402

if __name__ == "__main__":
    worker.main(lambda: FakeTranscriber(_segs(SONG)))
