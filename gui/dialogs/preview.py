"""▶ Pre-hearing a title from a dialog, on the decks' shared player.

Split off gui.dialogs.similar_dialog, so every dialog with ▶ buttons gives
the player back the same way.
"""
from PySide6.QtCore import QObject, Signal


class PreviewNews(QObject):
    """The main window's word that a player stopped or changed hands. One for
    the whole program, as path_look.LOOK_NEWS."""
    stopped = Signal()


PREVIEW_NEWS = PreviewNews()


def preview_over(widget, started) -> bool:
    """Whether the title `widget` started is no longer playing."""
    host = widget.parentWidget()
    sounding = getattr(host.window() if host else None, "prehear_sounding", None)
    return sounding is None or sounding() != started


def release_decks(widget) -> None:
    """The preview takes the decks' shared player over — the row that was
    running has to give its ■ back, or it keeps claiming the music."""
    host = widget.parentWidget()
    release = getattr(host.window(), "release_play_markers", None) if host else None
    if release is not None:
        release()


def stop_own_preview(widget, started, play_cb) -> None:
    """Stop the player, but only while it is still on the title `widget`
    started. The decks share the player, so a title the operator started
    since then is the live music and has to keep playing."""
    if started is None or not play_cb:
        return
    host = widget.parentWidget()
    win = host.window() if host else None
    # 🎧 prehear_path: the pre-listen title while that is what ▶ plays.
    deck_path = getattr(win, "prehear_path", None) or getattr(win, "deck_path", None)
    if deck_path is not None and deck_path() != started:
        return
    play_cb(None)
