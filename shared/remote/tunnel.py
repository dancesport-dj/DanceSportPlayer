"""🌐 A Cloudflare quick tunnel: the guest page on a public https address.

Guests on mobile data cannot reach this PC: it sits behind the venue's
router. `cloudflared tunnel --url` dials out to Cloudflare and gets a random
https://….trycloudflare.com address that leads back to the guest server on
127.0.0.1 — no account, no router setup, a new address each run. The guest
server sees every request come in from loopback, with the guest's own
address in `CF-Connecting-IP` (see guest_server).

cloudflared is not shipped. It is looked for next to the app, then in the
app's data folder (where a download goes), then on the PATH, then in the
places its installers use. Downloading it is the user's choice, asked in the
📨 window.

No Qt here: the callbacks run on the tunnel's reader thread.
"""
import contextlib
import hashlib
import io
import logging
import os
import platform
import re
import secrets
import socket
import struct
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
from pathlib import Path

from planner import config
from planner.tls import tls_context
from shared.path_lookup import which_outside_cwd

log = logging.getLogger("dancesport.guests")

# A fixed release, and the SHA-256 of each of its files as GitHub lists them:
# "latest" would run whatever the release page holds that day, unchecked. A
# new version needs its hashes here too.
CLOUDFLARED_VERSION = "2026.10.1"
DOWNLOAD_BASE = ("https://github.com/cloudflare/cloudflared/releases/download/"
                 f"{CLOUDFLARED_VERSION}/")
SHA256 = {
    "cloudflared-windows-amd64.exe": "4d2490e74082c5d48dbfedaf92576fa5bd1702379ab88eb7faa0cfbe8dc891b6",  # pragma: allowlist secret (a release checksum)
    "cloudflared-darwin-arm64.tgz": "647615df99d49cd179ea5e13ef760b9bbfb33630f6ae62f87e33dfadda60adcc",  # pragma: allowlist secret (a release checksum)
    "cloudflared-darwin-amd64.tgz": "3b0dbaf378337e9d7fb6cd235a76d1d6a7dee434c2d8edf9281164fb6a3837ab",  # pragma: allowlist secret (a release checksum)
    "cloudflared-linux-amd64": "3bfc539f45d2620c71debb7a86be0efa737ed5ccbad9eb85c787116900e5c586",  # pragma: allowlist secret (a release checksum)
    "cloudflared-linux-arm64": "2c65dfabf616c40efc7545d107d7a57ad5e21377e2964b7e88af19a238074a46",  # pragma: allowlist secret (a release checksum)
}
# Not `api.`: an error line can name Cloudflare's own API host.
URL_RE = re.compile(r"https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com")
CHUNK = 64 * 1024
STOP_SECS = 3
# trycloudflare.com's own nameservers, and how long to wait for them to know
# a new tunnel's name before handing its address out anyway.
NAMESERVERS = ("kevin.ns.cloudflare.com", "marjory.ns.cloudflare.com")
DNS_ASK_SECS = 2
DNS_POLL_SECS = 1.0
DNS_WAIT_SECS = 30
PROGRAM_FILES = (os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                  os.environ.get("ProgramFiles", r"C:\Program Files"))
LOCAL_APPDATA = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
# Where an installed cloudflared lives when the PATH misses it: an app started
# from Finder or the Dock gets launchd's PATH without Homebrew, and one started
# before the installer ran still has the old PATH. A place that cannot exist
# on this system simply never matches.
INSTALL_CANDIDATES = (
    *(Path(base) / "cloudflared" / "cloudflared.exe" for base in PROGRAM_FILES),  # the .msi
    LOCAL_APPDATA / "Microsoft" / "WinGet" / "Links" / "cloudflared.exe",  # winget
    Path.home() / "scoop" / "shims" / "cloudflared.exe",  # Scoop
    Path(r"C:\ProgramData\chocolatey\bin\cloudflared.exe"),  # Chocolatey
    Path("/opt/homebrew/bin/cloudflared"),  # Homebrew, Apple silicon
    Path("/usr/local/bin/cloudflared"),  # Homebrew on Intel, Linux packages
    Path("/opt/local/bin/cloudflared"),  # MacPorts
    Path("/home/linuxbrew/.linuxbrew/bin/cloudflared"),  # Homebrew on Linux
    Path.home() / ".linuxbrew" / "bin" / "cloudflared",  # …its per-user install
)


