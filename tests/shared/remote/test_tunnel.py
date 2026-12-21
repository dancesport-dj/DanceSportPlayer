"""🌐 The Cloudflare quick tunnel: finding cloudflared, fetching it, reading its address."""
import hashlib
import io
import shutil
import ssl
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import certifi

from planner import path_lookup
from shared.remote import tunnel

# What cloudflared prints on the way up, shortened from a real run.
FAKE = r'''
import sys, time
print("2026-10-17T10:00:00Z INF Requesting new quick Tunnel on trycloudflare.com...", flush=True)
print("2026-10-17T10:00:01Z INF |  https://moon-river-tango-waltz.trycloudflare.com  |", flush=True)
print("2026-10-17T10:00:02Z INF Registered tunnel connection", flush=True)
if sys.argv[1:] == ["exit"]:
    sys.exit(3)
time.sleep(30)
'''


class _Response(io.BytesIO):
    def __init__(self, data):
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data))}


def _pinned(asset, data):
    """The release hash of `asset` set to that of `data`, the fake download."""
    return mock.patch.dict(tunnel.SHA256, {asset: hashlib.sha256(data).hexdigest()})


class AssetTest(unittest.TestCase):
    def test_each_system_gets_its_release_file(self):
        cases = {("win32", "AMD64"): "cloudflared-windows-amd64.exe",
                 ("win32", "ARM64"): "cloudflared-windows-amd64.exe",
                 ("darwin", "arm64"): "cloudflared-darwin-arm64.tgz",
                 ("darwin", "x86_64"): "cloudflared-darwin-amd64.tgz",
                 ("linux", "x86_64"): "cloudflared-linux-amd64",
                 ("linux", "aarch64"): "cloudflared-linux-arm64",
                 ("linux", "riscv64"): None,
                 ("freebsd14", "amd64"): None}
        for (plat, machine), want in cases.items():
            self.assertEqual(tunnel.asset_name(plat, machine), want, (plat, machine))

    def test_the_binary_name(self):
        self.assertEqual(tunnel.binary_name("win32"), "cloudflared.exe")
        self.assertEqual(tunnel.binary_name("darwin"), "cloudflared")


class FindTest(unittest.TestCase):
    def setUp(self):
        self.dirs = (Path(tempfile.mkdtemp(prefix="dp_cf_a_")),
                     Path(tempfile.mkdtemp(prefix="dp_cf_b_")))
        for d in self.dirs:
            self.addCleanup(shutil.rmtree, d, ignore_errors=True)

    def test_next_to_the_app_first_then_the_data_folder_then_the_path(self):
        # An absolute path on every system: C:\bin\… is a relative name on
        # Linux and macOS, and one in the current folder is refused.
        on_path = Path.home() / "bin" / tunnel.binary_name()
        with mock.patch.object(path_lookup.shutil, "which", return_value=str(on_path)):
            self.assertEqual(tunnel.find_cloudflared(self.dirs), on_path)
            (self.dirs[1] / tunnel.binary_name()).write_bytes(b"x")
            self.assertEqual(tunnel.find_cloudflared(self.dirs),
                             self.dirs[1] / tunnel.binary_name())
            (self.dirs[0] / tunnel.binary_name()).write_bytes(b"x")
            self.assertEqual(tunnel.find_cloudflared(self.dirs),
                             self.dirs[0] / tunnel.binary_name())

    def test_nowhere_is_none(self):
        with mock.patch.object(path_lookup.shutil, "which", return_value=None), \
                mock.patch.object(tunnel, "INSTALL_CANDIDATES", ()):
            self.assertIsNone(tunnel.find_cloudflared(self.dirs))

    def test_a_copy_in_the_current_folder_is_not_taken_from_the_path(self):
        """Windows' lookup tries the current folder first; a cloudflared.exe
        planted there would otherwise open the tunnel."""
        planted = str(Path.cwd() / tunnel.binary_name())
        with mock.patch.object(path_lookup.shutil, "which", return_value=planted),                 mock.patch.object(tunnel, "INSTALL_CANDIDATES", ()):
            self.assertIsNone(tunnel.find_cloudflared(self.dirs))

    def test_an_installed_copy_off_the_path_is_found(self):
        # An app started from Finder, or before the installer touched PATH,
        # misses an installed cloudflared on the PATH: the install places count.
        installed = Path(tempfile.mkdtemp(prefix="dp_cf_inst_"))
        self.addCleanup(shutil.rmtree, installed, ignore_errors=True)
        binary = installed / tunnel.binary_name()
        binary.write_bytes(b"x")
        with mock.patch.object(path_lookup.shutil, "which", return_value=None), \
                mock.patch.object(tunnel, "INSTALL_CANDIDATES",
                                  (installed / "missing" / tunnel.binary_name(), binary)):
            self.assertEqual(tunnel.find_cloudflared(self.dirs), binary)

    def test_the_install_places_cover_each_system(self):
        places = {p.as_posix() for p in tunnel.INSTALL_CANDIDATES}
        self.assertIn("/opt/homebrew/bin/cloudflared", places)
        self.assertIn("/usr/local/bin/cloudflared", places)
        self.assertTrue(any(p.endswith("cloudflared/cloudflared.exe") for p in places))


class DownloadTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_cf_dl_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def test_the_binary_lands_whole_with_progress(self):
        data = b"MZ" + b"\0" * 200_000
        seen, urls = [], []

        def opener(url, timeout):
            urls.append(url)
            return _Response(data)
        with mock.patch.object(tunnel, "asset_name", return_value="cloudflared-windows-amd64.exe"),                 _pinned("cloudflared-windows-amd64.exe", data):
            path = tunnel.download(self.dir, lambda d, t: seen.append((d, t)), opener=opener)
        self.assertEqual(urls, [tunnel.DOWNLOAD_BASE + "cloudflared-windows-amd64.exe"])
        self.assertEqual(path, self.dir / tunnel.binary_name())
        self.assertEqual(path.read_bytes(), data)
        self.assertEqual(seen[-1], (len(data), len(data)))
        self.assertGreater(len(seen), 1)
        self.assertEqual([p.name for p in self.dir.iterdir()], [tunnel.binary_name()])

    def test_the_mac_archive_gives_up_its_binary(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tgz:
            info = tarfile.TarInfo("cloudflared")
            info.size = 5
            tgz.addfile(info, io.BytesIO(b"macho"))
        with mock.patch.object(tunnel, "asset_name", return_value="cloudflared-darwin-arm64.tgz"),                 _pinned("cloudflared-darwin-arm64.tgz", buf.getvalue()):
            path = tunnel.download(self.dir, opener=lambda url, timeout: _Response(buf.getvalue()))
        self.assertEqual(path.read_bytes(), b"macho")

    def test_no_build_for_this_system(self):
        with mock.patch.object(tunnel, "asset_name", return_value=None), self.assertRaises(ValueError):
            tunnel.download(self.dir, opener=mock.Mock())

    def test_the_download_checks_github_against_certifi_too(self):
        """A Mac without a CA file of its own failed with "certificate verify
        failed": certifi's roots come along with the system's."""
        with mock.patch.object(tunnel, "asset_name", return_value="cloudflared-linux-amd64"), \
                _pinned("cloudflared-linux-amd64", b"elf"), \
                mock.patch.object(tunnel.urllib.request, "urlopen",
                                  return_value=_Response(b"elf")) as urlopen:
            tunnel.download(self.dir)
        ctx = urlopen.call_args.kwargs["context"]
        self.assertIsInstance(ctx, ssl.SSLContext)
        roots = {c["serialNumber"] for c in ctx.get_ca_certs()}
        bundled = ssl.create_default_context(cafile=certifi.where()).get_ca_certs()
        self.assertTrue(bundled)
        self.assertLessEqual({c["serialNumber"] for c in bundled}, roots)

    def test_a_broken_download_leaves_no_binary(self):
        def opener(url, timeout):
            raise OSError("connection reset")
        with self.assertRaises(OSError):
            tunnel.download(self.dir, opener=opener)
        self.assertFalse((self.dir / tunnel.binary_name()).exists())

    def test_a_download_broken_halfway_leaves_no_part_file(self):
        """Review 2026-11-29: the .part of a dropped connection stayed in the
        data folder."""
        class _Dropping(_Response):
            def read(self, size=-1):
                if self.tell():
                    raise OSError("connection reset")
                return super().read(size)
        with mock.patch.object(tunnel, "asset_name", return_value="cloudflared-windows-amd64.exe"):
            with self.assertRaises(OSError):
                tunnel.download(self.dir, opener=lambda url, timeout:
                                _Dropping(b"MZ" + b"\0" * 200_000))
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_the_download_is_the_pinned_version(self):
        """"latest" would run whatever the release page holds today, checked
        against nothing."""
        self.assertNotIn("latest", tunnel.DOWNLOAD_BASE)
        self.assertTrue(tunnel.DOWNLOAD_BASE.endswith(f"/download/{tunnel.CLOUDFLARED_VERSION}/"))

    def test_every_release_file_has_its_hash(self):
        for plat, machine in (("win32", "AMD64"), ("darwin", "arm64"), ("darwin", "x86_64"),
                              ("linux", "x86_64"), ("linux", "aarch64")):
            asset = tunnel.asset_name(plat, machine)
            self.assertRegex(tunnel.SHA256.get(asset, ""), r"^[0-9a-f]{64}$", asset)

    def test_a_download_that_is_not_the_release_is_thrown_away(self):
        with mock.patch.object(tunnel, "asset_name", return_value="cloudflared-windows-amd64.exe"),                 _pinned("cloudflared-windows-amd64.exe", b"the real one"):
            with self.assertRaises(ValueError):
                tunnel.download(self.dir, opener=lambda url, timeout: _Response(b"MZ planted"))
        self.assertEqual(list(self.dir.iterdir()), [])


class NoSslBuildTest(unittest.TestCase):
    def test_the_tunnel_loads_in_a_build_without_ssl(self):
        """A player build without error reports drops the ssl module: the
        📨 and 📱 windows import this module, so it must load there too."""
        code = ("import sys; sys.modules['ssl'] = None; "
                "import shared.remote.tunnel")
        done = subprocess.run([sys.executable, "-c", code], capture_output=True,
                              text=True, cwd=Path(__file__).resolve().parents[3])
        self.assertEqual(done.returncode, 0, done.stderr)


class UrlPatternTest(unittest.TestCase):
    """Review #20: only the quick tunnel's own address is the public address."""

    def test_cloudflares_api_host_is_not_a_tunnel(self):
        line = "ERR Post https://api.trycloudflare.com/tunnel failed"
        self.assertIsNone(tunnel.URL_RE.search(line))

    def test_the_tunnel_name_still_matches(self):
        found = tunnel.URL_RE.search("INF |  https://moon-river.trycloudflare.com  |")
        self.assertEqual(found.group(0), "https://moon-river.trycloudflare.com")


class TunnelTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_cf_run_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.script = self.dir / "fake_cloudflared.py"
        self.script.write_text(FAKE, encoding="utf-8")

    def _tunnel(self, *args, resolves=lambda host: True):
        got = {"url": threading.Event(), "exit": threading.Event()}
        self.lines, self.codes, self.urls = [], [], []

        def on_url(url):
            self.urls.append(url)
            got["url"].set()

        def on_exit(code):
            self.codes.append(code)
            got["exit"].set()
        t = tunnel.Tunnel(Path("cloudflared"), 8766, on_url, self.lines.append, on_exit,
                          resolves=resolves)
        self.assertEqual(t.argv, ["cloudflared", "tunnel", "--no-autoupdate",
                                  "--url", "http://127.0.0.1:8766"])
        t.argv = [sys.executable, str(self.script), *args]
        self.addCleanup(t.stop)
        return t, got

    def test_stop_does_not_wait_for_cloudflared_to_end(self):
        """Review 2026-11-29: stop() waited up to STOP_SECS on the GUI thread
        (a SIGTERM'd cloudflared takes them all on macOS), then killed it.
        The waiting and the kill now happen off the caller's thread."""
        released, waited, killed = (threading.Event() for _ in range(3))

        class _Slow:
            def poll(self):
                return None

            def terminate(self):
                pass

            def wait(self, timeout=None):
                if killed.is_set():
                    return -9
                released.wait(5)        # cloudflared taking its time
                waited.set()
                raise subprocess.TimeoutExpired("cloudflared", timeout)

            def kill(self):
                killed.set()
        t = tunnel.Tunnel(Path("cloudflared"), 8766, None, None, None)
        t.proc = _Slow()
        t.stop()
        self.assertFalse(waited.is_set())   # back before the wait was over
        self.assertIsNone(t.proc)
        released.set()
        self.assertTrue(killed.wait(5))

    def test_a_restart_forgets_the_last_address(self):
        # Review 12-07 F80: url was only ever set once, so a Tunnel started
        # again kept announcing the address of its first run.
        t = tunnel.Tunnel(Path("cloudflared"), 8766, None, None, None)
        t.url = "https://old-run.trycloudflare.com"
        with (mock.patch.object(tunnel.subprocess, "Popen",
                                return_value=mock.Mock(stdout=None)),
              mock.patch.object(tunnel, "_tie_to_app")):   # no real process to tie
            t.start()
        self.assertEqual(t.url, "")

    def test_the_address_is_not_written_to_the_info_log(self):
        """The link is the guests' key; error reports carry INFO lines (#20)."""
        t, got = self._tunnel()
        with self.assertLogs("dancesport.guests", level="DEBUG") as cap:
            t.start()
            self.assertTrue(got["url"].wait(10))
            t.stop()
            self.assertTrue(got["exit"].wait(10))
        info = [r.getMessage() for r in cap.records if r.levelno >= 20]
        self.assertTrue(any("Guest tunnel up" in m for m in info))
        self.assertFalse(any("trycloudflare" in m for m in info), info)
        self.assertTrue(any("trycloudflare" in r.getMessage()
                            for r in cap.records if r.levelno == 10))

    def test_the_public_address_is_read_off_its_output(self):
        t, got = self._tunnel()
        t.start()
        self.assertTrue(got["url"].wait(10))
        self.assertEqual(t.url, "https://moon-river-tango-waltz.trycloudflare.com")
        self.assertEqual(self.urls, [t.url])
        self.assertTrue(t.running)
        t.stop()
        self.assertTrue(got["exit"].wait(10))
        self.assertFalse(t.running)

    def test_an_early_end_is_heard(self):
        t, got = self._tunnel("exit")
        t.start()
        self.assertTrue(got["exit"].wait(10))
        self.assertEqual(self.codes, [3])
        self.assertIn("Registered tunnel connection", self.lines[-1])

    def test_the_address_waits_until_its_name_is_published(self):
        # cloudflared prints the address before Cloudflare's DNS has the name;
        # a phone asking then hears "name not resolved" and keeps hearing it.
        published, asked = threading.Event(), []

        def resolves(host):
            asked.append(host)
            return published.is_set()
        t, got = self._tunnel(resolves=resolves)
        with mock.patch.object(tunnel, "DNS_POLL_SECS", 0.05):
            t.start()
            self.assertFalse(got["url"].wait(1))
            self.assertEqual(self.urls, [])
            self.assertIn("moon-river-tango-waltz.trycloudflare.com", asked)
            self.assertIn("Registered tunnel connection", self.lines[-1])  # still read
            published.set()
            self.assertTrue(got["url"].wait(10))
        self.assertEqual(self.urls, ["https://moon-river-tango-waltz.trycloudflare.com"])

    def test_a_name_never_seen_is_handed_out_after_the_wait(self):
        t, got = self._tunnel(resolves=lambda host: False)
        with mock.patch.object(tunnel, "DNS_POLL_SECS", 0.05), \
                mock.patch.object(tunnel, "DNS_WAIT_SECS", 0.3):
            t.start()
            self.assertTrue(got["url"].wait(10))
        self.assertEqual(len(self.urls), 1)

    def test_a_nameserver_name_that_never_resolves_is_given_up_on(self):
        """The lookup of the nameserver itself ran before the deadline and
        could stall for the resolver's own long timeout, twice."""
        gate = threading.Event()
        self.addCleanup(gate.set)
        began = time.monotonic()
        with mock.patch.object(tunnel, "DNS_ASK_SECS", 0.1),                 mock.patch.object(tunnel.socket, "gethostbyname",
                                  side_effect=lambda name: gate.wait(5) and "1.1.1.1"):
            self.assertIsNone(tunnel.name_published("x.trycloudflare.com"))
        self.assertLess(time.monotonic() - began, 2)

    def test_a_dns_that_cannot_be_asked_does_not_hold_it_back(self):
        t, got = self._tunnel(resolves=lambda host: None)
        t.start()
        self.assertTrue(got["url"].wait(10))

    def test_no_address_from_a_tunnel_that_ended_while_waiting(self):
        t, got = self._tunnel("exit", resolves=lambda host: False)
        with mock.patch.object(tunnel, "DNS_POLL_SECS", 0.05), \
                mock.patch.object(tunnel, "DNS_WAIT_SECS", 0.3):
            t.start()
            self.assertTrue(got["exit"].wait(10))
            self.assertFalse(got["url"].wait(1))

    def test_a_broken_output_pipe_still_reports_the_end(self):
        """#16.3: a read that raised ended the reader thread silently, and the
        app never heard on_exit for a tunnel it could no longer follow."""
        t, got = self._tunnel()

        class _Broken:
            def __init__(self, *a, **k):
                pass

            def __iter__(self):
                raise OSError("pipe broke")

        with mock.patch.object(tunnel.io, "TextIOWrapper", _Broken):
            t.start()
            self.assertTrue(got["exit"].wait(10))
        self.assertEqual(len(self.codes), 1)

    def test_a_missing_program_raises(self):
        t = tunnel.Tunnel(self.dir / "nothere.exe", 8766, on_url=print)
        with self.assertRaises(OSError):
            t.start()


@unittest.skipUnless(sys.platform == "win32", "a Windows job object")
class DiesWithTheAppTest(unittest.TestCase):
    """REVIEW 2026-12-07: stop() runs on a clean quit only. A crash, or the app
    ended from Task Manager, left cloudflared running and the guest page open
    to the internet."""

    def sleeper(self):
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"],
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.addCleanup(proc.wait, 10)
        self.addCleanup(proc.kill)
        return proc

    def test_a_process_in_the_job_ends_when_the_job_closes(self):
        import ctypes
        job = tunnel.kill_on_close_job()
        proc = self.sleeper()
        tunnel.assign_to_job(job, proc)
        ctypes.windll.kernel32.CloseHandle(job)   # what the system does when the app dies
        self.assertIsNotNone(proc.wait(10))

    def test_the_tunnel_puts_cloudflared_into_the_apps_job(self):
        import ctypes
        t = tunnel.Tunnel(Path("cloudflared"), 8766, lambda url: None)
        t.argv = [sys.executable, "-c", "import time; time.sleep(60)"]
        self.addCleanup(t.stop)
        t.start()
        inside = ctypes.c_int(0)
        ctypes.windll.kernel32.IsProcessInJob(
            ctypes.c_void_p(int(t.proc._handle)), ctypes.c_void_p(tunnel.APP_JOB),
            ctypes.byref(inside))
        self.assertTrue(inside.value)


class DnsTest(unittest.TestCase):
    """The question put to Cloudflare's own nameservers, and its answer."""

    def test_the_question_names_the_host(self):
        q = tunnel.dns_query("moon.trycloudflare.com", 0x1234)
        self.assertEqual(q[:12], bytes.fromhex("123400000001000000000000"))
        self.assertEqual(q[12:], b"\x04moon\x0dtrycloudflare\x03com\x00\x00\x01\x00\x01")

    def test_an_answer_with_a_record_is_published(self):
        head = bytes.fromhex("1234" "8400" "0001" "0001" "0000" "0000")
        self.assertTrue(tunnel.dns_answered(head, 0x1234))

    def test_no_such_name_or_a_stranger_is_not(self):
        nx = bytes.fromhex("1234" "8403" "0001" "0000" "0000" "0000")
        empty = bytes.fromhex("1234" "8400" "0001" "0000" "0000" "0000")
        other = bytes.fromhex("9999" "8400" "0001" "0001" "0000" "0000")
        for reply in (nx, empty, other, b"\x12"):
            self.assertFalse(tunnel.dns_answered(reply, 0x1234), reply)

    def _ask_with(self, replies):
        """name_published against a fake socket that hands out `replies`
        ((bytes, peer) pairs), then times out."""
        good = bytes.fromhex("1234" "8400" "0001" "0001" "0000" "0000")
        queue = [(good if r is None else r[0], r[1] if r else ("1.1.1.1", 53))
                 for r in replies]

        class Sock:
            def __enter__(self): return self
            def __exit__(self, *exc): return False
            def settimeout(self, secs): pass
            def sendto(self, data, addr): pass

            def recvfrom(self, n):
                if not queue:
                    raise TimeoutError()
                return queue.pop(0)
        with mock.patch.object(tunnel.socket, "socket", return_value=Sock()), \
                mock.patch.object(tunnel.socket, "gethostbyname", return_value="1.1.1.1"), \
                mock.patch.object(tunnel.secrets, "randbelow", return_value=0x1234):
            return tunnel.name_published("moon.trycloudflare.com")

    def test_a_reply_from_the_nameserver_counts(self):
        self.assertTrue(self._ask_with([None]))

    def test_a_reply_from_anyone_else_does_not(self):
        """#20.5: a spoofed packet with the right 16-bit id made the tunnel
        report itself up before the name resolved."""
        good = bytes.fromhex("1234" "8400" "0001" "0001" "0000" "0000")
        self.assertIsNone(self._ask_with([(good, ("6.6.6.6", 53))]))

    def test_a_spoofed_reply_does_not_hide_the_real_one(self):
        good = bytes.fromhex("1234" "8400" "0001" "0001" "0000" "0000")
        self.assertTrue(self._ask_with([(good, ("6.6.6.6", 53)), None]))

    def test_a_flood_from_strangers_ends_at_the_deadline(self):
        """A LAN peer sending faster than the wait kept the guest-tunnel thread
        in the loop for as long as the packets came."""
        started = time.monotonic()

        class Flood:
            def __enter__(self): return self
            def __exit__(self, *exc): return False
            def settimeout(self, secs): pass
            def sendto(self, data, addr): pass

            def recvfrom(self, n):
                # Not an OSError: name_published would take that for a timeout.
                if time.monotonic() - started > 1.0:
                    raise AssertionError("still reading the flood after 1 s")
                time.sleep(0.001)
                return b"\x12\x34", ("6.6.6.6", 53)
        with mock.patch.object(tunnel.socket, "socket", return_value=Flood()), \
                mock.patch.object(tunnel.socket, "gethostbyname", return_value="1.1.1.1"), \
                mock.patch.object(tunnel, "DNS_ASK_SECS", 0.05):
            self.assertIsNone(tunnel.name_published("moon.trycloudflare.com"))

    def test_nameservers_out_of_reach_tell_nothing(self):
        with mock.patch.object(tunnel.socket, "socket", side_effect=OSError("blocked")):
            self.assertIsNone(tunnel.name_published("moon.trycloudflare.com"))


if __name__ == "__main__":
    unittest.main()
