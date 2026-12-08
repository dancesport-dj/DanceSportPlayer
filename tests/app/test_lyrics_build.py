#!/usr/bin/env python3
"""📝 The lyrics analysis in the builds: the engine and the word lists go into
every build, the model only into the planner builds.

Run:  py -m unittest tests.app.test_lyrics_build -v

Marcel first had the new libraries planner-only, then (2026-11-30): "make sure
we can also use it in player build since it is usefull for search of music",
"dont bundle model but download with a ask dialog, jev tagging is not
included". The spec is plain Python run by PyInstaller, so these tests read it
as text, like the other spec tests in test_build_flavor.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

ENGINE = ("faster_whisper", "ctranslate2", "tokenizers", "av")


MAC_ENGINE = ("pywhispercpp", "av")


def spec() -> str:
    return (ROOT / "dancesport.spec").read_text(encoding="utf-8")


def _block(text: str, header: str) -> str:
    """The lines indented under the first `header` line, up to the next line
    at its level."""
    start = text.index(header + "\n") + len(header) + 1
    lines = []
    for line in text[start:].splitlines():
        if line and not line.startswith(" "):
            break
        lines.append(line)
    return "\n".join(lines)


def _player_excludes() -> str:
    return _block(spec(), "if PLAYER:")  # the first one: the player's excludes


class WordListBundleTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_every_build_bundles_the_word_lists(self):
        """PyInstaller follows imports, not the .txt files a module opens. The
        player build needs them too: every transcript is checked against them."""
        self.assertRegex(spec(), r'\ndatas \+= \[\(os\.path\.join\(SPECPATH, "planner", '
                                 r'"lyrics", "wordlists"')

    def test_every_list_the_checks_read_exists(self):
        lists = ROOT / "planner" / "lyrics" / "wordlists"
        for name in ("en.txt", "de.txt", "es.txt", "ru.txt", "ru_extra.txt", "ignored.txt"):
            with self.subTest(name=name):
                self.assertTrue((lists / name).is_file())


class WhisperBundleTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_every_build_collects_the_engine(self):
        """In the player build too: its library search finds what a title sings.
        A Mac collects whisper.cpp instead of faster-whisper."""
        line = spec().split("\nWHISPER_PKGS = (", 1)[1].split(")\n", 1)[0]
        mac, other = line.split(" if MACOS")
        self.assertIn("\ncollect_pkgs += WHISPER_PKGS\n", spec())
        for listed, pkgs in ((mac, MAC_ENGINE), (other, ENGINE)):
            for pkg in pkgs:
                with self.subTest(pkg=pkg):
                    self.assertIn(f'"{pkg}"', listed)

    def test_the_player_build_excludes_none_of_the_engine(self):
        player = _player_excludes()
        for pkg in (*ENGINE, *MAC_ENGINE, "huggingface_hub"):
            with self.subTest(pkg=pkg):
                self.assertNotIn(f'"{pkg}"', player)

    def test_the_player_build_keeps_ssl_for_the_model_download(self):
        self.assertNotIn('"ssl"', _player_excludes())

    def test_only_the_planner_builds_bundle_the_model(self):
        """Inside an `if not PLAYER:` block, no top-level line in between; the
        player build downloads it after asking."""
        self.assertRegex(spec(), r'\nif not PLAYER:\n(?: .*\n)*?\s+datas \+= \[\(os\.path\.join\('
                                 r'SPECPATH, "models", WHISPER_DIR')
        self.assertIn('WHISPER_DIR, WHISPER_FILE = (("whisper-small-ggml", "ggml-small.bin") '
                      'if MACOS\n', spec())

    def test_the_player_requirements_name_the_engine(self):
        """The CI player build installs from them."""
        text = (ROOT / "requirements-player.txt").read_text(encoding="utf-8")
        lock = (ROOT / "requirements-player.lock").read_text(encoding="utf-8")
        for pin in ("faster-whisper==1.2.1", "pywhispercpp==1.5.1", "av==18.1.1"):
            with self.subTest(pin=pin):
                self.assertIn(pin, text)
                self.assertIn(pin, lock)

    # ===== Core behavior =====
    def test_the_lite_build_keeps_huggingface_hub(self):
        """faster_whisper.utils imports it at module level, even for a model
        loaded from a folder."""
        self.assertNotIn('"huggingface_hub"', _block(spec(), "if not FULL:"))

    def test_no_build_carries_onnxruntime(self):
        """Only faster-whisper's VAD filter needs it, and the transcriber runs
        with the VAD off."""
        always = spec().split("excludes = [", 1)[1].split("]", 1)[0]
        self.assertIn('"onnxruntime"', always)

    def test_the_build_scripts_fetch_the_model_except_for_the_player(self):
        bat = (ROOT / "build_exe.bat").read_text(encoding="utf-8")
        self.assertRegex(bat, r'if /I not "%DANCESPORT_BUILD%"=="player" "%PY%" -m '
                              r'tools\.assets\.fetch_whisper_model')
        for name in ("build_app.sh", "build_linux.sh"):
            with self.subTest(script=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                self.assertRegex(text, r'if \[ "\$\{DANCESPORT_BUILD:-\}" != "player" \]; then\n'
                                       r'\s+"\$PY" -m tools\.assets\.fetch_whisper_model')

    def test_the_model_folder_stays_out_of_git(self):
        self.assertIn("/models/", (ROOT / ".gitignore").read_text(encoding="utf-8"))

    def test_the_engine_licences_are_named_for_the_player_build(self):
        text = (ROOT / "THIRD_PARTY_LICENSES.md").read_text(encoding="utf-8")
        player = text[text.index("## In the player build"):text.index("## Only in the planner")]
        for name, licence in (("faster-whisper", "MIT"), ("CTranslate2", "MIT"),
                              ("PyAV", "BSD-3-Clause"), ("tokenizers", "Apache-2.0"),
                              ("Whisper small", "MIT"), ("LDNOOBW", "CC-BY-4.0"),
                              ("pywhispercpp", "MIT")):
            with self.subTest(name=name):
                row = next((line for line in player.splitlines() if name in line), "")
                self.assertIn(licence, row)


if __name__ == "__main__":
    unittest.main()
