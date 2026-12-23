#!/usr/bin/env python3
"""🖥 Presenter themes of your own: kept in presenter_themes.json, checked when
read, offered beside the built-in ones.

Run:  .venv/Scripts/python.exe -m unittest tests.shared.appearance.test_presenter_themes -v
"""

import json
import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_presenter_themes_"))

from PySide6.QtGui import QColor, QImage

from planner.event import venue_pack as vp
from shared.appearance import presenter_picture, presenter_themes
from shared.appearance.presenter_theme import (
    DEFAULT_KEY,
    PICTURE_KEY,
    THEMES,
    theme_choices,
    theme_for,
)


def snowy_picture(folder: str) -> str:
    """A light blue picture on disk, as a flyer would be."""
    path = str(Path(folder) / "winter.png")
    image = QImage(64, 36, QImage.Format.Format_RGB32)
    image.fill(QColor("#cfe3f5"))
    image.save(path)
    return path


class _Clean(unittest.TestCase):

    def setUp(self):
        self.state = tempfile.mkdtemp(prefix="dp_presenter_themes_")
        self.env = os.environ.get("DANCEPLAYLIST_STATE_DIR")
        os.environ["DANCEPLAYLIST_STATE_DIR"] = self.state
        presenter_themes.load_themes()
        self.addCleanup(self._restore)

    def _restore(self):
        os.environ["DANCEPLAYLIST_STATE_DIR"] = self.env
        presenter_themes.load_themes()

    def saved(self, source, name="Winterwonderland"):
        theme = presenter_themes.copy_of(source, name)
        self.assertTrue(presenter_themes.put(theme))
        return theme