def binary_name(plat: str = sys.platform) -> str:
    return "cloudflared.exe" if plat == "win32" else "cloudflared"


def asset_name(plat: str = sys.platform, machine: str | None = None) -> str | None:
    """The release file for this system; None where Cloudflare builds none.
    Windows on ARM runs the amd64 build emulated: there is no arm64 .exe."""
    arch = (machine if machine is not None else platform.machine()).lower()
    arm = arch in ("arm64", "aarch64")
    if plat == "win32":
        return "cloudflared-windows-amd64.exe"
    if plat == "darwin":
        return "cloudflared-darwin-arm64.tgz" if arm else "cloudflared-darwin-amd64.tgz"
    if plat.startswith("linux"):
        if arm:
            return "cloudflared-linux-arm64"
        return "cloudflared-linux-amd64" if arch in ("x86_64", "amd64") else None
    return None


def find_cloudflared(dirs: tuple[Path, ...] | None = None) -> Path | None:
    """cloudflared next to the app, in its data folder, on the PATH, or where
    an installer put it (Program Files, winget, Scoop, Homebrew…)."""
    name = binary_name()
    for folder in dirs if dirs is not None else (config.INSTALL_DIR, config.APP_DIR):
        candidate = Path(folder) / name
        if candidate.is_file():
            return candidate
    found = which_outside_cwd("cloudflared")
    if found:
        return Path(found)
    return next((c for c in INSTALL_CANDIDATES if c.is_file()), None)


def _open(url: str, timeout: float):
    return urllib.request.urlopen(url, timeout=timeout,  # nosec B310: fixed https URL
                                  context=tls_context())


def download(dest_dir: Path, progress=None, opener=_open) -> Path:
    """Fetch cloudflared from Cloudflare's GitHub releases into `dest_dir`.

    `progress(done, total)` hears each chunk (total 0 when unknown). Written
    to a .part file first, so a broken download never looks like a binary,
    and thrown away unless its SHA-256 is the release's.
    Raises OSError (urllib's errors are OSErrors) or ValueError."""
    asset = asset_name()
    if asset is None:
        raise ValueError(f"no cloudflared build for {sys.platform} {platform.machine()}")
    dest_dir.mkdir(parents=True, exist_ok=True)
    part = dest_dir / (binary_name() + ".part")
    target = dest_dir / binary_name()
    try:
        _fetch_verified(opener, asset, part, progress)
        if asset.endswith(".tgz"):
            _extract_cloudflared(part)
        if sys.platform != "win32":
            os.chmod(part, 0o700)
        os.replace(part, target)
    except BaseException:
        # A dropped connection, a wrong hash: nothing half-made stays behind.
        part.unlink(missing_ok=True)
        raise
    log.info("🌐 cloudflared downloaded\n"
             "file: %s", target)
    return target


def _fetch_verified(opener, asset: str, part: Path, progress) -> None:
    """The release file into `part`; ValueError unless its SHA-256 is the
    pinned one."""
    digest = hashlib.sha256()
    with opener(DOWNLOAD_BASE + asset, timeout=60) as resp, open(part, "wb") as out:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        while chunk := resp.read(CHUNK):
            out.write(chunk)
            digest.update(chunk)
            done += len(chunk)
            if progress is not None:
                progress(done, total)
    if digest.hexdigest() != SHA256.get(asset):
        raise ValueError(f"{asset} is not the {CLOUDFLARED_VERSION} release: its SHA-256 differs")


def _extract_cloudflared(part: Path) -> None:
    """The macOS release is a .tgz holding the one binary: keep only that."""
    with tarfile.open(part, "r:gz") as tgz:
        member = next((m for m in tgz.getmembers()
                       if m.isfile() and Path(m.name).name == "cloudflared"), None)
        stream = tgz.extractfile(member) if member is not None else None
        if stream is None:
            raise ValueError("no cloudflared in the download")
        data = stream.read()
    part.write_bytes(data)


