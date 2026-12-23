"""🔔 Download and install a newer release, when the user asks for it.

Only for a release build of the player (the only flavor GitHub carries)
that can be replaced in place:
- Windows, installed by its setup (the uninstaller sits beside the .exe). The
  setup is started silently once the app has closed: Inno Setup replaces the
  files, keeps every file the app wrote, and starts the new version again (the
  /RELAUNCH=1 entry in installer/dancesport.iss).
- Linux, the unpacked tar.gz in a folder this user may write to. The new
  tar.gz is unpacked beside the download, and a small shell script
  (LINUX_SCRIPT) waits for the app to exit, swaps the program files in the
  app folder, keeps every file the app wrote there, and starts the app again.
- macOS on Apple silicon, the .app in a folder this user may write to (an
  admin's /Applications). The new .app is copied out of the downloaded .dmg
  beside the old one while the app still runs and shows the progress
  (MAC_PREPARE_SCRIPT); MAC_SCRIPT then waits for the app to exit, swaps the
  two and starts the new one.
  The data is not in the bundle (`config._in_app_bundle`), so the whole .app
  is swapped. The bundle is only ad hoc signed, so macOS asks for its folder
  permissions again, as it does after any new version; when the new app does
  not come up (Gatekeeper), System Settings opens at Privacy & Security.
A loose Windows folder from the zip and the planner builds keep the link to
the download page.

Nothing here runs on its own: the update notice's "Download and install"
button starts it. The download comes from this repository's release on
github.com, its size and SHA-256 checked against what GitHub's API lists.

No Qt in here: `download` runs on a plain thread and reports progress to a
callback, the caller moves it to the GUI thread.
"""
import contextlib
import hashlib
import http.client
import json
import logging
import os
import platform
import re
import shutil
import subprocess  # nosec B404: runs only MAC_PREPARE_SCRIPT
import sys
import tarfile
import tempfile
import threading
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from planner import config
from planner.tls import tls_context
from shared import update_check

log = logging.getLogger("dancesport.update")

TAG_API = f"https://api.github.com/repos/{update_check.REPO}/releases/tags/v%s"
DOWNLOAD_PREFIX = f"https://github.com/{update_check.REPO}/releases/download/"
DIGEST_RE = re.compile(r"sha256:([0-9a-f]{64})")
MAX_SETUP_BYTES = 1 << 30
CHUNK_BYTES = 1 << 20
DOWNLOAD_TIMEOUT_SECS = 30
# What the setup is told: no wizard and no questions, close a copy still
# running, and start the app again at the end (see installer/dancesport.iss).
SETUP_ARGS = ["/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS",
              "/RELAUNCH=1"]
# Where Windows lists the installed player: the AppId of its flavor in
# installer/dancesport.iss, with Inno Setup's ending.
UNINSTALL_KEY = (r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
                 r"\{AAFE0720-EE5E-4413-8104-7B048C563E4A}_is1")
