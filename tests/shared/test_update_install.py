"""🔔 Downloading and installing a newer release.

Run:  py -m unittest tests.shared.test_update_install -v

Marcel: "in the version outdate notice give the user the ability to download
and install it automatically incl. restart".
"""
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from shared import update_install as ui

VERSION = "2.2.0"
BODY = b"MZ" + b"x" * 5000
NAME = f"DanceSport-Player-{VERSION}-windows-setup-955c0bbbe6fa.exe"
URL = f"{ui.DOWNLOAD_PREFIX}v{VERSION}/{NAME}"


def asset(**changes):
    entry = {"name": NAME, "browser_download_url": URL, "size": len(BODY),
             "digest": "sha256:" + hashlib.sha256(BODY).hexdigest()}
    entry.update(changes)
    return entry


def release(*assets):
    zip_name = f"DanceSport-Player-{VERSION}-windows-ce5c7ba9b03f.zip"
    return {"tag_name": f"v{VERSION}", "assets": [
        {"name": zip_name, "browser_download_url": f"{ui.DOWNLOAD_PREFIX}v{VERSION}/{zip_name}",
         "size": 10, "digest": "sha256:" + "0" * 64}, *assets]}


class Response(io.BytesIO):
    def __init__(self, body, url=URL):
        super().__init__(body)
        self.url = url

    def geturl(self):
        return self.url

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def on_windows(test):
    """The release's Windows setup is this system's download. `ui.sys` is
    the one `sys`: under "win32" the ssl module of a Linux or macOS Python
    reaches for the Windows certificate store it lacks, so no TLS context
    is built (urlopen is mocked in these tests anyway)."""
    for patcher in (mock.patch.object(ui.sys, "platform", "win32"),
                    mock.patch.object(ui, "tls_context", return_value=None)):
        patcher.start()
        test.addCleanup(patcher.stop)


class DownloadTest(unittest.TestCase):

    def setUp(self):
        on_windows(self)
        self.folder = Path(tempfile.mkdtemp(prefix="dp_update_install_"))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.setup = ui.setup_of(release(asset()), VERSION)

    def fetch(self, body, stop=None, url=URL):
        with mock.patch.object(ui.urllib.request, "urlopen",
                               return_value=Response(body, url)):
            return ui.download(self.setup, self.folder, lambda *a: None,
                               stop or threading.Event())

    # ===== Acceptance criteria =====

    def test_the_listed_setup_is_downloaded(self):
        path = self.fetch(BODY)
        self.assertEqual(path.read_bytes(), BODY)
        self.assertEqual(path.name, NAME)

    def test_a_file_that_is_not_the_listed_one_is_deleted(self):
        with self.assertRaisesRegex(ui.UpdateError, "checksum"):
            self.fetch(b"MZ" + b"y" * 5000)
        self.assertEqual(list(self.folder.iterdir()), [])

    # ===== Core behavior =====

    def test_a_short_download_is_not_kept(self):
        with self.assertRaisesRegex(ui.UpdateError, "early"):
            self.fetch(BODY[:100])
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_a_longer_download_stops_at_the_listed_size(self):
        with self.assertRaisesRegex(ui.UpdateError, "larger"):
            self.fetch(BODY * 2)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_cancel_stops_and_deletes(self):
        stop = threading.Event()
        stop.set()
        with self.assertRaises(ui.DownloadStopped):
            self.fetch(BODY, stop)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_a_redirect_off_https_is_refused(self):
        with self.assertRaisesRegex(ui.UpdateError, "https"):
            self.fetch(BODY, url="http://example.invalid/x.exe")

    def test_progress_counts_up_to_the_size(self):
        seen = []
        with mock.patch.object(ui.urllib.request, "urlopen", return_value=Response(BODY)), \
                mock.patch.object(ui, "CHUNK_BYTES", 1000):
            ui.download(self.setup, self.folder, lambda d, t: seen.append((d, t)),
                        threading.Event())
        self.assertEqual(seen[-1], (len(BODY), len(BODY)))
        self.assertEqual(len(seen), 6)

    def test_a_network_error_is_an_update_error(self):
        with mock.patch.object(ui.urllib.request, "urlopen", side_effect=OSError("down")):
            with self.assertRaisesRegex(ui.UpdateError, "down"):
                ui.download(self.setup, self.folder, lambda *a: None, threading.Event())


