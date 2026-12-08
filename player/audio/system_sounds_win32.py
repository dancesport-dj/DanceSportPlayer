"""The Win32 half of 🔕 keeping Windows' own sounds off the PA — raw ctypes.

Windows plays every one of its sounds — the error ding, the notification chime,
a USB stick plugged in, and a QMessageBox of our own — through ONE audio session
per output device, the "System Sounds" slider of the volume mixer. Muting that
session silences all of them on that card while the music, which is a session
of its own, plays on untouched.

Same approach as shared.taskbar_win32: no comtypes, no pycaw, so the Core Audio
interfaces are called through their vtables by index. Nothing here decides
anything — player.audio.system_sounds owns the when. Importing it on a Mac raises.
"""

import ctypes
import sys

if sys.platform != "win32":   # pragma: no cover - guarded by the caller
    raise ImportError("player.audio.system_sounds_win32 is Windows-only")

from shared.taskbar_win32 import GUID, method, release

ole32 = ctypes.windll.ole32

# Vtable slots, fixed by mmdeviceapi.h / audiopolicy.h / audioclient.h.
QUERY_INTERFACE = 0
ENUM_AUDIO_ENDPOINTS = 3      # IMMDeviceEnumerator
COLLECTION_COUNT = 3          # IMMDeviceCollection
COLLECTION_ITEM = 4
ACTIVATE = 3                  # IMMDevice
GET_ID = 5
GET_SESSION_ENUMERATOR = 5    # IAudioSessionManager2
SESSION_COUNT = 3             # IAudioSessionEnumerator
GET_SESSION = 4
IS_SYSTEM_SOUNDS = 15         # IAudioSessionControl2
SET_MUTE = 5                  # ISimpleAudioVolume
GET_MUTE = 6

E_RENDER = 0
DEVICE_STATE_ACTIVE = 1
CLSCTX_ALL = 0x17
S_OK = 0

CLSID_MM_DEVICE_ENUMERATOR = GUID(0xBCDE0395, 0xE52F, 0x467C,
                                    (0x8E, 0x3D, 0xC4, 0x57, 0x92, 0x91, 0x69, 0x2E))
IID_MM_DEVICE_ENUMERATOR = GUID(0xA95664D2, 0x9614, 0x4F35,
                                  (0xA7, 0x46, 0xDE, 0x8D, 0xB6, 0x36, 0x17, 0xE6))
IID_AUDIO_SESSION_MANAGER2 = GUID(0x77AA99A0, 0x1BD6, 0x484F,
                                    (0x8B, 0xC7, 0x2C, 0x65, 0x4C, 0x9A, 0x9B, 0x6F))
IID_AUDIO_SESSION_CONTROL2 = GUID(0xBFB7FF88, 0x7239, 0x4FC9,
                                    (0x8F, 0xA2, 0x07, 0xC9, 0x50, 0xBE, 0x9C, 0x6D))
IID_SIMPLE_AUDIO_VOLUME = GUID(0x87CE5498, 0x68D6, 0x44E5,
                                 (0x92, 0x15, 0x6D, 0xA4, 0x7E, 0xF8, 0x83, 0xD8))

PTR = ctypes.POINTER(ctypes.c_void_p)

def _query(ptr: int, iid: GUID) -> int | None:
    out = ctypes.c_void_p()
    try:
        method(ptr, QUERY_INTERFACE, ctypes.c_void_p, PTR)(
            ptr, ctypes.byref(iid), ctypes.byref(out))
    except OSError:
        return None
    return out.value


def _system_sounds_of(device: int) -> int | None:
    """The ISimpleAudioVolume of one device's System Sounds session."""
    mgr = ctypes.c_void_p()
    method(device, ACTIVATE, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p,
            PTR)(device, ctypes.byref(IID_AUDIO_SESSION_MANAGER2),
                  CLSCTX_ALL, None, ctypes.byref(mgr))
    if not mgr.value:
        return None
    sessions = ctypes.c_void_p()
    try:
        method(mgr.value, GET_SESSION_ENUMERATOR, PTR)(
            mgr.value, ctypes.byref(sessions))
    finally:
        release(mgr.value)
    if not sessions.value:
        return None
    found = None
    try:
        count = ctypes.c_int()
        method(sessions.value, SESSION_COUNT, ctypes.POINTER(ctypes.c_int))(
            sessions.value, ctypes.byref(count))
        for i in range(count.value):
            ctl = ctypes.c_void_p()
            method(sessions.value, GET_SESSION, ctypes.c_int, PTR)(
                sessions.value, i, ctypes.byref(ctl))
            if not ctl.value:
                continue
            ctl2 = _query(ctl.value, IID_AUDIO_SESSION_CONTROL2)
            try:
                if ctl2 and method(ctl2, IS_SYSTEM_SOUNDS)(ctl2) == S_OK:
                    found = _query(ctl.value, IID_SIMPLE_AUDIO_VOLUME)
            finally:
                if ctl2:
                    release(ctl2)
                release(ctl.value)
            if found:
                break
    finally:
        release(sessions.value)
    return found


def _device_id(device: int) -> str:
    """The endpoint id — stable across unplugging and plugging back in."""
    out = ctypes.c_wchar_p()
    method(device, GET_ID, ctypes.POINTER(ctypes.c_wchar_p))(
        device, ctypes.byref(out))
    try:
        return out.value or ""
    finally:
        ole32.CoTaskMemFree(out)


def system_sound_volumes() -> list[tuple[str, int]]:
    """(endpoint id, ISimpleAudioVolume) per active output device — all of
    them, not just the default: the operator can switch the default
    mid-evening and the app's music follows it. The caller releases every
    pointer it gets."""
    enum = ctypes.c_void_p()
    hr = ole32.CoCreateInstance(ctypes.byref(CLSID_MM_DEVICE_ENUMERATOR), None,
                                 CLSCTX_ALL,
                                 ctypes.byref(IID_MM_DEVICE_ENUMERATOR),
                                 ctypes.byref(enum))
    if hr < 0 or not enum.value:
        return []
    volumes: list[tuple[str, int]] = []
    try:
        coll = ctypes.c_void_p()
        method(enum.value, ENUM_AUDIO_ENDPOINTS, ctypes.c_int, ctypes.c_ulong,
                PTR)(enum.value, E_RENDER, DEVICE_STATE_ACTIVE,
                      ctypes.byref(coll))
        if not coll.value:
            return volumes
        try:
            count = ctypes.c_uint()
            method(coll.value, COLLECTION_COUNT, ctypes.POINTER(ctypes.c_uint))(
                coll.value, ctypes.byref(count))
            for i in range(count.value):
                dev = ctypes.c_void_p()
                method(coll.value, COLLECTION_ITEM, ctypes.c_uint, PTR)(
                    coll.value, i, ctypes.byref(dev))
                if not dev.value:
                    continue
                vol = None
                try:
                    vol = _system_sounds_of(dev.value)
                    if vol:
                        volumes.append((_device_id(dev.value), vol))
                except OSError:   # a device that refuses — skip it, not all
                    if vol:
                        release(vol)
                finally:
                    release(dev.value)
        finally:
            release(coll.value)
    finally:
        release(enum.value)
    return volumes


def get_mute(vol: int) -> bool:
    muted = ctypes.c_int()
    method(vol, GET_MUTE, ctypes.POINTER(ctypes.c_int))(vol, ctypes.byref(muted))
    return bool(muted.value)


def set_mute(vol: int, on: bool) -> None:
    method(vol, SET_MUTE, ctypes.c_int, ctypes.c_void_p)(vol, int(on), None)