# The Linux tar.gz holds this one folder, with the program of the same name in
# it (build_linux.sh); `uname -m` names the release asset (arm64 for aarch64).
LINUX_APP = "DanceSport-Player"
SHELL = "/bin/sh"
LINUX_ARCHES = {"x86_64": "x86_64", "amd64": "x86_64", "aarch64": "arm64", "arm64": "arm64"}
# Run by SHELL after the app has closed: $1 the app's process id, $2 the
# unpacked new folder, $3 the app folder. The program and its _internal are
# moved aside, not deleted, until the copy has worked, so a failed copy puts
# them back; every other file in the folder (settings, database, logs) stays
# where it is. Then the app starts again: the new one, or the old one.
LINUX_SCRIPT = """\
pid=$1 new=$2 app=$3 exe=DanceSport-Player
i=0
while kill -0 "$pid" 2>/dev/null; do
  i=$((i+1)); [ $i -gt 300 ] && exit 1
  sleep 1
done
cd "$app" || exit 1
rm -rf _internal.old "$exe.old"
if mv _internal _internal.old && mv "$exe" "$exe.old" && cp -Rp "$new"/. .; then
  rm -rf _internal.old "$exe.old"
else
  [ -d _internal.old ] && { rm -rf _internal; mv _internal.old _internal; }
  [ -f "$exe.old" ] && { rm -f "$exe"; mv "$exe.old" "$exe"; }
fi
rm -rf "$(dirname "$new")"
nohup "./$exe" >/dev/null 2>&1 &
"""
# The macOS release is one .dmg for Apple silicon, holding MAC_APP.
MAC_APP = "DanceSport-Player.app"
MAC_ARCH = "arm64"
HDIUTIL = "/usr/bin/hdiutil"
# How long MAC_SCRIPT waits for the started app to show up as a process
# before it opens System Settings: a Gatekeeper block leaves no process.
MAC_LAUNCH_WAIT_SECS = 15
# MAC_SCRIPT's step log, beside session.log, so Export logs takes it along.
MAC_LOG = "update.log"
# The new .app, copied out of the .dmg beside the installed one while the app
# still runs (the same volume, so MAC_SCRIPT's swap is a rename).
MAC_NEW = MAC_APP + ".new"
# How often the copy into MAC_NEW is measured for the progress bar.
PREPARE_POLL_SECS = 0.5
# Run by SHELL while the app still runs: $1 an empty mount point, $2 the
# downloaded .dmg, $3 where the new .app goes. Exit 2: the .dmg did not
# mount, 3: it holds no MAC_APP, else ditto's exit code. Its SHA-256 is
# already checked, so hdiutil skips its own verification (-noverify).
MAC_PREPARE_SCRIPT = """\
mnt=$1 dmg=$2 new=$3 src=DanceSport-Player.app
hdiutil attach -nobrowse -readonly -noautoopen -noverify -mountpoint "$mnt" "$dmg" >/dev/null || exit 2
rc=3
[ -d "$mnt/$src" ] && { ditto "$mnt/$src" "$new"; rc=$?; }
hdiutil detach "$mnt" -quiet || hdiutil detach "$mnt" -force -quiet
exit $rc
"""
MAC_PREPARE_ERRORS = {2: "The download could not be opened as a disk image.",
                      3: "The download holds no DanceSport Player app."}
# Run by SHELL after the app has closed: $1 the app's process id, $2 the new
# .app MAC_PREPARE_SCRIPT copied, $3 the installed .app, $4
# MAC_LAUNCH_WAIT_SECS, $5 the log (MAC_LOG) each step appends its exit code
# to, since nothing else sees the script's output. The two are swapped by
# renaming, and a failed swap puts the old one back. A download by urllib is
# believed to carry no quarantine mark (not yet checked on a Mac), so any
# mark is cleared anyway. Then the app starts again; when it is not running
# after $4 seconds, System Settings opens where macOS offers "Open Anyway".
MAC_SCRIPT = """\
pid=$1 new=$2 app=$3 wait=$4 log=$5
settings='x-apple.systempreferences:com.apple.preference.security?General'
step() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >>"$log"; }
run() { "$@" 2>>"$log"; rc=$?; step "$1 $2 -> $rc"; return $rc; }
step "update $new -> $app"
i=0
while kill -0 "$pid" 2>/dev/null; do
  i=$((i+1)); [ $i -gt 300 ] && { step "app $pid still running, gave up"; exit 1; }
  sleep 1
done
if [ -d "$new" ]; then
  if run mv "$app" "$app.old"; then
    if run mv "$new" "$app"; then rm -rf "$app.old"; else run mv "$app.old" "$app"; fi
  fi
else
  step "no new app at $new"
fi
rm -rf "$new"
xattr -dr com.apple.quarantine "$app" 2>/dev/null
if run open "$app"; then
  i=0
  until pgrep -f "$app/Contents/MacOS/" >/dev/null; do
    i=$((i+1)); [ $i -gt "$wait" ] && { step "not running after $wait s"; run open "$settings"; break; }
    sleep 1
  done
  if [ $i -le "$wait" ]; then step "running"; fi
else
  run open "$settings"
fi
"""


class UpdateError(Exception):
    """The setup could not be found, fetched or trusted; the message says which."""


class DownloadStopped(UpdateError):
    """The user cancelled the download."""


