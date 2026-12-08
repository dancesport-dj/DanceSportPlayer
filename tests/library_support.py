"""Library steps the app runs on two threads, done in one call for a test."""


def relearn(lib) -> int:
    """Re-learn playlist popularity from the M3U folder, as the 📜 worker and
    the GUI thread do together (learn off the thread, adopt on it).
    Returns the number of M3U files analyzed."""
    return lib.adopt_playlist_index(lib.learn_playlist_index())
