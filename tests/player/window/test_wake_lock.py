#!/usr/bin/env python3
"""☀ Keeping the screen awake while the desk is working.

Windows counts idle time from the mouse and the keyboard, never from what comes
out of the speakers — so a tournament that nobody touches for an hour blanks
the screen and starts the screensaver, on the presenter beamer as well. The
desk holds the timeout off while music plays or the presenter screen stands,
and hands it back a while after neither does — on Windows through
SetThreadExecutionState, on macOS through a caffeinate that dies with the app,
on Linux through the desktop's screensaver service on D-Bus.

The hold outlasts the music by a while. A track switch passes through Stopped
and a dance floor waits between titles, and macOS measures idle time since the
last touch: handing the hold back there blanks a screen nobody touched for an
hour at once, and the next title's hold does not switch it back on.

Run:  py -m unittest tests.player.window.test_wake_lock -v
"""

import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_wake_lock_"))

from PySide6.QtWidgets import QApplication

from player.audio import wake_hold
from player.audio.wake_hold import WakeHold
from player.window.main_player import PlayerControlMixin
from shared.audio import playback
from tests.qt_test_support import reap_widget, stub_window_startup


class _Panel:
    def __init__(self, awake=True):
        self.awake = awake

    def keep_awake(self):
        return self.awake