@dataclass(frozen=True)
class Setup:
    """The release asset to download: the Windows setup, the Linux tar.gz or
    the macOS .dmg."""
    name: str
    url: str
    size: int
    sha256: str


def can_install() -> bool:
    """Whether this copy can be replaced by its release's own download."""
    if config.build_flavor() != "player" or not update_check.available():
        return False
    if sys.platform == "win32":
        return (config.INSTALL_DIR / "unins000.exe").is_file()
    if sys.platform.startswith("linux"):
        return _linux_can_replace(config.INSTALL_DIR)
    if sys.platform == "darwin":
        bundle = _mac_bundle(config.INSTALL_DIR)
        return bundle is not None and _mac_can_replace(bundle)
    return False


def _mac_bundle(install_dir: Path) -> Path | None:
    """The .app this program runs from: its Contents/MacOS is `install_dir`."""
    contents = install_dir.parent
    bundle = contents.parent
    if install_dir.name != "MacOS" or contents.name != "Contents" or bundle.suffix != ".app":
        return None
    return bundle


def _mac_can_replace(bundle: Path) -> bool:
    """An Apple silicon Mac, the .app in a folder this user may write to: a
    standard user's /Applications, a read-only .dmg and a translocated copy
    keep the link."""
    return (platform.machine().lower() == MAC_ARCH
            and os.access(bundle.parent, os.W_OK)
            and os.access(bundle, os.W_OK)
            and Path(SHELL).is_file()
            and Path(HDIUTIL).is_file())


def _linux_can_replace(app: Path) -> bool:
    """An unpacked tar.gz of a known machine type, in a folder this user may
    write to: one under /opt or /usr belongs to root and keeps the link."""
    return (_linux_arch() is not None
            and (app / LINUX_APP).is_file()
            and (app / "_internal").is_dir()
            and os.access(app, os.W_OK)
            and os.access(app / "_internal", os.W_OK)
            and Path(SHELL).is_file())


def _linux_arch() -> str | None:
    return LINUX_ARCHES.get(platform.machine().lower())


def _asset_re(version: str) -> re.Pattern:
    """The name of this system's download in release `version`."""
    if sys.platform.startswith("linux"):
        return re.compile(rf"DanceSport-Player-{re.escape(version)}"
                          rf"-linux-{_linux_arch()}-[0-9a-f]+\.tar\.gz")
    if sys.platform == "darwin":
        return re.compile(rf"DanceSport-Player-{re.escape(version)}-macos-[0-9a-f]+\.dmg")
    return re.compile(rf"DanceSport-Player-{re.escape(version)}"
                      r"-windows-setup-[0-9a-f]+\.exe")


def setup_of(release: dict, version: str) -> Setup | None:
    """This system's download among a release's assets, when GitHub lists it
    with a download address of this repository, a size and a SHA-256."""
    name_re = _asset_re(version)
    for asset in release.get("assets") or []:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name") or "")
        url = str(asset.get("browser_download_url") or "")
        digest = DIGEST_RE.fullmatch(str(asset.get("digest") or ""))
        size = asset.get("size")
        if (name_re.fullmatch(name) and url == DOWNLOAD_PREFIX + f"v{version}/{name}"
                and digest and isinstance(size, int) and 0 < size <= MAX_SETUP_BYTES):
            return Setup(name, url, size, digest.group(1))
    return None


def find_setup(version: str) -> Setup:
    """Ask GitHub for release `version` and pick this system's download."""
    request = urllib.request.Request(TAG_API % version, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "DanceSportPlayer",
    })
    try:
        with urllib.request.urlopen(request, timeout=update_check.TIMEOUT_SECS,  # nosec B310: fixed https URL
                                    context=tls_context()) as resp:
            release = json.loads(resp.read(update_check.MAX_BYTES))
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise UpdateError(f"GitHub could not be asked: {exc}") from exc
    setup = setup_of(release, version) if isinstance(release, dict) else None
    if setup is None:
        raise UpdateError(f"Release {version} has no download for this system "
                          "with a checksum.")
    return setup