class SetupOfTest(unittest.TestCase):

    def setUp(self):
        on_windows(self)

    def test_the_windows_setup_is_picked(self):
        setup = ui.setup_of(release(asset()), VERSION)
        self.assertEqual((setup.name, setup.url, setup.size),
                         (NAME, URL, len(BODY)))

    def test_a_release_without_a_setup_has_none(self):
        self.assertIsNone(ui.setup_of(release(), VERSION))

    def test_a_setup_of_another_version_is_not_taken(self):
        self.assertIsNone(ui.setup_of(release(asset()), "2.3.0"))

    def test_a_download_address_outside_the_repository_is_refused(self):
        foreign = asset(browser_download_url=f"https://example.invalid/{NAME}")
        self.assertIsNone(ui.setup_of(release(foreign), VERSION))

    def test_a_setup_without_a_checksum_is_refused(self):
        self.assertIsNone(ui.setup_of(release(asset(digest=None)), VERSION))
        self.assertIsNone(ui.setup_of(release(asset(digest="md5:abc")), VERSION))

    def test_an_impossible_size_is_refused(self):
        self.assertIsNone(ui.setup_of(release(asset(size=0)), VERSION))
        self.assertIsNone(ui.setup_of(release(asset(size=ui.MAX_SETUP_BYTES + 1)), VERSION))
        self.assertIsNone(ui.setup_of(release(asset(size="12")), VERSION))

    def test_find_setup_asks_for_the_release_tag(self):
        body = json.dumps(release(asset())).encode()
        with mock.patch.object(ui.urllib.request, "urlopen",
                               return_value=Response(body)) as urlopen:
            setup = ui.find_setup(VERSION)
        self.assertEqual(setup.name, NAME)
        self.assertEqual(urlopen.call_args[0][0].full_url,
                         f"https://api.github.com/repos/{ui.update_check.REPO}"
                         f"/releases/tags/v{VERSION}")

    def test_find_setup_says_when_there_is_none(self):
        with mock.patch.object(ui.urllib.request, "urlopen",
                               return_value=Response(json.dumps(release()).encode())):
            with self.assertRaisesRegex(ui.UpdateError, "no download for this system"):
                ui.find_setup(VERSION)


