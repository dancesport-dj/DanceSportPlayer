"""🖼 A presenter theme made from a picture: a flyer, a screenshot or a photo
behind the presenter screen, with colours that read on it.

Run:  py -m unittest tests.player.presenter.test_presenter_picture -v

Marcel, 2026-12-18: "allow a sceenshot as background for theme of the
presenter. f.e. i want it made for the winterwonderland". His choices: a
picture theme picked in ⚙ Settings → 🖥 Presenter, the picture filling the screen
under a veil.
"""
import base64
import os
import shutil
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

# Offscreen BEFORE any QApplication, state files into a temp dir.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_prespic_"))

from PySide6.QtGui import QColor, QImage

from planner import config
from planner.music import paths
from shared.appearance import presenter_picture as pp
from shared.appearance.presenter_theme import (
    DEFAULT_KEY,
    PICTURE_KEY,
    THEMES,
    theme_choices,
)
from tests.qt_test_support import qapp, reap_widget

STATE = ("LW", "Titel", ("00:10", "− 02:00", False, 0.1),
          [("TG", "Zweiter")], ("", ""))


def _picture(folder: Path, name: str, top: str, bottom: str | None = None,
             size=(100, 200), fmt: str = "JPG") -> str:
    """A picture of one colour, or `top` over `bottom` in two halves."""
    image = QImage(size[0], size[1], QImage.Format.Format_RGB32)
    image.fill(QColor(top))
    if bottom:
        for y in range(size[1] // 2, size[1]):
            for x in range(size[0]):
                image.setPixelColor(x, y, QColor(bottom))
    path = folder / name
    assert image.save(str(path), fmt, 95)
    return str(path)


class _Folder(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_prespic_t_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)


class PictureThemeTest(_Folder):
    """The colours a picture gets."""

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    # ===== Acceptance criteria =====
    def test_a_light_picture_gets_dark_text_under_a_light_veil(self):
        t = pp.picture_theme(_picture(self.dir, "snow.jpg", "#dfe7f2"))
        self.assertLess(QColor(t.hero).lightness(), 100)
        self.assertGreater(QColor(t.veil).lightness(), 200)
        self.assertEqual(t.bg, "transparent")

    def test_a_dark_picture_gets_light_text_under_a_dark_veil(self):
        t = pp.picture_theme(_picture(self.dir, "night.jpg", "#101830"))
        self.assertGreater(QColor(t.hero).lightness(), 200)
        self.assertLess(QColor(t.veil).lightness(), 60)

    def test_the_accent_takes_the_pictures_own_hue(self):
        t = pp.picture_theme(_picture(self.dir, "ice.jpg", "#9ab8e6"))
        hue = QColor(t.up).hslHue()
        self.assertTrue(200 <= hue <= 230, hue)
        self.assertEqual(t.fill, t.up)

    def test_a_jfif_file_is_read_like_a_jpeg(self):
        """What a browser saves a flyer as: JPEG data under another name."""
        path = _picture(self.dir, "flyer.jfif", "#dfe7f2", fmt="JPG")
        t = pp.picture_theme(path)
        self.assertIsNotNone(t)
        self.assertEqual(t.picture, path)

    # ===== Core behavior =====
    def test_a_grey_picture_keeps_a_gold_accent(self):
        """No colour of its own to take: the accent of the light theme."""
        t = pp.picture_theme(_picture(self.dir, "grey.jpg", "#d0d0d0"))
        self.assertEqual(t.up, THEMES["light"].up)

    def test_the_picture_choice_is_offered_after_the_themes(self):
        keys = [k for k, _label in theme_choices()]
        self.assertEqual(keys, [*THEMES, PICTURE_KEY])

    def test_a_missing_or_broken_picture_costs_only_the_picture(self):
        broken = self.dir / "broken.jpg"
        broken.write_bytes(b"not a picture")
        for path in ("", str(self.dir / "gone.jpg"), str(broken)):
            self.assertIs(pp.chosen_theme(PICTURE_KEY, path), THEMES[DEFAULT_KEY], path)

    def test_a_picture_on_a_foreign_share_is_never_opened(self):
        """Review 2026-12-22 SEC1: opening it hands the host the Windows login."""
        paths.set_own_shares({})
        self.addCleanup(paths.set_own_shares, {})
        foreign = r"\\evil-host\share\x.jpg"
        own = replace(THEMES["light"], key="own", picture=foreign)
        with mock.patch.object(pp, "QImage", side_effect=lambda: QImage()), \
                mock.patch.object(Path, "is_file", side_effect=AssertionError("looked")), \
                mock.patch.object(pp, "theme_for", return_value=own):
            self.assertIs(pp.chosen_theme(PICTURE_KEY, foreign), THEMES[DEFAULT_KEY])
            self.assertIs(pp.chosen_theme("own", foreign), THEMES[DEFAULT_KEY])
            self.assertIsNone(pp.landscape_references(foreign))

    def test_a_picture_in_the_apps_own_folder_on_a_share_is_shown(self):
        """The whole app on a NAS keeps its presenter_pictures there."""
        paths.set_own_shares({})
        self.addCleanup(paths.set_own_shares, {})
        with mock.patch.object(config, "APP_DIR", Path(r"\\nas\apps\player")):
            self.assertFalse(paths.is_foreign_network(
                r"\\nas\apps\player\presenter_pictures\x.jpg"))
            self.assertTrue(paths.is_foreign_network(r"\\nas\other\x.jpg"))

    def test_a_theme_key_ignores_the_picture(self):
        path = _picture(self.dir, "snow.jpg", "#dfe7f2")
        self.assertIs(pp.chosen_theme("light", path), THEMES["light"])

    def test_a_copy_cut_short_is_written_again(self):
        """A full disk or a killed app left half a picture under the final name."""
        first = _picture(self.dir, "flyer.jpg", "#dfe7f2")
        with mock.patch.object(pp, "PICTURE_DIR", self.dir / "store"):
            kept = Path(pp.keep_picture(first))
            kept.write_bytes(kept.read_bytes()[:10])
            self.assertEqual(Path(pp.keep_picture(first)), kept)
        self.assertEqual(kept.read_bytes(), Path(first).read_bytes())

    def test_a_copy_that_fails_leaves_nothing_behind(self):
        first = _picture(self.dir, "flyer.jpg", "#dfe7f2")
        store = self.dir / "store"

        def disk_full(path, data):
            with open(path, "wb") as f:
                f.write(data[:10])
            raise OSError("disk full")
        with mock.patch.object(pp, "PICTURE_DIR", store), \
                mock.patch.object(Path, "write_bytes", disk_full), \
                self.assertRaises(OSError):
            pp.keep_picture(first)
        self.assertEqual(list(store.iterdir()), [])

    def test_a_kept_copy_lives_in_the_app_folder_and_names_its_content(self):
        """A copy, so the flyer may move off the desktop. Its name carries a
        hash of the content: another picture under the same name is another
        file, and the open screen sees the change."""
        store = self.dir / "store"
        first = _picture(self.dir, "flyer.jpg", "#dfe7f2")
        with mock.patch.object(pp, "PICTURE_DIR", store):
            kept = pp.keep_picture(first)
            again = pp.keep_picture(first)
            second = _picture(self.dir, "flyer.jpg", "#101830")
            other = pp.keep_picture(second)
        self.assertEqual(Path(kept).parent, store)
        self.assertTrue(Path(kept).is_file())
        self.assertTrue(Path(kept).name.startswith("flyer-"))
        self.assertEqual(kept, again)
        self.assertNotEqual(kept, other)


class PresenterPictureTest(_Folder):
    """What the screen shows."""

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def _presenter(self):
        from player.presenter.presenter import PresenterWindow
        w = PresenterWindow(lambda: STATE)
        self.addCleanup(reap_widget, w)
        return w

    # ===== Acceptance criteria =====
    def test_the_picture_fills_the_screen_under_the_veil(self):
        """A portrait flyer on a landscape screen: scaled to the full width,
        top and bottom cut off, the middle kept."""
        w = self._presenter()
        w.set_theme(PICTURE_KEY, _picture(self.dir, "flyer.png", "#ff0000", "#0000ff",
                                          fmt="PNG"))
        w.resize(1600, 900)
        shot = w.grab().toImage()
        top, bottom = shot.pixelColor(3, 3), shot.pixelColor(3, 896)
        self.assertGreater(top.red(), top.blue())        # the upper half: red
        self.assertGreater(bottom.blue(), bottom.red())  # the lower half: blue
        # …seen through the veil (a dark one: red and blue are dark colours).
        self.assertLess(top.red(), 200)

    def test_the_picture_is_drawn_in_the_screens_own_pixels(self):
        """On a monitor scaled to 150 % the picture was cut at two thirds of
        the pixels and blown up again: soft."""
        w = self._presenter()
        w.resize(1600, 900)
        with mock.patch.object(w, "devicePixelRatioF", return_value=1.5):
            w.set_theme(PICTURE_KEY, _picture(self.dir, "flyer.jpg", "#dfe7f2"))
        fill = w.ground.fill
        self.assertEqual((fill.width(), fill.height()), (2400, 1350))
        self.assertEqual(fill.devicePixelRatio(), 1.5)

    def test_the_lines_let_the_picture_through(self):
        w = self._presenter()
        w.set_theme(PICTURE_KEY, _picture(self.dir, "snow.jpg", "#dfe7f2"))
        self.assertIn("background:transparent", w.styleSheet())
        self.assertIn(w.theme.hero, w.dance_lbl.styleSheet())

    # ===== Core behavior =====
    def test_another_picture_repaints_under_the_same_key(self):
        w = self._presenter()
        w.set_theme(PICTURE_KEY, _picture(self.dir, "a.jpg", "#dfe7f2"))
        second = _picture(self.dir, "b.jpg", "#101830")
        w.set_theme(PICTURE_KEY, second)
        self.assertEqual(w.theme.picture, second)
        self.assertGreater(QColor(w.theme.hero).lightness(), 200)

    def test_back_to_a_plain_theme_drops_the_picture(self):
        w = self._presenter()
        w.set_theme(PICTURE_KEY, _picture(self.dir, "a.jpg", "#dfe7f2"))
        w.set_theme("light")
        self.assertIsNone(w.ground.fill)
        self.assertIn(THEMES["light"].bg, w.styleSheet())

    def test_the_ais_style_reaches_the_screen(self):
        w = self._presenter()
        path = _picture(self.dir, "snow.jpg", "#dfe7f2")
        w.set_theme(PICTURE_KEY, path, {"picture": path, "text": "#1a2a4a",
                                        "font": "Georgia"})
        self.assertEqual(w.theme.hero, "#1a2a4a")
        self.assertEqual(w.theme.hero_families, ("Georgia",))


class PictureStyleTest(_Folder):
    """🤖 Colours and a font the AI picks for the picture (Marcel,
    2026-12-18: the AI suggests colours and font, "Both"). The veil stays
    the app's own choice: it is what keeps the lines readable."""

    FONTS = ["Georgia", "Segoe Script", "Arial"]

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def setUp(self):
        super().setUp()
        self.snow = _picture(self.dir, "snow.jpg", "#dfe7f2")

    def _styled(self, **style):
        return pp.chosen_theme(PICTURE_KEY, self.snow, {"picture": self.snow, **style})

    # ===== Acceptance criteria =====
    def test_the_ais_colours_and_font_dress_the_picture_theme(self):
        t = self._styled(text="#102040", secondary="#303848", accent="#7a1830",
                         font="Segoe Script")
        self.assertEqual((t.hero, t.left, t.sub), ("#102040", "#102040", "#303848"))
        self.assertEqual((t.up, t.fill), ("#7a1830", "#7a1830"))
        self.assertEqual(t.hero_families, ("Segoe Script",))
        self.assertEqual(t.veil, pp.LIGHT_VEIL)

    def test_the_question_carries_the_picture_and_the_fonts(self):
        big = _picture(self.dir, "big.jpg", "#dfe7f2", size=(2000, 1000))
        system, parts = pp.style_question(big, self.FONTS)
        self.assertIn("light", system)
        text = next(p["text"] for p in parts if p["type"] == "text")
        self.assertIn("Segoe Script", text)
        url = next(p["image_url"]["url"] for p in parts if p["type"] == "image_url")
        self.assertTrue(url.startswith("data:image/jpeg;base64,"))
        sent = QImage.fromData(base64.b64decode(url.split(",", 1)[1]))
        self.assertEqual(max(sent.width(), sent.height()), pp.STYLE_SIDE)

    # ===== Core behavior =====
    def test_a_colour_that_would_not_read_keeps_the_derived_one(self):
        """Light grey text on a light veil: that field only falls back."""
        derived = pp.picture_theme(self.snow)
        t = self._styled(text="#e0e0e0", accent="#7a1830")
        self.assertEqual(t.hero, derived.hero)
        self.assertEqual(t.up, "#7a1830")

    def test_a_style_made_for_another_picture_is_ignored(self):
        t = pp.chosen_theme(PICTURE_KEY, self.snow,
                            {"picture": str(self.dir / "old.jpg"), "text": "#102040"})
        self.assertEqual(t, pp.picture_theme(self.snow))

    def test_the_answer_is_found_inside_prose(self):
        reply = ('Here is a calm winter look:\n```json\n{"text": "#102040", '
                 '"secondary": "#303848", "accent": "#1e5696", "font": "Georgia"}\n```')
        self.assertEqual(pp.parse_style(reply, self.snow, self.FONTS), {
            "picture": self.snow, "text": "#102040", "secondary": "#303848",
            "accent": "#1e5696", "font": "Georgia"})

    def test_an_unknown_font_and_a_word_for_a_colour_are_dropped(self):
        reply = '{"text": "dark blue", "accent": "#1e5696", "font": "Comic Neue"}'
        self.assertEqual(pp.parse_style(reply, self.snow, self.FONTS),
                         {"picture": self.snow, "accent": "#1e5696"})

    # ===== Coverage and null checks =====
    def test_an_answer_without_json_is_no_style(self):
        self.assertIsNone(pp.parse_style("I cannot see the picture.", self.snow,
                                         self.FONTS))

    def test_the_offered_fonts_leave_out_the_vertical_faces(self):
        self.assertNotIn("@", "".join(f[0] for f in pp.offered_fonts()))


class LandscapeTest(_Folder):
    """🤖 An image model paints the flyer as a wide background without its
    text (date, prices). Marcel, 2026-12-18: "Both", colours and font by AI
    and the clean landscape."""

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    # ===== Acceptance criteria =====
    def test_the_flyer_goes_to_the_model_and_the_prompt_asks_for_no_text(self):
        flyer = _picture(self.dir, "flyer.jpg", "#dfe7f2", size=(2000, 1000))
        refs = pp.landscape_references(flyer)
        url = refs[0]["image_url"]["url"]
        self.assertEqual(refs[0]["type"], "image_url")
        sent = QImage.fromData(base64.b64decode(url.split(",", 1)[1]))
        self.assertEqual(max(sent.width(), sent.height()), pp.STYLE_SIDE)
        for word in ("16:9", "text", "dates", "prices"):
            self.assertIn(word, pp.LANDSCAPE_PROMPT)

    def test_the_painted_picture_is_kept_under_the_flyers_name(self):
        flyer = _picture(self.dir, "flyer.jpg", "#dfe7f2")
        kept_flyer = Path(self.dir / "kept")
        with mock.patch.object(pp, "PICTURE_DIR", kept_flyer):
            png = pp.keep_landscape(pp.keep_picture(flyer), b"\x89PNG\r\n\x1a\nA")
            jpeg = pp.keep_landscape(flyer, b"\xff\xd8\xffB")
        self.assertTrue(Path(png).name.startswith("flyer-landscape-"))
        self.assertEqual((Path(png).suffix, Path(jpeg).suffix), (".png", ".jpg"))
        self.assertEqual(Path(png).parent, kept_flyer)
        self.assertEqual(Path(png).read_bytes(), b"\x89PNG\r\n\x1a\nA")

    # ===== Coverage and null checks =====
    def test_an_unreadable_flyer_sends_nothing(self):
        self.assertIsNone(pp.landscape_references(str(self.dir / "gone.jpg")))


if __name__ == "__main__":
    unittest.main()
