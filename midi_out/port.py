"""The MIDI port. On Windows through the system itself, nothing to install; elsewhere through python-rtmidi.

A port named "udp:9000" sends each message to that local network port instead: for tests without a MIDI cable. The
message is followed by the instant it left (time.perf_counter(), 8 bytes): a busy computer can wake the receiver late.
"""
import socket
import struct
import sys
import time


class PortError(Exception):
    pass


class WindowsPort:
    """winmm.dll, part of every Windows."""

    def __init__(self, number):
        import ctypes
        self._dll = ctypes.WinDLL("winmm")
        self._dll.midiOutShortMsg.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
        self._dll.midiOutReset.argtypes = self._dll.midiOutClose.argtypes = (ctypes.c_void_p,)
        self._handle = ctypes.c_void_p()
        error = self._dll.midiOutOpen(ctypes.byref(self._handle), ctypes.c_uint(number), None, None, 0)
        if error:
            raise PortError(f"Windows cannot open this MIDI port (error {error}). Is another program using it?")

    @staticmethod
    def names():
        import ctypes

        class Caps(ctypes.Structure):
            _fields_ = [("mid", ctypes.c_uint16), ("pid", ctypes.c_uint16), ("version", ctypes.c_uint32),
                        ("name", ctypes.c_wchar * 32), ("technology", ctypes.c_uint16), ("voices", ctypes.c_uint16),
                        ("notes", ctypes.c_uint16), ("channels", ctypes.c_uint16), ("support", ctypes.c_uint32)]

        dll, names = ctypes.WinDLL("winmm"), []
        dll.midiOutGetDevCapsW.argtypes = (ctypes.c_size_t, ctypes.c_void_p, ctypes.c_uint)
        for i in range(dll.midiOutGetNumDevs()):
            caps = Caps()
            names.append("?" if dll.midiOutGetDevCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps)) else caps.name)
        return names

    def send(self, message):
        error = self._dll.midiOutShortMsg(self._handle, int.from_bytes(bytes(message), "little"))
        if error:
            raise PortError(f"The MIDI port does not answer (error {error}). Unplugged?")

    def close(self):
        self._dll.midiOutClose(self._handle)


class RtMidiPort:
    def __init__(self, number):
        self._out = _rtmidi().MidiOut()
        self._out.open_port(number)

    @staticmethod
    def names():
        return _rtmidi().MidiOut().get_ports()

    def send(self, message):
        self._out.send_message(list(message))

    def close(self):
        self._out.close_port()


class UdpPort:
    def __init__(self, number):
        self._to = ("127.0.0.1", number)
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def send(self, message):
        self._socket.sendto(bytes(message) + struct.pack("<d", time.perf_counter()), self._to)

    def close(self):
        self._socket.close()


def _rtmidi():
    try:
        import rtmidi
    except ImportError:
        raise PortError("Outside Windows, MIDI needs the library python-rtmidi") from None
    return rtmidi


def port_names():
    return (WindowsPort if sys.platform == "win32" else RtMidiPort).names()


def open_port(wanted):
    """The port whose name contains `wanted`. Never another one: Windows also lists a synthesizer that would be heard."""
    if wanted.startswith("udp:"):
        return UdpPort(int(wanted[4:]))
    names = port_names()
    for number, name in enumerate(names):
        if wanted.lower() in name.lower():
            return (WindowsPort if sys.platform == "win32" else RtMidiPort)(number)
    raise PortError(f"No MIDI port named '{wanted}'. Ports: {', '.join(names) or 'none'}")
