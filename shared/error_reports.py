"""🐞 Error reports: uncaught exceptions to GlitchTip, if the user said yes.

Opt-in. Nothing is sent unless ⚙ Settings → "Send error reports" is on, and
that checkbox only exists in a build that knows where to send them. The
address (the DSN) is not in the source — the repository is public and anyone
could post to it — but put in by the build: dancesport.spec writes the
DANCEPLAYLIST_ERROR_DSN variable (a GitHub secret in CI) into the bundle as
error_report_dsn.txt. A source run takes the same variable from the
environment or from the repo's git-ignored .env.

What goes out: the exception with its stack, the log lines before it as
breadcrumbs, the OS, the Python, the build flavor and the version (the
release tag the build came from, planner.version). Not the values of local
variables and not the computer's name, and the user's home folder is cut out
of every string, so a path reads ~\\Music\\…, not C:\\Users\\<name>\\Music\\….
The music and backup folders from ⚙ Settings go the same way (<music>\\…), and
so does the public address a phone or guest came from (<ip>). Song titles in the
breadcrumbs stay. A native crash (crash.log) is not sent:
it never reaches Python.
"""
import ipaddress
import logging
import os
import platform
import re
import sys
from pathlib import Path
from typing import Any

from planner import config
from planner.version import app_version

log = logging.getLogger("dancesport.errors")

DSN_ENV = "DANCEPLAYLIST_ERROR_DSN"
DSN_FILE = "error_report_dsn.txt"
# The repo's .env (git-ignored) for a source run: DANCEPLAYLIST_ERROR_DSN=...
ENV_FILE = Path(__file__).resolve().parents[1] / ".env"

active = False


def envFileValue(path: Path, key: str) -> str:
    """KEY=value from a .env file, or "" when the file or the key is missing."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    for line in lines:
        name, sep, value = line.partition("=")
        if sep and name.strip() == key:
            return value.strip().strip("\"'")
    return ""


def dsn() -> str:
    """Where reports go, or "" when this run has no address: the variable
    first, then the repo's .env in a source run, or the file the spec bundled
    in a build."""
    value = os.environ.get(DSN_ENV, "").strip()
    if value:
        return value
    if not getattr(sys, "frozen", False):
        return envFileValue(ENV_FILE, DSN_ENV)
    for folder in (Path(getattr(sys, "_MEIPASS", config.INSTALL_DIR)),
                   config.INSTALL_DIR):
        try:
            return (folder / DSN_FILE).read_text(encoding="utf-8").strip()
        except OSError:
            continue
    return ""


def available() -> bool:  # slop-mop noqa: ambiguity-mine - an optional feature's own can-this-run check
    """Whether this run could send reports at all — the settings offer the
    switch only then."""
    if not dsn():
        return False
    try:
        import sentry_sdk  # noqa: F401
    except ImportError:
        return False
    return True


def _path_pattern(folder: str) -> re.Pattern | None:
    parts = [p for p in re.split(r"[\\/]+", folder.strip().rstrip("\\/")) if p]
    if len(parts) == 1 and folder.strip().startswith(("/", "\\")):
        # A folder right under the root (/Hochzeit on macOS) is one part: cut
        # only where a path starts with it, not every word that spells it (F5).
        return re.compile(r"(?<![\w.~-])[\\/]+" + re.escape(parts[0]) + r"(?![\w.-])",
                          re.IGNORECASE)
    if len(parts) < 2:
        return None   # "" or a bare drive: cutting it would cut every path
    # A folder from the root (/home/x) takes its slash along where a path
    # starts with it: "~/a.m3u", not "/~/a.m3u". Inside a longer path
    # (/mnt/home/x) the slash stays and only the folder goes.
    lead = (r"(?:(?<![\w.~-])[\\/]+)?" if folder.strip().startswith(("/", "\\"))
            else "")
    # Any separator between the parts: C:\Users\x, c:/users/x, and the
    # doubled backslashes of a repr'd path.
    return re.compile(lead + r"[\\/]+".join(re.escape(p) for p in parts),
                      re.IGNORECASE)


# ⚙ The folders the music is in, from the settings (`apply_settings`). A
# library on another drive is named after the people it is for as often as
# not: "D:\Hochzeit Familie Beispiel".
FOLDER_KEYS = ("library_dir", "global_dir", "reference_path", "save_dir",
                "playlist_dir", "backup_dir")
folders: list[str] = []

# An address a phone or a guest came from. Only a public one is cut: a LAN or
# loopback address names no one and is what a connection error is about.
ADDRESS = re.compile(r"(?<![\w.:])(?:\d{1,3}(?:\.\d{1,3}){3}(?![\w.])"
                      r"|[0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7}(?![\w.:]))")


def _remember_folders(settings: dict) -> None:
    found = [str((settings or {}).get(k) or "") for k in FOLDER_KEYS]
    found += [str(p) for p in (settings or {}).get("remap_paths") or []]
    # Longest first: a library inside the whole-repo folder is cut whole.
    folders[:] = sorted({f for f in found if f.strip()}, key=len, reverse=True)


def _computer_pattern() -> re.Pattern | None:
    """The computer's name as a word of its own, without a ".local" behind it."""
    name = platform.node().split(".")[0]
    return re.compile(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])",
                      re.IGNORECASE) if name else None


