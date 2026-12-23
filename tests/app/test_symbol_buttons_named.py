#!/usr/bin/env python3
"""No button shows only a symbol without a name for the screen reader.

Run:  py -m unittest tests.app.test_symbol_buttons_named -v

A screen reader says "minus" for −, or nothing for an icon. The windows of an
evening are built and every button in them is looked at; the source of the
rest (dialogs, rows made on demand) is read for symbol buttons nobody names.
"""
import ast
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_symbol_buttons_"))

from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import QAbstractButton, QAbstractSlider, QLineEdit

import dancesport_gui as gui
from gui.window.layout_store import LAYOUT_KEY
from planner import i18n
from tests.qt_test_support import qapp, reap_widget

ROOT = Path(__file__).resolve().parents[2]
SHIPPED = ("gui", "player", "shared")
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
FACTORY = re.compile(r"(Button|_btn|_button)$")
# Hidden and without a caption until its list plays ("⏭  Auto" or "✋  Manual"
# then), or until a sound card is chosen (the card's name).
CAPTION_LATER = {"AdvanceCorner", "soundBadge"}
# Qt names its dock and tab buttons itself; its own translation is not loaded here.
QT_NAMES = {"Close", "Float", "Scroll Left", "Scroll Right"}
# The scan cannot follow these: two buttons named by the method that sets their
# state (the main window's test looks at them), and one with a title for a text.
NOT_BY_THE_SCAN = {"gui/window/main_deck_box.py: mode_btn",
                   "gui/window/main_deck_box.py: manual_btn",
                   "gui/dialogs/duplicate_titles_dialog.py: rb"}


def says_something(text: str) -> bool:
    return any(char.isalpha() for char in text)


def nameless_buttons(host) -> list[str]:
    """The buttons under `host` whose name a screen reader cannot say."""
    return sorted({f"{type(b.parent()).__name__}: {b.text()!r} ({b.toolTip()[:50]!r})"
                   for b in host.findChildren(QAbstractButton)
                   if not says_something(b.text()) and not says_something(b.accessibleName())
                   and not b.objectName().startswith("qt_")     # Qt's own, inside its widgets
                   and not isinstance(b.parent(), QLineEdit)    # …and its ✕ in a text box
                   and b.objectName() not in CAPTION_LATER})


class BuiltWindowsTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def open_window(self):
        settings = {"app_mode": "both", "play_mode": "playing", LAYOUT_KEY: {}}
        with mock.patch.object(gui, "load_settings", lambda *a, **kw: settings):
            win = gui.MainWindow()
        win.loading_dlg.accept()
        self.addCleanup(reap_widget, win)
        return win

    # ===== Acceptance criteria =====

    def test_the_main_window(self):
        win = self.open_window()
        for level in (0, 2):        # with words, and shrunk to icons
            with self.subTest(toolbar=level):
                win._apply_toolbar_compact(level)
                self.assertEqual(nameless_buttons(win), [])

    def test_the_names_follow_the_language(self):
        # The other catalogs hold every key the German one has (test_catalog_parity).
        def names(host):
            return {b.accessibleName() for b in host.findChildren(QAbstractButton)
                    if not says_something(b.text()) and b.accessibleName()}
        english = names(self.open_window())
        self.addCleanup(i18n.set_active, i18n.active_language())
        i18n.set_active("de")
        i18n.install_text_hook()
        self.addCleanup(i18n._restore_text_hook)
        self.assertEqual(english & names(self.open_window()) - QT_NAMES, set())

    def test_the_cartwall(self):
        from player.widgets.cartwall import CartwallWidget
        wall = CartwallWidget()
        self.addCleanup(reap_widget, wall)
        wall.resize(120, 400)       # too narrow for the words on ⏹
        self.assertEqual(nameless_buttons(wall), [])

    def test_the_mini_player_and_its_sliders(self):
        from player.widgets.preview_overlay import PreviewOverlay
        out = QAudioOutput()
        mini = PreviewOverlay(QMediaPlayer(out), out)
        self.addCleanup(reap_widget, mini)
        self.assertEqual(nameless_buttons(mini), [])
        self.assertEqual([s.accessibleName() for s in mini.findChildren(QAbstractSlider)],
                         ["Position in the title", "Volume"])

    def test_the_marks_of_a_paso_doble(self):
        from player.widgets.play_mode_panel import PlayModePanel
        panel = PlayModePanel({})
        self.addCleanup(reap_widget, panel)
        panel.set_pd_marks([52.3])
        self.assertEqual(nameless_buttons(panel), [])

    def test_the_settings(self):
        from gui.dialogs.settings_dialog import SettingsDialog
        dialog = SettingsDialog({}, None)
        self.addCleanup(reap_widget, dialog)
        self.assertEqual(nameless_buttons(dialog), [])