class SaveAThemeTest(_Clean):

    # ===== Acceptance criteria =====

    def test_a_picture_theme_saved_under_a_name_survives_a_restart(self):
        """Marcel: "make sure we can save a presenter theme" — the picture,
        the AI's colours and its font come back by the name alone."""
        picture = snowy_picture(self.state)
        style = {"picture": picture, "text": "#102040", "font": "Georgia"}
        winter = self.saved(presenter_picture.chosen_theme(PICTURE_KEY, picture, style))
        presenter_themes.load_themes()
        back = presenter_picture.chosen_theme(winter.key)
        self.assertEqual(back, winter)
        self.assertEqual(back.picture, picture)
        self.assertEqual(back.hero, "#102040")
        self.assertEqual(back.hero_families, ("Georgia",))

    def test_a_saved_theme_is_offered_after_the_built_in_ones(self):
        winter = self.saved(THEMES["light"])
        keys = [key for key, _label in theme_choices()]
        self.assertEqual(keys, [*THEMES, winter.key, PICTURE_KEY])
        self.assertIn((winter.key, "Winterwonderland"), theme_choices())

    # ===== Core behavior =====

    def test_a_copy_of_light_keeps_its_colours_and_font(self):
        """`track` is rgba(): a copy must still be accepted when read back."""
        copy = self.saved(THEMES["light"], "Hochzeit")
        presenter_themes.load_themes()
        self.assertEqual(replace(theme_for(copy.key), key="light", label=THEMES["light"].label),
                         THEMES["light"])

    def test_once_removed_the_setting_falls_back_to_default(self):
        winter = self.saved(THEMES["light"])
        self.assertTrue(presenter_themes.remove(winter.key))
        presenter_themes.load_themes()
        self.assertEqual(presenter_picture.chosen_theme(winter.key), THEMES[DEFAULT_KEY])

    def test_a_saved_theme_whose_picture_is_gone_falls_back_to_default(self):
        picture = snowy_picture(self.state)
        winter = self.saved(presenter_picture.chosen_theme(PICTURE_KEY, picture))
        Path(picture).unlink()
        self.assertEqual(presenter_picture.chosen_theme(winter.key), THEMES[DEFAULT_KEY])

    def test_a_second_theme_of_the_same_name_gets_its_own_key(self):
        one = self.saved(THEMES["light"], "Gala")
        two = self.saved(THEMES["default"], "Gala")
        self.assertNotEqual(one.key, two.key)
        self.assertEqual(len(presenter_themes.mine()), 2)

    def test_a_built_in_theme_cannot_be_removed(self):
        self.assertFalse(presenter_themes.remove("light"))
        self.assertIn("light", THEMES)

    def test_a_broken_entry_is_left_out_and_the_others_kept(self):
        good = presenter_themes.to_dict(presenter_themes.copy_of(THEMES["light"], "Gut"))
        bad = {**good, "key": "own_kaputt", "colours": {**good["colours"], "hero": "red"}}
        Path(self.state, presenter_themes.STORE.name).write_text(
            json.dumps({"version": 1, "themes": [bad, good]}), encoding="utf-8")
        with self.assertLogs("dancesport.gui.presenter", "WARNING") as logs:
            kept = presenter_themes.load_themes()
        self.assertEqual([t.key for t in kept], ["own_gut"])
        self.assertIn("colours.hero", logs.output[0])

    def test_a_broken_entry_stays_in_the_file_when_another_theme_is_saved(self):
        """A hand edit, or a later build's entry: the save used to delete it."""
        good = presenter_themes.to_dict(presenter_themes.copy_of(THEMES["light"], "Gut"))
        bad = {**good, "key": "own_neu", "colours": {**good["colours"], "hero": "red"}}
        file = Path(self.state, presenter_themes.STORE.name)
        file.write_text(json.dumps({"version": 1, "themes": [bad, "x", good, bad | good]}),
                        encoding="utf-8")
        presenter_themes.load_themes()
        neu = self.saved(THEMES["light"], "Neu")
        self.assertEqual(neu.key, "own_neu_2", "the broken entry holds its key")
        presenter_themes.remove("own_gut")
        themes = json.loads(file.read_text(encoding="utf-8"))["themes"]
        self.assertEqual(themes, [presenter_themes.to_dict(neu), bad, "x"])

    def test_when_the_file_cannot_be_written_the_theme_is_not_kept(self):
        theme = presenter_themes.copy_of(THEMES["light"], "Nie")
        with mock.patch.object(presenter_themes.STORE, "write", return_value=False):
            self.assertFalse(presenter_themes.put(theme))
        self.assertEqual(presenter_themes.mine(), [])

    # ===== Coverage and null checks =====

    def test_a_transparent_ground_needs_a_picture(self):
        data = presenter_themes.to_dict(presenter_themes.copy_of(THEMES["light"], "Leer"))
        data["colours"]["bg"] = "transparent"
        with self.assertRaisesRegex(ValueError, "colours.bg"):
            presenter_themes.from_dict(data)

    def test_a_picture_needs_a_veil(self):
        data = presenter_themes.to_dict(presenter_themes.copy_of(THEMES["light"], "Bild"))
        data["picture"] = "C:/x.png"
        with self.assertRaisesRegex(ValueError, "veil"):
            presenter_themes.from_dict(data)

    def test_something_else_is_not_a_theme(self):
        for data in (None, [], {"key": "light", "name": "x"}, {"key": "own_x", "name": ""}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                presenter_themes.from_dict(data)


class _WithPictures(_Clean):
    """A picture folder of its own, and a way to stand at another PC."""

    def setUp(self):
        super().setUp()
        self.pictures = Path(tempfile.mkdtemp(prefix="dp_presenter_pictures_"))
        patcher = mock.patch.object(presenter_picture, "PICTURE_DIR", self.pictures)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.file = Path(self.state) / "winter.json"

    def winter(self):
        picture = presenter_picture.keep_picture(snowy_picture(self.state))
        return self.saved(presenter_picture.chosen_theme(PICTURE_KEY, picture))

    def as_on_another_pc(self):
        """Nothing of this machine's themes and pictures left."""
        for theme in presenter_themes.mine():
            presenter_themes.remove(theme.key)
        for kept in self.pictures.iterdir():
            kept.unlink()

    def exported(self, **change):
        data = json.loads(self.file.read_text(encoding="utf-8"))
        data.update(change)
        self.file.write_text(json.dumps(data), encoding="utf-8")


class ThemeFileTest(_WithPictures):
    """One theme as a file, to give it to another PC or person."""

    # ===== Acceptance criteria =====

    def test_a_picture_theme_travels_with_its_picture(self):
        winter = self.winter()
        original = Path(winter.picture).read_bytes()
        presenter_themes.export(winter, self.file)
        self.as_on_another_pc()
        got = presenter_themes.import_file(self.file)
        self.assertEqual(got.label, "Winterwonderland")
        self.assertEqual(Path(got.picture).read_bytes(), original)
        self.assertEqual(Path(got.picture).parent, self.pictures)
        self.assertEqual(replace(got, picture=winter.picture, key=winter.key), winter)
        self.assertEqual(presenter_picture.chosen_theme(got.key), got)

    def test_an_imported_name_already_taken_gets_a_number(self):
        winter = self.winter()
        presenter_themes.export(winter, self.file)
        got = presenter_themes.import_file(self.file)
        self.assertEqual(got.label, "Winterwonderland (2)")
        self.assertNotEqual(got.key, winter.key)

    # ===== Core behavior =====

    def test_the_file_names_the_picture_as_it_came(self):
        presenter_themes.export(self.winter(), self.file)
        data = json.loads(self.file.read_text(encoding="utf-8"))
        self.assertEqual(data["picture"], "winter.png")

    def test_a_theme_without_a_picture_carries_none(self):
        presenter_themes.export(self.saved(THEMES["light"]), self.file)
        data = json.loads(self.file.read_text(encoding="utf-8"))
        self.assertNotIn("picture_data", data)
        self.as_on_another_pc()
        self.assertEqual(presenter_themes.import_file(self.file).picture, "")

    def test_a_file_that_is_no_theme_is_refused(self):
        self.file.write_text(json.dumps({"danceplaylist_look": 1}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "not an exported presenter theme"):
            presenter_themes.import_file(self.file)

    def test_a_picture_that_is_no_picture_is_refused(self):
        presenter_themes.export(self.winter(), self.file)
        self.exported(picture_data="bm9wZQ==")   # "nope"
        with self.assertRaisesRegex(ValueError, "picture"):
            presenter_themes.import_file(self.file)

    def test_a_picture_name_with_a_folder_in_it_is_refused(self):
        presenter_themes.export(self.winter(), self.file)
        for name in ("../evil.png", "C:/x/evil.png", "evil.exe", ""):
            self.exported(picture=name)
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "picture"):
                presenter_themes.import_file(self.file)
        self.assertEqual(sorted(p.name for p in self.pictures.iterdir()),
                         [Path(presenter_themes.mine()[0].picture).name])

    def test_when_the_file_cannot_be_kept_it_is_not_imported(self):
        presenter_themes.export(self.saved(THEMES["light"]), self.file)
        with mock.patch.object(presenter_themes.STORE, "write", return_value=False), \
                self.assertRaises(presenter_themes.NotSaved):
            presenter_themes.import_file(self.file)
        self.assertEqual(len(presenter_themes.mine()), 1)

    # ===== Coverage and null checks =====

    def test_a_file_too_big_for_a_theme_is_not_read(self):
        self.file.write_bytes(b" " * (presenter_themes.MAX_FILE_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "too big"):
            presenter_themes.import_file(self.file)

    def test_a_file_that_is_no_json_is_refused(self):
        self.file.write_text("{", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "not JSON"):
            presenter_themes.import_file(self.file)


class RemovedThemePictureTest(_WithPictures):
    """🗑 A theme removed takes its picture with it, unless something else
    still shows it. Marcel, 2026-12-18: "delete leftover pictures"."""

    # ===== Acceptance criteria =====

    def test_a_removed_theme_takes_its_picture_along(self):
        winter = self.winter()
        self.assertTrue(presenter_themes.remove(winter.key))
        self.assertFalse(Path(winter.picture).exists())

    # ===== Core behavior =====

    def test_a_picture_another_theme_shows_stays(self):
        winter = self.winter()
        other = self.saved(winter, "Schnee")
        presenter_themes.remove(winter.key)
        self.assertTrue(Path(other.picture).is_file())

    def test_a_picture_still_in_use_stays(self):
        winter = self.winter()
        presenter_themes.remove(winter.key, in_use=(winter.picture.replace("\\", "/"),))
        self.assertTrue(Path(winter.picture).is_file())

    def test_a_picture_outside_the_app_folder_is_never_deleted(self):
        picture = snowy_picture(self.state)
        winter = self.saved(presenter_picture.chosen_theme(PICTURE_KEY, picture))
        presenter_themes.remove(winter.key)
        self.assertTrue(Path(picture).is_file())

    def test_when_the_removal_is_not_saved_the_picture_stays(self):
        winter = self.winter()
        with mock.patch.object(presenter_themes.STORE, "write", return_value=False):
            self.assertFalse(presenter_themes.remove(winter.key))
        self.assertTrue(Path(winter.picture).is_file())


class ThemeInVenuePackTest(_WithPictures):
    """📦 A venue pack whose settings pick a theme of your own carries that
    theme: the venue PC has neither the theme nor its picture."""

    def setUp(self):
        super().setUp()
        self.pack = Path(self.state) / "v.dpvenue"
        self.venue = Path(self.state) / "venue"
        self.venue.mkdir()

    def packed(self, theme) -> None:
        """The pack, as 📦 Export venue pack writes it at home, `theme` picked."""
        settings = presenter_themes.with_carried_theme({"presenter_theme": theme.key})
        vp.write_pack(self.pack, {vp.SETTINGS_FILE: settings}, include_music=False)

    def unpacked(self) -> dict:
        """The settings as the venue PC starts with them, after the start
        took the theme in."""
        vp.stage_import(self.pack, self.venue, music_dir=None, picture_dir=self.pictures)
        vp.apply_pending(self.venue)
        settings = json.loads((self.venue / vp.SETTINGS_FILE).read_text("utf-8"))
        presenter_themes.adopt_carried_theme(settings)
        return settings

    # ===== Acceptance criteria =====

    def test_the_venue_pc_shows_the_theme_with_its_picture(self):
        winter = self.winter()
        original = Path(winter.picture).read_bytes()
        self.packed(winter)
        self.as_on_another_pc()
        landed = self.unpacked()
        shown = presenter_picture.chosen_theme(landed["presenter_theme"])
        self.assertEqual(shown.label, "Winterwonderland")
        self.assertEqual(Path(shown.picture).read_bytes(), original)

    def test_the_same_pack_every_evening_keeps_one_theme(self):
        winter = self.winter()
        self.packed(winter)
        self.as_on_another_pc()
        self.unpacked()
        landed = self.unpacked()
        self.assertEqual([t.label for t in presenter_themes.mine()], ["Winterwonderland"])
        self.assertEqual(landed["presenter_theme"], winter.key)

    # ===== Core behavior =====

    def test_an_edited_theme_replaces_the_venue_copy(self):
        winter = self.winter()
        self.packed(winter)
        self.as_on_another_pc()
        self.unpacked()
        venue_copy = presenter_themes.OWN[winter.key]
        # At home the heading turns red, and the next pack carries that…
        presenter_themes.put(replace(venue_copy, hero="#ff0000"))
        self.packed(venue_copy)
        # …into the venue PC, which still has last week's copy.
        presenter_themes.put(venue_copy)
        self.unpacked()
        self.assertEqual(len(presenter_themes.mine()), 1)
        self.assertEqual(presenter_themes.OWN[winter.key].hero, "#ff0000")

    def test_another_theme_under_the_key_is_left_and_the_pack_gets_its_own(self):
        winter = self.winter()
        self.packed(winter)
        self.as_on_another_pc()
        theirs = replace(THEMES["light"], key=winter.key, label="Ihr Thema")
        presenter_themes.put(theirs)
        landed = self.unpacked()
        self.assertEqual(presenter_themes.OWN[winter.key], theirs)
        self.assertNotEqual(landed["presenter_theme"], winter.key)
        self.assertEqual(presenter_picture.chosen_theme(landed["presenter_theme"]).label,
                         "Winterwonderland")

    def test_a_pack_in_conflict_taken_in_every_evening_leaves_one_copy(self):
        """Renamed at home, the theme keeps its key; the venue PC has another
        under it. Each evening added one more "Ball 2026"."""
        self.saved(THEMES["light"], "Ball")
        carried = presenter_themes.to_dict(presenter_themes.OWN["own_ball"])
        for hero in ("#111111", "#222222", "#333333"):
            carried = {**carried, "name": "Ball 2026",
                       "colours": {**carried["colours"], "hero": hero}}
            settings = {"presenter_theme": "own_ball",
                        presenter_themes.CARRIED_KEY: [carried]}
            presenter_themes.adopt_carried_theme(settings)
            self.assertEqual(settings["presenter_theme"], "own_ball_2026")
        self.assertEqual([t.label for t in presenter_themes.mine()], ["Ball", "Ball 2026"])
        self.assertEqual(presenter_themes.OWN["own_ball_2026"].hero, "#333333")

    def test_every_saved_theme_travels_not_only_the_picked_one(self):
        """Owner's request, 2026-12-20: the saved presenter themes go into
        the venue pack, so every one of them can be picked at the venue."""
        self.winter()
        self.saved(THEMES["light"], "Sommerfest")
        self.packed(THEMES["default"])
        self.as_on_another_pc()
        landed = self.unpacked()
        self.assertEqual(sorted(t.label for t in presenter_themes.mine()),
                         ["Sommerfest", "Winterwonderland"])
        self.assertEqual(landed["presenter_theme"], "default")

    def test_a_theme_whose_picture_is_gone_stays_home_the_others_travel(self):
        winter = self.winter()
        self.saved(THEMES["light"], "Sommerfest")
        Path(winter.picture).unlink()
        self.packed(THEMES["default"])
        self.as_on_another_pc()
        self.unpacked()
        self.assertEqual([t.label for t in presenter_themes.mine()], ["Sommerfest"])

    def test_a_pack_of_one_carried_theme_still_lands(self):
        """A pack written before every theme travelled carries one theme."""
        winter = self.winter()
        settings = {"presenter_theme": winter.key,
                    presenter_themes.CARRIED_KEY: presenter_themes._payload(winter)}
        self.as_on_another_pc()
        self.assertTrue(presenter_themes.adopt_carried_theme(settings))
        self.assertEqual(presenter_picture.chosen_theme(settings["presenter_theme"]).label,
                         "Winterwonderland")

    def test_a_picture_name_windows_refuses_is_kept_under_another(self):
        """Review 2026-12-22 SH1: a Mac names a flyer 'Ball? "A" 2026.png';
        writing it here raised before any window was up, at every start."""
        winter = self.winter()
        payload = presenter_themes._payload(winter)
        for name in ('Ball? "A" 2026.png', "Ball\t|<1>*.png", "B" * 250 + ".png"):
            with self.subTest(name=name):
                self.as_on_another_pc()
                settings = {"presenter_theme": winter.key,
                            presenter_themes.CARRIED_KEY: [{**payload, "picture": name}]}
                self.assertTrue(presenter_themes.adopt_carried_theme(settings))
                shown = presenter_picture.chosen_theme(settings["presenter_theme"])
                self.assertEqual(shown.label, "Winterwonderland")
                self.assertRegex(Path(shown.picture).name, r'\AB[^<>:"/\\|?*\x00-\x1f]*\.png\Z')

    def test_a_picture_that_cannot_be_written_waits_for_the_next_start(self):
        """Review 2026-12-22 SH1: a full disk must not stop the app; the
        other themes come in, and the one with the picture is tried again."""
        winter = self.winter()
        self.saved(THEMES["light"], "Sommerfest")
        settings = presenter_themes.with_carried_theme({"presenter_theme": winter.key})
        self.as_on_another_pc()
        with mock.patch.object(presenter_picture, "keep_picture_data",
                               side_effect=OSError("disk full")):
            self.assertTrue(presenter_themes.adopt_carried_theme(settings))
        self.assertEqual([t.label for t in presenter_themes.mine()], ["Sommerfest"])
        self.assertTrue(presenter_themes.adopt_carried_theme(settings))
        self.assertNotIn(presenter_themes.CARRIED_KEY, settings)
        self.assertEqual(presenter_picture.chosen_theme(settings["presenter_theme"]).label,
                         "Winterwonderland")

    def test_the_carried_theme_leaves_the_settings_once_taken(self):
        self.packed(self.winter())
        self.as_on_another_pc()
        self.assertNotIn(presenter_themes.CARRIED_KEY, self.unpacked())

    def test_no_theme_of_your_own_carries_nothing(self):
        settings = {"presenter_theme": "light"}
        self.assertEqual(presenter_themes.with_carried_theme(settings), settings)

    def test_a_damaged_carried_theme_shows_the_default(self):
        settings = {"presenter_theme": "own_x",
                    presenter_themes.CARRIED_KEY: {"key": "own_x", "name": ""}}
        self.assertTrue(presenter_themes.adopt_carried_theme(settings))
        self.assertNotIn(presenter_themes.CARRIED_KEY, settings)
        self.assertEqual(presenter_picture.chosen_theme(settings["presenter_theme"]).key,
                         DEFAULT_KEY)

    # ===== Coverage and null checks =====

    def test_a_theme_whose_picture_is_gone_carries_nothing(self):
        winter = self.winter()
        Path(winter.picture).unlink()
        settings = {"presenter_theme": winter.key}
        self.assertEqual(presenter_themes.with_carried_theme(settings), settings)

    def test_settings_without_a_carried_theme_stay_as_they_are(self):
        settings = {"presenter_theme": "light"}
        self.assertFalse(presenter_themes.adopt_carried_theme(settings))
        self.assertEqual(settings, {"presenter_theme": "light"})


if __name__ == "__main__":
    unittest.main()
