"""Where ⚡ Generate and 🤸 Practice draw their titles from.

Both offer the same four pools; the panel's source selector and the warm-up
dialog hand back one of these, and both resolve the wishlists the same way.
"""
from collections.abc import Iterable
from enum import StrEnum

from planner.models import MusicEntry


class Source(StrEnum):
    """The pool a generated list draws from. A str, so the value the combo
    box and the dialog store compares equal to it."""
    LIBRARY = "library"       # the whole Favorites library
    WISHLISTS = "wishlists"   # what is parked in the open ⭐ wishlists
    M3U = "m3u"               # the titles of one .m3u file
    FOLDERS = "folders"       # the titles in chosen library folders


def wishlist_titles(tables: Iterable) -> list[MusicEntry]:
    """The titles of the given ⭐ wishlist tables, in order, each file once."""
    entries: list[MusicEntry] = []
    seen: set[str] = set()
    for table in tables:
        for e in table.wishlist_entries():
            if str(e.path) not in seen:
                seen.add(str(e.path))
                entries.append(e)
    return entries