def download(setup: Setup, folder: Path, on_progress, stop: threading.Event) -> Path:
    """Fetch `setup` into `folder` and check it. `on_progress(done, total)`
    hears every chunk; `stop` set ends the download. A file that is not the
    one GitHub listed is deleted, never handed back."""
    target = folder / setup.name
    try:
        _fetch(setup, target, on_progress, stop)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    log.info("🔔 Update downloaded\n"
             "file: %s\n"
             "bytes: %s", target, setup.size)
    return target


def _fetch(setup: Setup, target: Path, on_progress, stop: threading.Event) -> None:
    request = urllib.request.Request(setup.url, headers={"User-Agent": "DanceSportPlayer"})
    digest = hashlib.sha256()
    done = 0
    try:
        with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT_SECS,  # nosec B310: checked github.com URL
                                    context=tls_context()) as resp, target.open("wb") as out:
            if not str(resp.geturl()).startswith("https://"):
                raise UpdateError("The download left https.")
            while chunk := resp.read(CHUNK_BYTES):
                if stop.is_set():
                    raise DownloadStopped("Download cancelled.")
                done += len(chunk)
                if done > setup.size:
                    raise UpdateError("The download is larger than GitHub said.")
                digest.update(chunk)
                out.write(chunk)
                on_progress(done, setup.size)
    except (OSError, http.client.HTTPException) as exc:
        raise UpdateError(f"The download failed: {exc}") from exc
    if done != setup.size:
        raise UpdateError("The download ended early.")
    if digest.hexdigest() != setup.sha256:
        raise UpdateError("The download does not match its checksum.")


def unpack(download: Path, on_progress, stop: threading.Event) -> Path:
    """What install_command takes: a Windows setup as it is, a macOS .dmg's
    app copied beside the installed one (_mac_prepare, which reports to
    `on_progress` and heeds `stop`), a Linux tar.gz
    unpacked beside it into its one DanceSport-Player folder (the tar.gz is
    then deleted). A tar.gz with anything outside that folder is refused, and
    the "data" filter keeps links out of it that point elsewhere."""
    if download.suffix == ".dmg":
        return _mac_prepare(download, on_progress, stop)
    if not download.name.endswith(".tar.gz"):
        return download
    try:
        with tarfile.open(download, "r:gz") as tar:
            names = tar.getnames()
            if not names or any(n.split("/")[0] != LINUX_APP for n in names):
                raise UpdateError("The download is not a DanceSport Player folder.")
            tar.extractall(download.parent, filter="data")
    except (OSError, tarfile.TarError) as exc:
        raise UpdateError(f"The download could not be unpacked: {exc}") from exc
    download.unlink(missing_ok=True)
    new_app = download.parent / LINUX_APP
    if not (new_app / LINUX_APP).is_file() or not (new_app / "_internal").is_dir():
        raise UpdateError("The download holds no DanceSport Player program.")
    return new_app


def _mac_prepare(dmg: Path, on_progress, stop: threading.Event) -> Path:
    """Copy the .app out of `dmg` beside the installed one, as MAC_NEW, while
    this app still runs; → that copy. `on_progress(done, total)` hears the
    bytes copied against the mounted original. The .dmg is deleted after.
    The copy cannot be cut short: `stop` set meanwhile discards it once done."""
    bundle = _mac_bundle(config.INSTALL_DIR)
    if bundle is None:      # can_install() offers no update outside a .app
        raise UpdateError("This copy does not run from a DanceSport Player .app.")
    new = bundle.with_name(MAC_NEW)
    shutil.rmtree(new, ignore_errors=True)     # left by an earlier try
    mount = Path(tempfile.mkdtemp(prefix="dancesport-dmg-"))
    try:
        code, errors = _copy_with_progress(
            [SHELL, "-c", MAC_PREPARE_SCRIPT, "sh", mount.as_posix(), dmg.as_posix(),
             new.as_posix()], mount / MAC_APP, new, on_progress)
    finally:
        with contextlib.suppress(OSError):
            mount.rmdir()
    if code or stop.is_set():
        shutil.rmtree(new, ignore_errors=True)
        if stop.is_set():
            raise DownloadStopped("Install cancelled.")
        log.warning("🔔 Update not prepared\n"
                    "exit code: %s\n"
                    "errors: %s", code, errors.strip())
        raise UpdateError(MAC_PREPARE_ERRORS.get(
            code, "The new version could not be copied next to this one."))
    dmg.unlink(missing_ok=True)
    with contextlib.suppress(OSError):
        dmg.parent.rmdir()
    log.info("🔔 Update prepared\n"
             "app: %s", new)
    return new


