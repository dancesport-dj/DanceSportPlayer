"""Which process is at the other end of a local TCP connection (Windows).

The Rubber Band stretch listens on a local port for the ffmpeg it started;
any program on the machine can connect there, so it asks Windows who did.
"""
import ctypes
import socket
import sys
from ctypes import wintypes

TCP_TABLE_OWNER_PID_ALL = 5
ERROR_INSUFFICIENT_BUFFER = 122


class _Row(ctypes.Structure):
    """MIB_TCPROW_OWNER_PID: ports in network byte order in the low word."""
    _fields_ = [("state", wintypes.DWORD), ("local_addr", wintypes.DWORD),
                ("local_port", wintypes.DWORD), ("remote_addr", wintypes.DWORD),
                ("remote_port", wintypes.DWORD), ("pid", wintypes.DWORD)]


def peer_pid(conn: socket.socket) -> int | None:
    """The process id behind `conn`'s far end, or None where it can't be
    told (not Windows, the table could not be read)."""
    if sys.platform != "win32":
        return None
    far, near = conn.getpeername()[1], conn.getsockname()[1]
    for row in _tcp_rows():
        if (socket.ntohs(row.local_port & 0xFFFF) == far
                and socket.ntohs(row.remote_port & 0xFFFF) == near):
            return row.pid
    return None


def _tcp_rows() -> list[_Row]:
    get_table = ctypes.windll.iphlpapi.GetExtendedTcpTable
    size = wintypes.DWORD(0)
    for _ in range(3):   # the table can grow between the size query and the read
        buf = ctypes.create_string_buffer(size.value or 4)
        err = get_table(buf, ctypes.byref(size), False, socket.AF_INET,
                        TCP_TABLE_OWNER_PID_ALL, 0)
        if err == 0:
            count = wintypes.DWORD.from_buffer(buf).value
            rows = (_Row * count).from_buffer(buf, ctypes.sizeof(wintypes.DWORD))
            return list(rows)
        if err != ERROR_INSUFFICIENT_BUFFER:
            break
    return []


TH32CS_SNAPPROCESS = 0x2


class _ProcessEntry(ctypes.Structure):
    """PROCESSENTRY32W."""
    _fields_ = [("size", wintypes.DWORD), ("usage", wintypes.DWORD),
                ("pid", wintypes.DWORD), ("heap_id", ctypes.c_size_t),
                ("module_id", wintypes.DWORD), ("threads", wintypes.DWORD),
                ("parent_pid", wintypes.DWORD), ("priority", ctypes.c_long),
                ("flags", wintypes.DWORD), ("exe", ctypes.c_wchar * 260)]


def parent_pid(pid: int) -> int | None:
    """The process that started `pid`, None where it can't be told. A shim
    (a package manager's ffmpeg.exe, the venv's python.exe) starts the real
    program as its child, and that child is the one that connects."""
    if sys.platform != "win32":
        return None
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == wintypes.HANDLE(-1).value:
        return None
    try:
        entry = _ProcessEntry()
        entry.size = ctypes.sizeof(_ProcessEntry)
        more = kernel32.Process32FirstW(snap, ctypes.byref(entry))
        while more:
            if entry.pid == pid:
                return entry.parent_pid
            more = kernel32.Process32NextW(snap, ctypes.byref(entry))
        return None
    finally:
        kernel32.CloseHandle(snap)