def tunnel_command(binary: Path, port: int) -> list[str]:
    return [str(binary), "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"]


def dns_query(host: str, qid: int) -> bytes:
    """A DNS question for the A record of `host`, no recursion asked for."""
    name = b"".join(bytes([len(label)]) + label.encode("ascii") for label in host.split("."))
    return struct.pack(">6H", qid, 0, 1, 0, 0, 0) + name + b"\0" + struct.pack(">2H", 1, 1)


def dns_answered(reply: bytes, qid: int) -> bool:
    """Whether `reply` answers question `qid` with a record: no error, not empty."""
    if len(reply) < 12:
        return False
    rid, flags, _, answers = struct.unpack(">4H", reply[:8])
    return rid == qid and bool(flags & 0x8000) and flags & 0xF == 0 and answers > 0


def _address_of(name: str) -> str:
    """`name`'s address, given up on after DNS_ASK_SECS: gethostbyname has no
    timeout of its own and the system resolver's can run to many seconds."""
    found: list[str] = []

    def look():
        with contextlib.suppress(OSError):   # no such name: the same as no answer
            found.append(socket.gethostbyname(name))

    worker = threading.Thread(target=look, daemon=True)
    worker.start()
    worker.join(DNS_ASK_SECS)
    if not found:
        raise TimeoutError(name)   # an OSError: the next server, as for a silent one
    return found[0]


def name_published(host: str) -> bool | None:
    """Whether trycloudflare.com's own nameservers know `host` yet; None when
    neither could be asked. Asked there, not through this PC's resolver: a
    resolver told "no such name" keeps that for a minute (the zone's negative
    TTL), and the venue router's would pass it on to every guest on its Wi-Fi."""
    qid = secrets.randbelow(1 << 16)
    for server in NAMESERVERS:
        try:
            ip = _address_of(server)
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.sendto(dns_query(host, qid), (ip, 53))
                # Only the nameserver's own packet counts: anyone on the LAN
                # can guess a 16-bit id, and a flood must not stretch the wait.
                deadline = time.monotonic() + DNS_ASK_SECS
                while True:
                    left = deadline - time.monotonic()
                    if left <= 0:
                        raise TimeoutError   # the next server, as for a silent one
                    sock.settimeout(left)
                    reply, peer = sock.recvfrom(512)
                    if peer[0] == ip:
                        break
        except OSError:
            continue
        return dns_answered(reply, qid)
    return None


def _reap(proc: subprocess.Popen) -> None:
    """Give a terminated cloudflared STOP_SECS to end, then kill it."""
    try:
        proc.wait(STOP_SECS)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


# Windows: the job every cloudflared of this app runs in, made on first use.
# The system closes its handle when the app ends, however it ends, and the
# job's kill-on-close flag then ends cloudflared too: stop() runs on a clean
# quit only, and a crash left the guest page open to the internet.
APP_JOB: int | None = None
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000