def _mask_address(m: re.Match) -> str:
    try:
        return "<ip>" if ipaddress.ip_address(m.group()).is_global else m.group()
    except ValueError:
        return m.group()


def scrub(event: dict) -> dict:
    """The event without the music and backup folders (→ "<music>"), the home
    folder (→ "~"), a client's public address (→ "<ip>") and the computer's
    name (→ "<pc>")."""
    cuts = [(p, "<music>") for p in map(_path_pattern, folders) if p]
    home = _path_pattern(str(Path.home()))
    cuts += [(home, "~")] if home else []
    computer = _computer_pattern()     # last: a folder's own name may hold it
    cuts += [(computer, "<pc>")] if computer else []

    def walk(value) -> Any:
        if isinstance(value, str):
            for pattern, token in cuts:
                value = pattern.sub(token, value)
            return ADDRESS.sub(_mask_address, value)
        if isinstance(value, dict):
            return {k: walk(v) for k, v in value.items()}
        if isinstance(value, list):
            return [walk(v) for v in value]
        if isinstance(value, tuple):
            return tuple(walk(v) for v in value)
        return value

    # The installed packages carry only versions, and a four-part one
    # (6.12.1.140) reads exactly like a public address.
    out = walk({k: v for k, v in event.items() if k != "modules"})
    if "modules" in event:
        out["modules"] = event["modules"]
    out.pop("server_name", None)
    return out


def _before_send(event: Any, _hint: Any) -> Any:
    # Any: sentry hands in its Event TypedDict, scrub works on plain dicts.
    return scrub(event)


def _before_breadcrumb(crumb, _hint):
    return scrub(crumb)


def _systemTrustTransport():
    """sentry's HTTP transport, trusting the system's certificates as well as
    certifi's. A virus scanner that inspects HTTPS (Norton, on Marcel's PC)
    presents its own certificate, which Windows trusts and certifi does not —
    with certifi alone every report failed the handshake, silently."""
    import ssl

    from sentry_sdk.transport import HttpTransport

    class SystemTrustTransport(HttpTransport):
        def _get_pool_options(self):
            options = super()._get_pool_options()
            # The system store; urllib3 loads options["ca_certs"] (certifi)
            # into the same context on top.
            options["ssl_context"] = ssl.create_default_context()
            return options

    return SystemTrustTransport


def apply_settings(settings: dict) -> bool:  # slop-mop noqa: ambiguity-mine - the settings hook each settings-driven module has
    """Start or stop sending, as the settings say. Returns whether reports
    are on now. Called at start-up and whenever ⚙ Settings is saved."""
    global active
    _remember_folders(settings)
    wanted = bool((settings or {}).get("error_reports")) and available()
    if wanted == active:
        return active
    try:
        import sentry_sdk
        from sentry_sdk.integrations.logging import LoggingIntegration
    except ImportError as exc:
        log.warning("🐞 Error reports unavailable: %s", exc)
        return False
    if wanted:
        sentry_sdk.init(
            dsn=dsn(),
            environment=config.build_flavor(),
            release=app_version(),
            # sentry-sdk 3 collects the user and the values of local variables
            # unless told not to.
            data_collection={"user_info": False, "stack_frame_variables": False},
            server_name="",
            auto_enabling_integrations=False,
            # Log lines become breadcrumbs only; the uncaught exception is
            # the report, not every handled error that was logged. level=None:
            # no Sentry logs, which skip before_send and so the scrub.
            integrations=[LoggingIntegration(level=None, event_level=None,
                                             breadcrumb_level=logging.INFO)],
            before_send=_before_send,
            before_breadcrumb=_before_breadcrumb,
            transport=_systemTrustTransport(),
        )
        log.info("🐞 Error reports on")
    else:
        sentry_sdk.get_client().close()
        log.info("🐞 Error reports off")
    active = wanted
    return active
