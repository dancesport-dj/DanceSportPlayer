"""🎛 HID input from a DJ controller that does not speak MIDI — through hidapi.

Native Instruments' Traktor controllers (and others) talk HID unless switched
into a MIDI mode. HID has no notion of "button 3": a device sends a report of
raw bytes, and `planner.playing.controller.hid_controls` turns the bytes that changed
into controls the 🎛 learn step can bind. hidapi (the `hid` module) is
optional; without it there are simply no HID devices.

Nothing Qt lives here. Reports are read on a thread of our own and handed to
the callback from that thread; the caller moves them onto the GUI thread.
"""

import contextlib
import logging
import threading

log = logging.getLogger("dancesport.hid")

try:
    import hid
except ImportError:   # pragma: no cover - hidapi not installed
    hid = None

# USB vendors of DJ controllers listed without "all HID devices" ticked:
# Native Instruments, Pioneer DJ, inMusic (Numark / Denon DJ), Hercules,
# Reloop, Korg, Allen & Heath, Behringer.
DJ_VENDORS = frozenset({0x17CC, 0x2B73, 0x08E4, 0x15E4, 0x06F8, 0x200C,
                        0x0944, 0x22F0, 0x1397})
READ_SIZE = 256
READ_TIMEOUT_MS = 200
CLOSE_JOIN_SECS = 1.0   # how long close() waits for the reader to finish its read

def _hid_id(vendor: int, product: int) -> str:
    return f"{vendor:04x}:{product:04x}"


def _units() -> dict[str, list[dict]]:
    """The interfaces of every HID unit plugged in now, by id. A second unit
    of the same model (told apart by its serial number) is "vvvv:pppp #2",
    as two identical MIDI controllers are; units without a serial can't be
    told apart and stay one."""
    if hid is None:
        return {}
    units, serials = {}, {}
    for d in hid.enumerate():
        ident = _hid_id(d.get("vendor_id", 0), d.get("product_id", 0))
        seen = serials.setdefault(ident, [])
        serial = d.get("serial_number") or ""
        if serial not in seen:
            seen.append(serial)
        n = seen.index(serial) + 1
        units.setdefault(ident if n == 1 else f"{ident} #{n}", []).append(d)
    return units


def list_devices(all_devices: bool = False) -> list[tuple[str, str]]:
    """(id, name) per HID device plugged in now, one entry per device however
    many interfaces it has. DJ vendors only unless `all_devices`."""
    out = []
    for ident, ifaces in _units().items():
        d = ifaces[0]
        if not (all_devices or d.get("vendor_id", 0) in DJ_VENDORS):
            continue
        name = " ".join(s for s in (d.get("manufacturer_string") or "",
                                    d.get("product_string") or "")
                        if s.strip()) or ident
        out.append((ident, name.strip()))
    return out


def _path_for(ident: str):
    """The interface to read: the vendor-defined one (where controllers put
    their buttons), else the device's first."""
    ifaces = _units().get(ident)
    if not ifaces:
        return None
    for d in ifaces:
        if d.get("usage_page", 0) >= 0xFF00:
            return d["path"]
    return ifaces[0]["path"]


class HidInput:
    """One open HID device. `on_report(bytes)` runs on the reader thread for
    every input report; `close()` stops it."""

    def __init__(self, ident: str, on_report):
        if hid is None:
            raise OSError("HID input needs the hidapi package")
        path = _path_for(ident)
        if path is None:
            raise OSError(f"HID device not found: {ident}")
        self.name = ident
        self.dev = hid.device()
        try:
            self.dev.open_path(path)
        except OSError as exc:
            raise OSError(f"could not open HID device {ident} — another "
                          f"program may hold it ({exc})") from exc
        self.on_report = on_report
        self.stop = threading.Event()
        # The handle must not be freed under a read still running natively:
        # whichever of close() and the ending reader comes last closes it.
        self.lock = threading.Lock()
        self.reader_ended = False
        self.close_owed = False
        self._thread = threading.Thread(target=self._run, name="hid-input",
                                        daemon=True)
        self._thread.start()

    def _run(self):
        try:
            self._read_reports()
        finally:
            with self.lock:
                self.reader_ended = True
                close_now = self.close_owed
            if close_now:
                self._close_device()

    def _read_reports(self):
        while not self.stop.is_set():
            try:
                data = self.dev.read(READ_SIZE, READ_TIMEOUT_MS)
            except (OSError, ValueError):
                log.warning("🎛 HID device %s stopped answering", self.name)
                break
            if data:
                try:
                    self.on_report(bytes(data))
                except Exception:
                    log.exception("🎛 HID report handler failed")

    @property
    def alive(self) -> bool:
        """False once the reader has stopped — a read error is how an
        unplug shows up, and asking costs nothing (an enumeration does)."""
        return self._thread.is_alive()

    def close(self) -> None:
        self.stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=CLOSE_JOIN_SECS)
        with self.lock:
            if not self.reader_ended:
                self.close_owed = True   # still in dev.read(): it closes on its way out
                return
        self._close_device()

    def _close_device(self) -> None:
        with contextlib.suppress(OSError):
            self.dev.close()