def kill_on_close_job() -> int:
    """A new Windows job whose processes end when its last handle closes.
    Raises OSError when the system refuses one."""
    import ctypes
    from ctypes import wintypes

    class BasicLimits(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64),
                    ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", wintypes.DWORD),
                    ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t),
                    ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t),
                    ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD)]

    class ExtendedLimits(ctypes.Structure):
        _fields_ = [("BasicLimitInformation", BasicLimits),
                    ("IoInfo", ctypes.c_uint64 * 6),
                    ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t)]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int,
                                                 ctypes.c_void_p, wintypes.DWORD]
    job = kernel32.CreateJobObjectW(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    limits = ExtendedLimits()
    limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not kernel32.SetInformationJobObject(job, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                                            ctypes.byref(limits), ctypes.sizeof(limits)):
        error = ctypes.WinError(ctypes.get_last_error())
        kernel32.CloseHandle(job)
        raise error
    return job


def assign_to_job(job: int, proc: subprocess.Popen) -> None:
    """Put `proc` into `job`. Raises OSError when the system refuses."""
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    handle = int(getattr(proc, "_handle"))   # Popen's own process handle (Windows)
    if not kernel32.AssignProcessToJobObject(job, handle):
        raise ctypes.WinError(ctypes.get_last_error())


def _tie_to_app(proc: subprocess.Popen) -> None:
    """Windows: cloudflared ends with the app, even when the app crashes."""
    global APP_JOB
    if sys.platform != "win32":
        return
    try:
        if APP_JOB is None:
            APP_JOB = kill_on_close_job()
        assign_to_job(APP_JOB, proc)
    except OSError as exc:
        log.warning("🌐 cloudflared not tied to the app, a crash leaves it running\n"
                    "error: %s", exc)


class Tunnel:
    """One cloudflared quick tunnel to `port` on this PC.

    `on_url(url)` hears the public address once its name resolves,
    `on_line(text)` each line cloudflared prints, `on_exit(code)` its end —
    also after `stop()`. All on the tunnel's own threads. `resolves(host)` is
    `name_published` but in tests."""

    def __init__(self, binary: Path, port: int, on_url, on_line=None, on_exit=None,
                 resolves=name_published):
        self.argv = tunnel_command(binary, port)
        self.url = ""
        self.on_url = on_url
        self.on_line = on_line
        self.on_exit = on_exit
        self.resolves = resolves
        self.proc: subprocess.Popen | None = None

    @property
    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self) -> None:
        """Start cloudflared. Raises OSError when it cannot be run."""
        # A quick tunnel gets a new name each run; the old one is dead.
        self.url = ""
        self.proc = subprocess.Popen(
            self.argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        _tie_to_app(self.proc)
        threading.Thread(target=self._read, args=(self.proc,), daemon=True,
                         name="guest-tunnel").start()

    def stop(self) -> None:
        proc, self.proc = self.proc, None
        if proc is None or proc.poll() is not None:
            return
        proc.terminate()
        # The GUI thread doesn't wait out STOP_SECS. At quit the app leaves
        # through os._exit, which waits for no thread, so this kill never
        # comes there: SIGTERM alone makes cloudflared take no new request and
        # end within its grace period; on Windows the job ends it anyway.
        threading.Thread(target=_reap, args=(proc,), name="tunnel-stop").start()

    def _read(self, proc: subprocess.Popen) -> None:
        if proc.stdout is None:
            return
        try:
            for line in io.TextIOWrapper(proc.stdout, encoding="utf-8", errors="replace"):
                text = line.rstrip()
                self._call(self.on_line, text)
                found = URL_RE.search(text)
                if found and not self.url:
                    self.url = found.group(0)
                    threading.Thread(target=self._announce, args=(proc, self.url),
                                     daemon=True, name="guest-tunnel-dns").start()
        except Exception as exc:
            # A tunnel nobody reads can't be followed: end it, so on_exit tells.
            log.warning("🌐 Guest tunnel output unreadable\n"
                        "error: %s", exc)
            proc.kill()
        code = proc.wait()
        log.info("🌐 Guest tunnel ended\n"
                 "exit code: %s", code)
        self._call(self.on_exit, code)

    def _announce(self, proc: subprocess.Popen, url: str) -> None:
        """Hand the address out once its name resolves. cloudflared prints it
        before Cloudflare's DNS has the name: a phone asking then hears "name
        not resolved", and its resolver keeps that answer for a minute."""
        host = url.split("//", 1)[1]
        started = time.monotonic()
        while (published := self.resolves(host)) is False:
            if time.monotonic() - started >= DNS_WAIT_SECS:
                break
            time.sleep(DNS_POLL_SECS)
        if self.proc is not proc or proc.poll() is not None:
            return   # stopped or ended while waiting: on_exit tells
        log.info("🌐 Guest tunnel up\n"
                 "name published: %s after %.1f s",
                 {True: "yes", False: "not yet", None: "unknown"}[published],
                 time.monotonic() - started)
        log.debug("🌐 Guest tunnel address: %s", url)   # the guests' key: not in INFO (#20)
        self._call(self.on_url, url)

    @staticmethod
    def _call(listener, arg) -> None:
        if listener is None:
            return
        try:
            listener(arg)
        except Exception as exc:
            log.debug("🌐 Tunnel listener failed: %s", exc)
