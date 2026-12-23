"""Library steps the app runs on two threads, done in one call for a test,
and the patch that makes one file of a scan the stuck one."""
from unittest import mock

import planner.music.library as library


def relearn(lib) -> int:
    """Re-learn playlist popularity from the M3U folder, as the 📜 worker and
    the GUI thread do together (learn off the thread, adopt on it).
    Returns the number of M3U files analyzed."""
    return lib.adopt_playlist_index(lib.learn_playlist_index())


def only_stuck(name: str, secs: float = 0.2):
    """A patch: the scan gives up its wait for the file `name` after `secs`,
    and waits as long as it takes for every other file. With a short
    STALL_SECS for all, a healthy file read late on a busy machine is set
    aside too."""
    real = library.ReadAhead.take

    def take(ahead, path):
        with mock.patch.object(library, "STALL_SECS", secs if path.name == name else 60.0):
            return real(ahead, path)

    return mock.patch.object(library.ReadAhead, "take", take)
