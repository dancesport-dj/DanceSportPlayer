"""🖥 The machine the app runs on, and what the app uses of it — for session.log.

A tester's slow start could not be weighed: his log said neither what kind of
computer it ran on nor how busy the app kept it. Standard library only, one
branch per system; whatever a system won't tell comes back as None and is
logged as "?".
"""
import ctypes
import logging
import os
import platform
import re
import subprocess
import sys
import threading
import time
from contextlib import contextmanager, suppress
from pathlib import PureWindowsPath

log = logging.getLogger(__name__)

GB = 1024 ** 3
MB = 1024 ** 2


def os_name() -> str:
    """e.g. 'Windows 11 (10.0.26300) AMD64', 'macOS 14.5 arm64', 'Linux 6.8.0 x86_64'."""
    machine = platform.machine()
    if sys.platform == "darwin":
        return f"macOS {platform.mac_ver()[0]} {machine}"
    if sys.platform == "win32":
        return f"Windows {platform.release()} ({platform.version()}) {machine}"
    return f"{platform.system()} {platform.release()} {machine}"


def _command_output(*cmd: str) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def cpu_name() -> str | None:
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:  # pragma: allowlist secret (a registry path)
                return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        except OSError:
            return platform.processor() or None
    if sys.platform == "darwin":
        return _command_output("sysctl", "-n", "machdep.cpu.brand_string").strip() or None
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or None


class _MemoryStatus(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def ram() -> tuple[int | None, int | None]:
    """(total, available) bytes of physical memory."""
    if sys.platform == "win32":
        status = _MemoryStatus()
        status.dwLength = ctypes.sizeof(_MemoryStatus)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return status.ullTotalPhys, status.ullAvailPhys
        return None, None
    if sys.platform == "darwin":
        total = _command_output("sysctl", "-n", "hw.memsize").strip()
        # Free plus what macOS gives back on demand (inactive, purgeable,
        # speculative): roughly what Activity Monitor leaves out of "used".
        stat = _command_output("vm_stat")
        size = re.search(r"page size of (\d+) bytes", stat)
        pages = {k: int(v) for k, v in re.findall(r"Pages (\w+):\s+(\d+)", stat)}
        avail = None
        if size and pages:
            avail = int(size.group(1)) * sum(
                pages.get(k, 0) for k in ("free", "inactive", "purgeable", "speculative"))
        return (int(total) if total.isdigit() else None), avail
    info = {}
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                key, _, rest = line.partition(":")
                info[key] = int(rest.split()[0]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    return info.get("MemTotal"), info.get("MemAvailable")


class _ProcessMemory(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]


def app_ram() -> int | None:
    """Bytes of physical memory this process holds right now."""
    if sys.platform == "win32":
        counters = _ProcessMemory()
        counters.cb = ctypes.sizeof(_ProcessMemory)
        kernel32 = ctypes.windll.kernel32
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        if ctypes.windll.psapi.GetProcessMemoryInfo(
                ctypes.c_void_p(kernel32.GetCurrentProcess()),
                ctypes.byref(counters), counters.cb):
            return counters.WorkingSetSize
        return None
    if sys.platform == "darwin":
        rss = _command_output("ps", "-o", "rss=", "-p", str(os.getpid())).strip()
        return int(rss) * 1024 if rss.isdigit() else None
    try:
        with open("/proc/self/status", encoding="utf-8") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def runs_as(pid: int, name: str) -> bool:
    """Windows: whether process `pid` runs and its program file is called
    `name` (no ending; empty: any). A number is given out again after a
    process ends, so the number alone proves nothing. A process this user may
    not look at counts as running."""
    query, synchronize, access_denied, timed_out = 0x1000, 0x100000, 5, 0x102
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = ctypes.c_void_p
    handle = ctypes.c_void_p(kernel32.OpenProcess(query | synchronize, False, pid))
    if not handle:
        return ctypes.get_last_error() == access_denied
    try:
        if kernel32.WaitForSingleObject(handle, 0) != timed_out:
            return False
        path = ctypes.create_unicode_buffer(32768)
        size = ctypes.c_ulong(len(path))
        if not name or not kernel32.QueryFullProcessImageNameW(
                handle, 0, path, ctypes.byref(size)):
            return True
        return PureWindowsPath(path.value).stem.lower() == name.lower()
    finally:
        kernel32.CloseHandle(handle)


def _gb(n: int | None) -> str:
    return "?" if n is None else f"{n / GB:.1f} GB"


def _mb(n: int | None) -> str:
    return "?" if n is None else f"{n / MB:.0f} MB"


def machine_lines() -> str:
    """The session-start block: system, CPU and memory, one per line."""
    total, avail = ram()
    return (f"system: {os_name()}\n"
            f"cpu: {cpu_name() or '?'} ({os.cpu_count() or '?'} threads)\n"
            f"ram: {_gb(total)} total, {_gb(avail)} free\n"
            f"app ram: {_mb(app_ram())}")


ABOVE_NORMAL_PRIORITY_CLASS = 0x8000


def raise_process_priority() -> None:
    """🔊 The app above the other programs on Windows. On a PC with every core
    busy, Qt's own output started the music 1.6-4 s after ▶, as its decoder
    threads waited for CPU; above normal it starts in 0.3 s, as on an idle PC.
    The scan's threads still drop to lowest within it (lower_thread_priority),
    which is where other programs run. Linux and macOS are left alone: raising
    a process there takes root or is not offered."""
    if sys.platform != "win32":
        return
    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    kernel32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    kernel32.SetPriorityClass(kernel32.GetCurrentProcess(), ABOVE_NORMAL_PRIORITY_CLASS)



# Lowest, but not idle or background mode: the scan's Python code shares a lock
# with the GUI's, and a thread starved of CPU while holding it would stall the GUI.
LOWEST = -2               # Windows THREAD_PRIORITY_LOWEST
NICE = 15                 # Linux: a thread's own niceness
QOS_CLASS_UTILITY = 0x11   # macOS: long work the user follows by a progress bar
NORMAL = 0                # Windows THREAD_PRIORITY_NORMAL, Linux niceness 0
QOS_CLASS_DEFAULT = 0x15   # macOS: a thread with no class of its own


def lower_thread_priority() -> None:
    """🐢 The calling thread below the GUI and the audio player, for the
    library scan and its read-ahead: when the CPU is short, they wait, not the
    music. It changes no Python lock — the scan's Python code still takes
    turns with the GUI's. A system that refuses leaves the thread as it was."""
    _set_thread_priority(LOWEST, NICE, QOS_CLASS_UTILITY)


def normal_thread_priority() -> None:
    """🐇 The calling thread back at normal, for lowered work that must now
    end soon. A system that refuses (Linux within RLIMIT_NICE) leaves it low."""
    _set_thread_priority(NORMAL, NORMAL, QOS_CLASS_DEFAULT)


def _set_thread_priority(windows: int, nice: int, qos_class: int) -> None:
    try:
        if sys.platform == "win32":
            kernel32 = ctypes.WinDLL("kernel32")
            kernel32.GetCurrentThread.restype = ctypes.c_void_p
            kernel32.SetThreadPriority.argtypes = [ctypes.c_void_p, ctypes.c_int]
            kernel32.SetThreadPriority(kernel32.GetCurrentThread(), windows)
        elif sys.platform == "darwin":
            ctypes.CDLL(None).pthread_set_qos_class_self_np(qos_class, 0)
        else:
            # On Linux the niceness is per thread, under the thread's own id.
            os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), nice)
    except (OSError, AttributeError):
        pass


ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