class SourceTest(unittest.TestCase):

    def test_every_symbol_button_in_the_source_is_named(self):
        found = {f"{path.relative_to(ROOT).as_posix()}: {button}"
                 for folder in SHIPPED for path in sorted((ROOT / folder).rglob("*.py"))
                 for button in unnamed_in(path.read_text(encoding="utf-8"))}
        self.assertEqual(found, NOT_BY_THE_SCAN)

    # ===== Edge cases =====

    def test_a_new_symbol_button_without_a_name_is_found(self):
        self.assertEqual(unnamed_in('b = QToolButton()\nb.setText("✕")\n'), ["b"])
        self.assertEqual(unnamed_in('b = QPushButton("▶")\n'), ["b"])
        self.assertEqual(unnamed_in('b = QPushButton("▶")\nb.setAccessibleName("x")\n'), [])
        self.assertEqual(unnamed_in('b = QPushButton("▶  Play")\n'), [])
        self.assertEqual(unnamed_in('b: QPushButton = QPushButton("▶")\n'), ["b"])

    def test_a_button_with_only_an_icon_is_found(self):
        self.assertEqual(unnamed_in('b = QToolButton()\nb.setIcon(icon)\n'), ["b"])
        self.assertEqual(unnamed_in('b = QPushButton("Play")\nb.setIcon(icon)\n'), [])

    def test_a_name_in_one_function_does_not_cover_the_next(self):
        source = ('def one():\n    b = QPushButton("▶")\n    name_by_tip(b)\n'
                  'def two():\n    b = QPushButton("✕")\n')
        self.assertEqual(unnamed_in(source), ["b"])

    def test_an_attribute_may_be_named_in_another_method(self):
        source = ('def one(self):\n    self.b = QPushButton("▶")\n'
                  'def two(self):\n    name_by_tip(self.b)\n')
        self.assertEqual(unnamed_in(source), [])


def unnamed_in(source: str) -> list[str]:
    """The buttons in `source` that show only a symbol or an icon and get no name.

    A local name counts inside its own function only: two functions may both
    say `btn`. An attribute (`self.x`) counts in the whole file."""
    tree = ast.parse(source)
    scopes = [tree, *(n for n in ast.walk(tree) if isinstance(n, FUNCTIONS))]
    per_scope = [_buttons_of(scope) for scope in scopes]
    named_anywhere = {name for _shown, named in per_scope for name in named if "." in name}
    shown_by_attribute: dict[str, list[ast.expr | None]] = {}
    found = []
    for shown, named in per_scope:
        for name, captions in shown.items():
            if "." in name:
                shown_by_attribute.setdefault(name, []).extend(captions)
            elif name not in named and _only_symbols(captions):
                found.append(name)
    return found + [name for name, captions in shown_by_attribute.items()
                    if name not in named_anywhere and _only_symbols(captions)]


def _buttons_of(scope: ast.AST) -> tuple[dict[str, list[ast.expr | None]], set[str]]:
    """What the buttons made or dressed in `scope` show (None is an icon), and
    the names given a name there."""
    nodes = list(_own_nodes(scope))
    shown: dict[str, list[ast.expr | None]] = {}
    for node in nodes:
        if (isinstance(node, ast.Assign | ast.AnnAssign) and isinstance(node.value, ast.Call)
                and FACTORY.search(ast.unparse(node.value.func))):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                shown.setdefault(ast.unparse(target), []).extend(node.value.args)
    named: set[str] = set()
    for call in (n for n in nodes if isinstance(n, ast.Call)):
        func = call.func
        if isinstance(func, ast.Name) and func.id == "name_by_tip":
            named.update(ast.unparse(arg) for arg in call.args)
        elif isinstance(func, ast.Attribute):
            owner = ast.unparse(func.value)
            if func.attr == "setAccessibleName":
                named.add(owner)
            elif owner in shown and func.attr == "setText":
                shown[owner].extend(call.args)
            elif owner in shown and func.attr == "setIcon":
                shown[owner].append(None)
    # `for w, name in ((self.x, i18n.t(…)), …): w.setAccessibleName(name)`
    named.update(ast.unparse(n.elts[0]) for n in nodes
                 if isinstance(n, ast.Tuple) and len(n.elts) == 2
                 and ast.unparse(n.elts[1]).startswith("i18n.t("))
    return shown, named


def _own_nodes(scope: ast.AST):
    """The nodes of `scope` without those of the functions inside it."""
    for child in ast.iter_child_nodes(scope):
        if not isinstance(child, FUNCTIONS):
            yield child
            yield from _own_nodes(child)


def _only_symbols(captions: list[ast.expr | None]) -> bool:
    words = [part.value for caption in captions if caption is not None
             for part in ast.walk(caption)
             if isinstance(part, ast.Constant) and isinstance(part.value, str) and part.value.strip()]
    if not words:
        return None in captions and not any(_read_from_data(c) for c in captions)
    return not any(says_something(word) for word in words)


def _read_from_data(caption: ast.expr | None) -> bool:
    """A caption the source does not spell out: a variable, a call."""
    return caption is not None and not isinstance(caption, ast.Constant)


if __name__ == "__main__":
    unittest.main()