class WakeLockTest(unittest.TestCase):
    """`_refresh_wake_lock` against the two things that can want the screen."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.calls = []
        real = wake_hold.keep_display_awake

        def fake(on):
            self.calls.append(on)
            return self.answer

        self.answer = True
        wake_hold.keep_display_awake = fake
        self.addCleanup(setattr, wake_hold, "keep_display_awake", real)

        self.win = PlayerControlMixin.__new__(PlayerControlMixin)
        self.win.play_panel = _Panel()
        self.win.desks = [self.win]
        self.win.presenter = None
        self.win._wake_hold = WakeHold()
        self.playing = False
        self.win._is_player_running = lambda: self.playing

    def test_music_on_the_speakers_holds_the_screen(self):
        self.playing = True
        self.win._refresh_wake_lock()
        self.assertEqual(self.calls, [True])
        self.assertTrue(self.win._wake_hold.held)

    def test_a_standing_presenter_screen_holds_it_without_music(self):
        """The beamer shows the running order between heats too — blanking it
        there is exactly as wrong as blanking it during one."""
        self.win.presenter = object()
        self.win._refresh_wake_lock()
        self.assertEqual(self.calls, [True])

    def test_with_neither_the_machine_gets_its_timeouts_back(self):
        """Once the gap has outlasted any pause between titles."""
        self.playing = True
        self.win._refresh_wake_lock()
        self.playing = False
        self.win._refresh_wake_lock()
        self.win._wake_hold.release.timeout.emit()
        self.assertEqual(self.calls, [True, False])
        self.assertFalse(self.win._wake_hold.held)

    def test_the_hold_outlasts_the_end_of_the_music(self):
        """The gap between two titles, with nobody at the machine: macOS counts
        idle time since the last touch, so letting go here blanks the screen."""
        self.playing = True
        self.win._refresh_wake_lock()
        self.playing = False
        self.win._refresh_wake_lock()
        self.assertEqual(self.calls, [True])
        self.assertTrue(self.win._wake_hold.held)
        self.assertTrue(self.win._wake_hold.release.isActive())

    def test_the_next_title_keeps_the_hold_it_never_lost(self):
        self.playing = True
        self.win._refresh_wake_lock()
        self.playing = False
        self.win._refresh_wake_lock()
        self.playing = True
        self.win._refresh_wake_lock()
        self.assertEqual(self.calls, [True])
        self.assertFalse(self.win._wake_hold.release.isActive())

    def test_more_edges_in_the_gap_do_not_push_the_release_back(self):
        self.playing = True
        self.win._refresh_wake_lock()
        self.playing = False
        self.win._refresh_wake_lock()
        self.win._wake_hold.release.start = self.fail
        self.win._refresh_wake_lock()

    def test_a_desk_that_never_played_starts_no_release(self):
        self.win._refresh_wake_lock()
        self.assertEqual(self.calls, [])
        self.assertFalse(self.win._wake_hold.release.isActive())

    def test_the_switch_off_means_off(self):
        self.win.play_panel = _Panel(awake=False)
        self.playing = True
        self.win._refresh_wake_lock()
        self.assertEqual(self.calls, [])

    def test_switching_it_off_mid_song_releases_the_hold(self):
        self.playing = True
        self.win._refresh_wake_lock()
        self.win.play_panel.awake = False
        self.win._refresh_wake_lock()
        self.assertEqual(self.calls, [True, False])

    def test_switching_it_off_in_the_gap_releases_at_once(self):
        self.playing = True
        self.win._refresh_wake_lock()
        self.playing = False
        self.win._refresh_wake_lock()
        self.win.play_panel.awake = False
        self.win._refresh_wake_lock()
        self.assertEqual(self.calls, [True, False])
        self.assertFalse(self.win._wake_hold.held)
        self.assertFalse(self.win._wake_hold.release.isActive())

    def test_only_the_changes_reach_the_os(self):
        """Every playback edge calls in, and a track switch passes through
        Stopped — no reason to hand the timeout back and take it again."""
        self.playing = True
        for _ in range(4):
            self.win._refresh_wake_lock()
        self.assertEqual(self.calls, [True])

    def test_a_refused_hold_is_tried_again_next_time(self):
        """Nothing is held, so nothing may be remembered as held — otherwise a
        single refusal at startup would leave the screen unprotected all day."""
        self.answer = False
        self.playing = True
        self.win._refresh_wake_lock()
        self.assertFalse(self.win._wake_hold.held)
        self.win._refresh_wake_lock()
        self.assertEqual(self.calls, [True, True])


class WakeLockWindowTest(unittest.TestCase):
    """The release on the real window: the timer has to be there and wired."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls, {"app_mode": "both"})

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.calls = []
        patcher = mock.patch.object(
            wake_hold, "keep_display_awake",
            lambda on: self.calls.append(on) or True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_the_release_timer_hands_the_screen_back(self):
        self.win._wake_hold.held = True
        self.win._refresh_wake_lock()
        self.assertTrue(self.win._wake_hold.release.isActive())
        self.assertEqual(self.calls, [])
        self.win._wake_hold.release.stop()
        self.win._wake_hold.release.timeout.emit()
        self.assertEqual(self.calls, [False])
        self.assertFalse(self.win._wake_hold.held)

    def test_the_hold_lasts_longer_than_a_pause_between_titles(self):
        self.assertGreaterEqual(self.win._wake_hold.release.interval(), 5 * 60_000)
        self.assertTrue(self.win._wake_hold.release.isSingleShot())


class _Caffeinate:
    """Stand-in for the caffeinate child process."""

    def __init__(self, argv):
        self.argv = argv
        self.alive = True
        self.terminated = False

    def poll(self):
        return None if self.alive else 0

    def terminate(self):
        self.terminated = True
        self.alive = False


class MacWakeLockTest(unittest.TestCase):
    """macOS holds the screen with `caffeinate` — the assertion Apple ships."""

    def setUp(self):
        self.started = []

        def fake_popen(argv):
            self.started.append(_Caffeinate(argv))
            return self.started[-1]

        real_popen = playback.subprocess.Popen
        playback.subprocess.Popen = fake_popen
        self.addCleanup(setattr, playback.subprocess, "Popen", real_popen)
        self.addCleanup(setattr, playback, "CAFFEINATE", None)
        playback.CAFFEINATE = None

    def test_it_holds_the_display_and_the_machine(self):
        self.assertTrue(playback._awake_macos(True))
        argv = self.started[0].argv
        self.assertEqual(argv[0], "caffeinate")
        self.assertIn("-d", argv)     # the display assertion
        self.assertIn("-i", argv)     # …and no idle sleep either

    def test_the_helper_dies_with_the_app(self):
        """-w <our pid>: a crash on our side must not leave the screen pinned
        on until somebody reboots the machine."""
        import os
        playback._awake_macos(True)
        argv = self.started[0].argv
        self.assertEqual(argv[argv.index("-w") + 1], str(os.getpid()))

    def test_releasing_it_ends_the_helper(self):
        playback._awake_macos(True)
        playback._awake_macos(False)
        self.assertTrue(self.started[0].terminated)
        self.assertIsNone(playback.CAFFEINATE)

    def test_a_second_arm_does_not_start_a_second_helper(self):
        playback._awake_macos(True)
        playback._awake_macos(True)
        self.assertEqual(len(self.started), 1)

    def test_a_helper_that_died_is_replaced(self):
        playback._awake_macos(True)
        self.started[0].alive = False
        playback._awake_macos(True)
        self.assertEqual(len(self.started), 2)

    def test_releasing_without_a_helper_is_no_error(self):
        self.assertTrue(playback._awake_macos(False))
        self.assertEqual(self.started, [])


class _Bus:
    """Stand-in for PySide6.QtDBus, recording what the wake lock asks of it."""

    def __init__(self, test):
        self.test = test

        class Connection:
            class BusType:
                SessionBus = "session"

            @staticmethod
            def connectToBus(kind, name):
                test.opened.append((kind, name))
                return self

            @staticmethod
            def disconnectFromBus(name):
                test.closed.append(name)

        class Message:
            class MessageType:
                ErrorMessage = "error"
                ReplyMessage = "reply"

        class Reply:
            def __init__(self, kind):
                self.kind = kind

            def type(self):
                return self.kind

            def errorMessage(self):
                return "no such service"

        class Interface:
            def __init__(self, service, path, interface, bus):
                test.interfaces.append((service, path, interface))

            def call(self, method, *args):
                test.calls.append((method, args))
                return Reply(test.reply)

        self.QDBusConnection = Connection
        self.QDBusMessage = Message
        self.QDBusInterface = Interface

    def isConnected(self):
        return self.test.connected


class LinuxWakeLockTest(unittest.TestCase):
    """Marcel: "setz das linux screen wachhalten feature um". Linux asks the
    desktop's screensaver service, which GNOME, KDE, Xfce and Cinnamon answer
    on X11 and Wayland alike."""

    def setUp(self):
        import sys
        self.opened, self.closed, self.interfaces, self.calls = [], [], [], []
        self.connected = True
        self.reply = "reply"
        bus = _Bus(self)
        real = sys.modules.get("PySide6.QtDBus")
        sys.modules["PySide6.QtDBus"] = bus
        self.addCleanup(sys.modules.__setitem__, "PySide6.QtDBus", real)
        self.addCleanup(setattr, playback, "INHIBITED", False)
        playback.INHIBITED = False

    def test_it_asks_the_screensaver_service_to_hold_off(self):
        self.assertTrue(playback._awake_linux(True))
        self.assertEqual(self.interfaces, [("org.freedesktop.ScreenSaver",
                                            "/org/freedesktop/ScreenSaver",
                                            "org.freedesktop.ScreenSaver")])
        method, args = self.calls[0]
        self.assertEqual(method, "Inhibit")
        self.assertEqual(len(args), 2)          # application name, reason

    def test_the_hold_is_its_own_connection_and_closing_it_releases(self):
        """The desktop drops an inhibit whose connection goes away: closing it
        is the release, and a crash of the app releases it as well."""
        playback._awake_linux(True)
        self.assertEqual(len(self.opened), 1)
        name = self.opened[0][1]
        playback._awake_linux(False)
        self.assertEqual(self.closed, [name])

    def test_a_second_arm_asks_only_once(self):
        playback._awake_linux(True)
        playback._awake_linux(True)
        self.assertEqual(len(self.calls), 1)

    def test_releasing_without_a_hold_is_no_error(self):
        self.assertTrue(playback._awake_linux(False))
        self.assertEqual(self.closed, [])

    def test_a_desktop_without_the_service_refuses_and_holds_nothing(self):
        self.reply = "error"
        self.assertFalse(playback._awake_linux(True))
        self.assertEqual(len(self.closed), 1)
        self.reply = "reply"
        self.assertTrue(playback._awake_linux(True))   # tried again next time

    def test_no_session_bus_is_a_refusal(self):
        self.connected = False
        self.assertFalse(playback._awake_linux(True))
        self.assertEqual(self.calls, [])

    def test_linux_is_dispatched_to_it(self):
        import sys
        from unittest import mock
        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(playback, "_awake_linux",
                                  return_value=True) as fn:
            self.assertTrue(playback.keep_display_awake(True))
        fn.assert_called_once_with(True)



if __name__ == "__main__":
    unittest.main(verbosity=2)