def _hold_system_awake():
    """Ask the OS not to idle-sleep; answers how to let go, or None."""
    if sys.platform == "win32":
        # Per thread: the desk's screen hold on the GUI thread is not touched.
        kernel32 = ctypes.WinDLL("kernel32")
        kernel32.SetThreadExecutionState.argtypes = [ctypes.c_uint]
        kernel32.SetThreadExecutionState.restype = ctypes.c_uint
        if not kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED):
            return None
        return lambda: kernel32.SetThreadExecutionState(ES_CONTINUOUS)
    if sys.platform == "darwin":
        # -i only: the screen may go dark, the machine keeps working.
        # -w ties the helper to us, so a crash does not leave it holding.
        proc = subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])

        def let_go():
            proc.terminate()
            # Reaped here, not left a zombie until some later Popen.
            with suppress(subprocess.TimeoutExpired):
                proc.wait(timeout=2)
        return let_go
    return None


@contextmanager
def system_kept_awake(reason: str):
    """☕ The machine stays out of idle sleep while the block runs.

    A Mac left alone with the lyrics pass slept after its idle time, and its
    maintenance wakes every 15 minutes let it do two or three titles each:
    1251 titles in eleven hours instead of about 250 an hour. A system that
    refuses leaves the block running as it would have anyway."""
    try:
        release = _hold_system_awake()
    except (OSError, AttributeError) as ex:
        log.warning("☕ System could not be kept awake\n"
                    "for: %s\n"
                    "error: %s", reason, ex)
        release = None
    if release is not None:
        log.info("☕ System kept awake\nfor: %s", reason)
    try:
        yield
    finally:
        if release is not None:
            release()
            log.info("☕ System released to its idle timer\nfor: %s", reason)


class UsageMeter:
    """What the app uses right now: its memory, the machine's free memory, and
    its CPU time since the last reading as a share of one core (above 100 %
    means more than one core was busy) and of the whole machine."""

    def __init__(self):
        self.wall = time.perf_counter()
        self.cpu = time.process_time()

    def lines(self) -> str:
        wall, cpu = time.perf_counter(), time.process_time()
        share = (cpu - self.cpu) / (wall - self.wall) * 100 if wall > self.wall else 0.0
        self.wall, self.cpu = wall, cpu
        cpu_line = f"app cpu: {share:.0f} % of one core"
        cores = os.cpu_count()
        if cores:
            cpu_line += f" = {share / 100:.1f} of {cores} cores ({share / cores:.0f} %)"
        return (f"app ram: {_mb(app_ram())}\n"
                f"free ram: {_gb(ram()[1])}\n"
                f"{cpu_line}")
