"""The `claude` CLI as a backend: finding it, its logins, running it and
stopping it; and how a failed call is told apart (a transient hiccup, a rate
limit) from one that will not get better.

Split off planner.generate.llm, which asks this backend and OpenRouter in turn.
"""
import logging
import os
import re
import shlex
import shutil
import ssl
import subprocess
import tempfile
import time
from collections.abc import Sequence
from pathlib import Path

from planner.music.paths import is_foreign_network
from planner.path_lookup import which_outside_cwd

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
    # Never one in the current folder (Windows' lookup tries that first), and
    # one there must not hide the real one further down PATH.
    found = which_outside_cwd("claude")
    if found:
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


def _taskkill() -> str:
    """Windows' own taskkill by its full path: a bare name is looked up in the
    current folder first."""
    return os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")


def _kill_cli(proc) -> None:
    """Kill the CLI and whatever it started, then drain its pipes without hanging.

    On Windows the npm install is claude.cmd: proc is cmd.exe, and killing it
    alone leaves node running with the pipes open, so communicate() would wait
    for node forever. taskkill /T takes the whole tree."""
    if WINDOWS:
        try:
            subprocess.run([_taskkill(), "/T", "/F", "/PID", str(proc.pid)],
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
    check_cli_model("claude", model)
    binary = resolve_claude_bin()
    if not binary:
        raise RuntimeError(
            "claude CLI not found — not on PATH and not at any of "
            + ", ".join(CLAUDE_BIN_FALLBACKS)
            + ".\nSet the CLAUDE_BIN environment variable to its full path.")

    env = _claude_env(config_dir)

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
    return _run_cli(cmd, prompt, label="claude -p", env=env,
                    timeout=timeout, cancel=cancel)


def _claude_env(config_dir: str) -> dict:
    # CLAUDECODE must go or a nested invocation refuses to start.
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    if config_dir:
        env["CLAUDE_CONFIG_DIR"] = config_dir
    # The temp folder sits under the user's home, so the CLI walks up to the
    # login's own CLAUDE.md and sends it along with every pick. This switch drops
    # only those files; --bare would also drop the OAuth login, and
    # --setting-sources "" the profile's settings.json (env routing, apiKeyHelper).
    env["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] = "1"
    return env


# ── claude on a picture: the presenter's ✨ colours and 🖼 landscape ──────────
# The picture goes into a temp folder of its own as flyer<ext>; a painted one
# comes back as out.png in the same folder.
PICTURE_STEM = "flyer"
PICTURE_OUT = "out.png"
JPEG_SUFFIXES = (".jpg", ".jpeg", ".jfif", ".jpe")
# Reading the picture is all the colours need. Painting needs a script: the
# file tools are held to the folder by the allow rules, but a script run by
# Python can reach whatever the user can (spec 040).
LOOK_TOOLS = ("Read",)
LOOK_RULES = ("Read(./**)",)
PAINT_TOOLS = ("Read", "Write", "Edit", "Bash")
PAINT_RULES = ("Read(./**)", "Edit(./**)", "Write(./**)", "Bash(python *)", "Bash(py *)")


def call_claude_on_picture(prompt: str, picture: str, *, paint: bool = False,
                           model: str = CLAUDE_MODEL, timeout: int = 600,
                           config_dir: str = "", cancel=None) -> tuple[str, bytes | None]:
    """Run `claude -p` in a temp folder holding only a copy of `picture`.

    Returns (what it said, the bytes of the out.png it painted or None). With
    `paint` it may run Python scripts there; without, it may only read. Every
    other tool call is refused without a prompt. A painted out.png counts even
    when the CLI fails after writing it (a host that runs out of credit on the
    closing sentence)."""
    check_cli_model("claude", model)
    binary = resolve_claude_bin()
    if not binary:
        raise RuntimeError("claude CLI not found — not on PATH. Set the CLAUDE_BIN "
                           "environment variable to its full path.")
    tools, rules = (PAINT_TOOLS, PAINT_RULES) if paint else (LOOK_TOOLS, LOOK_RULES)
    cmd = [binary, "-p", "--output-format", "text", "--model", model,
           "--tools", ",".join(tools), "--allowedTools", *rules,
           "--permission-mode", "dontAsk", "--permission-prompts", "none",
           "--strict-mcp-config", "--mcp-config", '{"mcpServers": {}}',
           "--no-session-persistence"]
    log.info("🤖 asking claude -p about a picture\n"
             "model: %s\n"
             "tools: %s\n"
             "timeout: %ds", model, ",".join(tools), timeout)
    return _on_picture_copy(picture, paint, "claude -p", lambda folder, _name: _run_cli(
        cmd, prompt, label="claude -p", env=_claude_env(config_dir),
        timeout=timeout, cancel=cancel, cwd=folder))


def _on_picture_copy(picture: str, paint: bool, label: str, run) -> tuple[str, bytes | None]:
    """Call `run(folder, name)` in a temp folder holding only a copy of
    `picture` as `name`. Returns (what it said, the out.png it painted or
    None); a painted out.png counts even when the run failed after it."""
    with tempfile.TemporaryDirectory(prefix="dp_pic_", ignore_cleanup_errors=True) as folder:
        name = picture_file_name(picture)
        shutil.copyfile(picture, os.path.join(folder, name))
        out = os.path.join(folder, PICTURE_OUT)
        try:
            said = run(folder, name)
        except RuntimeError as exc:
            if not (paint and os.path.isfile(out)):
                raise
            log.warning("⚠️ %s failed after painting the picture, keeping it\n"
                        "error: %s", label, exc)
            said = ""
        painted = None
        if paint and os.path.isfile(out):
            with open(out, "rb") as fh:
                painted = fh.read()
    return said, painted


def call_cli_on_picture(cli: str, prompt: str, picture: str, *, paint: bool = False,
                        model: str = "", timeout: int = 600, config_dir: str = "",
                        cancel=None, **extra) -> tuple[str, bytes | None]:
    """The chosen CLI on a copy of `picture`, in a folder of its own; the
    prompt names the file. claude gets its tools by rule; codex sees the
    picture and may write only in the folder when painting; opencode sees
    it with every tool off, so it cannot paint; an own command decides its
    tools itself. Returns as call_claude_on_picture."""
    if cli == "claude":
        return call_claude_on_picture(prompt, picture, paint=paint, model=model,
                                      timeout=timeout, config_dir=config_dir, cancel=cancel)
    if cli == "opencode" and paint:
        raise RuntimeError("opencode runs with every tool off here, so it cannot "
                           "edit the picture")
    runner = {"codex": call_codex_cli, "opencode": call_opencode_cli, "own": call_own_cli}[cli]

    def run(folder: str, name: str) -> str:
        attach = {"codex": {"images": [name], "sandbox": "workspace-write" if paint else "read-only"},
                  "opencode": {"files": [name]}}.get(cli, {})
        return runner(prompt, model=model, timeout=timeout, cancel=cancel, cwd=folder,
                      **attach, **extra)

    return _on_picture_copy(picture, paint, CLI_LABELS[cli], run)


def picture_file_name(picture: str) -> str:
    """The name the copy of `picture` has in claude's folder. A JPEG is
    always .jpg: claude's Read takes a .jfif for text and never sees it."""
    suffix = Path(picture).suffix.lower()
    return PICTURE_STEM + (".jpg" if suffix in JPEG_SUFFIXES else suffix)


def _run_cli(cmd: list[str] | str, prompt: str, *, label: str, env: dict,
             timeout: int, cancel, cwd: str = "") -> str:
    """Run one CLI with the prompt on stdin, in an empty temp folder (or in
    `cwd`, a folder the caller made and cleans up), and return what it
    printed. A stop or the timeout kills it and its children; a non-zero exit
    raises with what it said."""
    if cwd:
        return _run_cli_in(cmd, prompt, label=label, env=env, timeout=timeout,
                           cancel=cancel, cwd=cwd)
    with tempfile.TemporaryDirectory(prefix="dp_cli_", ignore_cleanup_errors=True) as empty:
        return _run_cli_in(cmd, prompt, label=label, env=env, timeout=timeout,
                           cancel=cancel, cwd=empty)


def _run_cli_in(cmd: list[str] | str, prompt: str, *, label: str, env: dict,
                timeout: int, cancel, cwd: str) -> str:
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
                # The label, not the line: an own command may carry a key.
                raise subprocess.TimeoutExpired(label, timeout) from None
    if proc.returncode != 0:
        # The CLI explains itself on stdout, not stderr — a bad model, an expired
        # login and a hit usage limit all exit 1 with stderr empty.
        detail = ((stdout or "").strip() or (stderr or "").strip()
                  or "no output on either stream")
        raise RuntimeError(f"{label} exited {proc.returncode}: {detail[:400]}")
    return stdout


# ── Backend 1, other programs: codex, opencode and an own command ────────────
# ⚙ Settings → 🤖 AI names which CLI is tier 1; claude stays the default.
CLI_NAMES = ("claude", "codex", "opencode", "own")
CLI_LABELS = {"claude": "claude -p", "codex": "codex exec", "opencode": "opencode run",
              "own": "own command"}

# How an own command is started: as a program, or by a shell that reads the
# line. cmd and PowerShell exist on Windows only.
OWN_SHELLS = ("program", "powershell", "cmd", "bash") if os.name == "nt" else ("program", "bash")
# Git Bash, not the WSL launcher that System32 also calls bash.exe.
GIT_BASH = ("~/AppData/Local/Programs/Git/bin/bash.exe", "C:/Program Files/Git/bin/bash.exe",
            "C:/Program Files (x86)/Git/bin/bash.exe")

# Each CLI's model names, as strict as MODEL_NAME and for the same reason
# (a Windows .cmd shim hands the argument to cmd.exe). Empty = the CLI's own.
CODEX_MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,99}")
# opencode wants provider/model, optionally #variant.
OPENCODE_MODEL_NAME = re.compile(
    r"(?=.{3,120}$)[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._:/-]*(?:#[A-Za-z0-9._-]+)?")
CLI_MODEL_NAMES = {"claude": MODEL_NAME, "codex": CODEX_MODEL_NAME,
                   "opencode": OPENCODE_MODEL_NAME}

CLI_BIN_FALLBACKS = {
    "codex": ("~/AppData/Roaming/npm/codex.cmd", "/usr/local/bin/codex",
              "/opt/homebrew/bin/codex"),
    "opencode": ("~/.opencode/bin/opencode.exe", "~/.opencode/bin/opencode",
                 "~/AppData/Roaming/npm/opencode.cmd", "/usr/local/bin/opencode",
                 "/opt/homebrew/bin/opencode"),
}

# opencode has no switch that turns its tools off; an inline config that
# denies every permission does (catch-all rule "*": "deny").
OPENCODE_NO_TOOLS = '{"permission": "deny"}'

ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def resolve_cli_bin(name: str) -> str | None:
    """Absolute path to codex or opencode, or None. CODEX_BIN / OPENCODE_BIN
    win over PATH; one in the current folder never counts."""
    if name == "claude":
        return resolve_claude_bin()
    override = os.environ.get(f"{name.upper()}_BIN", "").strip()
    if override and os.path.isfile(override):
        return override
    found = which_outside_cwd(name)
    if found:
        return found
    for candidate in CLI_BIN_FALLBACKS.get(name, ()):
        path = os.path.expanduser(candidate)
        if os.path.isfile(path):
            return path
    return None


def check_cli_model(name: str, model: str) -> None:
    """Raise ValueError for a model name the CLI must not be handed. Empty is
    fine for codex and opencode: each then takes its own default. An own
    command has no model: its line says what it needs."""
    if name == "own" or (not model and name != "claude"):
        return
    if not CLI_MODEL_NAMES[name].fullmatch(model or ""):
        raise ValueError(f"not a model name for the {name} CLI: {str(model)[:60]!r}")


def _cli_binary(name: str) -> str:
    binary = resolve_cli_bin(name)
    if not binary:
        raise RuntimeError(
            f"{name} CLI not found — not on PATH. Set the {name.upper()}_BIN "
            "environment variable to its full path.")
    return binary


def call_codex_cli(prompt: str, model: str = "", timeout: int = 600,
                   cancel=None, cwd: str = "", images: Sequence[str] = (),
                   sandbox: str = "read-only", **_ignored) -> str:
    """Run `codex exec` with the prompt on stdin and return its last message.

    Read-only sandbox (workspace-write: only `cwd` may change), no session
    kept, outside any git repository; `images` go along with the prompt.
    The answer comes from the file -o writes, so its progress lines stay out."""
    check_cli_model("codex", model)
    binary = _cli_binary("codex")
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    log.info("🤖 asking codex exec\n"
             "model: %s\n"
             "prompt: %d chars\n"
             "timeout: %ds", model or "default", len(prompt), timeout)
    # The answer file sits apart, so the folder the CLI works in stays empty.
    with tempfile.TemporaryDirectory(prefix="dp_codex_out_", ignore_cleanup_errors=True) as out_dir:
        answer = os.path.join(out_dir, "answer.txt")
        cmd = [binary, "exec", "--skip-git-repo-check", "--ephemeral",
               "--sandbox", sandbox, "-o", answer]
        if model:
            cmd += ["-m", model]
        for image in images:
            cmd += ["--image", image]
        cmd.append("-")
        _run_cli(cmd, prompt, label="codex exec", env=env, timeout=timeout, cancel=cancel,
                 cwd=cwd)
        try:
            with open(answer, encoding="utf-8", errors="replace") as fh:
                text = fh.read().strip()
        except OSError:
            text = ""
    if not text:
        raise RuntimeError("codex exec gave no answer")
    return text


def call_opencode_cli(prompt: str, model: str = "", timeout: int = 600,
                      cancel=None, cwd: str = "", files: Sequence[str] = (),
                      **_ignored) -> str:
    """Run `opencode run` with the prompt on stdin and return its answer.

    Every tool permission is denied by an inline config, and the project
    config of whatever folder it sits in is not read."""
    check_cli_model("opencode", model)
    binary = _cli_binary("opencode")
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    env["OPENCODE_CONFIG_CONTENT"] = OPENCODE_NO_TOOLS
    env["OPENCODE_DISABLE_PROJECT_CONFIG"] = "1"
    log.info("🤖 asking opencode run\n"
             "model: %s\n"
             "prompt: %d chars\n"
             "timeout: %ds", model or "default", len(prompt), timeout)
    cmd = [binary, "run"]
    if model:
        cmd += ["-m", model]
    for name in files:   # attached to the message: seen without a tool
        cmd += ["--file", name]
    out = _run_cli(cmd, prompt, label="opencode run", env=env, timeout=timeout, cancel=cancel,
                   cwd=cwd)
    text = ANSI_ESCAPE.sub("", out).strip()
    if not text:
        raise RuntimeError("opencode run gave no answer")
    return text


def resolve_bash() -> str | None:
    """The bash an own command runs in: Git Bash on Windows, never WSL's."""
    if os.name != "nt":
        return shutil.which("bash")
    for candidate in GIT_BASH:
        path = os.path.expanduser(candidate)
        if os.path.isfile(path):
            return path
    found = which_outside_cwd("bash")
    if found and "system32" not in found.lower():
        return found
    return None


def own_program(command: str) -> str:
    """The program an own command line starts, by name only: the rest of the
    line may hold a key, so logs and labels show this much."""
    try:
        first = shlex.split(command, posix=os.name != "nt")[0]
    except (ValueError, IndexError):
        return ""
    return os.path.basename(first.strip('"'))


def own_where(command: str, shell: str) -> str | None:
    """Where the program or shell of an own command is, or None. A program on
    a network share is named as typed: asking for it would send this user's
    login to a host that may be half typed."""
    if shell == "powershell":
        return which_outside_cwd("powershell")
    if shell == "cmd":
        return os.environ.get("COMSPEC") or shutil.which("cmd")
    if shell == "bash":
        return resolve_bash()
    try:
        first = shlex.split(command, posix=os.name != "nt")[0].strip('"')
    except (ValueError, IndexError):
        return None
    if is_foreign_network(first):
        return first
    return first if os.path.isfile(first) else which_outside_cwd(first)


# A Claude Code login folder name that goes into a shell line unquoted-safe.
LOGIN_FOLDER = re.compile(r"\.claude-[A-Za-z0-9._-]+")


def claude_logins(home: Path | None = None) -> list[tuple[str, str, str]]:
    """Each extra Claude Code login on this PC (a `~/.claude-<name>` folder
    `claude_config_dirs` finds) as (folder name, own command line, shell).
    The line points claude at that folder through CLAUDE_CONFIG_DIR, so it
    answers with that login's account; plain ~/.claude is the claude CLI's
    own default and needs no line."""
    logins = []
    for path in claude_config_dirs(str(home) if home is not None else ""):
        folder = Path(path)
        if not LOGIN_FOLDER.fullmatch(folder.name):
            continue
        if os.name == "nt":
            line = f'$env:CLAUDE_CONFIG_DIR = "$HOME\\{folder.name}"; claude -p'
            logins.append((folder.name, line, "powershell"))
        else:
            logins.append((folder.name, f'CLAUDE_CONFIG_DIR="$HOME/{folder.name}" claude -p', "bash"))
    return logins


def own_argv(command: str, shell: str):
    """What Popen starts for an own command. A Windows program line goes as
    it stands: splitting it would keep its quotes inside the parts."""
    if shell == "powershell":
        powershell = which_outside_cwd("powershell")
        if not powershell:
            raise RuntimeError("own command: no PowerShell found")
        # PowerShell writes its own text (a cmdlet's output, its errors) in
        # the console's code page; the answer is read as UTF-8.
        return [powershell, "-NoProfile", "-NonInteractive",
                "-Command", "[Console]::OutputEncoding = [Text.Encoding]::UTF8; " + command]
    if shell == "cmd":
        return f'"{os.environ.get("COMSPEC") or "cmd.exe"}" /d /s /c "{command}"'
    if shell == "bash":
        bash = resolve_bash()
        if not bash:
            raise RuntimeError("own command: no bash found (Git Bash on Windows)")
        return [bash, "-c", command]
    return command if os.name == "nt" else shlex.split(command)


def call_own_cli(prompt: str, command: str = "", shell: str = "program",
                 timeout: int = 600, cancel=None, cwd: str = "", **_ignored) -> str:
    """Run the own command of ⚙ Settings → 🤖 AI with the prompt on stdin and
    return what it printed. Only the program's name goes into the log."""
    if not command.strip():
        raise RuntimeError("no own command set in ⚙ Settings → 🤖 AI")
    if shell not in OWN_SHELLS:
        raise RuntimeError(f"own command: cannot run it with {shell!r} here")
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    log.info("🤖 asking an own command\n"
             "program: %s\n"
             "run with: %s\n"
             "prompt: %d chars\n"
             "timeout: %ds", own_program(command), shell, len(prompt), timeout)
    out = _run_cli(own_argv(command, shell), prompt, label="own command", env=env,
                   timeout=timeout, cancel=cancel, cwd=cwd)
    text = ANSI_ESCAPE.sub("", out).strip()
    if not text:
        raise RuntimeError("own command gave no answer")
    return text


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
