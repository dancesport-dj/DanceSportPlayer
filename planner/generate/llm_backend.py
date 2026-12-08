"""The `claude` CLI as a backend: finding it, its logins, running it and
stopping it; and how a failed call is told apart (a transient hiccup, a rate
limit) from one that will not get better.

Split off planner.generate.llm, which asks this backend and OpenRouter in turn.
"""
import logging
import os
import re
import shutil
import ssl
import subprocess
import tempfile
import time

log = logging.getLogger("dancesport.llm")


# The claude CLI's alias for the latest Opus, so a new one is taken without a
# code change (Marcel: "use latest opus model not a specific one").
# Overridable via the gui_settings.json key 'ai_model'.
CLAUDE_MODEL = "opus"


# What `--model` may be handed: the setting (and a venue pack) is free text, and
# behind a Windows `claude.cmd` shim cmd.exe reads `&` or `>` in it as syntax.
MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/\[\]-]{0,99}")


# ── Backend 1: the claude CLI ────────────────────────────────────────────────
# Where the installers put it when PATH does not carry it — a GUI started from
# the Explorer inherits a much smaller PATH than the user's own terminal.
CLAUDE_BIN_FALLBACKS = (
    "~/.local/bin/claude.exe",     # native installer, Windows
    "~/.local/bin/claude",         # native installer, macOS / Linux
    "~/AppData/Roaming/npm/claude.cmd",
    "~/.claude/local/claude",      # `claude migrate-installer` target
    "/usr/local/bin/claude",
)


def resolve_claude_bin() -> str | None:
    """Absolute path to the claude CLI, or None. CLAUDE_BIN wins over PATH."""
    override = os.environ.get("CLAUDE_BIN", "").strip()
    if override and os.path.isfile(override):
        return override
    found = shutil.which("claude")
    # Never one in the current folder: Windows' lookup tries that first.
    if found and os.path.realpath(os.path.dirname(found)) != os.path.realpath(os.getcwd()):
        return found
    for candidate in CLAUDE_BIN_FALLBACKS:
        path = os.path.expanduser(candidate)
        if os.path.isfile(path):
            return path
    return None


def claude_available() -> bool:
    return resolve_claude_bin() is not None


# What makes a directory a claude login rather than any other dotfolder.
CLAUDE_CONFIG_MARKERS = (".credentials.json", "settings.json", "projects")


def claude_config_dirs(home: str = "") -> list[str]:
    """Every `claude` login on this machine: ~/.claude and the profiles beside
    it (~/.claude-profil1, …), plain ~/.claude first.

    A shell that exports CLAUDE_CONFIG_DIR picks one of these; a GUI started
    from the desktop has no such variable and would silently take ~/.claude,
    which may well be the logged-out one."""
    home = home or os.path.expanduser("~")
    try:
        names = sorted(os.listdir(home))
    except OSError:
        return []
    found = []
    for name in names:
        if not name.startswith(".claude"):
            continue
        path = os.path.join(home, name)
        if not os.path.isdir(path):
            continue
        if any(os.path.exists(os.path.join(path, m))
               for m in CLAUDE_CONFIG_MARKERS):
            found.append(path)
    found.sort(key=lambda p: os.path.basename(p) != ".claude")
    return found


def default_claude_config_dir() -> str:
    """The login to offer when the user has not chosen one: whatever the
    environment already points at, else nothing (the CLI's own default)."""
    return os.environ.get("CLAUDE_CONFIG_DIR", "").strip()


class Cancelled(Exception):
    """The user stopped the run. Not a failure: no fallback, no retry, no sweep."""


def raise_if_cancelled(cancel) -> None:
    if cancel is not None and cancel.is_set():
        raise Cancelled()


WINDOWS = os.name == "nt"


# How long a killed CLI may take to let go of its pipes before we stop waiting.
DRAIN_SECS = 5


def _kill_cli(proc) -> None:
    """Kill the CLI and whatever it started, then drain its pipes without hanging.

    On Windows the npm install is claude.cmd: proc is cmd.exe, and killing it
    alone leaves node running with the pipes open, so communicate() would wait
    for node forever. taskkill /T takes the whole tree."""
    if WINDOWS:
        try:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                           capture_output=True, timeout=DRAIN_SECS,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError) as e:
            log.warning("⚠️ taskkill of the claude CLI failed\n"
                        "error: %s", e)
    proc.kill()
    try:
        proc.communicate(timeout=DRAIN_SECS)
    except subprocess.TimeoutExpired:
        # Closing the pipes now would block on the reader threads still in
        # read(); they are daemon threads, so they are left to end with the child.
        log.warning("⚠️ the killed claude CLI still holds its pipes\n"
                    "waited: %ss", DRAIN_SECS)


