"""🎛 The window's playlist tables: the decks, the 📅 day decks, the wishlists
and the warm-up list, and the Deck kept for each of them.

Split off MainWindow (H1, DeckManager steps), where they were 19 loose
attributes that every deck, fold, wishlist, persistence and player mixin
read. Held here, the window has one name for "its tables".

A state move only: the window still creates the tables (`_setup_decks`)
and wires them up, decides which one has the focus and how many show, and
`self.deck(table)` still hands out each table's Deck.
"""
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from gui.decks.deck import Deck
    from gui.table.playlist_table import PlaylistTable


# MainWindow._setup_decks fills every table while the window is built, and
# none of them is None after that. Until then they are None, which only a test
# host that leaves a table out ever sees; typed as filled, so that no caller
# has to check for a table the window always has.
UNSET = cast("PlaylistTable", None)


class DeckSet:
    """Every PlaylistTable the main window shows, built once at startup.

    - `tableA` … `tableH`: the eight playlist decks, also in `decks`.
    - `day_decks`: the eight 📅 competition-day decks.
    - `wishlist` … `wishlist4`: the flat wishlists, also in `wishlists`.
    - `warmup_table`: the warm-up (Eintanzen) list.
    - `all_tables`: all of the above, the decks first and the warm-up last.
    - `deck_of`: each table's Deck, reached through `MainWindow.deck(table)`.
    - `landed`: the lists filled anew while `_cues_held` runs, else None.
    - `table`: the focused deck, the one the toolbar and the combos act on.
    - `deck_count`: how many decks are visible: 1, 2, 4 or 8, or 0 when
      only playing.
    """

    def __init__(self) -> None:
        self.tableA: PlaylistTable = UNSET
        self.tableB: PlaylistTable = UNSET
        self.tableC: PlaylistTable = UNSET
        self.tableD: PlaylistTable = UNSET
        self.tableE: PlaylistTable = UNSET
        self.tableF: PlaylistTable = UNSET
        self.tableG: PlaylistTable = UNSET
        self.tableH: PlaylistTable = UNSET
        self.wishlist: PlaylistTable = UNSET
        self.wishlist2: PlaylistTable = UNSET
        self.wishlist3: PlaylistTable = UNSET
        self.wishlist4: PlaylistTable = UNSET
        self.warmup_table: PlaylistTable = UNSET
        self.decks: list[PlaylistTable] = []
        self.day_decks: list[PlaylistTable] = []
        self.wishlists: list[PlaylistTable] = []
        self.all_tables: list[PlaylistTable] = []
        self.deck_of: dict[PlaylistTable, Deck] = {}
        self.landed: list[PlaylistTable] | None = None
        self.table: PlaylistTable = UNSET
        self.deck_count = 1
