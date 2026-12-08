#!/usr/bin/env python3
"""🎨 Which settings changes offer a restart: the look shows only after one.

Run:  py -m unittest tests.gui.window.test_look_changed_between -v

docs/manual/06-settings.md, "Look": theme, accent colour and language take
effect after a restart, and a change there offers one. `look_changed_between`
decides that from the settings before and after ⚙ OK.
"""
import unittest

from gui.screen_mode import SCREEN_MODES
from gui.window.main_global import look_changed_between
from planner.i18n import LANGUAGES
from shared.appearance.theme import ACCENT_DEFAULT, FONT_SCALES, THEMES

# "language" set explicitly: left empty it falls back to the computer's
# language, and on a German Windows a change to "de" would read as unchanged.
BASE = {"theme": "light", "accent_color": ACCENT_DEFAULT, "font_scale": 100,
        "screen_mode": "auto", "language": "en", "german_dance_terms": False}

# One valid other value per look key: an invalid one falls back to the default
# and would read as no change.
OTHER_LOOK = {
    "theme": next(t for t in THEMES if t != "light"),
    "accent_color": "#ff0000",
    "font_scale": next(s for s in FONT_SCALES if s != 100),
    "screen_mode": next(m for m in SCREEN_MODES if m != "auto"),
    "language": next(code for code, *_ in LANGUAGES if code != "en"),
    "german_dance_terms": True,
}


class LookChangedBetweenTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_each_look_key_changed_offers_a_restart(self):
        for key, value in OTHER_LOOK.items():
            with self.subTest(key=key):
                self.assertTrue(look_changed_between(BASE, {**BASE, key: value}))

    def test_an_unrelated_key_changed_offers_none(self):
        self.assertFalse(look_changed_between(BASE, {**BASE, "library_dir": "D:/Music"}))

    def test_unchanged_settings_offer_none(self):
        self.assertFalse(look_changed_between(BASE, dict(BASE)))

    # ===== Core behavior =====

    def test_a_look_key_changed_back_is_no_change(self):
        """Old and new are compared, not whether the key was touched."""
        changed = {**BASE, **OTHER_LOOK}
        self.assertFalse(look_changed_between(changed, dict(changed)))

    def test_the_accent_is_compared_case_blind(self):
        self.assertFalse(look_changed_between({**BASE, "accent_color": "#FF0000"},
                                              {**BASE, "accent_color": "#ff0000"}))

    # ===== Coverage and null checks =====

    def test_an_invalid_value_counts_as_its_default(self):
        self.assertFalse(look_changed_between(BASE, {**BASE, "theme": "no such look",
                                                     "font_scale": 37}))

    def test_a_missing_dance_terms_key_equals_false(self):
        without = {k: v for k, v in BASE.items() if k != "german_dance_terms"}
        self.assertFalse(look_changed_between(BASE, without))


if __name__ == "__main__":
    unittest.main()