def call_claude_cli(prompt: str, model: str = CLAUDE_MODEL,
                    timeout: int = 600, config_dir: str = "",
                    cancel=None) -> str:
    """Run `claude -p` with the prompt on stdin and return its answer.

    `config_dir` pins CLAUDE_CONFIG_DIR — which login the CLI uses. Without it
    the CLI falls back to ~/.claude, which is a *different* profile than the one
    a shell with CLAUDE_CONFIG_DIR exported would use, and can be logged out.

    `cancel` (a threading.Event) set while the CLI thinks kills it within a
    second and raises Cancelled.
    """
    if not MODEL_NAME.fullmatch(model or ""):
        raise ValueError(f"not a model name for the claude CLI: {str(model)[:60]!r}")
    binary = resolve_claude_bin()
    if not binary:
        raise RuntimeError(
            "claude CLI not found — not on PATH and not at any of "
            + ", ".join(CLAUDE_BIN_FALLBACKS)
            + ".\nSet the CLAUDE_BIN environment variable to its full path.")

    # CLAUDECODE must go or a nested invocation refuses to start.
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    if config_dir:
        env["CLAUDE_CONFIG_DIR"] = config_dir
    # The temp folder sits under the user's home, so the CLI walks up to the
    # login's own CLAUDE.md and sends it along with every pick. This switch drops
    # only those files; --bare would also drop the OAuth login, and
    # --setting-sources "" the profile's settings.json (env routing, apiKeyHelper).
    env["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] = "1"

    log.info("🤖 asking claude -p\n"
             "model: %s\n"
             "prompt: %d chars\n"
             "timeout: %ds", model, len(prompt), timeout)
    # The prompt carries library text someone else wrote (titles, ID3 comment
    # markers). The answer is plain text, so the CLI gets no tools, none of the
    # login's MCP servers, no transcript of it kept, and an empty folder to sit
    # in instead of the app's.
    cmd = [binary, "-p", "--output-format", "text", "--model", model,
           "--tools", "", "--strict-mcp-config",
           "--mcp-config", '{"mcpServers": {}}', "--no-session-persistence"]
    # A node the CLI left behind may still hold a file in there: the answer
    # is in by then, and a temp folder left over must not fail the run.
    with tempfile.TemporaryDirectory(prefix="dp_claude_", ignore_cleanup_errors=True) as cwd:
        proc = subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding="utf-8",
            errors="replace", env=env, cwd=cwd,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        # Waited on a second at a time so a stop gets through; the input goes
        # with the first wait only (communicate refuses it on a later one).
        deadline = time.monotonic() + timeout
        pending = prompt
        while True:
            try:
                stdout, stderr = proc.communicate(pending, timeout=1)
                break
            except subprocess.TimeoutExpired:
                pending = None
                stopped = cancel is not None and cancel.is_set()
                if stopped or time.monotonic() >= deadline:
                    _kill_cli(proc)
                    if stopped:
                        raise Cancelled() from None
                    raise subprocess.TimeoutExpired(cmd, timeout) from None
    if proc.returncode != 0:
        # The CLI explains itself on stdout, not stderr — a bad model, an expired
        # login and a hit usage limit all exit 1 with stderr empty.
        detail = ((stdout or "").strip() or (stderr or "").strip()
                  or "no output on either stream")
        raise RuntimeError(f"claude -p exited {proc.returncode}: {detail[:400]}")
    return stdout


TRANSIENT_RE = re.compile(
    r"""(?: http\s*(?:429|5\d\d)            # 'HTTP 529: overloaded'
        | overload
        | rate[\s_-]?limit
        | too\s+many\s+requests
        | temporarily\s+unavailable
        | (?:internal\s+)?server\s+error
        | bad\s+gateway | service\s+unavailable
        | connection\s+(?:reset|refused|aborted|error)
        | remote\s+end\s+closed | broken\s+pipe
        )""", re.IGNORECASE | re.VERBOSE)


LOCAL_OS_ERRORS = (ssl.SSLCertVerificationError, FileNotFoundError, PermissionError)


def is_transient(exc: BaseException) -> bool:
    """True for a failure that is the host having a moment, not the request
    being wrong.

    A 429/5xx, an overload, a dropped socket: the same prompt may well go
    through a minute later. A bad key, a missing CLI, a hit usage limit or a
    malformed answer will fail exactly the same way, so those are NOT transient
    and must reach the fallback backend at once.

    Neither is a timeout: the host already had its whole timeout, and asking
    again three times over two backends and two turns kept a hung run going
    for hours. A 504 still is — that is the gateway answering.
    """
    reason = getattr(exc, "reason", None)            # URLError wraps the socket's
    if isinstance(exc, (subprocess.TimeoutExpired, TimeoutError)) \
            or isinstance(reason, TimeoutError):
        return False
    # A certificate this machine cannot verify, a CLI path that is gone, a
    # denied file: OSErrors too, but the next try fails the same way.
    if isinstance(exc, LOCAL_OS_ERRORS) or isinstance(reason, LOCAL_OS_ERRORS):
        return False
    if isinstance(exc, OSError):
        # URLError, ConnectionReset, socket timeout — all OSError underneath.
        return True
    return bool(TRANSIENT_RE.search(str(exc)))


# A limit that waiting lifts: the subscription's usage limit ('Claude AI usage
# limit reached|<epoch>', "You've hit your limit · resets 3pm") or an API's 429.
RATE_LIMIT_RE = re.compile(
    r"usage\s+limit|hit\s+your\s+(?:\w+\s+)?limit|limit\s+reached"
    r"|rate[\s_-]?limit|too\s+many\s+requests|\b429\b", re.IGNORECASE)


RESET_EPOCH_RE = re.compile(r"limit reached\|(\d{10})\b", re.IGNORECASE)


def is_rate_limited(exc: BaseException) -> bool:
    """True when asking again later — not now — would go through."""
    return bool(RATE_LIMIT_RE.search(str(exc)))


def rate_limit_reset(text: str) -> float | None:
    """When the limit lifts (epoch seconds), if the message says so."""
    m = RESET_EPOCH_RE.search(text or "")
    return float(m.group(1)) if m else None