def _copy_with_progress(command: list[str], source: Path, target: Path,
                        on_progress) -> tuple[int, str]:
    """Run `command`, which copies `source` to `target`, and report
    on_progress(bytes in target, bytes in source) until it ends; → its exit
    code and what it wrote to stderr."""
    process = subprocess.Popen(command, stdout=subprocess.DEVNULL,  # nosec B603: our own script
                               stderr=subprocess.PIPE, text=True)
    total = 0
    while True:
        try:
            _, errors = process.communicate(timeout=PREPARE_POLL_SECS)
            return process.returncode, errors or ""
        except subprocess.TimeoutExpired:
            if not total and source.is_dir():
                total = _tree_bytes(source)
            if total:
                on_progress(min(_tree_bytes(target), total), total)


def _tree_bytes(folder: Path) -> int:
    """The size of every file under `folder`, links not followed."""
    size = 0
    for root, _dirs, files in os.walk(folder):
        for name in files:
            with contextlib.suppress(OSError):
                size += os.lstat(os.path.join(root, name)).st_size
    return size


def discard(prepared: Path) -> None:
    """Delete what `unpack` gave, when the install is declined: the new .app
    beside the installed one, else the download's own temp folder."""
    shutil.rmtree(prepared if prepared.name == MAC_NEW else prepared.parent,
                  ignore_errors=True)


def _registered_mode() -> str | None:
    """The setup switch for the way this Windows copy was installed: Inno
    Setup lists an all-users install under HKLM and a per-user one under HKCU,
    and finds an earlier copy only in the same mode. None without an entry for
    this folder."""
    try:
        import winreg
    except ImportError:         # not Windows
        return None
    own = os.path.normcase(os.path.normpath(config.INSTALL_DIR))
    for hive, mode in ((winreg.HKEY_LOCAL_MACHINE, "/ALLUSERS"),
                       (winreg.HKEY_CURRENT_USER, "/CURRENTUSER")):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(hive, UNINSTALL_KEY, 0, winreg.KEY_READ | view) as key:
                    folder = winreg.QueryValueEx(key, "InstallLocation")[0]
            except OSError:
                continue
            if folder and os.path.normcase(os.path.normpath(folder)) == own:
                return mode
    return None


def install_command(setup_file: Path) -> tuple[str, list[str]]:
    """(program, arguments) that installs `setup_file` (what `unpack` gave)
    over this copy. The new macOS .app is swapped in by MAC_SCRIPT once this
    process has ended, an unpacked Linux folder copied in by LINUX_SCRIPT. A
    Windows copy is updated in its own folder, for all users (Windows asks for
    admin rights) or for this user only, as it was installed; without an entry
    in the registry a copy under Program Files counts as one for all users."""
    if setup_file.name == MAC_NEW:
        return SHELL, ["-c", MAC_SCRIPT, "sh", str(os.getpid()), str(setup_file),
                       str(_mac_bundle(config.INSTALL_DIR)), str(MAC_LAUNCH_WAIT_SECS),
                       str(config.APP_DIR / MAC_LOG)]
    if setup_file.is_dir():
        return SHELL, ["-c", LINUX_SCRIPT, "sh", str(os.getpid()),
                           str(setup_file), str(config.INSTALL_DIR)]
    program_files = [Path(p) for p in (os.environ.get("ProgramW6432"),
                                       os.environ.get("ProgramFiles")) if p]
    for_all = any(config.INSTALL_DIR.is_relative_to(p) for p in program_files)
    mode = _registered_mode() or ("/ALLUSERS" if for_all else "/CURRENTUSER")
    return str(setup_file), [*SETUP_ARGS, mode, f"/DIR={config.INSTALL_DIR}"]