class CanInstallTest(unittest.TestCase):

    def setUp(self):
        self.app_dir = Path(tempfile.mkdtemp(prefix="dp_update_app_"))
        self.addCleanup(shutil.rmtree, self.app_dir, ignore_errors=True)
        (self.app_dir / "unins000.exe").write_bytes(b"")
        for target, name, value in (
                (ui.sys, "platform", "win32"),
                (ui.config, "INSTALL_DIR", self.app_dir)):
            patcher = mock.patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        for target, name, value in (
                (ui.config, "build_flavor", "player"),
                (ui.update_check, "available", True)):
            patcher = mock.patch.object(target, name, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_an_installed_windows_player_can(self):
        self.assertTrue(ui.can_install())

    def test_a_loose_folder_cannot(self):
        (self.app_dir / "unins000.exe").unlink()
        self.assertFalse(ui.can_install())

    def test_a_planner_build_cannot(self):
        # GitHub carries only the player's setup; the planner's AppId differs.
        with mock.patch.object(ui.config, "build_flavor", return_value="lite"):
            self.assertFalse(ui.can_install())

    def test_another_system_cannot(self):
        with mock.patch.object(ui.sys, "platform", "darwin"):
            self.assertFalse(ui.can_install())

    def test_a_build_that_cannot_check_cannot(self):
        with mock.patch.object(ui.update_check, "available", return_value=False):
            self.assertFalse(ui.can_install())


class FakeWinreg:
    """The reads install_command makes, from `installs`: a list of
    (hive, view, InstallLocation) under the player's uninstall key."""
    HKEY_LOCAL_MACHINE, HKEY_CURRENT_USER = "HKLM", "HKCU"
    KEY_READ, KEY_WOW64_64KEY, KEY_WOW64_32KEY = 1, 64, 32

    def __init__(self, installs):
        self.installs = installs

    def OpenKey(self, hive, path, _reserved=0, access=1):
        self.assert_key(path)
        for root, view, location in self.installs:
            if root == hive and access & view:
                return contextlib.nullcontext(location)
        raise FileNotFoundError(path)

    def QueryValueEx(self, location, name):
        if name != "InstallLocation" or location is None:
            raise FileNotFoundError(name)
        return location, 1

    @staticmethod
    def assert_key(path):
        guid = re.search(r'Flavor == "player".*?AppGuid "([^"]+)"', (
            Path(__file__).resolve().parents[2] / "installer" / "dancesport.iss"
        ).read_text(encoding="utf-8"), re.S).group(1)
        assert path.endswith("\\Uninstall\\{" + guid + "}_is1"), path


class InstallCommandTest(unittest.TestCase):

    def command(self, app_dir, *installs):
        env = {"ProgramFiles": r"C:\Program Files", "ProgramW6432": r"C:\Program Files"}
        with mock.patch.object(ui.config, "INSTALL_DIR", Path(app_dir)), \
                mock.patch.dict(sys.modules, winreg=FakeWinreg(installs)), \
                mock.patch.dict(ui.os.environ, env):
            return ui.install_command(Path(r"C:\Temp\setup.exe"))

    # Review 2026-12-22 BU1: the update of an all-users copy in a folder of
    # the user's choice installed a second, empty copy for this user only.
    @unittest.skipUnless(sys.platform == "win32", "Windows paths")
    def test_an_all_users_copy_outside_program_files_is_updated_where_it_is(self):
        for view in (64, 32):
            with self.subTest(view=view):
                _, args = self.command(r"D:\DanceSport", ("HKLM", view, "d:\\dancesport\\"))
                self.assertIn("/ALLUSERS", args)
                self.assertNotIn("/CURRENTUSER", args)
                self.assertIn(r"/DIR=D:\DanceSport", args)

    @unittest.skipUnless(sys.platform == "win32", "Windows paths")
    def test_two_installed_copies_each_get_their_own_update(self):
        both = (("HKLM", 64, "D:\\DanceSport\\"),
                ("HKCU", 64, "C:\\Program Files\\Mine\\"))
        self.assertIn("/ALLUSERS", self.command(r"D:\DanceSport", *both)[1])
        self.assertIn("/CURRENTUSER", self.command(r"C:\Program Files\Mine", *both)[1])

    def test_an_entry_of_another_folder_or_without_one_says_nothing(self):
        for location in ("E:\\Else\\", "", None):
            with self.subTest(location=location):
                _, args = self.command(r"D:\DanceSport", ("HKLM", 64, location))
                self.assertIn("/CURRENTUSER", args)

    @unittest.skipUnless(sys.platform == "win32", "Program Files is a Windows folder")
    def test_a_program_files_copy_is_updated_for_all_users(self):
        program, args = self.command(r"C:\Program Files\DanceSport-Player")
        self.assertEqual(program, r"C:\Temp\setup.exe")
        self.assertIn("/ALLUSERS", args)

    def test_a_user_copy_is_updated_for_this_user(self):
        _, args = self.command(r"C:\Users\x\AppData\Local\Programs\DanceSport-Player")
        self.assertIn("/CURRENTUSER", args)

    def test_the_setup_runs_silently_and_starts_the_app_again(self):
        _, args = self.command(r"C:\Program Files\DanceSport-Player")
        for flag in ("/SILENT", "/SUPPRESSMSGBOXES", "/CLOSEAPPLICATIONS", "/RELAUNCH=1"):
            self.assertIn(flag, args)

    def test_an_unpacked_linux_folder_is_copied_in_by_the_script(self):
        new_app = Path(tempfile.mkdtemp(prefix="dp_update_new_"))
        self.addCleanup(shutil.rmtree, new_app, ignore_errors=True)
        with mock.patch.object(ui.config, "INSTALL_DIR", Path("/home/x/DanceSport-Player")):
            program, args = ui.install_command(new_app)
        self.assertEqual(program, ui.SHELL)
        self.assertEqual(args, ["-c", ui.LINUX_SCRIPT, "sh", str(ui.os.getpid()),
                                str(new_app), str(Path("/home/x/DanceSport-Player"))])


# Marcel: "do linux version" (the update notice's Download and install).

LINUX_NAME = f"DanceSport-Player-{VERSION}-linux-x86_64-fe1c3a0032cc.tar.gz"
ARM_NAME = f"DanceSport-Player-{VERSION}-linux-arm64-8a046ff875bb.tar.gz"


def linux_asset(name):
    return asset(name=name, browser_download_url=f"{ui.DOWNLOAD_PREFIX}v{VERSION}/{name}")


def on_linux(test, machine="x86_64"):
    for target, name, value in ((ui.sys, "platform", "linux"),
                                (ui.platform, "machine", lambda: machine)):
        patcher = mock.patch.object(target, name, value)
        patcher.start()
        test.addCleanup(patcher.stop)


def app_folder(root, program_text, internal_file):
    """An unpacked DanceSport-Player folder: the program and its _internal."""
    folder = root / ui.LINUX_APP
    (folder / "_internal").mkdir(parents=True)
    (folder / "_internal" / internal_file).write_text("lib")
    program = folder / ui.LINUX_APP
    program.write_text(program_text, newline="\n")
    program.chmod(0o755)
    return folder


def tar_gz(path, root, arcnames=None):
    with tarfile.open(path, "w:gz") as tar:
        for name in arcnames or [ui.LINUX_APP]:
            tar.add(root / ui.LINUX_APP, arcname=name)
    return path


class LinuxSetupOfTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_the_tar_gz_of_this_machine_is_picked(self):
        on_linux(self)
        setup = ui.setup_of(release(asset(), linux_asset(ARM_NAME), linux_asset(LINUX_NAME)),
                            VERSION)
        self.assertEqual(setup.name, LINUX_NAME)

    def test_an_arm_machine_gets_the_arm64_tar_gz(self):
        on_linux(self, "aarch64")
        setup = ui.setup_of(release(linux_asset(LINUX_NAME), linux_asset(ARM_NAME)), VERSION)
        self.assertEqual(setup.name, ARM_NAME)

    # ===== Core behavior =====

    def test_linux_never_takes_the_windows_setup(self):
        on_linux(self)
        self.assertIsNone(ui.setup_of(release(asset()), VERSION))

    def test_an_unknown_machine_takes_nothing(self):
        on_linux(self, "riscv64")
        self.assertIsNone(ui.setup_of(release(linux_asset(LINUX_NAME)), VERSION))


class LinuxCanInstallTest(unittest.TestCase):

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="dp_update_linux_"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.app_dir = app_folder(self.root, "#!/bin/sh\n", "libpython.so")
        on_linux(self)
        for target, name, value in ((ui.config, "INSTALL_DIR", self.app_dir),
                                    (ui, "SHELL", sys.executable)):
            patcher = mock.patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        for target, name, value in ((ui.config, "build_flavor", "player"),
                                    (ui.update_check, "available", True)):
            patcher = mock.patch.object(target, name, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)

    # ===== Acceptance criteria =====

    def test_an_unpacked_player_in_a_writable_folder_can(self):
        self.assertTrue(ui.can_install())

    def test_a_folder_owned_by_root_cannot(self):
        with mock.patch.object(ui.os, "access", return_value=False):
            self.assertFalse(ui.can_install())

    # ===== Core behavior =====

    def test_a_folder_without_the_program_cannot(self):
        (self.app_dir / ui.LINUX_APP).unlink()
        self.assertFalse(ui.can_install())

    def test_a_folder_without_its_bundle_cannot(self):
        shutil.rmtree(self.app_dir / "_internal")
        self.assertFalse(ui.can_install())

    def test_an_unknown_machine_cannot(self):
        with mock.patch.object(ui.platform, "machine", return_value="riscv64"):
            self.assertFalse(ui.can_install())

    def test_a_planner_build_cannot(self):
        with mock.patch.object(ui.config, "build_flavor", return_value="lite"):
            self.assertFalse(ui.can_install())

    # ===== Coverage and null checks =====

    def test_a_system_without_a_shell_cannot(self):
        with mock.patch.object(ui, "SHELL", str(self.root / "no-shell")):
            self.assertFalse(ui.can_install())


def unpack_quietly(download):
    return ui.unpack(download, lambda done, total: None, threading.Event())


class UnpackTest(unittest.TestCase):

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="dp_update_unpack_"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.download = self.root / "download"
        self.download.mkdir()
        self.built = self.root / "built"
        app_folder(self.built, "#!/bin/sh\n", "libpython.so")

    # ===== Acceptance criteria =====

    def test_the_tar_gz_is_unpacked_into_its_folder(self):
        new_app = unpack_quietly(tar_gz(self.download / LINUX_NAME, self.built))
        self.assertEqual(new_app, self.download / ui.LINUX_APP)
        self.assertTrue((new_app / "_internal" / "libpython.so").is_file())
        self.assertFalse((self.download / LINUX_NAME).exists())

    def test_anything_outside_the_app_folder_is_refused(self):
        archive = tar_gz(self.download / LINUX_NAME, self.built, [ui.LINUX_APP, "elsewhere"])
        with self.assertRaisesRegex(ui.UpdateError, "not a DanceSport Player folder"):
            unpack_quietly(archive)
        self.assertFalse((self.download / "elsewhere").exists())

    # ===== Core behavior =====

    def test_a_folder_without_the_program_is_refused(self):
        (self.built / ui.LINUX_APP / ui.LINUX_APP).unlink()
        with self.assertRaisesRegex(ui.UpdateError, "no DanceSport Player program"):
            unpack_quietly(tar_gz(self.download / LINUX_NAME, self.built))

    def test_a_broken_tar_gz_is_an_update_error(self):
        broken = self.download / LINUX_NAME
        broken.write_bytes(b"not a tar")
        with self.assertRaisesRegex(ui.UpdateError, "could not be unpacked"):
            unpack_quietly(broken)

    def test_a_windows_setup_is_passed_on_as_it_is(self):
        setup = self.download / NAME
        self.assertEqual(unpack_quietly(setup), setup)


@unittest.skipUnless(shutil.which("sh"), "needs a POSIX shell")
class LinuxScriptTest(unittest.TestCase):
    """LINUX_SCRIPT run for real by sh, on a fake app folder. The process id
    given is one no process has, so the script does not wait."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="dp_update_script_"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.app = app_folder(self.root / "app", self.program("old"), "old.so")
        (self.app / "planner_config.json").write_text("{}")
        self.download = self.root / "download"
        self.new_app = app_folder(self.download, self.program("new"), "new.so")

    def program(self, which):
        return f"#!/bin/sh\necho {which} > started.txt\n"

    def run_script(self, new_app):
        subprocess.run([shutil.which("sh"), "-c", ui.LINUX_SCRIPT, "sh", "999999",
                        new_app.as_posix(), self.app.as_posix()],
                       check=True, timeout=30)

    def started(self):
        """What the app the script started wrote, once it has written it."""
        marker = self.app / "started.txt"
        deadline = time.monotonic() + 10
        while not marker.is_file() and time.monotonic() < deadline:
            time.sleep(0.05)
        return marker.read_text().strip()

    # ===== Acceptance criteria =====

    def test_the_new_version_replaces_the_program_and_starts(self):
        self.run_script(self.new_app)
        self.assertEqual(self.started(), "new")
        self.assertTrue((self.app / "_internal" / "new.so").is_file())
        self.assertFalse((self.app / "_internal" / "old.so").exists())

    def test_the_files_the_app_wrote_stay(self):
        self.run_script(self.new_app)
        self.started()
        self.assertEqual((self.app / "planner_config.json").read_text(), "{}")

    # ===== Core behavior =====

    def test_a_failed_copy_puts_the_old_version_back_and_starts_it(self):
        self.run_script(self.download / "missing" / ui.LINUX_APP)
        self.assertEqual(self.started(), "old")
        self.assertTrue((self.app / "_internal" / "old.so").is_file())
        self.assertFalse((self.app / "_internal.old").exists())

    def test_the_download_folder_is_removed(self):
        self.run_script(self.new_app)
        self.started()
        self.assertFalse(self.download.exists())


# Marcel: "is it possible to do mac install dmg and then open setting so user
# can auth it to start?", "he has to do so or so".

MAC_NAME = f"DanceSport-Player-{VERSION}-macos-3c9d1e7a50b2.dmg"


def mac_asset(name=MAC_NAME):
    return asset(name=name, browser_download_url=f"{ui.DOWNLOAD_PREFIX}v{VERSION}/{name}")


def on_mac(test, machine="arm64"):
    for target, name, value in ((ui.sys, "platform", "darwin"),
                                (ui.platform, "machine", lambda: machine)):
        patcher = mock.patch.object(target, name, value)
        patcher.start()
        test.addCleanup(patcher.stop)


def mac_bundle(folder, program_text):
    """A DanceSport-Player.app in `folder` whose program is `program_text`."""
    macos = folder / ui.MAC_APP / "Contents" / "MacOS"
    macos.mkdir(parents=True)
    program = macos / "DanceSport-Player"
    program.write_text(program_text, newline="\n")
    program.chmod(0o755)
    return folder / ui.MAC_APP


class MacSetupOfTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_the_dmg_is_picked(self):
        on_mac(self)
        setup = ui.setup_of(release(asset(), linux_asset(LINUX_NAME), mac_asset()), VERSION)
        self.assertEqual(setup.name, MAC_NAME)

    # ===== Core behavior =====

    def test_a_mac_never_takes_the_windows_setup(self):
        on_mac(self)
        self.assertIsNone(ui.setup_of(release(asset()), VERSION))

    def test_a_dmg_of_another_version_is_not_taken(self):
        on_mac(self)
        other = MAC_NAME.replace(VERSION, "9.9.9")
        self.assertIsNone(ui.setup_of(release(mac_asset(other)), VERSION))


class MacCanInstallTest(unittest.TestCase):

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="dp_update_mac_"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.bundle = mac_bundle(self.root / "Applications", "#!/bin/sh\n")
        on_mac(self)
        for target, name, value in (
                (ui.config, "INSTALL_DIR", self.bundle / "Contents" / "MacOS"),
                (ui, "SHELL", sys.executable),
                (ui, "HDIUTIL", sys.executable)):
            patcher = mock.patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        for target, name, value in ((ui.config, "build_flavor", "player"),
                                    (ui.update_check, "available", True)):
            patcher = mock.patch.object(target, name, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)

    # ===== Acceptance criteria =====

    def test_an_app_in_a_writable_applications_folder_can(self):
        self.assertTrue(ui.can_install())

    def test_a_standard_users_applications_folder_cannot(self):
        with mock.patch.object(ui.os, "access", return_value=False):
            self.assertFalse(ui.can_install())

    # ===== Core behavior =====

    def test_an_intel_mac_cannot(self):
        # The release's one .dmg is built for Apple silicon.
        with mock.patch.object(ui.platform, "machine", return_value="x86_64"):
            self.assertFalse(ui.can_install())

    def test_a_program_outside_an_app_bundle_cannot(self):
        with mock.patch.object(ui.config, "INSTALL_DIR", self.root):
            self.assertFalse(ui.can_install())

    def test_a_planner_build_cannot(self):
        with mock.patch.object(ui.config, "build_flavor", return_value="lite"):
            self.assertFalse(ui.can_install())

    # ===== Coverage and null checks =====

    def test_a_mac_without_hdiutil_cannot(self):
        with mock.patch.object(ui, "HDIUTIL", str(self.root / "no-hdiutil")):
            self.assertFalse(ui.can_install())

    def test_the_new_app_is_swapped_in_by_the_script(self):
        new = self.bundle.with_name(ui.MAC_NEW)
        new.mkdir()
        program, args = ui.install_command(new)
        self.assertEqual(program, ui.SHELL)
        self.assertEqual(args, ["-c", ui.MAC_SCRIPT, "sh", str(ui.os.getpid()), str(new),
                                str(self.bundle), str(ui.MAC_LAUNCH_WAIT_SECS),
                                str(ui.config.APP_DIR / ui.MAC_LOG)])


# Stand-ins for the macOS tools MAC_PREPARE_SCRIPT and MAC_SCRIPT call, first
# on their PATH. The .dmg is a plain tar here: "attach" unpacks it into the
# mount point. `ditto` takes a second when the test asks for a slow copy, so the
# progress gets measured. `open` runs the app's program, or fails when the
# test blocks it the way Gatekeeper does; `pgrep` finds the app once its
# program has written started.txt.
# A real `hdiutil attach` shows the whole image at once, so the fake one
# unpacks beside the mount point and moves the finished .app in with one
# rename: unpacked in place, a poll could size a half-written .app. The tar comes
# through stdin: GNU tar takes "C:" in a file name for a host, and the option
# that stops it is unknown to a Mac's tar.
STUBS = {
    "hdiutil": """\
case "$1" in
attach) while [ $# -gt 1 ]; do [ "$1" = -mountpoint ] && mnt=$2; shift; done
        [ -f "$1" ] || exit 1
        mkdir "$mnt.part" && tar -xf - -C "$mnt.part" < "$1" &&
        mv "$mnt.part"/* "$mnt"/ && rmdir "$mnt.part" ;;
detach) rm -rf "$2"/* ; echo detach >> "$STUB_LOG" ;;
esac
""",
    "ditto": 'cp -R "$1" "$2" && { [ -f "$STUB_ROOT/slow" ] && sleep 1; true; }\n',
    "xattr": 'echo "xattr $*" >> "$STUB_LOG"\n',
    "open": """\
case "$1" in
x-apple*) echo "settings $1" >> "$STUB_LOG" ;;
*) [ -f "$STUB_ROOT/blocked" ] && exit 1
   "$1/Contents/MacOS/DanceSport-Player" & ;;
esac
""",
    "pgrep": '[ -f "$STUB_ROOT/started.txt" ]\n',
}


def stub_tools(root):
    """STUBS as programs in root/bin; → that folder."""
    folder = root / "bin"
    folder.mkdir()
    for name, body in STUBS.items():
        stub = folder / name
        stub.write_text("#!/bin/sh\n" + body, newline="\n")
        stub.chmod(0o755)
    return folder


def started_program(which):
    return f'#!/bin/sh\necho {which} > "$STUB_ROOT/started.txt"\n'


@unittest.skipUnless(shutil.which("sh"), "needs a POSIX shell")
class MacPrepareTest(unittest.TestCase):
    """unpack of a .dmg: MAC_PREPARE_SCRIPT run for real by sh while the app
    still runs, with hdiutil and ditto stubbed."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="dp_update_macprep_"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.applications = self.root / "Applications"
        self.bundle = mac_bundle(self.applications, started_program("old"))
        self.new = self.applications / ui.MAC_NEW
        self.download = self.root / "download"
        self.download.mkdir()
        self.dmg = self.download / MAC_NAME
        built = mac_bundle(self.root / "built", started_program("new"))
        (built / "Contents" / "Resources").mkdir()
        (built / "Contents" / "Resources" / "library.bin").write_bytes(b"x" * 200_000)
        self.disk_image(built)
        bin_folder = stub_tools(self.root)
        for target, name, value in (
                (ui.config, "INSTALL_DIR", self.bundle / "Contents" / "MacOS"),
                (ui, "SHELL", shutil.which("sh")),
                (ui, "PREPARE_POLL_SECS", 0.1)):
            patcher = mock.patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.dict(os.environ, {
            "STUB_ROOT": self.root.as_posix(),
            "STUB_LOG": (self.root / "log.txt").as_posix(),
            "PATH": str(bin_folder) + os.pathsep + os.environ.get("PATH", "")})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.progress = []

    def disk_image(self, app):
        with tarfile.open(self.dmg, "w") as image:
            image.add(app, arcname=app.name)

    def prepare(self, dmg=None, stop=None):
        return ui.unpack(dmg or self.dmg, lambda done, total: self.progress.append((done, total)),
                         stop or threading.Event())

    def program_of(self, bundle):
        return (bundle / "Contents" / "MacOS" / "DanceSport-Player").read_text()

    # ===== Acceptance criteria =====

    def test_the_new_app_is_copied_beside_the_installed_one_before_the_app_closes(self):
        self.assertEqual(self.prepare(), self.new)
        self.assertIn("echo new", self.program_of(self.new))
        self.assertIn("echo old", self.program_of(self.bundle))
        self.assertFalse(self.download.exists())

    def test_the_copy_reports_its_progress_up_to_the_whole_app(self):
        (self.root / "slow").write_text("")
        self.prepare()
        done, total = self.progress[-1]
        self.assertGreater(total, 200_000)
        self.assertEqual(done, total)

    # ===== Core behavior =====

    def test_declining_deletes_only_the_new_app(self):
        other = self.applications / "Other.app"
        other.mkdir()
        ui.discard(self.prepare())
        self.assertFalse(self.new.exists())
        self.assertTrue(self.bundle.is_dir())
        self.assertTrue(other.is_dir())

    def test_a_dmg_that_does_not_mount_is_an_update_error(self):
        with self.assertRaisesRegex(ui.UpdateError, "disk image"):
            self.prepare(self.download / "missing.dmg")
        self.assertFalse(self.new.exists())

    def test_a_dmg_without_the_app_is_an_update_error(self):
        other = self.root / "other" / "Other.app"
        other.mkdir(parents=True)
        self.disk_image(other)
        with self.assertRaisesRegex(ui.UpdateError, "no DanceSport Player app"):
            self.prepare()
        self.assertFalse(self.new.exists())
        self.assertIn("detach", (self.root / "log.txt").read_text())

    def test_cancel_during_the_copy_discards_it(self):
        stop = threading.Event()
        stop.set()
        with self.assertRaises(ui.DownloadStopped):
            self.prepare(stop=stop)
        self.assertFalse(self.new.exists())
        self.assertIn("echo old", self.program_of(self.bundle))

    def test_a_copy_left_by_an_earlier_try_is_replaced(self):
        self.new.mkdir()
        (self.new / "stale").write_text("")
        self.prepare()
        self.assertFalse((self.new / "stale").exists())


@unittest.skipUnless(shutil.which("sh"), "needs a POSIX shell")
class MacScriptTest(unittest.TestCase):
    """MAC_SCRIPT run for real by sh, with the macOS tools stubbed. The process
    id given is one no process has, so the script does not wait."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="dp_update_macscript_"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.applications = self.root / "Applications"
        self.app = mac_bundle(self.applications, started_program("old"))
        self.new = self.applications / ui.MAC_NEW
        shutil.move(mac_bundle(self.root / "prepared", started_program("new")), self.new)
        self.bin = stub_tools(self.root)
        self.steps = self.root / "update.log"

    def run_script(self, new=None, wait=5):
        env = {**os.environ, "STUB_ROOT": self.root.as_posix(),
               "STUB_LOG": (self.root / "log.txt").as_posix(),
               "PATH": str(self.bin) + os.pathsep + os.environ.get("PATH", "")}
        # Git's bin/sh.exe puts its own /usr/bin (with a real mv) before the
        # PATH it is given, so the stubs go first once more inside the shell.
        stubs_first = 'PATH="$(cd "$STUB_ROOT/bin" && pwd):$PATH"\n'
        subprocess.run([shutil.which("sh"), "-c", stubs_first + ui.MAC_SCRIPT, "sh", "999999",
                        (new or self.new).as_posix(), self.app.as_posix(), str(wait),
                        self.steps.as_posix()],
                       check=True, timeout=60, env=env)

    def started(self):
        """What the app the script started wrote, once it has written it."""
        marker = self.root / "started.txt"
        deadline = time.monotonic() + 10
        while not marker.is_file() and time.monotonic() < deadline:
            time.sleep(0.05)
        return marker.read_text().strip()

    def log(self):
        log = self.root / "log.txt"
        return log.read_text() if log.is_file() else ""

    # ===== Acceptance criteria =====

    def test_the_new_app_replaces_the_old_one_and_starts(self):
        self.run_script()
        self.assertEqual(self.started(), "new")
        self.assertFalse((self.applications / f"{ui.MAC_APP}.old").exists())
        self.assertFalse(self.new.exists())

    def test_a_blocked_start_opens_privacy_and_security(self):
        (self.root / "blocked").write_text("")
        self.run_script()
        self.assertIn("settings x-apple.systempreferences:com.apple.preference.security",
                      self.log())

    def test_an_app_that_never_comes_up_opens_settings_too(self):
        program = self.new / "Contents" / "MacOS" / "DanceSport-Player"
        program.write_text("#!/bin/sh\n", newline="\n")
        self.run_script(wait=1)
        self.assertIn("settings ", self.log())

    # ===== Core behavior =====

    def test_a_started_app_does_not_open_settings(self):
        self.run_script()
        self.started()
        self.assertNotIn("settings", self.log())

    def test_a_failed_swap_puts_the_old_app_back(self):
        mv = self.bin / "mv"
        mv.write_text('#!/bin/sh\ncase "$1" in *.new) exit 1 ;; esac\n'
                      'exec /usr/bin/mv "$@"\n', newline="\n")
        mv.chmod(0o755)
        self.run_script()
        self.assertEqual(self.started(), "old")
        self.assertFalse((self.applications / f"{ui.MAC_APP}.old").exists())
        self.assertFalse(self.new.exists())

    def test_without_a_new_app_the_old_one_starts(self):
        self.run_script(self.applications / "missing.app.new")
        self.assertEqual(self.started(), "old")
        self.assertIn("no new app", self.steps.read_text())

    def test_the_quarantine_mark_is_cleared(self):
        self.run_script()
        self.started()
        self.assertIn("xattr -dr com.apple.quarantine", self.log())

    def test_each_step_and_its_exit_code_go_to_the_update_log(self):
        self.run_script()
        self.started()
        steps = self.steps.read_text()
        for step in ("mv ", "-> 0", "open ", "running"):
            self.assertIn(step, steps)


if __name__ == "__main__":
    unittest.main()
